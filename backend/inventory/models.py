from django.db import models


class Product(models.Model):
    company = models.ForeignKey("accounts.Company", on_delete=models.CASCADE, related_name="inventory_products")
    name = models.CharField(max_length=150)
    sku = models.CharField(max_length=60)
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reorder_level = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["company", "sku"], name="unique_company_product_sku")]

    def __str__(self):
        return f"{self.name} ({self.sku})"
