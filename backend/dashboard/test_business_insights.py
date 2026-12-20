from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from attendance.models import Attendance
from employees.models import Employee
from inventory.models import Product
from payroll.models import Payroll
from sales.models import Sale


class BusinessInsightsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username='insights-owner', email='insights-owner@test.local', password='StrongPass!123')
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        self.company = Company.objects.create(name='Insights Test Company', owner=self.owner, enabled_modules=['workforce', 'inventory', 'sales'])
        CompanyMembership.objects.create(company=self.company, user=self.owner, role=CompanyMembership.ROLE_OWNER)
        self.employee = Employee.objects.create(company=self.company, employee_id='INS-001', full_name='Test Employee', email='insights-employee@test.local', department='Operations', designation='Associate', joining_date='2025-01-01', monthly_salary=Decimal('20000'), status='Active')
        token = Token.objects.create(user=self.owner)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {token.key}'

    def test_returns_company_scoped_operational_metrics_and_insights(self):
        Product.objects.create(company=self.company, name='Low Stock Item', sku='INS-LOW', quantity=Decimal('1'), reorder_level=Decimal('5'))
        Sale.objects.create(company=self.company, invoice_number='INS-INV-001', subtotal=Decimal('1000'), total=Decimal('1000'), payment_status='Paid')
        Attendance.objects.create(employee=self.employee, date='2026-12-20', status='Present')
        Payroll.objects.create(employee=self.employee, month=12, year=2026, basic_salary=Decimal('20000'), allowances=Decimal('1000'), deductions=Decimal('500'), status='Pending')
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
        other = Company.objects.create(name='Other Insights Company', owner=self.owner, enabled_modules=['inventory', 'sales'])
        Product.objects.create(company=other, name='Other Company Item', sku='OTHER-001', quantity=Decimal('0'), reorder_level=Decimal('10'))
        Sale.objects.create(company=other, invoice_number='OTHER-INV-001', subtotal=Decimal('9000'), total=Decimal('9000'))
        response = self.client.get('/api/dashboard/business-insights/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['metrics']['active_products'], 0)
        self.assertEqual(response.json()['metrics']['low_stock_products'], 0)
        self.assertEqual(response.json()['metrics']['revenue_30_days'], 0.0)

    def test_manager_cannot_view_owner_consolidated_insights(self):
        User = get_user_model()
        manager = User.objects.create_user(username='insights-manager', email='insights-manager@test.local', password='StrongPass!123')
        AccountProfile.objects.create(user=manager, email_verified=True)
        CompanyMembership.objects.create(company=self.company, user=manager, role=CompanyMembership.ROLE_MANAGER)
        token = Token.objects.create(user=manager)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {token.key}'
        response = self.client.get('/api/dashboard/business-insights/')
        self.assertEqual(response.status_code, 403)
