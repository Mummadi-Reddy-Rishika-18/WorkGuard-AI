from .assistant import assistant_ask
from django.urls import path
from . import views
from .business_insights import business_insights

urlpatterns = [
    path('stats/', views.dashboard_stats, name='dashboard_stats'),
    path('analytics/', views.monthly_hr_analytics, name='monthly_hr_analytics'),
    path('business-insights/', business_insights, name='business_insights'),
    path("assistant/ask/", assistant_ask, name="assistant_ask"),
]
