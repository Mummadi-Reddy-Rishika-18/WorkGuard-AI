
from django.conf import settings
from django.db import models


class AccountProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_profile",
    )
    email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.email or self.user.username


class Company(models.Model):
    """A private company workspace with configurable business modules."""

    BUSINESS_TYPES = [
        ("general", "General Business"),
        ("retail", "Retail Shop"),
        ("restaurant", "Restaurant / Cafe"),
        ("boutique", "Boutique"),
        ("services", "IT / Professional Services"),
        ("manufacturing", "Manufacturing"),
    ]

    AVAILABLE_MODULES = {"hr", "inventory", "sales", "projects"}

    name = models.CharField(max_length=150)
    business_type = models.CharField(max_length=20, choices=BUSINESS_TYPES, default="general")
    enabled_modules = models.JSONField(default=list, blank=True)
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="workguard_company",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class CompanyMembership(models.Model):
    ROLE_ADMIN = "Admin"
    ROLE_HR = "HR Manager"
    ROLE_EMPLOYEE = "Employee"

    ROLE_CHOICES = [
        (ROLE_ADMIN, "Admin"),
        (ROLE_HR, "HR Manager"),
        (ROLE_EMPLOYEE, "Employee"),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_membership",
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_EMPLOYEE,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "user"],
                name="unique_company_membership",
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.company} - {self.role}"
