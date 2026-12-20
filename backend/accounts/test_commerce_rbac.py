from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership


class CommerceRolePermissionTests(TestCase):
    """Regression tests for Owner, Manager and Employee commerce permissions."""

    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="rbac-owner@example.test",
            email="rbac-owner@example.test",
            password="Strong-Test-Password-2026!",
        )
        self.manager = User.objects.create_user(
            username="rbac-manager@example.test",
            email="rbac-manager@example.test",
            password="Strong-Test-Password-2026!",
        )
        self.employee = User.objects.create_user(
            username="rbac-employee@example.test",
            email="rbac-employee@example.test",
            password="Strong-Test-Password-2026!",
        )
        for user in (self.owner, self.manager, self.employee):
            AccountProfile.objects.create(user=user, email_verified=True)

        self.company = Company.objects.create(
            name="Commerce RBAC Test Company",
            owner=self.owner,
            enabled_modules=["workforce", "inventory", "sales"],
        )
        CompanyMembership.objects.create(
            company=self.company,
            user=self.owner,
            role=CompanyMembership.ROLE_OWNER,
        )
        self.manager_membership = CompanyMembership.objects.create(
            company=self.company,
            user=self.manager,
            role=CompanyMembership.ROLE_MANAGER,
            module_permissions=[],
        )
        self.employee_membership = CompanyMembership.objects.create(
            company=self.company,
            user=self.employee,
            role=CompanyMembership.ROLE_EMPLOYEE,
            module_permissions=[],
        )

    def authenticate_as(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def test_manager_without_inventory_view_permission_is_denied(self):
        self.authenticate_as(self.manager)

        response = self.client.get("/api/inventory/")

        self.assertEqual(response.status_code, 403)

    def test_manager_with_inventory_view_permission_can_view_inventory(self):
        self.manager_membership.module_permissions = ["inventory.view"]
        self.manager_membership.save(update_fields=["module_permissions"])
        self.authenticate_as(self.manager)

        response = self.client.get("/api/inventory/")

        self.assertEqual(response.status_code, 200, response.content)

    def test_manager_without_stock_permission_cannot_change_stock(self):
        self.authenticate_as(self.manager)

        response = self.client.post(
            "/api/inventory/movement/",
            data={"product_id": 999999, "quantity": "1", "movement_type": "IN"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_manager_with_stock_permission_reaches_stock_endpoint(self):
        self.manager_membership.module_permissions = ["inventory.stock_update"]
        self.manager_membership.save(update_fields=["module_permissions"])
        self.authenticate_as(self.manager)

        response = self.client.post(
            "/api/inventory/movement/",
            data={"product_id": 999999, "quantity": "1", "movement_type": "IN"},
            content_type="application/json",
        )

        # The request passes RBAC and is rejected only because the product is absent.
        self.assertEqual(response.status_code, 404)

    def test_manager_without_sales_analytics_permission_is_denied(self):
        self.authenticate_as(self.manager)

        response = self.client.get("/api/sales/analytics/")

        self.assertEqual(response.status_code, 403)

    def test_manager_with_sales_analytics_permission_can_view_analytics(self):
        self.manager_membership.module_permissions = ["sales.view_analytics"]
        self.manager_membership.save(update_fields=["module_permissions"])
        self.authenticate_as(self.manager)

        response = self.client.get("/api/sales/analytics/")

        self.assertEqual(response.status_code, 200, response.content)

    def test_employee_without_explicit_commerce_permission_is_denied(self):
        self.authenticate_as(self.employee)

        inventory_response = self.client.get("/api/inventory/")
        sales_response = self.client.get("/api/sales/")

        self.assertEqual(inventory_response.status_code, 403)
        self.assertEqual(sales_response.status_code, 403)

    def test_owner_can_access_commerce_without_extra_permission_grants(self):
        self.authenticate_as(self.owner)

        inventory_response = self.client.get("/api/inventory/")
        sales_response = self.client.get("/api/sales/")

        self.assertEqual(inventory_response.status_code, 200, inventory_response.content)
        self.assertEqual(sales_response.status_code, 200, sales_response.content)
