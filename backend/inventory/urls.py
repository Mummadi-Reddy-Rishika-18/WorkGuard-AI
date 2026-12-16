from django.urls import path
from . import views
urlpatterns = [path("", views.products), path("movement/", views.stock_movement)]
