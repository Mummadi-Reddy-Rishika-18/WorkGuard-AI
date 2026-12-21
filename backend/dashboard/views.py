from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Sum

from employees.models import Employee
from attendance.models import Attendance
from payroll.models import Payroll
from compliance.models import ComplianceDocument
from leave_management.models import LeaveRequest


def dashboard_stats(request):
    today = timezone.localdate()
    employee_scope = Employee.objects.filter(company=request.company)
    if request.company_role == 'Manager':
        employee_scope = employee_scope.filter(manager=request.user)

    total_employees = employee_scope.count()
    active_employees = employee_scope.filter(status='Active').count()
    attendance_scope = Attendance.objects.filter(employee__in=employee_scope)
    present_today = attendance_scope.filter(date=today, status__iexact='Present').count()
    absent_today = attendance_scope.filter(date=today, status__iexact='Absent').count()
    total_marked_today = attendance_scope.filter(date=today).count()

    # TenantManager intentionally hides payroll and compliance rows from
    # Managers. The dashboard may expose aggregate counts only, so use the
    # base manager with explicit company + manager filters for this summary.
    if request.company_role == 'Manager':
        payroll_scope = Payroll._base_manager.filter(
            employee__company_id=request.company.pk,
            employee__manager_id=request.user.pk,
        )
    else:
        payroll_scope = Payroll.objects.filter(employee__in=employee_scope)

    total_payroll = payroll_scope.count()
    pending_payroll = payroll_scope.filter(status__iexact='Pending').count()
    paid_payroll = payroll_scope.filter(status__iexact='Paid').count()
    paid_amount = payroll_scope.filter(status__iexact='Paid').aggregate(
        total=Sum('net_salary')
    )['total'] or 0
    pending_amount = payroll_scope.filter(status__iexact='Pending').aggregate(
        total=Sum('net_salary')
    )['total'] or 0
    current_month = payroll_scope.filter(month=today.month, year=today.year)

    if request.company_role == 'Manager':
        compliance_scope = ComplianceDocument._base_manager.filter(
            employee__company_id=request.company.pk,
            employee__manager_id=request.user.pk,
        )
    else:
        compliance_scope = ComplianceDocument.objects.filter(employee__in=employee_scope)

    valid_documents = compliance_scope.filter(status__iexact='Valid').count()
    expiring_documents = compliance_scope.filter(status__iexact='Expiring Soon').count()
    expired_documents = compliance_scope.filter(status__iexact='Expired').count()
    pending_review_documents = compliance_scope.filter(
        status__in=['Pending', 'Review Required']
    ).count()

    data = {
        'employees': {'total': total_employees, 'active': active_employees},
        'attendance': {
            'present_today': present_today,
            'absent_today': absent_today,
            'total_marked': total_marked_today,
        },
        'payroll': {
            'total_records': total_payroll,
            'pending': pending_payroll,
            'paid': paid_payroll,
            'current_month_records': current_month.count(),
            'current_month_pending': current_month.filter(status__iexact='Pending').count(),
            'current_month_paid': current_month.filter(status__iexact='Paid').count(),
        },
        'compliance': {
            'valid': valid_documents,
            'expiring_soon': expiring_documents,
            'expired': expired_documents,
            'pending_review': pending_review_documents,
        },
    }
    if request.company_role == 'Manager':
        # Managers can see payroll record counts, but never salary amounts.
        data['leaves'] = {'pending': LeaveRequest.objects.filter(status='Pending', employee__in=employee_scope).count()}
    else:
        # Salary amounts are visible only to the company Owner.
        data['payroll']['paid_amount'] = float(paid_amount)
        data['payroll']['pending_amount'] = float(pending_amount)
        data['payroll']['total_amount'] = float(paid_amount + pending_amount)
        data['payroll']['current_month_amount'] = float(
            current_month.aggregate(total=Sum('net_salary'))['total'] or 0
        )
        data['payroll']['current_month_pending_amount'] = float(
            current_month.filter(status__iexact='Pending').aggregate(total=Sum('net_salary'))['total'] or 0
        )
    return JsonResponse(data)


def monthly_hr_analytics(request):
    today = timezone.localdate()
    attendance_data = []
    payroll_data = []
    for offset in range(5, -1, -1):
        month_index = today.month - offset
        year = today.year
        while month_index <= 0:
            month_index += 12
            year -= 1

        attendance_records = Attendance.objects.filter(
            employee__company=request.company, date__year=year, date__month=month_index
        )
        if request.company_role == 'Manager':
            attendance_records = attendance_records.filter(employee__manager=request.user)
        present = attendance_records.filter(status__iexact='Present').count()
        absent = attendance_records.filter(status__iexact='Absent').count()
        attendance_data.append({
            'month': f'{year}-{month_index:02d}',
            'present': present,
            'absent': absent,
            'total': attendance_records.count(),
        })

        # Salary amounts are returned only to Owners.
        if request.company_role != 'Manager':
            payroll_records = Payroll.objects.filter(
                employee__company=request.company, year=year, month=month_index
            )
            paid_amount = payroll_records.filter(status__iexact='Paid').aggregate(total=Sum('net_salary'))['total'] or 0
            pending_amount = payroll_records.filter(status__iexact='Pending').aggregate(total=Sum('net_salary'))['total'] or 0
            payroll_data.append({
                'month': f'{year}-{month_index:02d}',
                'paid_amount': float(paid_amount),
                'pending_amount': float(pending_amount),
                'total_amount': float(paid_amount + pending_amount),
            })
    return JsonResponse({'attendance_trends': attendance_data, 'payroll_trends': payroll_data})
