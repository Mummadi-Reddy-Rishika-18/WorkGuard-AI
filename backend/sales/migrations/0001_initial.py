from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("accounts", "0004_company_business_workspace"), ("inventory", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name="Sale", fields=[
        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
        ("product_name", models.CharField(max_length=150)), ("sku", models.CharField(max_length=60)),
        ("quantity", models.PositiveIntegerField()), ("unit_price", models.DecimalField(decimal_places=2, max_digits=12)),
        ("total_amount", models.DecimalField(decimal_places=2, max_digits=14)), ("customer_name", models.CharField(blank=True, max_length=150)),
        ("notes", models.TextField(blank=True)), ("sale_date", models.DateField()), ("created_at", models.DateTimeField(auto_now_add=True)),
        ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sales_records", to="accounts.company")),
        ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sales_records", to="inventory.product")),
    ], options={"ordering": ["-sale_date", "-id"]})]
