from django.urls import path
from . import views

urlpatterns = [
    path('<int:product_id>/', views.update_product, name='product-update'),
    path("", views.products, name="products"),
    path("movement/", views.stock_movement, name="stock-movement"),
    path("suppliers/", views.suppliers, name="suppliers"),
]
