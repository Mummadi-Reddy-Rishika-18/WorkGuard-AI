from django.urls import path
from .views import sales, sale_invoice_pdf, sales_analytics, refund_sale

urlpatterns = [
    path("analytics/", sales_analytics, name="sales-analytics"),
    path("", sales, name="sales"),
    path("<int:sale_id>/invoice/pdf/", sale_invoice_pdf, name="sale_invoice_pdf"),
    path("<int:sale_id>/refund/", refund_sale, name="sale-refund"),
]
