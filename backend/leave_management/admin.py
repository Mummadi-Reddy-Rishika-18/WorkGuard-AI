
from django.contrib import admin
from .models import LeaveRequest


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'employee',
        'leave_type',
        'start_date',
        'end_date',
        'status',
        'created_at',
    )

    list_filter = (
        'leave_type',
        'status',
        'start_date',
    )

    search_fields = (
        'employee__full_name',
        'employee__employee_id',
        'reason',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )
