
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import Company
from accounts.tenant import (
    set_current_company_id,
    reset_current_company_id,
    set_current_employee_id,
    reset_current_employee_id,
)
from employees.models import Employee
from attendance.models import Attendance
from payroll.models import Payroll
from leave_management.models import LeaveRequest
from compliance.models import ComplianceDocument


class TenantManagerIsolationTests(TestCase):

    def setUp(self):
        User = get_user_model()

        # Create company owners
        self.admin1 = User.objects.create_user(
            username="owner1",
            email="owner1@example.com",
            password="StrongPass!123",
        )

        self.admin2 = User.objects.create_user(
            username="owner2",
            email="owner2@example.com",
            password="StrongPass!123",
        )

        # Create companies
        self.company1 = Company.objects.create(
            name="Company One",
            owner=self.admin1,
        )

        self.company2 = Company.objects.create(
            name="Company Two",
            owner=self.admin2,
        )

        # Create employees
        self.employee1 = Employee.objects.create(
            company=self.company1,
            employee_id="A1",
            full_name="Person One",
            email="person1@example.com",
            phone="111",
            department="Ops",
            designation="Staff",
            joining_date=date(2025, 1, 1),
            monthly_salary=1000,
        )

        self.employee2 = Employee.objects.create(
            company=self.company1,
            employee_id="A2",
            full_name="Person Two",
            email="person2@example.com",
            phone="222",
            department="Ops",
            designation="Staff",
            joining_date=date(2025, 1, 1),
            monthly_salary=2000,
        )

        self.employee3 = Employee.objects.create(
            company=self.company2,
            employee_id="B1",
            full_name="Person Three",
            email="person3@example.com",
            phone="333",
            department="Ops",
            designation="Staff",
            joining_date=date(2025, 1, 1),
            monthly_salary=3000,
        )

        # Create attendance records
        Attendance.objects.create(
            employee=self.employee1,
            date=date(2026, 1, 1),
            status="Present",
        )

        Attendance.objects.create(
            employee=self.employee2,
            date=date(2026, 1, 1),
            status="Present",
        )

        Attendance.objects.create(
            employee=self.employee3,
            date=date(2026, 1, 1),
            status="Present",
        )

        # Create payroll records using numeric salary values
        Payroll.objects.create(
            employee=self.employee1,
            month=1,
            year=2026,
            basic_salary=1000,
        )

        Payroll.objects.create(
            employee=self.employee2,
            month=1,
            year=2026,
            basic_salary=2000,
        )

        Payroll.objects.create(
            employee=self.employee3,
            month=1,
            year=2026,
            basic_salary=3000,
        )

        # Activate company-level tenant context
        self.company_token = set_current_company_id(
            self.company1.pk
        )

    def tearDown(self):
        reset_current_company_id(self.company_token)

    def test_company_context_filters_employee_and_related_records(self):

        # Only employees belonging to Company One should appear
        self.assertSetEqual(
            set(Employee.objects.values_list("pk", flat=True)),
            {
                self.employee1.pk,
                self.employee2.pk,
            },
        )

        # Only Company One attendance records should appear
        self.assertEqual(
            Attendance.objects.count(),
            2,
        )

        # Only Company One payroll records should appear
        self.assertEqual(
            Payroll.objects.count(),
            2,
        )

    def test_employee_context_filters_to_own_records(self):

        # Restrict queries to Employee One
        token = set_current_employee_id(
            self.employee1.pk
        )

        try:
            self.assertEqual(
                list(Employee.objects.values_list("pk", flat=True)),
                [self.employee1.pk],
            )

            self.assertEqual(
                Attendance.objects.count(),
                1,
            )

            self.assertEqual(
                Payroll.objects.count(),
                1,
            )

            self.assertEqual(
                LeaveRequest.objects.count(),
                0,
            )

            self.assertEqual(
                ComplianceDocument.objects.count(),
                0,
            )

        finally:
            reset_current_employee_id(token)
