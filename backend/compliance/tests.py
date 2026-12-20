from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from accounts.models import Company
from compliance.models import ComplianceDocument
from employees.models import Employee


class ComplianceDocumentStatusTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="compliance-owner",
            email="compliance-owner@example.com",
            password="test-password-123",
        )
        self.company = Company.objects.create(
            name="Compliance Test Shop",
            owner=self.owner,
            business_type="retail",
        )
        self.employee = Employee.objects.create(
            company=self.company,
            employee_id="CMP001",
            full_name="Test Employee",
            email="compliance-employee@example.com",
            phone="9876543210",
            department="Operations",
            designation="Assistant",
            joining_date="2026-01-01",
            monthly_salary="25000.00",
        )
        self.today = timezone.localdate()

    def create_document(self, expiry_date=None, issue_date=None):
        return ComplianceDocument.objects.create(
            employee=self.employee,
            document_type="Other",
            document_name="Test Document",
            issue_date=issue_date,
            expiry_date=expiry_date,
        )

    def test_document_without_expiry_is_pending(self):
        document = self.create_document()
        self.assertEqual(document.status, "Pending")

    def test_document_expired_before_today_is_expired(self):
        document = self.create_document(expiry_date=self.today - timedelta(days=1))
        self.assertEqual(document.status, "Expired")

    def test_document_expiring_within_thirty_days_is_expiring_soon(self):
        document = self.create_document(expiry_date=self.today + timedelta(days=30))
        self.assertEqual(document.status, "Expiring Soon")

    def test_document_with_more_than_thirty_days_is_valid(self):
        document = self.create_document(expiry_date=self.today + timedelta(days=31))
        self.assertEqual(document.status, "Valid")

    def test_future_issue_date_requires_review(self):
        document = self.create_document(
            issue_date=self.today + timedelta(days=1),
            expiry_date=self.today + timedelta(days=60),
        )
        self.assertEqual(document.status, "Review Required")

    def test_expiry_before_issue_date_requires_review(self):
        document = self.create_document(
            issue_date=self.today,
            expiry_date=self.today - timedelta(days=1),
        )
        self.assertEqual(document.status, "Review Required")
