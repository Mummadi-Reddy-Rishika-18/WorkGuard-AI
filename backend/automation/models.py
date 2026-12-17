from django.conf import settings
from django.db import models


class WorkflowDefinition(models.Model):
    company = models.ForeignKey("accounts.Company", on_delete=models.CASCADE, related_name="automation_workflows")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=120)
    definition = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    interval_minutes = models.PositiveIntegerField(null=True, blank=True)
    next_run_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["company", "is_active", "next_run_at"])]

    def __str__(self):
        return f"{self.company.name}: {self.name}"


class WorkflowRun(models.Model):
    STATUS_CHOICES = [("Running", "Running"), ("Completed", "Completed"), ("Failed", "Failed")]
    workflow = models.ForeignKey(WorkflowDefinition, on_delete=models.CASCADE, related_name="runs")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="Running")
    result = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]


class ReviewTask(models.Model):
    STATUS_CHOICES = [("Open", "Open"), ("Completed", "Completed")]
    company = models.ForeignKey("accounts.Company", on_delete=models.CASCADE, related_name="workflow_review_tasks")
    workflow_run = models.ForeignKey(WorkflowRun, on_delete=models.CASCADE, related_name="review_tasks", null=True, blank=True)
    title = models.CharField(max_length=180)
    description = models.TextField()
    severity = models.CharField(max_length=12, default="High")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="Open")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    completed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="completed_workguard_reviews")
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
