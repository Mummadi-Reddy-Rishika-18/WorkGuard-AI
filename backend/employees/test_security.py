from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from employees.models import Employee


class EmployeeIdentityPermissionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="identity-owner@example.test",
            email="identity-owner@example.test",
            password="Strong-Test-Password-2026!",
        )
        self.manager = User.objects.create_user(
            username="identity-manager@example.test",
            email="identity-manager@example.test",
            password="Strong-Test-Password-2026!",
        )
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        AccountProfile.objects.create(user=self.manager, email_verified=True)

        self.company = Company.objects.create(
            name="Identity Security Test",
            owner=self.owner,
        )
        CompanyMembership.objects.create(
            company=self.company,
            user=self.owner,
            role=CompanyMembership.ROLE_OWNER,
        )
        CompanyMembership.objects.create(
            company=self.company,
            user=self.manager,
            role=CompanyMembership.ROLE_MANAGER,
        )
        self.employee = Employee.objects.create(
            company=self.company,
            manager=self.manager,
            employee_id="WG-IDENTITY-01",
            full_name="Test Employee",
            email="employee.identity@example.test",
            phone="9000000000",
            department="Operations",
            designation="Staff",
            joining_date=date(2026, 1, 1),
            monthly_salary="25000.00",
        )

    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def test_manager_cannot_change_employee_login_email(self):
        self.authenticate(self.manager)

        response = self.client.put(
            f"/api/employees/update/{self.employee.pk}/",
            data={"email": "attacker-controlled@example.test"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.email, "employee.identity@example.test")

    def test_manager_cannot_change_employee_code(self):
        self.authenticate(self.manager)

        response = self.client.put(
            f"/api/employees/update/{self.employee.pk}/",
            data={"employee_id": "WG-CHANGED-01"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.employee_id, "WG-IDENTITY-01")

    def test_manager_can_still_update_operational_employee_details(self):
        self.authenticate(self.manager)

        response = self.client.put(
            f"/api/employees/update/{self.employee.pk}/",
            data={"phone": "9111111111", "designation": "Senior Staff"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.phone, "9111111111")
        self.assertEqual(self.employee.designation, "Senior Staff")

    def test_owner_can_change_employee_identity_fields(self):
        self.authenticate(self.owner)

        response = self.client.put(
            f"/api/employees/update/{self.employee.pk}/",
            data={
                "email": "updated.identity@example.test",
                "employee_id": "WG-IDENTITY-02",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.email, "updated.identity@example.test")
        self.assertEqual(self.employee.employee_id, "WG-IDENTITY-02")
