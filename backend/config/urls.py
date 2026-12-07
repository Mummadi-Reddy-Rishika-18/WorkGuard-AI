
from django.contrib import admin
from django.urls import path, include
from compliance.views import compliance_document_file


urlpatterns = [
    path('admin/', admin.site.urls),
    path('private-documents/<int:document_id>/', compliance_document_file, name='compliance_document_file'),
    path('api/auth/', include('accounts.urls')),

    path('api/dashboard/', include('dashboard.urls')),
    path('api/employees/', include('employees.urls')),
    path('api/attendance/', include('attendance.urls')),
    path('api/payroll/', include('payroll.urls')),
    path('api/compliance/', include('compliance.urls')),
    path('api/leaves/', include('leave_management.urls')),

    path('api/reports/', include('reports.urls')),
]

