from django.db import migrations, models

def migrate_legacy_roles(apps, schema_editor):
    Membership = apps.get_model("accounts", "CompanyMembership")
    db = schema_editor.connection.alias
    Membership.objects.using(db).filter(role="Admin").update(role="Owner")
    Membership.objects.using(db).filter(role="HR Manager").update(role="Manager")

class Migration(migrations.Migration):
    dependencies = [("accounts", "0005_company_address_company_email_company_gstin_and_more")]
    operations = [
        migrations.AddField(model_name="accountprofile", name="must_change_password", field=models.BooleanField(default=False)),
        migrations.AlterField(model_name="companymembership", name="role", field=models.CharField(choices=[("Owner", "Owner"), ("Manager", "Manager"), ("Employee", "Employee")], default="Employee", max_length=20)),
        migrations.RunPython(migrate_legacy_roles, migrations.RunPython.noop),
    ]
