
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def create_admin_memberships(apps, schema_editor):
    Company = apps.get_model("accounts", "Company")
    CompanyMembership = apps.get_model(
        "accounts",
        "CompanyMembership",
    )

    db_alias = schema_editor.connection.alias

    for company in Company.objects.using(db_alias).all().iterator():
        CompanyMembership.objects.using(db_alias).get_or_create(
            user_id=company.owner_id,
            defaults={
                "company_id": company.pk,
                "role": "Admin",
                "is_active": True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_company"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CompanyMembership",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "role",
                    models.CharField(
                        choices=[
                            ("Admin", "Admin"),
                            ("HR Manager", "HR Manager"),
                            ("Employee", "Employee"),
                        ],
                        default="Employee",
                        max_length=20,
                    ),
                ),
                (
                    "is_active",
                    models.BooleanField(default=True),
                ),
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True),
                ),
                (
                    "company",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="memberships",
                        to="accounts.company",
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="company_membership",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["created_at"],
            },
        ),
        migrations.AddConstraint(
            model_name="companymembership",
            constraint=models.UniqueConstraint(
                fields=("company", "user"),
                name="unique_company_membership",
            ),
        ),
        migrations.RunPython(
            create_admin_memberships,
            migrations.RunPython.noop,
        ),
    ]
