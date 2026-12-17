from collections import deque
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from accounts.models import BusinessNotification
from employees.models import Employee
from attendance.models import Attendance
from payroll.models import Payroll
from compliance.models import ComplianceDocument
from .models import WorkflowDefinition, WorkflowRun, ReviewTask


ALLOWED_STEPS = {"employees", "attendance", "payroll", "compliance", "risk", "condition", "review", "report"}


def ordered_nodes(definition):
    if not isinstance(definition, dict):
        raise ValueError("Workflow definition must be an object.")
    nodes = definition.get("nodes", [])
    edges = definition.get("edges", [])
    if (
        not isinstance(nodes, list)
        or not isinstance(edges, list)
        or len(nodes) > 50
        or len(edges) > 100
    ):
        raise ValueError("Workflow must contain no more than 50 steps and 100 connections.")
    node_map = {}
    for node in nodes:
        if not isinstance(node, dict) or not node.get("id") or not isinstance(node.get("data"), dict):
            raise ValueError("Each workflow step must have an id and data.")
        kind = node["data"].get("kind")
        if kind not in ALLOWED_STEPS:
            raise ValueError("Workflow contains an unsupported step.")
        node_map[str(node["id"])] = node
    incoming = {key: 0 for key in node_map}
    outgoing = {key: [] for key in node_map}
    for edge in edges:
        if not isinstance(edge, dict):
            raise ValueError("Workflow connection is invalid.")
        source, target = str(edge.get("source", "")), str(edge.get("target", ""))
        if source not in node_map or target not in node_map:
            raise ValueError("Workflow connection references a missing step.")
        outgoing[source].append(target)
        incoming[target] += 1
    queue = deque(key for key in node_map if incoming[key] == 0)
    result = []
    while queue:
        key = queue.popleft()
        result.append(node_map[key])
        for target in outgoing[key]:
            incoming[target] -= 1
            if incoming[target] == 0:
                queue.append(target)
    if len(result) != len(node_map):
        raise ValueError("Workflow contains a connection loop.")
    return result


def execute_workflow(workflow, actor=None):
    run = WorkflowRun.objects.create(workflow=workflow, status="Running")
    company = workflow.company
    context = {"high_risk": 0, "results": [], "should_review": False}
    try:
        nodes = ordered_nodes(workflow.definition or {})
        for node in nodes:
            kind = node["data"]["kind"]
            if kind == "employees":
                count = Employee._base_manager.filter(company=company).count()
                result = f"{count} employee records loaded"
            elif kind == "attendance":
                count = Attendance._base_manager.filter(employee__company=company).count()
                result = f"{count} attendance records loaded"
            elif kind == "payroll":
                qs = Payroll._base_manager.filter(employee__company=company)
                result = f"{qs.count()} payroll records checked (amounts are not exposed in workflow results)"
            elif kind == "compliance":
                qs = ComplianceDocument._base_manager.filter(employee__company=company)
                result = f"{qs.count()} compliance documents checked"
            elif kind == "risk":
                expired = ComplianceDocument._base_manager.filter(
                    employee__company=company, expiry_date__lt=timezone.localdate()
                ).count()
                missing_email = Employee._base_manager.filter(company=company).filter(email="").count()
                inactive = Employee._base_manager.filter(company=company, status__iexact="Inactive").count()
                context["high_risk"] = expired + missing_email
                result = f"{context['high_risk']} high-priority flags; {inactive} inactive employees"
            elif kind == "condition":
                context["should_review"] = context["high_risk"] > 0
                result = "Review required" if context["should_review"] else "No high-priority flags"
            elif kind == "review":
                if context["should_review"]:
                    task, created = ReviewTask.objects.get_or_create(
                        company=company,
                        workflow_run=run,
                        title=f"Review findings from {workflow.name}",
                        defaults={
                            "description": f"The workflow identified {context['high_risk']} high-priority record flags. Verify the source records and resolve each item.",
                            "severity": "High",
                            "assigned_to": actor or workflow.created_by or company.owner,
                        },
                    )
                    result = f"Created review task #{task.pk}"
                else:
                    result = "Skipped: no high-priority flags"
            elif kind == "report":
                result = "Workflow summary saved. Download detailed reports from Reports."
            context["results"].append({"step_id": str(node["id"]), "kind": kind, "result": result})
        run.status = "Completed"
        run.result = context
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "result", "finished_at"])
        workflow.last_run_at = run.finished_at
        if workflow.interval_minutes:
            workflow.next_run_at = run.finished_at + timedelta(minutes=workflow.interval_minutes)
        workflow.save(update_fields=["last_run_at", "next_run_at", "updated_at"])
        if context["high_risk"]:
            BusinessNotification.objects.get_or_create(
                company=company,
                dedup_key=f"workflow-run-{run.pk}",
                defaults={
                    "category": "workflow",
                    "severity": "warning",
                    "title": f"Workflow review required: {workflow.name}",
                    "message": f"{context['high_risk']} high-priority findings were identified. Open Workflow Reviews to resolve them.",
                },
            )
        return run
    except Exception as exc:
        run.status = "Failed"
        run.error = str(exc)[:2000]
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "error", "finished_at"])
        workflow.last_run_at = run.finished_at
        if workflow.interval_minutes:
            workflow.next_run_at = run.finished_at + timedelta(minutes=workflow.interval_minutes)
        workflow.save(update_fields=["last_run_at", "next_run_at", "updated_at"])
        return run
