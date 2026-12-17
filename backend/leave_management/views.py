
import json
from datetime import date

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError

from employees.models import Employee
from .models import LeaveRequest


def serialize_leave(record):
    return {
        'id': record.id,
        'employee_id': record.employee.id,
        'employee_code': record.employee.employee_id,
        'employee_name': record.employee.full_name,
        'department': record.employee.department,
        'leave_type': record.leave_type,
        'start_date': record.start_date.isoformat(),
        'end_date': record.end_date.isoformat(),
        'total_days': record.total_days,
        'reason': record.reason,
        'status': record.status,
        'manager_remarks': record.manager_remarks,
        'created_at': record.created_at.isoformat(),
    }


def parse_dates(start_date, end_date):
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except (ValueError, TypeError):
        raise ValueError(
            'Enter valid dates in YYYY-MM-DD format.'
        )

    if end < start:
        raise ValueError(
            'End date cannot be earlier than start date.'
        )

    return start, end


def check_overlap(employee, start, end, exclude_id=None):
    records = LeaveRequest.objects.filter(
        employee=employee,
        status__in=['Pending', 'Approved'],
        start_date__lte=end,
        end_date__gte=start,
    )

    if exclude_id is not None:
        records = records.exclude(pk=exclude_id)

    if records.exists():
        raise ValueError(
            'This employee already has a pending or approved '
            'leave request for overlapping dates.'
        )


def leave_list(request):
    if request.method != 'GET':
        return JsonResponse(
            {'error': 'Only GET method is allowed.'},
            status=405
        )

    records = LeaveRequest.objects.select_related(
        'employee'
    ).all()
    if request.company_role == 'Manager':
        records = records.filter(employee__manager=request.user)
    elif request.company_role == 'Employee':
        records = records.filter(employee=request.employee)

    data = [serialize_leave(record) for record in records]

    return JsonResponse({
        'leaves': data,
        'total': len(data),
        'pending': sum(
            item['status'] == 'Pending' for item in data
        ),
        'approved': sum(
            item['status'] == 'Approved' for item in data
        ),
        'rejected': sum(
            item['status'] == 'Rejected' for item in data
        ),
    })


@csrf_exempt
def leave_create(request):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Only POST method is allowed.'},
            status=405
        )

    try:
        body = json.loads(request.body)

        employee_id = body.get('employee_id')
        if getattr(request, 'company_role', None) == 'Employee':
            employee_id = request.employee.pk
        leave_type = body.get('leave_type')
        start_date = body.get('start_date')
        end_date = body.get('end_date')
        reason = body.get('reason', '').strip()

        if not all([
            employee_id,
            leave_type,
            start_date,
            end_date,
            reason
        ]):
            return JsonResponse(
                {'error': 'All fields are required.'},
                status=400
            )

        employee = Employee.objects.filter(
            pk=employee_id,
            **({'manager': request.user} if request.company_role == 'Manager' else {})
        ).first()

        if employee is None:
            return JsonResponse(
                {'error': 'Employee not found.'},
                status=404
            )

        if employee.status != 'Active':
            return JsonResponse(
                {'error': 'Only active employees can apply for leave.'},
                status=400
            )

        valid_types = dict(LeaveRequest.LEAVE_TYPE_CHOICES)

        if leave_type not in valid_types:
            return JsonResponse(
                {'error': 'Invalid leave type.'},
                status=400
            )

        start, end = parse_dates(start_date, end_date)

        check_overlap(employee, start, end)

        record = LeaveRequest(
            employee=employee,
            leave_type=leave_type,
            start_date=start,
            end_date=end,
            reason=reason,
            status='Pending'
        )

        record.full_clean()
        record.save()

        return JsonResponse({
            'message': 'Leave request created successfully.',
            'leave': serialize_leave(record)
        }, status=201)

    except (ValueError, ValidationError) as error:
        return JsonResponse(
            {'error': str(error)},
            status=400
        )

    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid JSON request.'},
            status=400
        )


@csrf_exempt
def leave_update(request, pk):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Only POST method is allowed.'},
            status=405
        )

    record = get_object_or_404(
        LeaveRequest.objects.select_related('employee'),
        pk=pk
    )

    if record.status != 'Pending':
        return JsonResponse(
            {'error': 'Only pending requests can be edited.'},
            status=400
        )

    try:
        body = json.loads(request.body)

        employee_id = body.get(
            'employee_id',
            record.employee_id
        )

        employee = Employee.objects.filter(
            pk=employee_id,
            status='Active'
        ).first()

        if employee is None:
            return JsonResponse(
                {'error': 'Active employee not found.'},
                status=404
            )

        leave_type = body.get(
            'leave_type',
            record.leave_type
        )

        if leave_type not in dict(LeaveRequest.LEAVE_TYPE_CHOICES):
            return JsonResponse(
                {'error': 'Invalid leave type.'},
                status=400
            )

        start_date = body.get(
            'start_date',
            record.start_date.isoformat()
        )

        end_date = body.get(
            'end_date',
            record.end_date.isoformat()
        )

        reason = body.get(
            'reason',
            record.reason
        ).strip()

        if not reason:
            return JsonResponse(
                {'error': 'Reason is required.'},
                status=400
            )

        start, end = parse_dates(start_date, end_date)

        check_overlap(
            employee,
            start,
            end,
            exclude_id=record.id
        )

        record.employee = employee
        record.leave_type = leave_type
        record.start_date = start
        record.end_date = end
        record.reason = reason

        record.full_clean()
        record.save()

        return JsonResponse({
            'message': 'Leave request updated successfully.',
            'leave': serialize_leave(record)
        })

    except (ValueError, ValidationError) as error:
        return JsonResponse(
            {'error': str(error)},
            status=400
        )

    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid JSON request.'},
            status=400
        )


@csrf_exempt
def leave_update_status(request, pk):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Only POST method is allowed.'},
            status=405
        )

    record = get_object_or_404(
        LeaveRequest.objects.select_related('employee'),
        pk=pk,
        **({'employee__manager': request.user} if request.company_role == 'Manager' else {})
    )

    try:
        body = json.loads(request.body)

        new_status = body.get('status')
        remarks = body.get('manager_remarks', '')

        if new_status not in ['Approved', 'Rejected']:
            return JsonResponse(
                {'error': 'Choose Approved or Rejected.'},
                status=400
            )

        if record.status != 'Pending':
            return JsonResponse(
                {'error': 'Only pending requests can be reviewed.'},
                status=400
            )

        record.status = new_status
        record.manager_remarks = remarks
        record.save()

        return JsonResponse({
            'message': f'Leave request {new_status.lower()} successfully.',
            'leave': serialize_leave(record)
        })

    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid JSON request.'},
            status=400
        )


@csrf_exempt
def leave_delete(request, pk):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Only POST method is allowed.'},
            status=405
        )

    record = get_object_or_404(
        LeaveRequest,
        pk=pk
    )

    record.delete()

    return JsonResponse({
        'message': 'Leave request deleted successfully.'
    })
