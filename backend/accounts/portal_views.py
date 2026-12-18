from django.core import signing
from django.http import JsonResponse
from django.urls import reverse

from attendance.models import Attendance
from compliance.models import ComplianceDocument
from leave_management.models import LeaveRequest
from payroll.models import Payroll


def current_user(request):
    """Return the authenticated user's role and safe account details."""
    membership = getattr(request, "company_membership", None)
    role = getattr(request, "company_role", "Admin")
    employee = getattr(request, "employee", None)
    return JsonResponse({
        "user": {
            "id": request.user.pk,
            "email": request.user.email,
            "name": request.user.get_full_name() or request.user.email,
        },
        "role": role,
        "company": {
            "id": request.company.pk,
            "name": request.company.name,
        },
        "employee_id": employee.pk if employee else None,
        "membership_active": membership.is_active if membership else True,
    })


def employee_portal(request):
    """Return only the authenticated employee's personal workspace data."""
    employee = getattr(request, "employee", None)
    if getattr(request, "company_role", None) != "Employee" or employee is None:
        return JsonResponse({"detail": "Employee access is required."}, status=403)

    attendance = Attendance.objects.filter(employee=employee).order_by("-date", "-id")[:50]
    payroll = Payroll.objects.filter(employee=employee).order_by("-year", "-month")[:36]
    documents = ComplianceDocument.objects.filter(employee=employee).order_by("expiry_date")
    leaves = LeaveRequest.objects.filter(employee=employee).order_by("-created_at")[:50]

    attendance_data = [{
        "id": row.pk,
        "date": row.date.isoformat(),
        "check_in": row.check_in.strftime("%H:%M") if row.check_in else "",
        "check_out": row.check_out.strftime("%H:%M") if row.check_out else "",
        "status": row.status,
        "remarks": row.remarks,
    } for row in attendance]

    payroll_data = [{
        "id": row.pk,
        "month": row.month,
        "year": row.year,
        "basic_salary": str(row.basic_salary),
        "allowances": str(row.allowances),
        "deductions": str(row.deductions),
        "net_salary": str(row.net_salary),
        "status": row.status,
    } for row in payroll]

    document_data = []
    for row in documents:
        file_url = ""
        if row.document_file:
            signature = signing.dumps(
                {"document_id": row.pk, "company_id": request.company.pk},
                salt="workguard-private-document",
            )
            file_url = request.build_absolute_uri(
                reverse("compliance_document_file", kwargs={"document_id": row.pk}) + "?sig=" + signature
            )
        document_data.append({
            "id": row.pk,
            "document_type": row.document_type,
            "document_name": row.document_name,
            "document_file": file_url,
            "issue_date": row.issue_date.isoformat() if row.issue_date else "",
            "expiry_date": row.expiry_date.isoformat() if row.expiry_date else "",
            "status": row.status,
            "notes": row.notes,
        })

    leave_data = [{
        "id": row.pk,
        "leave_type": row.leave_type,
        "start_date": row.start_date.isoformat(),
        "end_date": row.end_date.isoformat(),
        "total_days": row.total_days,
        "reason": row.reason,
        "status": row.status,
        "manager_remarks": row.manager_remarks,
        "created_at": row.created_at.isoformat(),
    } for row in leaves]

    return JsonResponse({
        "employee": {
            "id": employee.pk,
            "employee_id": employee.employee_id,
            "full_name": employee.full_name,
            "email": employee.email,
            "phone": employee.phone,
            "department": employee.department,
            "designation": employee.designation,
            "joining_date": employee.joining_date.isoformat() if employee.joining_date else "",
            "status": employee.status,
        },
        "attendance": attendance_data,
        "payroll": payroll_data,
        "documents": document_data,
        "leaves": leave_data,
    })
