from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def create_existing_companies(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    Company = apps.get_model("accounts", "Company")

    for user in User.objects.all().iterator():
        email = user.email or user.username
        base = (email.split("@")[0] or user.username)[:120]
        Company.objects.get_or_create(
            owner_id=user.pk,
            defaults={"name": f"{base}'s Workspace"},
        )


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Company",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("owner", models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="workguard_company",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
        ),
        migrations.RunPython(create_existing_companies, migrations.RunPython.noop),
    ]
