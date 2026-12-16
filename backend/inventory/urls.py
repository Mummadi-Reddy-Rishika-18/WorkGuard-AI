from django.urls import path
from . import views

urlpatterns = [
    path("", views.product_list, name="inventory-products"),
    path("<int:product_id>/", views.product_detail, name="inventory-product-detail"),
    path("<int:product_id>/adjust-stock/", views.adjust_stock, name="inventory-adjust-stock"),
]
