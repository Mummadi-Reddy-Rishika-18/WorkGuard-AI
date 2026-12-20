from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import Company
from employees.models import Employee
from leave_management.models import LeaveRequest


class LeaveRequestModelTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="leave-owner",
            email="leave-owner@example.com",
            password="test-password-123",
        )
        self.company = Company.objects.create(
            name="Leave Test Shop",
            owner=self.owner,
            business_type="retail",
        )
        self.employee = Employee.objects.create(
            company=self.company,
            employee_id="LEV001",
            full_name="Test Employee",
            email="leave-employee@example.com",
            phone="9876543210",
            department="Operations",
            designation="Assistant",
            joining_date="2026-01-01",
            monthly_salary="25000.00",
        )

    def test_leave_request_calculates_inclusive_total_days(self):
        leave = LeaveRequest(
            employee=self.employee,
            leave_type="Casual",
            start_date=date(2026, 12, 21),
            end_date=date(2026, 12, 23),
            reason="Personal work",
        )
        leave.full_clean()
        self.assertEqual(leave.total_days, 3)

    def test_end_date_before_start_date_is_invalid(self):
        leave = LeaveRequest(
            employee=self.employee,
            leave_type="Casual",
            start_date=date(2026, 12, 23),
            end_date=date(2026, 12, 21),
            reason="Personal work",
        )
        with self.assertRaises(ValidationError):
            leave.clean()
