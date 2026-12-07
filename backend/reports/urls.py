
from django.urls import path
from . import views

urlpatterns = [
    path(
        "risk-detection/",
        views.risk_detection,
        name="risk_detection",
    ),
    path(
        "<str:report_type>/<str:file_format>/",
        views.report_download,
        name="report_download",
    ),
]
