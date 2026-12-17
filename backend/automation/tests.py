from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from automation.models import WorkflowDefinition, WorkflowRun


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
