
from django.urls import path
from .views import sales, sale_invoice_pdf

urlpatterns = [
    path("", sales, name="sales"),
    path(
        "<int:sale_id>/invoice/pdf/",
        sale_invoice_pdf,
        name="sale_invoice_pdf",
    ),
]
