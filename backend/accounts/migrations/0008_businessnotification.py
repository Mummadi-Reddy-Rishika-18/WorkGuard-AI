from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("accounts", "0007_module_permissions_audit_log")]
    operations = [
        migrations.CreateModel(
            name="BusinessNotification",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("dedup_key", models.CharField(max_length=180)),
                ("category", models.CharField(max_length=40)),
                ("severity", models.CharField(default="warning", max_length=12)),
                ("title", models.CharField(max_length=180)),
                ("message", models.TextField()),
                ("is_read", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="notifications", to="accounts.company")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="businessnotification",
            constraint=models.UniqueConstraint(fields=("company", "dedup_key"), name="unique_company_notification_key"),
        ),
    ]
