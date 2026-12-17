from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("sales", "0001_initial")]
    operations = [
        migrations.AlterField(
            model_name="sale",
            name="payment_status",
            field=models.CharField(choices=[("Paid", "Paid"), ("Pending", "Pending"), ("Partial", "Partial"), ("Refunded", "Refunded")], default="Paid", max_length=20),
        ),
    ]
