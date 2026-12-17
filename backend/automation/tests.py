from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from automation.models import WorkflowDefinition, WorkflowRun, ReviewTask
from accounts.models import BusinessNotification
from employees.models import Employee
from compliance.models import ComplianceDocument
from inventory.models import Product
from automation.services import execute_workflow


class WorkflowApiIntegrationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="automation-owner@example.test",
            email="automation-owner@example.test",
            password="Strong-Test-Password-2026!",
        )
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        self.company = Company.objects.create(name="Automation Test Company", owner=self.owner)
        CompanyMembership.objects.create(
            company=self.company, user=self.owner,
            role=CompanyMembership.ROLE_OWNER,
        )
        self.owner_token = Token.objects.create(user=self.owner)

        self.manager = User.objects.create_user(
            username="automation-manager@example.test",
            email="automation-manager@example.test",
            password="Strong-Test-Password-2026!",
        )
        AccountProfile.objects.create(user=self.manager, email_verified=True)
        CompanyMembership.objects.create(
            company=self.company, user=self.manager,
            role=CompanyMembership.ROLE_MANAGER,
        )
        self.manager_token = Token.objects.create(user=self.manager)

        self.employee_user = User.objects.create_user(
            username="automation-employee@example.test",
            email="automation-employee@example.test",
            password="Strong-Test-Password-2026!",
        )
        AccountProfile.objects.create(user=self.employee_user, email_verified=True)
        CompanyMembership.objects.create(
            company=self.company, user=self.employee_user,
            role=CompanyMembership.ROLE_EMPLOYEE,
        )
        self.employee_token = Token.objects.create(user=self.employee_user)

    def auth(self, token):
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def workflow_definition(self, kind="employees"):
        return {
            "nodes": [{
                "id": "step-1",
                "type": "workflowStep",
                "position": {"x": 0, "y": 0},
                "data": {
                    "kind": kind,
                    "title": "Integration test step",
                    "description": "Test",
                    "status": "Pending",
                },
            }],
            "edges": [],
        }

    def test_owner_can_save_and_run_company_workflow(self):
        self.auth(self.owner_token)
        response = self.client.post(
            "/api/automation/workflows/",
            data={
                "name": "Integration test",
                "definition": self.workflow_definition(),
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        workflow_id = response.json()["workflow"]["id"]

        run_response = self.client.post(
            f"/api/automation/workflows/{workflow_id}/run/",
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(run_response.status_code, 200, run_response.content)
        self.assertEqual(run_response.json()["run"]["status"], "Completed")
        self.assertEqual(WorkflowRun.objects.filter(workflow_id=workflow_id).count(), 1)

    def test_manager_can_run_workflow_without_payroll_amounts(self):
        self.auth(self.manager_token)
        response = self.client.post(
            "/api/automation/workflows/",
            data={
                "name": "Manager workflow",
                "definition": self.workflow_definition("payroll"),
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        workflow_id = response.json()["workflow"]["id"]
        run_response = self.client.post(
            f"/api/automation/workflows/{workflow_id}/run/",
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(run_response.status_code, 200, run_response.content)
        result_text = str(run_response.json()["run"]["result"])
        self.assertIn("payroll records checked", result_text)
        self.assertNotIn("₹", result_text)

    def test_employee_cannot_access_workflow_automation(self):
        self.auth(self.employee_token)
        response = self.client.get("/api/automation/workflows/")
        self.assertEqual(response.status_code, 403)


    def test_scheduled_worker_runs_due_company_workflow(self):
        workflow = WorkflowDefinition.objects.create(
            company=self.company,
            name="Scheduled integration workflow",
            definition=self.workflow_definition(),
            interval_minutes=60,
            next_run_at=timezone.now() - timedelta(minutes=10),
        )
        call_command("run_scheduled_workflows", stdout=StringIO())
        workflow.refresh_from_db()
        self.assertEqual(WorkflowRun.objects.filter(workflow=workflow, status="Completed").count(), 1)
        self.assertGreater(workflow.next_run_at, timezone.now())

    def test_risk_workflow_creates_assigned_review_task_and_notification(self):
        today = timezone.localdate()
        employee = Employee.objects.create(
            company=self.company,
            employee_id="AUTO-RISK-001",
            full_name="Risk Review Employee",
            email="risk.review@example.test",
            phone="9000000001",
            department="Operations",
            designation="Staff",
            joining_date=today - timedelta(days=90),
            monthly_salary=Decimal("20000.00"),
            status="Active",
        )
        ComplianceDocument.objects.create(
            employee=employee,
            document_type="Employment Agreement",
            document_name="Expired Agreement",
            issue_date=today - timedelta(days=365),
            expiry_date=today - timedelta(days=1),
        )
        definition = {
            "nodes": [
                {"id": "risk", "data": {"kind": "risk"}},
                {"id": "condition", "data": {"kind": "condition"}},
                {"id": "review", "data": {"kind": "review"}},
            ],
            "edges": [
                {"source": "risk", "target": "condition"},
                {"source": "condition", "target": "review"},
            ],
        }
        workflow = WorkflowDefinition.objects.create(
            company=self.company,
            created_by=self.owner,
            name="Risk review workflow",
            definition=definition,
        )

        run = execute_workflow(workflow, actor=self.manager)

        self.assertEqual(run.status, "Completed")
        task = ReviewTask.objects.get(workflow_run=run)
        self.assertEqual(task.assigned_to, self.manager)
        self.assertEqual(
            BusinessNotification.objects.filter(
                company=self.company,
                dedup_key=f"workflow-run-{run.pk}",
            ).count(),
            1,
        )

    def test_scheduled_risk_review_assigns_workflow_creator(self):
        today = timezone.localdate()
        employee = Employee.objects.create(
            company=self.company,
            employee_id="AUTO-RISK-002",
            full_name="Scheduled Risk Employee",
            email="scheduled.risk@example.test",
            phone="9000000002",
            department="Operations",
            designation="Staff",
            joining_date=today - timedelta(days=90),
            monthly_salary=Decimal("20000.00"),
            status="Active",
        )
        ComplianceDocument.objects.create(
            employee=employee,
            document_type="Employment Agreement",
            document_name="Expired Agreement",
            issue_date=today - timedelta(days=365),
            expiry_date=today - timedelta(days=1),
        )
        definition = {
            "nodes": [
                {"id": "risk", "data": {"kind": "risk"}},
                {"id": "condition", "data": {"kind": "condition"}},
                {"id": "review", "data": {"kind": "review"}},
            ],
            "edges": [
                {"source": "risk", "target": "condition"},
                {"source": "condition", "target": "review"},
            ],
        }
        workflow = WorkflowDefinition.objects.create(
            company=self.company,
            created_by=self.owner,
            name="Scheduled risk review workflow",
            definition=definition,
            interval_minutes=60,
            next_run_at=timezone.now() - timedelta(minutes=5),
        )

        call_command("run_scheduled_workflows", stdout=StringIO())

        run = WorkflowRun.objects.get(workflow=workflow)
        task = ReviewTask.objects.get(workflow_run=run)
        self.assertEqual(task.assigned_to, self.owner)

    def test_workflow_data_is_company_scoped(self):
        other_owner = get_user_model().objects.create_user(
            username="other-automation-owner@example.test",
            email="other-automation-owner@example.test",
            password="Strong-Test-Password-2026!",
        )
        other_company = Company.objects.create(
            name="Other Company", owner=other_owner
        )
        workflow = WorkflowDefinition.objects.create(
            company=other_company,
            name="Private workflow",
            definition=self.workflow_definition(),
        )
        self.auth(self.owner_token)
        response = self.client.get(f"/api/automation/workflows/{workflow.pk}/")
        self.assertEqual(response.status_code, 404)


class NotificationDispatchIntegrationTests(TestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        EMAIL_HOST_USER="smtp-user@example.test",
        EMAIL_HOST_PASSWORD="test-smtp-password",
    )
    def test_compliance_and_low_stock_alerts_are_created_and_emailed_once(self):
        owner = get_user_model().objects.create_user(
            username="notification-owner@example.test",
            email="notification-owner@example.test",
            password="Strong-Test-Password-2026!",
        )
        company = Company.objects.create(
            name="Notification Test Company",
            owner=owner,
        )
        employee = Employee.objects.create(
            company=company,
            employee_id="NT001",
            full_name="Notification Employee",
            email="notify.employee@example.test",
            phone="9000000000",
            department="Operations",
            designation="Staff",
            joining_date=timezone.localdate() - timedelta(days=90),
            monthly_salary=Decimal("20000.00"),
            status="Active",
        )
        ComplianceDocument.objects.create(
            employee=employee,
            document_type="Employment Agreement",
            document_name="Agreement",
            issue_date=timezone.localdate() - timedelta(days=30),
            expiry_date=timezone.localdate() + timedelta(days=7),
        )
        Product.objects.create(
            company=company,
            name="Test Product",
            sku="NT-STOCK-001",
            quantity=Decimal("1.00"),
            reorder_level=Decimal("5.00"),
        )

        mail.outbox = []
        call_command("dispatch_workguard_notifications", stdout=StringIO())
        self.assertEqual(BusinessNotification.objects.filter(company=company).count(), 2)
        self.assertEqual(len(mail.outbox), 2)

        call_command("dispatch_workguard_notifications", stdout=StringIO())
        self.assertEqual(BusinessNotification.objects.filter(company=company).count(), 2)
        self.assertEqual(len(mail.outbox), 2)
