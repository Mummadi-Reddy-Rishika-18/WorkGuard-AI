
from .assistant import assistant_ask
from django.urls import path
from . import views

urlpatterns = [
    path('stats/', views.dashboard_stats, name='dashboard_stats'),
    path('analytics/', views.monthly_hr_analytics, name='monthly_hr_analytics'),
    path("assistant/ask/", assistant_ask, name="assistant_ask"),
]
