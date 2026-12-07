
from django.contrib import admin
from .models import Payroll


@admin.register(Payroll)
class PayrollAdmin(admin.ModelAdmin):

    list_display = (
        'employee',
        'month',
        'year',
        'basic_salary',
        'allowances',
        'deductions',
        'net_salary',
        'status',
    )

    search_fields = (
        'employee__full_name',
        'employee__employee_id',
    )

    list_filter = (
        'month',
        'year',
        'status',
    )

    ordering = ('-year', '-month')
