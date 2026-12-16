from django.conf import settings
from django.db import models


class Project(models.Model):
    STATUS_PLANNING = "Planning"
    STATUS_ACTIVE = "Active"
    STATUS_ON_HOLD = "On Hold"
    STATUS_COMPLETED = "Completed"
    STATUS_CHOICES = [(STATUS_PLANNING, "Planning"), (STATUS_ACTIVE, "Active"), (STATUS_ON_HOLD, "On Hold"), (STATUS_COMPLETED, "Completed")]

    company = models.ForeignKey("accounts.Company", on_delete=models.CASCADE, related_name="workspace_projects")
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PLANNING)
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="owned_workguard_projects")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
