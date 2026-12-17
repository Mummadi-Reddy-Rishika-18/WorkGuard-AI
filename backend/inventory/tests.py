import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from accounts.models import AccountProfile, Company, CompanyMembership
from inventory.models import Product


class InventoryProductValidationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="inventory-owner",
            email="inventory-owner@test.local",
            password="StrongPass!123",
        )
        AccountProfile.objects.create(user=self.owner, email_verified=True)
        self.company = Company.objects.create(
            name="Inventory Test",
            owner=self.owner,
            enabled_modules=["workforce", "inventory"],
        )
        CompanyMembership.objects.create(
            company=self.company,
            user=self.owner,
            role=CompanyMembership.ROLE_OWNER,
        )
        token = Token.objects.create(user=self.owner)
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Token {token.key}"

    def payload(self, **overrides):
        data = {
            "name": "Test Product",
            "sku": "TEST-001",
            "quantity": "10.00",
            "reorder_level": "2.00",
            "cost_price": "5.00",
            "selling_price": "8.00",
        }
        data.update(overrides)
        return data

    def create_product(self, **overrides):
        return self.client.post(
            "/api/inventory/",
            data=json.dumps(self.payload(**overrides)),
            content_type="application/json",
        )

    def test_owner_can_create_valid_product(self):
        response = self.create_product()
        self.assertEqual(response.status_code, 201)
        product = Product.objects.get(company=self.company, sku="TEST-001")
        self.assertEqual(product.quantity, Decimal("10.00"))
        self.assertEqual(product.selling_price, Decimal("8.00"))

    def test_negative_stock_is_rejected(self):
        response = self.create_product(quantity="-1")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Product.objects.filter(company=self.company).exists())

    def test_negative_reorder_level_is_rejected(self):
        response = self.create_product(reorder_level="-1")
        self.assertEqual(response.status_code, 400)

    def test_negative_prices_are_rejected(self):
        for field in ("cost_price", "selling_price"):
            with self.subTest(field=field):
                response = self.create_product(**{field: "-0.01"})
                self.assertEqual(response.status_code, 400)

    def test_non_finite_and_over_precision_amounts_are_rejected(self):
        for value in ("NaN", "Infinity", "1.234", "10000000000"):
            with self.subTest(value=value):
                response = self.create_product(quantity=value)
                self.assertEqual(response.status_code, 400)

    def test_name_and_sku_are_required(self):
        for field in ("name", "sku"):
            with self.subTest(field=field):
                response = self.create_product(**{field: "   "})
                self.assertEqual(response.status_code, 400)
