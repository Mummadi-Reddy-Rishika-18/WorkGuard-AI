
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

from compliance.views import compliance_document_file
from accounts.profile_views import current_user


def custom_404(request, exception):
    if request.path.startswith("/api/"):
        return JsonResponse(
            {
                "detail": "The requested API endpoint was not found.",
                "status": 404,
            },
            status=404,
        )

    return JsonResponse(
        {
            "message": "Page not found.",
            "status": 404,
        },
        status=404,
    )


urlpatterns = [
    path("admin/", admin.site.urls),

    path(
        "private-documents/<int:document_id>/",
        compliance_document_file,
        name="compliance_document_file",
    ),

    path("api/auth/", include("accounts.urls")),
    path("api/me/", current_user, name="current_user"),
    
    path("api/dashboard/", include("dashboard.urls")),
    path("api/employees/", include("employees.urls")),
    path("api/attendance/", include("attendance.urls")),
    path("api/payroll/", include("payroll.urls")),
    path("api/compliance/", include("compliance.urls")),
    path("api/leaves/", include("leave_management.urls")),
    path("api/reports/", include("reports.urls")),
    path("api/inventory/", include("inventory.urls")),
    path("api/sales/", include("sales.urls")),
    path("api/automation/", include("automation.urls")),
]


handler404 = "config.urls.custom_404"
