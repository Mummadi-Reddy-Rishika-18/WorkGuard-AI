import json
import os
from unittest.mock import MagicMock
from django.test import SimpleTestCase as TestCase, TestCase as DjangoTestCase
from unittest.mock import patch

from dashboard.ai_provider import generate_answer
from automation.services import ordered_nodes


class GenerativeAssistantProviderTests(TestCase):
    def test_provider_is_disabled_without_server_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(generate_answer("hello", "No data", "Owner", "Test Co"))

    @patch("dashboard.ai_provider.urlopen")
    def test_provider_returns_model_response_and_uses_server_key(self, mock_open):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "Here is a useful answer."}}]
        }).encode("utf-8")
        mock_open.return_value = response
        with patch.dict(os.environ, {
            "WORKGUARD_AI_API_KEY": "test-secret",
            "WORKGUARD_AI_BASE_URL": "https://provider.example/v1",
            "WORKGUARD_AI_MODEL": "test-model",
            "WORKGUARD_AI_SHARE_COMPANY_CONTEXT": "true",
        }, clear=True):
            answer = generate_answer("How can I improve attendance?", "Present: 8", "Owner", "Test Co")
        self.assertEqual(answer, "Here is a useful answer.")
        request = mock_open.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer test-secret")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertIn("Present: 8", payload["messages"][1]["content"])


    @patch("dashboard.ai_provider.urlopen")
    def test_company_context_is_not_shared_without_explicit_opt_in(self, mock_open):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "I can help with general guidance."}}]
        }).encode("utf-8")
        mock_open.return_value = response
        with patch.dict(os.environ, {
            "WORKGUARD_AI_API_KEY": "test-secret",
        }, clear=True):
            generate_answer("How can I improve attendance?", "Private employee facts", "Owner", "Private Company")
        request = mock_open.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        prompt = payload["messages"][0]["content"] + payload["messages"][1]["content"]
        self.assertNotIn("Private employee facts", prompt)
        self.assertNotIn("Private Company", prompt)

    @patch("dashboard.ai_provider.urlopen", side_effect=TimeoutError("provider timeout"))
    def test_provider_timeout_falls_back_without_crashing(self, _mock_open):
        with patch.dict(os.environ, {"WORKGUARD_AI_API_KEY": "test-secret"}, clear=True):
            self.assertIsNone(generate_answer("hello", "No data", "Owner", "Test Co"))


class WorkflowValidationTests(TestCase):
    def test_workflow_steps_are_ordered_by_connections(self):
        definition = {
            "nodes": [
                {"id": "second", "data": {"kind": "attendance"}},
                {"id": "first", "data": {"kind": "employees"}},
            ],
            "edges": [{"source": "first", "target": "second"}],
        }
        self.assertEqual(
            [node["id"] for node in ordered_nodes(definition)],
            ["first", "second"],
        )

    def test_workflow_cycle_is_rejected(self):
        definition = {
            "nodes": [
                {"id": "a", "data": {"kind": "employees"}},
                {"id": "b", "data": {"kind": "attendance"}},
            ],
            "edges": [
                {"source": "a", "target": "b"},
                {"source": "b", "target": "a"},
            ],
        }
        with self.assertRaisesMessage(ValueError, "connection loop"):
            ordered_nodes(definition)

    def test_unknown_step_is_rejected(self):
        with self.assertRaisesMessage(ValueError, "unsupported step"):
            ordered_nodes({"nodes": [{"id": "x", "data": {"kind": "run-shell"}}], "edges": []})


