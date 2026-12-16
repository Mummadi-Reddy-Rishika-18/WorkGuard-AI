from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_companymembership"),
    ]

    operations = [
        migrations.AddField(
            model_name="company",
            name="business_type",
            field=models.CharField(
                choices=[
                    ("general", "General Business"),
                    ("retail", "Retail Shop"),
                    ("restaurant", "Restaurant / Cafe"),
                    ("boutique", "Boutique"),
                    ("services", "IT / Professional Services"),
                    ("manufacturing", "Manufacturing"),
                ],
                default="general",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="company",
            name="enabled_modules",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
}
