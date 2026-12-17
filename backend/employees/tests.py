import json
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from employees.models import Employee


class EmployeeValidationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="employee-test-owner",
            email="employee-test-owner@test.local",
            password="StrongPass!123",
        )
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        self.company = Company.objects.create(name="Employee Test", owner=self.owner)
        CompanyMembership.objects.create(
            company=self.company,
            user=self.owner,
            role=CompanyMembership.ROLE_OWNER,
        )
        token = Token.objects.create(user=self.owner)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def payload(self, **overrides):
        data = {
            "employee_id": "WG-TEST-01",
            "full_name": "Test Employee",
            "email": "test-employee@test.local",
            "phone": "9876543210",
            "department": "Engineering",
            "designation": "Developer",
            "joining_date": "2026-01-01",
            "monthly_salary": "25000.00",
            "status": "Active",
        }
        data.update(overrides)
        return data

    def create_employee(self, **overrides):
        return self.client.post(
            "/api/employees/create/",
            data=json.dumps(self.payload(**overrides)),
            content_type="application/json",
        )

    def test_owner_can_create_employee_with_valid_salary(self):
        response = self.create_employee()
        self.assertEqual(response.status_code, 201)
        employee = Employee.objects.get(company=self.company, employee_id="WG-TEST-01")
        self.assertEqual(str(employee.monthly_salary), "25000.00")

    def test_negative_salary_is_rejected(self):
        response = self.create_employee(monthly_salary="-1")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Employee.objects.filter(company=self.company).exists())

    def test_salary_with_more_than_two_decimal_places_is_rejected(self):
        response = self.create_employee(monthly_salary="100.123")
        self.assertEqual(response.status_code, 400)

    def test_invalid_employee_status_is_rejected(self):
        response = self.create_employee(status="Unknown")
        self.assertEqual(response.status_code, 400)
