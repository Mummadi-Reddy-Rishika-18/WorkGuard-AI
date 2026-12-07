
from django.db import models
from employees.models import Employee
from decimal import Decimal
from accounts.tenant import TenantManager


class Payroll(models.Model):
    objects = TenantManager()

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Paid', 'Paid'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='payroll_records'
    )

    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()

    basic_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    allowances = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    deductions = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    net_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['employee', 'month', 'year'],
                name='unique_employee_monthly_payroll'
            )
        ]
        ordering = ['-year', '-month']

    def save(self, *args, **kwargs):
        self.net_salary = (
            self.basic_salary
            + self.allowances
            - self.deductions
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee.full_name} - {self.month}/{self.year}"
