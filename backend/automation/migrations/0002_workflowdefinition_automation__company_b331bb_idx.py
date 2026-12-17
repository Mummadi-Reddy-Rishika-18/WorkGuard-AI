from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("automation", "0001_initial"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="workflowdefinition",
            index=models.Index(
                fields=["company", "is_active", "next_run_at"],
                name="automation__company_b331bb_idx",
            ),
        ),
    ]
