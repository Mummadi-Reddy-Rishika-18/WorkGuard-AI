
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
    module_permissions = models.JSONField(default=list, blank=True)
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


class AuditLog(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="audit_logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="workguard_audit_events")
    action = models.CharField(max_length=80)
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=80, blank=True, default="")
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.entity_type} {self.entity_id}"


class BusinessNotification(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="notifications")
    dedup_key = models.CharField(max_length=180)
    category = models.CharField(max_length=40)
    severity = models.CharField(max_length=12, default="warning")
    title = models.CharField(max_length=180)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["company", "dedup_key"], name="unique_company_notification_key")]
