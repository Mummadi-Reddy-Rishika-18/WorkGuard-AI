import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0006_role_based_access"),
        ("employees", "0002_employee_company_and_company_unique"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="employee",
            name="manager",
            field=models.ForeignKey(
                blank=True,
                help_text="Manager responsible for this employee. Must belong to the same company.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="managed_employees",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
