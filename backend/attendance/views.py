
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from employees.models import Employee
from .models import Attendance
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
import json
from datetime import date


def attendance_list(request):
    records = Attendance.objects.select_related(
        'employee'
    ).filter(employee__company=request.company).all().order_by('-date', '-id')
    if request.company_role == 'Manager':
        records = records.filter(employee__manager=request.user)
    elif request.company_role == 'Employee':
        records = records.filter(employee=request.employee)

    data = []

    for record in records:
        data.append({
            'id': record.id,
            'employee_id': record.employee.employee_id,
            'employee_name': record.employee.full_name,
            'date': record.date.isoformat(),
            'check_in': record.check_in.strftime('%H:%M') if record.check_in else '',
            'check_out': record.check_out.strftime('%H:%M') if record.check_out else '',
            'status': record.status,
            'remarks': record.remarks,
        })

    return JsonResponse({'attendance': data})


@csrf_exempt
def attendance_create(request):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Only POST method is allowed'},
            status=405
        )

    try:
        body = json.loads(request.body)

        employee_id = body.get('employee_id')
        attendance_date = body.get('date')
        status = body.get('status', 'Present')

        if not employee_id or not attendance_date:
            return JsonResponse(
                {'error': 'Employee and date are required'},
                status=400
            )

        try:
            attendance_date = date.fromisoformat(str(attendance_date))
        except (TypeError, ValueError):
            return JsonResponse({'error': 'Enter a valid date in YYYY-MM-DD format.'}, status=400)

        if status not in dict(Attendance.STATUS_CHOICES):
            return JsonResponse({'error': 'Select a valid attendance status.'}, status=400)

        try:
            employee = Employee.objects.get(
                company=request.company,
                employee_id=employee_id,
                status='Active',
                **({'manager': request.user} if request.company_role == 'Manager' else {})
            )
        except Employee.DoesNotExist:
            return JsonResponse(
                {'error': 'Active employee not found'},
                status=404
            )

        existing_record = Attendance.objects.filter(
            employee=employee,
            date=attendance_date
        ).first()

        if existing_record:
            return JsonResponse({
                'error': (
                    f'Attendance already marked for '
                    f'{employee.full_name} on {attendance_date}. '
                    'Please use the existing record.'
                )
            }, status=409)

        record = Attendance.objects.create(
            employee=employee,
            date=attendance_date,
            check_in=body.get('check_in') or None,
            check_out=body.get('check_out') or None,
            status=status,
            remarks=body.get('remarks', '')
        )

        return JsonResponse({
            'message': 'Attendance recorded successfully',
            'id': record.id
        }, status=201)

    except IntegrityError:
        return JsonResponse({
            'error': 'Attendance already exists for this employee and date.'
        }, status=409)

    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid JSON data'},
            status=400
        )

    except Exception as error:
        return JsonResponse(
            {'error': str(error)},
            status=400
        )


@csrf_exempt
def attendance_update(request, pk):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Only POST method is allowed'},
            status=405
        )

    try:
        body = json.loads(request.body)

        record = get_object_or_404(
            Attendance.objects.select_related('employee').filter(
                employee__company=request.company
            ),
            pk=pk,
            **({'employee__manager': request.user} if request.company_role == 'Manager' else {})
        )

        employee_id = body.get('employee_id')
        attendance_date = body.get('date', record.date.isoformat())

        if not attendance_date:
            return JsonResponse(
                {'error': 'Attendance date is required'},
                status=400
            )

        try:
            attendance_date = date.fromisoformat(str(attendance_date))
        except (TypeError, ValueError):
            return JsonResponse({'error': 'Enter a valid date in YYYY-MM-DD format.'}, status=400)

        status = body.get('status', record.status)
        if status not in dict(Attendance.STATUS_CHOICES):
            return JsonResponse({'error': 'Select a valid attendance status.'}, status=400)

        if employee_id:
            try:
                employee = Employee.objects.get(
                    company=request.company,
                    employee_id=employee_id,
                    status='Active',
                    **({'manager': request.user} if request.company_role == 'Manager' else {})
                )
            except Employee.DoesNotExist:
                return JsonResponse(
                    {'error': 'Active employee not found'},
                    status=404
                )
        else:
            employee = record.employee

        # Prevent conflicts with another attendance record
        duplicate = Attendance.objects.filter(
            employee=employee,
            date=attendance_date
        ).exclude(pk=record.pk).exists()

        if duplicate:
            return JsonResponse({
                'error': (
                    f'Attendance already exists for '
                    f'{employee.full_name} on {attendance_date}.'
                )
            }, status=409)

        record.employee = employee
        record.date = attendance_date
        record.check_in = body.get('check_in') or None
        record.check_out = body.get('check_out') or None
        record.status = status
        record.remarks = body.get('remarks', record.remarks)

        record.save()

        return JsonResponse({
            'message': 'Attendance updated successfully',
            'id': record.id
        })

    except Attendance.DoesNotExist:
        return JsonResponse(
            {'error': 'Attendance record not found'},
            status=404
        )

    except IntegrityError:
        return JsonResponse({
            'error': 'Attendance already exists for this employee and date.'
        }, status=409)

    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid JSON data'},
            status=400
        )

    except Exception as error:
        return JsonResponse(
            {'error': str(error)},
            status=400
        )
@csrf_exempt
def attendance_delete(request, pk):
    if request.method != 'POST':
        return JsonResponse({
            'error': 'Only POST method is allowed'
        }, status=405)

    record = get_object_or_404(
        Attendance.objects.select_related('employee').filter(
            employee__company=request.company
        ),
        pk=pk,
        **({'employee__manager': request.user} if request.company_role == 'Manager' else {})
    )
    record.delete()

    return JsonResponse({
        'message': 'Attendance record deleted successfully'
    })