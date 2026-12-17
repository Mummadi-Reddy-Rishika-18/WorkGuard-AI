import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404

from .models import Employee


def employee_list(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Only GET method is allowed'}, status=405)

    employees = Employee.objects.all().order_by('id')
    if request.company_role == 'Manager':
        employees = employees.filter(manager=request.user)

    data = []

    for employee in employees:
        data.append({
            'id': employee.id,
            'employee_id': employee.employee_id,
            'full_name': employee.full_name,
            'email': employee.email,
            'phone': employee.phone,
            'department': employee.department,
            'designation': employee.designation,
            'joining_date': employee.joining_date.isoformat() if employee.joining_date else '',
            'monthly_salary': str(employee.monthly_salary) if request.company_role == 'Owner' else None,
            'status': employee.status,
        })

    return JsonResponse({'employees': data})


@csrf_exempt
def employee_create(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method is allowed'}, status=405)

    try:
        body = json.loads(request.body)

        required_fields = [
            'employee_id',
            'full_name',
            'email',
            'phone',
            'department',
            'designation',
            'joining_date',
            'monthly_salary'
        ]

        for field in required_fields:
            if not body.get(field):
                return JsonResponse(
                    {'error': f'{field} is required'},
                    status=400
                )

        employee = Employee.objects.create(
            employee_id=body['employee_id'],
            full_name=body['full_name'],
            email=body['email'],
            phone=body['phone'],
            department=body['department'],
            designation=body['designation'],
            joining_date=body['joining_date'],
            monthly_salary=body['monthly_salary'],
            status=body.get('status', 'Active')
        )

        return JsonResponse({
            'message': 'Employee created successfully',
            'id': employee.id
        }, status=201)

    except Exception as error:
        return JsonResponse({'error': str(error)}, status=400)


@csrf_exempt
def employee_update(request, employee_id):
    if request.method not in ['PUT', 'PATCH', 'POST']:
        return JsonResponse(
            {'error': 'Only PUT, PATCH or POST methods are allowed'},
            status=405
        )

    employee = get_object_or_404(Employee, id=employee_id)

    try:
        body = json.loads(request.body)

        editable_fields = [
            'employee_id',
            'full_name',
            'email',
            'phone',
            'department',
            'designation',
            'joining_date',
            'monthly_salary',
            'status'
        ]

        for field in editable_fields:
            if field in body:
                setattr(employee, field, body[field])

        employee.save()

        return JsonResponse({
            'message': 'Employee updated successfully',
            'id': employee.id
        })

    except Exception as error:
        return JsonResponse({'error': str(error)}, status=400)


@csrf_exempt
def employee_delete(request, employee_id):
    if request.method != 'DELETE':
        return JsonResponse(
            {'error': 'Only DELETE method is allowed'},
            status=405
        )

    employee = get_object_or_404(Employee, id=employee_id)
    employee.delete()

    return JsonResponse({
        'message': 'Employee deleted successfully'
    })