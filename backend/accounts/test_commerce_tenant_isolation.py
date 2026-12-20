from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from inventory.models import Product, StockMovement, Supplier
from sales.models import Sale, SaleItem


class CommerceTenantIsolationTests(TestCase):
    """Regression tests proving commerce endpoints stay inside one company."""

    def setUp(self):
        User = get_user_model()
        self.owner_a = User.objects.create_user(
            username="commerce-owner-a@example.test",
            email="commerce-owner-a@example.test",
            password="Strong-Test-Password-2026!",
        )
        self.owner_b = User.objects.create_user(
            username="commerce-owner-b@example.test",
            email="commerce-owner-b@example.test",
            password="Strong-Test-Password-2026!",
        )
        AccountProfile.objects.create(user=self.owner_a, email_verified=True)
        AccountProfile.objects.create(user=self.owner_b, email_verified=True)

        self.company_a = Company.objects.create(
            name="Commerce Company A",
            owner=self.owner_a,
            enabled_modules=["workforce", "inventory", "sales"],
        )
        self.company_b = Company.objects.create(
            name="Commerce Company B",
            owner=self.owner_b,
            enabled_modules=["workforce", "inventory", "sales"],
        )
        CompanyMembership.objects.create(
            company=self.company_a,
            user=self.owner_a,
            role=CompanyMembership.ROLE_OWNER,
        )
        CompanyMembership.objects.create(
            company=self.company_b,
            user=self.owner_b,
            role=CompanyMembership.ROLE_OWNER,
        )

        self.supplier_a = Supplier.objects.create(
            company=self.company_a,
            name="Company A Supplier",
        )
        self.supplier_b = Supplier.objects.create(
            company=self.company_b,
            name="Company B Supplier",
        )
        self.product_a = Product.objects.create(
            company=self.company_a,
            supplier=self.supplier_a,
            name="Company A Product",
            sku="A-001",
            quantity=Decimal("10.00"),
            selling_price=Decimal("25.00"),
        )
        self.product_b = Product.objects.create(
            company=self.company_b,
            supplier=self.supplier_b,
            name="Company B Product",
            sku="B-001",
            quantity=Decimal("20.00"),
            selling_price=Decimal("40.00"),
        )

        self.sale_a = Sale.objects.create(
            company=self.company_a,
            invoice_number="A-INV-001",
            customer_name="Customer A",
            subtotal=Decimal("25.00"),
            total=Decimal("25.00"),
        )
        SaleItem.objects.create(
            sale=self.sale_a,
            product=self.product_a,
            product_name=self.product_a.name,
            quantity=Decimal("1.00"),
            unit_price=Decimal("25.00"),
            line_total=Decimal("25.00"),
        )
        self.sale_b = Sale.objects.create(
            company=self.company_b,
            invoice_number="B-INV-001",
            customer_name="Customer B",
            subtotal=Decimal("40.00"),
            total=Decimal("40.00"),
        )
        SaleItem.objects.create(
            sale=self.sale_b,
            product=self.product_b,
            product_name=self.product_b.name,
            quantity=Decimal("1.00"),
            unit_price=Decimal("40.00"),
            line_total=Decimal("40.00"),
        )

        token, _ = Token.objects.get_or_create(user=self.owner_a)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def test_inventory_list_never_returns_another_company_products(self):
        response = self.client.get("/api/inventory/")

        self.assertEqual(response.status_code, 200, response.content)
        products = response.json()["products"]
        self.assertEqual([item["sku"] for item in products], ["A-001"])
        self.assertNotIn("Company B Product", response.content.decode())

    def test_supplier_list_never_returns_another_company_suppliers(self):
        response = self.client.get("/api/inventory/suppliers/")

        self.assertEqual(response.status_code, 200, response.content)
        suppliers = response.json()["suppliers"]
        self.assertEqual([item["name"] for item in suppliers], ["Company A Supplier"])
        self.assertNotIn("Company B Supplier", response.content.decode())

    def test_sales_list_never_returns_another_company_invoices(self):
        response = self.client.get("/api/sales/")

        self.assertEqual(response.status_code, 200, response.content)
        sales = response.json()["sales"]
        self.assertEqual([item["invoice_number"] for item in sales], ["A-INV-001"])
        self.assertNotIn("B-INV-001", response.content.decode())

    def test_company_cannot_update_another_company_product(self):
        response = self.client.put(
            f"/api/inventory/{self.product_b.pk}/",
            data={"name": "Hijacked Product"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 404)
        self.product_b.refresh_from_db()
        self.assertEqual(self.product_b.name, "Company B Product")

    def test_company_cannot_change_another_company_stock(self):
        response = self.client.post(
            "/api/inventory/movement/",
            data={
                "product_id": self.product_b.pk,
                "quantity": "5",
                "movement_type": StockMovement.OUT,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 404)
        self.product_b.refresh_from_db()
        self.assertEqual(self.product_b.quantity, Decimal("20.00"))
        self.assertFalse(
            StockMovement.objects.filter(
                company=self.company_a,
                product=self.product_b,
            ).exists()
        )

    def test_company_cannot_download_another_company_invoice(self):
        response = self.client.get(
            f"/api/sales/{self.sale_b.pk}/invoice/pdf/"
        )

        self.assertEqual(response.status_code, 404)

    def test_company_cannot_assign_another_company_supplier_to_product(self):
        response = self.client.post(
            "/api/inventory/",
            data={
                "name": "Invalid Supplier Product",
                "sku": "A-002",
                "supplier_id": self.supplier_b.pk,
                "quantity": "1",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            Product.objects.filter(company=self.company_a, sku="A-002").exists()
        )
