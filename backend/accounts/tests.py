
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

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

from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, CompanyMembership


class RoleAccessTests(TestCase):
    def setUp(self):
        self.owner = self.make_user("owner-role@example.test")
        self.manager = self.make_user("manager-role@example.test")
        self.other_manager = self.make_user("other-manager-role@example.test")
        self.employee_user = self.make_user("worker-role@example.test")

        self.company = Company.objects.create(name="Role Test Company", owner=self.owner)
        CompanyMembership.objects.create(company=self.company, user=self.owner, role=CompanyMembership.ROLE_OWNER)
        CompanyMembership.objects.create(company=self.company, user=self.manager, role=CompanyMembership.ROLE_MANAGER)
        CompanyMembership.objects.create(company=self.company, user=self.other_manager, role=CompanyMembership.ROLE_MANAGER)
        CompanyMembership.objects.create(company=self.company, user=self.employee_user, role=CompanyMembership.ROLE_EMPLOYEE)

        self.assigned_employee = self.make_employee(
            "WG001", "Assigned Worker", "worker-role@example.test", self.manager
        )
        self.unassigned_employee = self.make_employee(
            "WG002", "Other Worker", "other-worker-role@example.test", self.other_manager
        )
        Attendance.objects.create(employee=self.assigned_employee, date=date(2026, 12, 1), status="Present")
        Attendance.objects.create(employee=self.unassigned_employee, date=date(2026, 12, 1), status="Present")

    def make_user(self, email):
        user = get_user_model().objects.create_user(
            username=email,
            email=email,
            password="Strong-Test-Password-2026!",
        )
        AccountProfile.objects.create(user=user, email_verified=True)
        return user

    def make_employee(self, code, name, email, manager):
        return Employee.objects.create(
            company=self.company,
            manager=manager,
            employee_id=code,
            full_name=name,
            email=email,
            phone="9000000000",
            department="Operations",
            designation="Staff",
            joining_date=date(2026, 1, 1),
            monthly_salary="25000.00",
            status="Active",
        )

    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def test_manager_sees_only_assigned_employees_and_attendance(self):
        self.authenticate(self.manager)
        employees_response = self.client.get("/api/employees/")
        self.assertEqual(employees_response.status_code, 200)
        employees = employees_response.json()["employees"]
        self.assertEqual([item["employee_id"] for item in employees], ["WG001"])
        self.assertIsNone(employees[0]["monthly_salary"])

        attendance_response = self.client.get("/api/attendance/")
        self.assertEqual(attendance_response.status_code, 200)
        attendance = attendance_response.json()["attendance"]
        self.assertEqual([item["employee_id"] for item in attendance], ["WG001"])

    def test_manager_cannot_access_payroll(self):
        self.authenticate(self.manager)
        response = self.client.get("/api/payroll/")
        self.assertEqual(response.status_code, 403)

    def test_employee_sees_only_own_attendance(self):
        self.authenticate(self.employee_user)
        response = self.client.get("/api/attendance/")
        self.assertEqual(response.status_code, 200)
        attendance = response.json()["attendance"]
        self.assertEqual([item["employee_id"] for item in attendance], ["WG001"])

    def test_owner_can_assign_employee_to_manager(self):
        self.authenticate(self.owner)
        response = self.client.post(
            "/api/auth/team/assignments/",
            data={"employee_id": self.unassigned_employee.pk, "manager_id": self.manager.pk},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.unassigned_employee.refresh_from_db()
        self.assertEqual(self.unassigned_employee.manager_id, self.manager.pk)

    def test_manager_cannot_change_employee_assignments(self):
        self.authenticate(self.manager)
        response = self.client.post(
            "/api/auth/team/assignments/",
            data={"employee_id": self.unassigned_employee.pk, "manager_id": self.manager.pk},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_delete_assigned_employee_records(self):
        self.authenticate(self.manager)
        response = self.client.delete(f"/api/employees/delete/{self.assigned_employee.pk}/")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Employee._base_manager.filter(pk=self.assigned_employee.pk).exists())

    def test_manager_can_delete_assigned_pending_leave_with_delete_method(self):
        leave = LeaveRequest.objects.create(
            employee=self.assigned_employee,
            leave_type="Casual",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 10),
            reason="Personal work",
        )
        self.authenticate(self.manager)
        response = self.client.delete(f"/api/leaves/delete/{leave.pk}/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(LeaveRequest.objects.filter(pk=leave.pk).exists())

    def test_manager_dashboard_exposes_only_assigned_payroll_and_compliance_counts(self):
        today = timezone.localdate()
        Payroll.objects.create(
            employee=self.assigned_employee,
            month=today.month,
            year=today.year,
            basic_salary=Decimal("25000.00"),
        )
        Payroll.objects.create(
            employee=self.unassigned_employee,
            month=today.month,
            year=today.year,
            basic_salary=Decimal("30000.00"),
        )
        ComplianceDocument.objects.create(
            employee=self.assigned_employee,
            document_type="Employment Agreement",
            document_name="Assigned agreement",
            issue_date=today - timedelta(days=10),
            expiry_date=today + timedelta(days=10),
        )
        ComplianceDocument.objects.create(
            employee=self.unassigned_employee,
            document_type="Employment Agreement",
            document_name="Other agreement",
            issue_date=today - timedelta(days=10),
            expiry_date=today + timedelta(days=90),
        )
        self.authenticate(self.manager)
        response = self.client.get("/api/dashboard/stats/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["payroll"]["total_records"], 1)
        self.assertEqual(data["payroll"]["pending"], 1)
        self.assertEqual(data["payroll"]["current_month_records"], 1)
        self.assertEqual(data["compliance"]["expiring_soon"], 1)
        self.assertEqual(data["compliance"]["valid"], 0)
        self.assertNotIn("25000", response.content.decode())
        self.assertNotIn("30000", response.content.decode())

    def test_manager_ai_assistant_blocks_payroll_and_compliance_questions(self):
        self.authenticate(self.manager)
        for question in ("What is Rahul's salary?", "Show compliance documents"):
            response = self.client.post(
                "/api/dashboard/assistant/ask/",
                data={"question": question},
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("does not have access", response.json()["answer"])


    def test_owner_manager_and_employee_can_log_in_with_correct_roles(self):
        for user, expected_role in (
            (self.owner, "Owner"),
            (self.manager, "Manager"),
            (self.employee_user, "Employee"),
        ):
            response = self.client.post(
                "/api/auth/login/",
                data={"email": user.email, "password": "Strong-Test-Password-2026!"},
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(response.json()["role"], expected_role)



class PayrollAndInventoryHardeningTests(RoleAccessTests):
    def test_manager_cannot_read_or_mutate_payroll_endpoints(self):
        self.authenticate(self.manager)
        self.assertEqual(self.client.get("/api/payroll/").status_code, 403)
        self.assertEqual(self.client.post("/api/payroll/create/", data={}, content_type="application/json").status_code, 403)

    def test_employee_cannot_read_company_payroll_list(self):
        self.authenticate(self.employee_user)
        self.assertEqual(self.client.get("/api/payroll/").status_code, 403)

    def test_manager_without_inventory_grant_is_denied(self):
        self.authenticate(self.manager)
        self.assertEqual(self.client.get("/api/inventory/").status_code, 403)

    def test_employee_without_sales_grant_is_denied(self):
        self.authenticate(self.employee_user)
        self.assertEqual(self.client.get("/api/sales/").status_code, 403)

    def test_owner_can_filter_audit_log(self):
        self.authenticate(self.owner)
        response = self.client.get("/api/auth/audit-logs/?limit=10&action=STOCK")
        self.assertEqual(response.status_code, 200)
        self.assertIn("logs", response.json())


from django.core.management import call_command
from accounts.models import BusinessNotification
from inventory.models import Product


class BusinessNotificationTests(RoleAccessTests):
    def test_low_stock_notification_command_is_idempotent(self):
        Product.objects.create(company=self.company, name="Low Stock Test", sku="LOW-001", quantity="2", reorder_level="5")
        call_command("generate_notifications")
        call_command("generate_notifications")
        self.assertEqual(BusinessNotification.objects.filter(company=self.company, category="low_stock").count(), 1)

    def test_manager_sees_only_inventory_alerts_when_inventory_permission_is_granted(self):
        BusinessNotification.objects.create(company=self.company, dedup_key="stock-alert", category="low_stock", title="Low stock", message="Stock alert")
        BusinessNotification.objects.create(company=self.company, dedup_key="compliance-alert", category="compliance", title="Document expiry", message="Another employee document expires")
        membership = CompanyMembership.objects.get(company=self.company, user=self.manager)
        membership.module_permissions = ["inventory.view"]
        membership.save(update_fields=["module_permissions"])

        self.authenticate(self.manager)
        response = self.client.get("/api/auth/notifications/")

        self.assertEqual(response.status_code, 200)
        notifications = response.json()["notifications"]
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0]["category"], "low_stock")

        post_response = self.client.post(
            "/api/auth/notifications/",
            data={"ids": [BusinessNotification.objects.get(dedup_key="compliance-alert").pk]},
            content_type="application/json",
        )
        self.assertEqual(post_response.status_code, 200)
        compliance_alert = BusinessNotification.objects.get(dedup_key="compliance-alert")
        self.assertFalse(compliance_alert.is_read)

    def test_manager_without_inventory_permission_sees_no_company_alerts(self):
        BusinessNotification.objects.create(company=self.company, dedup_key="stock-alert-no-grant", category="low_stock", title="Low stock", message="Stock alert")
        self.authenticate(self.manager)
        response = self.client.get("/api/auth/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["notifications"], [])

    def test_employee_cannot_read_or_mark_company_notifications(self):
        notification = BusinessNotification.objects.create(company=self.company, dedup_key="employee-alert", category="compliance", title="Expiry", message="Test")
        self.authenticate(self.employee_user)

        get_response = self.client.get("/api/auth/notifications/")
        post_response = self.client.post("/api/auth/notifications/", data={"ids":[notification.pk]}, content_type="application/json")

        self.assertEqual(get_response.status_code, 403)
        self.assertEqual(post_response.status_code, 403)
        notification.refresh_from_db()
        self.assertFalse(notification.is_read)

    def test_owner_can_read_company_notifications(self):
        BusinessNotification.objects.create(company=self.company, dedup_key="owner-alert", category="compliance", title="Document expiry", message="Company alert")
        self.authenticate(self.owner)
        response = self.client.get("/api/auth/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["notifications"]), 1)
