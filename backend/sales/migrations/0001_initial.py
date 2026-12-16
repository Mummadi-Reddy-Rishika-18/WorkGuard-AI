import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [("accounts", "0004_company_business_modules"), ("inventory", "0001_initial")]
    operations = [
        migrations.CreateModel(name="Sale", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("invoice_number", models.CharField(max_length=40)), ("customer_name", models.CharField(blank=True, max_length=160)), ("subtotal", models.DecimalField(decimal_places=2, max_digits=14)), ("discount", models.DecimalField(decimal_places=2, default=0, max_digits=14)), ("tax", models.DecimalField(decimal_places=2, default=0, max_digits=14)), ("total", models.DecimalField(decimal_places=2, max_digits=14)), ("payment_status", models.CharField(choices=[("Paid", "Paid"), ("Pending", "Pending"), ("Partial", "Partial")], default="Paid", max_length=20)), ("created_at", models.DateTimeField(auto_now_add=True)), ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sales", to="accounts.company"))], options={"ordering": ["-created_at"]}),
        migrations.AddConstraint(model_name="sale", constraint=models.UniqueConstraint(fields=("company", "invoice_number"), name="unique_invoice_per_company")),
        migrations.CreateModel(name="SaleItem", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("product_name", models.CharField(max_length=160)), ("quantity", models.DecimalField(decimal_places=2, max_digits=12)), ("unit_price", models.DecimalField(decimal_places=2, max_digits=12)), ("line_total", models.DecimalField(decimal_places=2, max_digits=14)), ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="inventory.product")), ("sale", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="sales.sale"))]),
    ]
