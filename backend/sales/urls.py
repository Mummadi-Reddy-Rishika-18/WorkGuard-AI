from django.urls import path
from .views import sales
urlpatterns = [path("", sales)]
