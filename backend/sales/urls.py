from django.urls import path
from .views import sales, sale_invoice_pdf, sales_analytics, refund_sale, refund_requests, review_refund

urlpatterns = [
    path("analytics/", sales_analytics, name="sales-analytics"),
    path("", sales, name="sales"),
    path("<int:sale_id>/invoice/pdf/", sale_invoice_pdf, name="sale_invoice_pdf"),
    path("<int:sale_id>/refund/", refund_sale, name="sale-refund"),
    path("refunds/", refund_requests, name="refund-requests"),
    path("refunds/<int:refund_id>/review/", review_refund, name="refund-review"),
]
