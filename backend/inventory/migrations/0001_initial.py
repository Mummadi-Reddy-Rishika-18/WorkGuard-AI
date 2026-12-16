import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [("accounts", "0004_company_business_modules")]
    operations = [
        migrations.CreateModel(name="Product", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("name", models.CharField(max_length=160)), ("sku", models.CharField(max_length=60)), ("category", models.CharField(blank=True, max_length=100)), ("description", models.TextField(blank=True)), ("unit", models.CharField(default="piece", max_length=30)), ("quantity", models.DecimalField(decimal_places=2, default=0, max_digits=12)), ("reorder_level", models.DecimalField(decimal_places=2, default=5, max_digits=12)), ("cost_price", models.DecimalField(decimal_places=2, default=0, max_digits=12)), ("selling_price", models.DecimalField(decimal_places=2, default=0, max_digits=12)), ("is_active", models.BooleanField(default=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)), ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="products", to="accounts.company"))]),
        migrations.AddConstraint(model_name="product", constraint=models.UniqueConstraint(fields=("company", "sku"), name="unique_product_sku_per_company")),
        migrations.CreateModel(name="StockMovement", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("movement_type", models.CharField(choices=[("IN", "Stock In"), ("OUT", "Stock Out"), ("ADJUSTMENT", "Adjustment")], max_length=12)), ("quantity", models.DecimalField(decimal_places=2, max_digits=12)), ("reference", models.CharField(blank=True, max_length=100)), ("notes", models.CharField(blank=True, max_length=255)), ("created_at", models.DateTimeField(auto_now_add=True)), ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="accounts.company")), ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="movements", to="inventory.product"))]),
    ]
