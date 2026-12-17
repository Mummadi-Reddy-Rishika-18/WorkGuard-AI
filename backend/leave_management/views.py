import json
from datetime import date

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from employees.models import Employee
from .models import LeaveRequest


OWNER = "Owner"
MANAGER = "Manager"
EMPLOYEE = "Employee"


def serialize_leave(record):
    return {
        "id": record.id,
        "employee_id": record.employee.id,
        "employee_code": record.employee.employee_id,
        "employee_name": record.employee.full_name,
        "department": record.employee.department,
        "leave_type": record.leave_type,
        "start_date": record.start_date.isoformat(),
        "end_date": record.end_date.isoformat(),
        "total_days": record.total_days,
        "reason": record.reason,
        "status": record.status,
        "manager_remarks": record.manager_remarks,
        "created_at": record.created_at.isoformat(),
    }


def company_records(request):
    records = LeaveRequest.objects.select_related("employee").filter(
        employee__company=request.company
    )
    if request.company_role == MANAGER:
        records = records.filter(employee__manager=request.user)
    elif request.company_role == EMPLOYEE:
        records = records.filter(employee=request.employee)
    return records


def parse_dates(start_date, end_date):
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except (ValueError, TypeError):
        raise ValueError("Enter valid dates in YYYY-MM-DD format.")
    if end < start:
        raise ValueError("End date cannot be earlier than start date.")
    return start, end


def check_overlap(employee, start, end, exclude_id=None):
    records = LeaveRequest.objects.filter(
        employee=employee,
        status__in=["Pending", "Approved"],
        start_date__lte=end,
        end_date__gte=start,
    )
    if exclude_id is not None:
        records = records.exclude(pk=exclude_id)
    if records.exists():
        raise ValueError(
            "This employee already has a pending or approved leave request for overlapping dates."
        )


def leave_list(request):
    if request.method != "GET":
        return JsonResponse({"error": "Only GET method is allowed."}, status=405)

    data = [serialize_leave(record) for record in company_records(request)]
    return JsonResponse({
        "leaves": data,
        "total": len(data),
        "pending": sum(item["status"] == "Pending" for item in data),
        "approved": sum(item["status"] == "Approved" for item in data),
        "rejected": sum(item["status"] == "Rejected" for item in data),
    })


@csrf_exempt
def leave_create(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed."}, status=405)

    try:
        body = json.loads(request.body or "{}")
        if not isinstance(body, dict):
            return JsonResponse({"error": "Invalid JSON request."}, status=400)

        employee_id = body.get("employee_id")
        if request.company_role == EMPLOYEE:
            employee_id = request.employee.pk

        leave_type = body.get("leave_type")
        start_date = body.get("start_date")
        end_date = body.get("end_date")
        reason = str(body.get("reason", "")).strip()

        if not all([employee_id, leave_type, start_date, end_date, reason]):
            return JsonResponse({"error": "All fields are required."}, status=400)

        employees = Employee.objects.filter(company=request.company)
        if request.company_role == MANAGER:
            employees = employees.filter(manager=request.user)

        employee = employees.filter(pk=employee_id, status="Active").first()
        if employee is None:
            return JsonResponse({"error": "Active employee not found or not assigned to you."}, status=404)

        if leave_type not in dict(LeaveRequest.LEAVE_TYPE_CHOICES):
            return JsonResponse({"error": "Invalid leave type."}, status=400)

        start, end = parse_dates(start_date, end_date)
        check_overlap(employee, start, end)

        record = LeaveRequest(
            employee=employee,
            leave_type=leave_type,
            start_date=start,
            end_date=end,
            reason=reason,
            status="Pending",
        )
        record.full_clean()
        record.save()

        return JsonResponse({
            "message": "Leave request created successfully.",
            "leave": serialize_leave(record),
        }, status=201)

    except (ValueError, ValidationError) as error:
        return JsonResponse({"error": str(error)}, status=400)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON request."}, status=400)


@csrf_exempt
def leave_update(request, pk):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed."}, status=405)

    record = company_records(request).filter(pk=pk).first()
    if record is None:
        return JsonResponse({"error": "Leave request not found."}, status=404)

    if record.status != "Pending":
        return JsonResponse({"error": "Only pending requests can be edited."}, status=400)

    try:
        body = json.loads(request.body or "{}")
        if not isinstance(body, dict):
            return JsonResponse({"error": "Invalid JSON request."}, status=400)

        # Employees may edit their own request but cannot change its owner.
        employee_id = record.employee_id
        if request.company_role != EMPLOYEE:
            employee_id = body.get("employee_id", record.employee_id)

        employees = Employee.objects.filter(
            company=request.company,
            status="Active",
        )
        if request.company_role == MANAGER:
            employees = employees.filter(manager=request.user)

        employee = employees.filter(pk=employee_id).first()
        if employee is None:
            return JsonResponse({"error": "Active employee not found or not assigned to you."}, status=404)

        leave_type = body.get("leave_type", record.leave_type)
        if leave_type not in dict(LeaveRequest.LEAVE_TYPE_CHOICES):
            return JsonResponse({"error": "Invalid leave type."}, status=400)

        start, end = parse_dates(
            body.get("start_date", record.start_date.isoformat()),
            body.get("end_date", record.end_date.isoformat()),
        )
        reason = str(body.get("reason", record.reason)).strip()
        if not reason:
            return JsonResponse({"error": "Reason is required."}, status=400)

        check_overlap(employee, start, end, exclude_id=record.pk)

        record.employee = employee
        record.leave_type = leave_type
        record.start_date = start
        record.end_date = end
        record.reason = reason
        record.full_clean()
        record.save()

        return JsonResponse({
            "message": "Leave request updated successfully.",
            "leave": serialize_leave(record),
        })

    except (ValueError, ValidationError) as error:
        return JsonResponse({"error": str(error)}, status=400)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON request."}, status=400)


@csrf_exempt
def leave_update_status(request, pk):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed."}, status=405)

    if request.company_role == EMPLOYEE:
        return JsonResponse({"error": "Employees cannot review leave requests."}, status=403)

    record = company_records(request).filter(pk=pk).first()
    if record is None:
        return JsonResponse({"error": "Leave request not found."}, status=404)

    try:
        body = json.loads(request.body or "{}")
        new_status = body.get("status")
        remarks = str(body.get("manager_remarks", ""))

        if new_status not in ("Approved", "Rejected"):
            return JsonResponse({"error": "Choose Approved or Rejected."}, status=400)
        if record.status != "Pending":
            return JsonResponse({"error": "Only pending requests can be reviewed."}, status=400)

        record.status = new_status
        record.manager_remarks = remarks
        record.save(update_fields=["status", "manager_remarks", "updated_at"])

        return JsonResponse({
            "message": f"Leave request {new_status.lower()} successfully.",
            "leave": serialize_leave(record),
        })
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON request."}, status=400)


@csrf_exempt
def leave_delete(request, pk):
    if request.method not in ("POST", "DELETE"):
        return JsonResponse({"error": "Only POST or DELETE methods are allowed."}, status=405)

    if request.company_role == EMPLOYEE:
        return JsonResponse({"error": "Employees cannot delete leave requests."}, status=403)

    record = company_records(request).filter(pk=pk).first()
    if record is None:
        return JsonResponse({"error": "Leave request not found."}, status=404)

    record.delete()
    return JsonResponse({"message": "Leave request deleted successfully."})