class BusinessInsightsEndpointTests(DjangoTestCase):
    def setUp(self):
        from decimal import Decimal
        from django.contrib.auth import get_user_model
        from rest_framework.authtoken.models import Token
        from accounts.models import AccountProfile, Company, CompanyMembership
        from employees.models import Employee
        User = get_user_model()
        self.owner = User.objects.create_user(username='insights-owner', email='insights-owner@test.local', password='StrongPass!123')
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        self.company = Company.objects.create(name='Insights Test Company', owner=self.owner, enabled_modules=['workforce', 'inventory', 'sales'])
        CompanyMembership.objects.create(company=self.company, user=self.owner, role=CompanyMembership.ROLE_OWNER)
        self.employee = Employee.objects.create(company=self.company, employee_id='INS-001', full_name='Test Employee', email='insights-employee@test.local', phone='9000000001', department='Operations', designation='Associate', joining_date='2025-01-01', monthly_salary=Decimal('20000'), status='Active')
        token = Token.objects.create(user=self.owner)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {token.key}'

    def test_returns_company_scoped_operational_metrics_and_insights(self):
        from decimal import Decimal
        from django.utils import timezone
        from attendance.models import Attendance
        from inventory.models import Product
        from payroll.models import Payroll
        from sales.models import Sale
        Product.objects.create(company=self.company, name='Low Stock Item', sku='INS-LOW', quantity=Decimal('1'), reorder_level=Decimal('5'))
        Sale.objects.create(company=self.company, invoice_number='INS-INV-001', subtotal=Decimal('1000'), total=Decimal('1000'), payment_status='Paid')
        Attendance.objects.create(employee=self.employee, date=timezone.localdate(), status='Present')
        Payroll.objects.create(employee=self.employee, month=timezone.localdate().month, year=timezone.localdate().year, basic_salary=Decimal('20000'), allowances=Decimal('1000'), deductions=Decimal('500'), status='Pending')
        response = self.client.get('/api/dashboard/business-insights/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['metrics']['active_products'], 1)
        self.assertEqual(data['metrics']['low_stock_products'], 1)
        self.assertEqual(data['metrics']['revenue_30_days'], 1000.0)
        self.assertEqual(data['metrics']['invoices_30_days'], 1)
        self.assertEqual(data['metrics']['pending_payroll_records'], 1)
        self.assertTrue(any(item['category'] == 'Inventory' for item in data['insights']))
        self.assertTrue(any(item['category'] == 'Payroll' for item in data['insights']))

    def test_does_not_include_another_company_inventory_or_sales(self):
        from decimal import Decimal
        from django.contrib.auth import get_user_model
        from accounts.models import AccountProfile, Company
        from inventory.models import Product
        from sales.models import Sale
        User = get_user_model()
        other_owner = User.objects.create_user(username='other-insights-owner', email='other-insights-owner@test.local', password='StrongPass!123')
        AccountProfile.objects.create(user=other_owner, email_verified=True)
        other = Company.objects.create(name='Other Insights Company', owner=other_owner, enabled_modules=['inventory', 'sales'])
        Product.objects.create(company=other, name='Other Company Item', sku='OTHER-001', quantity=Decimal('0'), reorder_level=Decimal('10'))
        Sale.objects.create(company=other, invoice_number='OTHER-INV-001', subtotal=Decimal('9000'), total=Decimal('9000'))
        response = self.client.get('/api/dashboard/business-insights/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['metrics']['active_products'], 0)
        self.assertEqual(response.json()['metrics']['low_stock_products'], 0)
        self.assertEqual(response.json()['metrics']['revenue_30_days'], 0.0)

    def test_manager_cannot_view_owner_consolidated_insights(self):
        from django.contrib.auth import get_user_model
        from rest_framework.authtoken.models import Token
        from accounts.models import AccountProfile, CompanyMembership
        User = get_user_model()
        manager = User.objects.create_user(username='insights-manager', email='insights-manager@test.local', password='StrongPass!123')
        AccountProfile.objects.create(user=manager, email_verified=True)
        CompanyMembership.objects.create(company=self.company, user=manager, role=CompanyMembership.ROLE_MANAGER)
        token = Token.objects.create(user=manager)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {token.key}'
        response = self.client.get('/api/dashboard/business-insights/')
        self.assertEqual(response.status_code, 403)
