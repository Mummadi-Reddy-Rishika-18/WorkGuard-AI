import json

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import WorkflowDefinition, WorkflowRun, ReviewTask
from .services import execute_workflow, ordered_nodes


def workflow_data(item):
    return {
        "id": item.id,
        "name": item.name,
        "definition": item.definition,
        "is_active": item.is_active,
        "interval_minutes": item.interval_minutes,
        "next_run_at": item.next_run_at.isoformat() if item.next_run_at else None,
        "last_run_at": item.last_run_at.isoformat() if item.last_run_at else None,
        "created_at": item.created_at.isoformat(),
    }


@csrf_exempt
def workflows(request):
    company = request.company
    if request.method == "GET":
        return JsonResponse({"workflows": [workflow_data(x) for x in WorkflowDefinition.objects.filter(company=company)]})
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        if not isinstance(data, dict):
            return JsonResponse({"detail": "Send a JSON object."}, status=400)
        name = str(data.get("name", "Untitled workflow")).strip()[:120]
        definition = data.get("definition")
        interval = data.get("interval_minutes")
        if not name or not isinstance(definition, dict):
            return JsonResponse({"detail": "Provide a workflow name and definition."}, status=400)
        ordered_nodes(definition)
        if interval is not None:
            interval = int(interval)
            if interval < 15 or interval > 10080:
                return JsonResponse({"detail": "Schedule interval must be between 15 and 10080 minutes."}, status=400)
        item = WorkflowDefinition.objects.create(
            company=company, created_by=request.user, name=name,
            definition=definition, interval_minutes=interval,
            next_run_at=timezone.now() if interval else None,
        )
        return JsonResponse({"workflow": workflow_data(item)}, status=201)
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        return JsonResponse({"detail": str(exc) or "Invalid workflow data."}, status=400)


@csrf_exempt
def workflow_detail(request, workflow_id):
    item = WorkflowDefinition.objects.filter(company=request.company, pk=workflow_id).first()
    if item is None:
        return JsonResponse({"detail": "Workflow not found."}, status=404)
    if request.method == "GET":
        return JsonResponse({"workflow": workflow_data(item)})
    if request.method == "PUT":
        try:
            data = json.loads(request.body or "{}")
            if not isinstance(data, dict):
                return JsonResponse({"detail": "Send a JSON object."}, status=400)
            if "name" in data:
                item.name = str(data["name"]).strip()[:120]
            if "definition" in data:
                ordered_nodes(data["definition"])
                item.definition = data["definition"]
            if "is_active" in data:
                item.is_active = bool(data["is_active"])
            if "interval_minutes" in data:
                interval = data["interval_minutes"]
                interval = int(interval) if interval is not None else None
                if interval is not None and not 15 <= interval <= 10080:
                    return JsonResponse({"detail": "Schedule interval must be between 15 and 10080 minutes."}, status=400)
                item.interval_minutes = interval
                item.next_run_at = timezone.now() if interval and item.is_active else None
            item.save()
            return JsonResponse({"workflow": workflow_data(item)})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return JsonResponse({"detail": str(exc) or "Invalid workflow data."}, status=400)
    if request.method == "DELETE":
        item.delete()
        return JsonResponse({"message": "Workflow deleted."})
    return JsonResponse({"detail": "Method not allowed."}, status=405)


@csrf_exempt
def run_workflow(request, workflow_id):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    item = WorkflowDefinition.objects.filter(company=request.company, pk=workflow_id).first()
    if item is None:
        return JsonResponse({"detail": "Workflow not found."}, status=404)
    run = execute_workflow(item, actor=request.user)
    return JsonResponse({
        "run": {
            "id": run.id, "status": run.status, "result": run.result,
            "error": run.error, "started_at": run.started_at.isoformat(),
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        }
    }, status=status)


@csrf_exempt
def reviews(request):
    if request.method == "GET":
        items = ReviewTask.objects.filter(company=request.company).select_related("assigned_to")
        return JsonResponse({"reviews": [{
            "id": x.id, "title": x.title, "description": x.description,
            "severity": x.severity, "status": x.status,
            "assigned_to": x.assigned_to.email if x.assigned_to else None,
            "created_at": x.created_at.isoformat(),
        } for x in items[:200]]})
    return JsonResponse({"detail": "Method not allowed."}, status=405)


@csrf_exempt
def complete_review(request, review_id):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    item = ReviewTask.objects.filter(company=request.company, pk=review_id).first()
    if item is None:
        return JsonResponse({"detail": "Review task not found."}, status=404)
    item.status = "Completed"
    item.completed_by = request.user
    item.completed_at = timezone.now()
    item.save(update_fields=["status", "completed_by", "completed_at"])
    return JsonResponse({"message": "Review task completed."})
