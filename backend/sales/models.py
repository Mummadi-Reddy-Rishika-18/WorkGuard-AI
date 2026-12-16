from django.conf import settings
from django.db import models


class Sale(models.Model):
    company = models.ForeignKey("accounts.Company", on_delete=models.CASCADE, related_name="sales_records")
    product = models.ForeignKey("inventory.Product", on_delete=models.PROTECT, related_name="sales_records")
    product_name = models.CharField(max_length=150)
    sku = models.CharField(max_length=60)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    customer_name = models.CharField(max_length=150, blank=True)
    notes = models.TextField(blank=True)
    sale_date = models.DateField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sale_date", "-id"]

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"
