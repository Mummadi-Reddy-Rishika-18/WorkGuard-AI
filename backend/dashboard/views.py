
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

    employee_scope = Employee.objects.all()
    if request.company_role == 'Manager':
        employee_scope = employee_scope.filter(manager=request.user)
    total_employees = employee_scope.count()
    active_employees = employee_scope.filter(status='Active').count()

    attendance_scope = Attendance.objects.all()
    if request.company_role == 'Manager':
        attendance_scope = attendance_scope.filter(employee__manager=request.user)
    present_today = attendance_scope.filter(
        date=today,
        status='Present'
    ).count()

    absent_today = attendance_scope.filter(
        date=today,
        status='Absent'
    ).count()

    total_payroll = Payroll.objects.count()
    pending_payroll = Payroll.objects.filter(status='Pending').count()
    paid_payroll = Payroll.objects.filter(status='Paid').count()

    valid_documents = ComplianceDocument.objects.filter(
        status='Valid'
    ).count()

    expiring_documents = ComplianceDocument.objects.filter(
        status='Expiring Soon'
    ).count()

    expired_documents = ComplianceDocument.objects.filter(
        status='Expired'
    ).count()

    if request.company_role == 'Manager':
        pending_leaves = LeaveRequest.objects.filter(status='Pending', employee__manager=request.user).count()
        return JsonResponse({
            'employees': {'total': total_employees, 'active': active_employees},
            'attendance': {'present_today': present_today, 'absent_today': absent_today},
            'payroll': {'total_records': 0, 'pending': 0, 'paid': 0},
            'compliance': {'valid': 0, 'expiring_soon': 0, 'expired': 0},
        })

    return JsonResponse({
        'employees': {
            'total': total_employees,
            'active': active_employees
        },
        'attendance': {
            'present_today': present_today,
            'absent_today': absent_today
        },
        'payroll': {
            'total_records': total_payroll,
            'pending': pending_payroll,
            'paid': paid_payroll
        },
        'compliance': {
            'valid': valid_documents,
            'expiring_soon': expiring_documents,
            'expired': expired_documents
        }
    })


def monthly_hr_analytics(request):
    today = timezone.localdate()

    attendance_data = []
    payroll_data = []

    # Last 6 calendar months, including the current month
    for offset in range(5, -1, -1):
        month_index = today.month - offset
        year = today.year

        while month_index <= 0:
            month_index += 12
            year -= 1

        # Attendance records for this month
        attendance_records = Attendance.objects.filter(
            date__year=year,
            date__month=month_index
        )
        if request.company_role == 'Manager':
            attendance_records = attendance_records.filter(employee__manager=request.user)

        present = attendance_records.filter(
            status='Present'
        ).count()

        absent = attendance_records.filter(
            status='Absent'
        ).count()

        total = attendance_records.count()

        attendance_data.append({
            'month': f'{year}-{month_index:02d}',
            'present': present,
            'absent': absent,
            'total': total
        })

        # Payroll records for this month
        payroll_records = Payroll.objects.filter(
            year=year,
            month=month_index
        )

        paid_amount = payroll_records.filter(
            status='Paid'
        ).aggregate(total=Sum('net_salary'))['total'] or 0

        pending_amount = payroll_records.filter(
            status='Pending'
        ).aggregate(total=Sum('net_salary'))['total'] or 0

        total_amount = paid_amount + pending_amount

        payroll_data.append({
            'month': f'{year}-{month_index:02d}',
            'paid_amount': float(paid_amount),
            'pending_amount': float(pending_amount),
            'total_amount': float(total_amount)
        })

    if request.company_role == 'Manager':
        return JsonResponse({'attendance_trends': attendance_data, 'payroll_trends': []})
    return JsonResponse({'attendance_trends': attendance_data, 'payroll_trends': payroll_data})
