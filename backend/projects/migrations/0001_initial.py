from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("accounts", "0004_company_business_workspace"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name="Project", fields=[
        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
        ("name", models.CharField(max_length=160)), ("description", models.TextField(blank=True)),
        ("status", models.CharField(choices=[("Planning", "Planning"), ("Active", "Active"), ("On Hold", "On Hold"), ("Completed", "Completed")], default="Planning", max_length=20)),
        ("start_date", models.DateField(blank=True, null=True)), ("due_date", models.DateField(blank=True, null=True)),
        ("budget", models.DecimalField(decimal_places=2, default=0, max_digits=14)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)),
        ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="workspace_projects", to="accounts.company")),
        ("owner", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="owned_workguard_projects", to=settings.AUTH_USER_MODEL)),
    ], options={"ordering": ["-created_at"]})]
