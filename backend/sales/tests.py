from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from employees.models import Employee
from inventory.models import Product
from sales.models import Sale, SaleItem, RefundRequest


class RefundWorkflowTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="refund-owner", email="refund-owner@test.local", password="StrongPass!123")
        self.manager = User.objects.create_user(username="refund-manager", email="refund-manager@test.local", password="StrongPass!123")
        for user in (self.owner, self.manager):
            AccountProfile.objects.create(user=user, email_verified=True)
        self.company = Company.objects.create(name="Refund Test", owner=self.owner, enabled_modules=["sales"])
        CompanyMembership.objects.create(company=self.company, user=self.owner, role="Owner")
        CompanyMembership.objects.create(company=self.company, user=self.manager, role="Manager", module_permissions=["sales.refund"])
        self.product = Product.objects.create(company=self.company, name="Test Item", sku="REF-001", quantity="0", reorder_level="5", selling_price="100")
        self.sale = Sale.objects.create(company=self.company, invoice_number="REF-INV-001", subtotal="200", total="200", payment_status="Paid")
        self.item = SaleItem.objects.create(sale=self.sale, product=self.product, product_name="Test Item", quantity="2", unit_price="100", line_total="200")

    def auth(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def request_refund(self, amount="50", quantity="1"):
        return self.client.post("/api/sales/refunds/", data={
            "sale_id": self.sale.pk,
            "amount": amount,
            "reason": "Customer returned item",
            "items": [{"sale_item_id": self.item.pk, "quantity": quantity}],
        }, content_type="application/json")

    def test_manager_can_request_but_cannot_approve_refund(self):
        self.auth(self.manager)
        response = self.request_refund()
        self.assertEqual(response.status_code, 201)
        refund_id = response.json()["refund"]["id"]
        self.assertEqual(self.client.post(f"/api/sales/refunds/{refund_id}/review/", data={"decision":"approve"}, content_type="application/json").status_code, 403)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, Decimal("0"))

    def test_owner_approval_restores_only_returned_quantity(self):
        self.auth(self.manager)
        response = self.request_refund()
        refund_id = response.json()["refund"]["id"]
        self.auth(self.owner)
        reviewed = self.client.post(f"/api/sales/refunds/{refund_id}/review/", data={"decision":"approve"}, content_type="application/json")
        self.assertEqual(reviewed.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, Decimal("1"))
        self.assertEqual(RefundRequest.objects.get(pk=refund_id).status, RefundRequest.APPROVED)

    def test_rejected_refund_does_not_restore_stock(self):
        self.auth(self.manager)
        refund_id = self.request_refund().json()["refund"]["id"]
        self.auth(self.owner)
        response = self.client.post(f"/api/sales/refunds/{refund_id}/review/", data={"decision":"reject","notes":"Not eligible"}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, Decimal("0"))

    def test_refund_cannot_exceed_remaining_item_quantity(self):
        self.auth(self.manager)
        self.assertEqual(self.request_refund(quantity="3").status_code, 409)

    def test_manager_without_refund_permission_is_denied(self):
        membership = CompanyMembership.objects.get(user=self.manager)
        membership.module_permissions = []
        membership.save(update_fields=["module_permissions"])
        self.auth(self.manager)
        self.assertEqual(self.request_refund().status_code, 403)
