import json
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from employees.models import Employee


class AttendanceActiveEmployeeTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="attendance-test-owner",
            email="attendance-test-owner@test.local",
            password="StrongPass!123",
        )
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        self.company = Company.objects.create(name="Attendance Test", owner=self.owner)
        CompanyMembership.objects.create(
            company=self.company,
            user=self.owner,
            role=CompanyMembership.ROLE_OWNER,
        )
        token = Token.objects.create(user=self.owner)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

        self.active_employee = self.make_employee("WG-ATT-01", "Active")
        self.inactive_employee = self.make_employee("WG-ATT-02", "Inactive")

    def make_employee(self, employee_id, status):
        return Employee.objects.create(
            company=self.company,
            employee_id=employee_id,
            full_name=f"Employee {employee_id}",
            email=f"{employee_id.lower()}@test.local",
            phone="9876543210",
            department="Operations",
            designation="Executive",
            joining_date=date(2026, 1, 1),
            monthly_salary=Decimal("0.00"),
            status=status,
        )

    def mark(self, employee_id, attendance_date=None, **extra):
        data = {
            "employee_id": employee_id,
            "date": attendance_date or date.today().isoformat(),
            "status": "Present",
        }
        data.update(extra)
        return self.client.post(
            "/api/attendance/create/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_active_employee_can_be_marked_present(self):
        response = self.mark(self.active_employee.employee_id)
        self.assertEqual(response.status_code, 201)

    def test_inactive_employee_cannot_be_marked_present(self):
        response = self.mark(self.inactive_employee.employee_id)
        self.assertEqual(response.status_code, 404)

    def test_duplicate_attendance_is_rejected(self):
        day = date.today().isoformat()
        self.assertEqual(self.mark(self.active_employee.employee_id, day).status_code, 201)
        self.assertEqual(self.mark(self.active_employee.employee_id, day).status_code, 409)

    def test_invalid_date_and_status_are_rejected(self):
        self.assertEqual(self.mark(self.active_employee.employee_id, "not-a-date").status_code, 400)
        self.assertEqual(self.mark(self.active_employee.employee_id, status="Unknown").status_code, 400)
