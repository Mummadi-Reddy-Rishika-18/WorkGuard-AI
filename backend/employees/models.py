from django.conf import settings
from django.db import models

from accounts.models import Company
from accounts.tenant import TenantManager


class Employee(models.Model):
    STATUS_CHOICES = [
        ("Active", "Active"),
        ("Inactive", "Inactive"),
        ("On Leave", "On Leave"),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="employees",
    )
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_employees",
        help_text="Manager responsible for this employee. Must belong to the same company.",
    )
    employee_id = models.CharField(max_length=20)
    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    department = models.CharField(max_length=100)
    designation = models.CharField(max_length=100)
    joining_date = models.DateField()
    monthly_salary = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Active",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = TenantManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "employee_id"],
                name="unique_employee_code_per_company",
            ),
            models.UniqueConstraint(
                fields=["company", "email"],
                name="unique_employee_email_per_company",
            ),
        ]

    def __str__(self):
        return f"{self.employee_id} - {self.full_name}"
