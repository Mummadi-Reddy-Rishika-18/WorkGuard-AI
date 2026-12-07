
from datetime import date

from django.db import models
from django.utils import timezone

from employees.models import Employee
from accounts.tenant import TenantManager


class ComplianceDocument(models.Model):
    objects = TenantManager()

    DOCUMENT_TYPES = [
        ('Employment Agreement', 'Employment Agreement'),
        ('Identity Proof', 'Identity Proof'),
        ('Tax Document', 'Tax Document'),
        ('Labour Certificate', 'Labour Certificate'),
        ('Other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('Valid', 'Valid'),
        ('Expiring Soon', 'Expiring Soon'),
        ('Expired', 'Expired'),
        ('Pending', 'Pending'),
        ('Review Required', 'Review Required'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='compliance_documents'
    )

    document_type = models.CharField(
        max_length=100,
        choices=DOCUMENT_TYPES
    )

    document_name = models.CharField(max_length=200)

    document_file = models.FileField(
        upload_to='compliance_documents/',
        null=True,
        blank=True
    )

    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending',
        editable=False
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['expiry_date']

    def save(self, *args, **kwargs):

        today = timezone.localdate()

        if isinstance(self.expiry_date, str):
            self.expiry_date = date.fromisoformat(self.expiry_date)

        if isinstance(self.issue_date, str):
            self.issue_date = date.fromisoformat(self.issue_date)

        if self.issue_date and self.issue_date > today:
            self.status = 'Review Required'

        elif (
            self.issue_date
            and self.expiry_date
            and self.expiry_date < self.issue_date
        ):
            self.status = 'Review Required'

        elif not self.expiry_date:
            self.status = 'Pending'

        elif self.expiry_date < today:
            self.status = 'Expired'

        elif (self.expiry_date - today).days <= 30:
            self.status = 'Expiring Soon'

        else:
            self.status = 'Valid'

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee.full_name} - {self.document_name}"
