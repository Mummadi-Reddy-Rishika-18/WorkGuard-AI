from django.db import migrations, models

def enable_workforce_for_existing_companies(apps, schema_editor):
    Company = apps.get_model("accounts", "Company")
    db = schema_editor.connection.alias
    Company.objects.using(db).filter(enabled_modules=[]).update(enabled_modules=["workforce"])

class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_companymembership")]
    operations = [
        migrations.AddField(model_name="company", name="business_type", field=models.CharField(choices=[("retail", "Retail Shop"), ("restaurant", "Restaurant / Cafe"), ("boutique", "Boutique"), ("services", "IT / Service Business"), ("wholesale", "Wholesale / Distribution"), ("other", "Other Small Business")], default="other", max_length=20)),
        migrations.AddField(model_name="company", name="enabled_modules", field=models.JSONField(blank=True, default=list)),
        migrations.RunPython(enable_workforce_for_existing_companies, migrations.RunPython.noop),
    ]
