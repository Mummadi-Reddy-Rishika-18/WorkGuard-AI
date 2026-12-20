from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from accounts.models import Company
from employees.models import Employee
from payroll.models import Payroll


class PayrollModelTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="payroll-owner",
            email="payroll-owner@example.com",
            password="test-password-123",
        )
        self.company = Company.objects.create(
            name="Payroll Test Shop",
            owner=self.owner,
            business_type="retail",
        )
        self.employee = Employee.objects.create(
            company=self.company,
            employee_id="PAY001",
            full_name="Test Employee",
            email="payroll-employee@example.com",
            phone="9876543210",
            department="Operations",
            designation="Assistant",
            joining_date="2026-01-01",
            monthly_salary=Decimal("25000.00"),
        )

    def test_net_salary_is_calculated_on_save(self):
        payroll = Payroll.objects.create(
            employee=self.employee,
            month=12,
            year=2026,
            basic_salary=Decimal("25000.00"),
            allowances=Decimal("2000.00"),
            deductions=Decimal("500.00"),
        )
        self.assertEqual(payroll.net_salary, Decimal("26500.00"))

    def test_net_salary_is_recalculated_when_payroll_is_updated(self):
        payroll = Payroll.objects.create(
            employee=self.employee,
            month=11,
            year=2026,
            basic_salary=Decimal("25000.00"),
            allowances=Decimal("1000.00"),
            deductions=Decimal("500.00"),
        )
        payroll.allowances = Decimal("2500.00")
        payroll.save()
        payroll.refresh_from_db()
        self.assertEqual(payroll.net_salary, Decimal("27000.00"))

    def test_duplicate_employee_month_year_is_rejected(self):
        Payroll.objects.create(
            employee=self.employee,
            month=10,
            year=2026,
            basic_salary=Decimal("25000.00"),
        )
        with self.assertRaises(IntegrityError):
            Payroll.objects.create(
                employee=self.employee,
                month=10,
                year=2026,
                basic_salary=Decimal("25000.00"),
            )
