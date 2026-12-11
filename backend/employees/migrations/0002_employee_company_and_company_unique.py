from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion



def assign_existing_employees(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    Company = apps.get_model("accounts", "Company")
    Employee = apps.get_model("employees", "Employee")

    db_alias = schema_editor.connection.alias

    unassigned = (
        Employee._base_manager.using(db_alias)
        .filter(company__isnull=True)
    )

    # No existing employees: nothing needs to be assigned.
    if not unassigned.exists():
        return

    owner = (
        User._base_manager.using(db_alias)
        .filter(is_superuser=False)
        .order_by("pk")
        .first()
    )

    if owner is None:
        owner = (
            User._base_manager.using(db_alias)
            .order_by("pk")
            .first()
        )

    if owner is None:
        raise RuntimeError(
            "Existing employees need a registered owner account."
        )

    company = (
        Company._base_manager.using(db_alias)
        .filter(owner_id=owner.pk)
        .first()
    )

    if company is None:
        raise RuntimeError(
            "The existing employee owner has no company."
        )

    unassigned.update(company_id=company.pk)

class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_company"),
        ("employees", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="employee",
            name="company",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="employees",
                to="accounts.company",
            ),
        ),
        migrations.RunPython(assign_existing_employees, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="employee",
            name="company",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="employees",
                to="accounts.company",
            ),
        ),
        migrations.AlterField(
            model_name="employee",
            name="employee_id",
            field=models.CharField(max_length=20),
        ),
        migrations.AlterField(
            model_name="employee",
            name="email",
            field=models.EmailField(max_length=254),
        ),
        migrations.AddConstraint(
            model_name="employee",
            constraint=models.UniqueConstraint(
                fields=("company", "employee_id"),
                name="unique_employee_code_per_company",
            ),
        ),
        migrations.AddConstraint(
            model_name="employee",
            constraint=models.UniqueConstraint(
                fields=("company", "email"),
                name="unique_employee_email_per_company",
            ),
        ),
    ]
