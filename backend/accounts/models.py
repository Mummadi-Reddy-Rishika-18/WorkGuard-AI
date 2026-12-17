
from django.conf import settings
from django.db import models


class AccountProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_profile"
    )
    email_verified = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.email or self.user.username


class Company(models.Model):
    BUSINESS_TYPES = [
        ("retail", "Retail Shop"),
        ("restaurant", "Restaurant / Cafe"),
        ("boutique", "Boutique"),
        ("services", "IT / Service Business"),
        ("wholesale", "Wholesale / Distribution"),
        ("other", "Other Small Business"),
    ]

    name = models.CharField(max_length=150)

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="workguard_company"
    )

    business_type = models.CharField(
        max_length=20,
        choices=BUSINESS_TYPES,
        default="other"
    )

    # Business contact details
    address = models.TextField(blank=True, default="")
    phone = models.CharField(max_length=20, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    gstin = models.CharField(max_length=15, blank=True, default="")

    enabled_modules = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class CompanyMembership(models.Model):
    ROLE_OWNER = "Owner"
    ROLE_MANAGER = "Manager"
    ROLE_EMPLOYEE = "Employee"
    ROLE_ADMIN = ROLE_OWNER
    ROLE_HR = ROLE_MANAGER
    ROLE_CHOICES = [(ROLE_OWNER, "Owner"), (ROLE_MANAGER, "Manager"), (ROLE_EMPLOYEE, "Employee")]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="memberships"
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_membership"
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_EMPLOYEE
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "user"],
                name="unique_company_membership"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.company} - {self.role}"
