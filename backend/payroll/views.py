
import json
from decimal import Decimal, InvalidOperation

from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.db import IntegrityError
from django.db.models import Q

from employees.models import Employee
from .models import Payroll

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def error_response(message, status=400):
    return JsonResponse({'error': message}, status=status)


def owner_only(request):
    return getattr(request, 'company_role', None) == 'Owner'


def owner_required_response(request):
    if not owner_only(request):
        return error_response(
            'Only the business Owner can manage company payroll.',
            403
        )
    return None


def get_company_employee(request, employee_identifier):
    """
    Find an employee using either:
    1. Employee code (WG003)
    2. Database primary key (7)

    The employee must belong to the current company.
    """
    if employee_identifier is None:
        return None

    identifier = str(employee_identifier).strip()

    if not identifier:
        return None

    employee_filter = Q(employee_id=identifier)

    if identifier.isdigit():
        employee_filter |= Q(pk=int(identifier))

    return Employee.objects.filter(
        company=request.company
    ).filter(employee_filter).first()


def parse_salary(value, field_name):
    try:
        amount = Decimal(str(value))

        if not amount.is_finite() or amount < 0:
            raise ValueError(
                f'{field_name} must be a non-negative number'
            )

        return amount

    except (InvalidOperation, TypeError):
        raise ValueError(f'Invalid {field_name}')


def validate_month_year(month, year):
    month = int(month)
    year = int(year)

    if month < 1 or month > 12:
        raise ValueError('Month must be between 1 and 12')

    if year < 2000 or year > 2100:
        raise ValueError(
            'Enter a valid year between 2000 and 2100'
        )

    return month, year


def payroll_list(request):
    denied = owner_required_response(request)

    if denied:
        return denied

    if request.method != 'GET':
        return error_response('Only GET allowed', 405)

    records = Payroll.objects.select_related('employee').filter(
        employee__company=request.company
    ).order_by('-year', '-month', '-id')

    data = []

    for record in records:
        data.append({
            'id': record.id,
            'employee_id': record.employee.employee_id,
            'employee_name': record.employee.full_name,
            'department': record.employee.department,
            'month': record.month,
            'year': record.year,
            'basic_salary': str(record.basic_salary),
            'allowances': str(record.allowances),
            'deductions': str(record.deductions),
            'net_salary': str(record.net_salary),
            'status': record.status,
        })

    return JsonResponse({'payroll': data})


def my_payroll_list(request):
    """Return payslips belonging only to the authenticated employee."""

    if request.method != 'GET':
        return error_response('Only GET allowed', 405)

    employee = getattr(request, 'employee', None)

    if employee is None:
        return error_response('Employee account required', 403)

    records = Payroll.objects.select_related('employee').filter(
        employee_id=employee.pk
    ).order_by('-year', '-month', '-id')

    data = [{
        'id': record.id,
        'employee_id': record.employee.employee_id,
        'employee_name': record.employee.full_name,
        'department': record.employee.department,
        'month': record.month,
        'year': record.year,
        'basic_salary': str(record.basic_salary),
        'allowances': str(record.allowances),
        'deductions': str(record.deductions),
        'net_salary': str(record.net_salary),
        'status': record.status,
    } for record in records]

    return JsonResponse({'payroll': data})


@csrf_exempt
def payroll_create(request):
    denied = owner_required_response(request)

    if denied:
        return denied

    if request.method != 'POST':
        return error_response('Only POST allowed', 405)

    try:
        body = json.loads(request.body)

        employee_id = body.get('employee_id')

        if not employee_id:
            return error_response('Employee ID is required')

        # Supports both employee code and database ID.
        employee = get_company_employee(
            request,
            employee_id
        )

        if not employee:
            return error_response('Employee not found', 404)

        month, year = validate_month_year(
            body.get('month'),
            body.get('year')
        )

        basic_salary = parse_salary(
            body.get('basic_salary'),
            'Basic salary'
        )

        allowances = parse_salary(
            body.get('allowances', 0),
            'Allowances'
        )

        deductions = parse_salary(
            body.get('deductions', 0),
            'Deductions'
        )

        if deductions > basic_salary + allowances:
            return error_response(
                'Deductions cannot exceed basic salary plus allowances'
            )

        payroll = Payroll.objects.create(
            employee=employee,
            month=month,
            year=year,
            basic_salary=basic_salary,
            allowances=allowances,
            deductions=deductions,
            status='Pending'
        )

        return JsonResponse({
            'message': 'Payroll created successfully',
            'id': payroll.id,
            'net_salary': str(payroll.net_salary)
        }, status=201)

    except (KeyError, ValueError, InvalidOperation, TypeError) as error:
        return error_response(str(error))

    except IntegrityError:
        return error_response(
            'Payroll already exists for this employee and month'
        )


@csrf_exempt
def payroll_update(request, payroll_id):
    denied = owner_required_response(request)

    if denied:
        return denied

    if request.method != 'PUT':
        return error_response('Only PUT allowed', 405)

    payroll = get_object_or_404(
        Payroll.objects.filter(
            employee__company=request.company
        ),
        id=payroll_id
    )

    if payroll.status == 'Paid':
        return error_response(
            'Paid payroll records cannot be edited'
        )

    try:
        body = json.loads(request.body)

        if 'employee_id' in body:
            employee = get_company_employee(
                request,
                body['employee_id']
            )

            if not employee:
                return error_response('Employee not found', 404)

            payroll.employee = employee

        month = body.get('month', payroll.month)
        year = body.get('year', payroll.year)

        payroll.month, payroll.year = validate_month_year(
            month,
            year
        )

        for field in [
            'basic_salary',
            'allowances',
            'deductions'
        ]:
            if field in body:
                setattr(
                    payroll,
                    field,
                    parse_salary(
                        body[field],
                        field.replace('_', ' ').title()
                    )
                )

        if payroll.deductions > (
            payroll.basic_salary + payroll.allowances
        ):
            return error_response(
                'Deductions cannot exceed basic salary plus allowances'
            )

        payroll.save()

        return JsonResponse({
            'message': 'Payroll updated successfully',
            'net_salary': str(payroll.net_salary)
        })

    except (KeyError, ValueError, InvalidOperation, TypeError) as error:
        return error_response(str(error))

    except IntegrityError:
        return error_response(
            'Payroll already exists for this employee and month'
        )


@csrf_exempt
def payroll_mark_paid(request, payroll_id):
    denied = owner_required_response(request)

    if denied:
        return denied

    if request.method != 'POST':
        return error_response('Only POST allowed', 405)

    payroll = get_object_or_404(
        Payroll.objects.filter(
            employee__company=request.company
        ),
        id=payroll_id
    )

    if payroll.status == 'Paid':
        return error_response(
            'Payroll is already marked as paid'
        )

    payroll.status = 'Paid'
    payroll.save()

    return JsonResponse({
        'message': 'Payroll marked as paid successfully'
    })


@csrf_exempt
def payroll_delete(request, payroll_id):
    denied = owner_required_response(request)

    if denied:
        return denied

    if request.method != 'DELETE':
        return error_response('Only DELETE allowed', 405)

    payroll = get_object_or_404(
        Payroll.objects.filter(
            employee__company=request.company
        ),
        id=payroll_id
    )

    payroll.delete()

    return JsonResponse({
        'message': 'Payroll deleted successfully'
    })


def payroll_salary_slip(request, payroll_id):
    payroll = get_object_or_404(
        Payroll.objects.select_related('employee').filter(
            employee__company=request.company
        ),
        id=payroll_id,
        **(
            {'employee': request.employee}
            if request.company_role == 'Employee'
            else {}
        )
    )

    response = HttpResponse(
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="salary_slip_'
        f'{payroll.employee.employee_id}_'
        f'{payroll.month}_{payroll.year}.pdf"'
    )

    pdf = canvas.Canvas(response, pagesize=A4)

    width, height = A4

    pdf.setTitle('WorkGuard AI Salary Slip')

    pdf.setFont('Helvetica-Bold', 20)
    pdf.drawString(
        50,
        height - 60,
        'WORKGUARD AI'
    )

    pdf.setFont('Helvetica-Bold', 15)
    pdf.drawString(
        50,
        height - 100,
        'SALARY SLIP'
    )

    pdf.setFont('Helvetica', 11)

    y = height - 145

    details = [
        ('Employee Name', payroll.employee.full_name),
        ('Employee ID', payroll.employee.employee_id),
        ('Department', payroll.employee.department),
        ('Designation', payroll.employee.designation),
        ('Salary Month', f'{payroll.month}/{payroll.year}'),
        ('Payment Status', payroll.status),
    ]

    for label, value in details:
        pdf.drawString(
            50,
            y,
            f'{label}: {value}'
        )
        y -= 25

    y -= 15

    pdf.setFont('Helvetica-Bold', 12)
    pdf.drawString(
        50,
        y,
        'SALARY BREAKDOWN'
    )

    y -= 30

    pdf.setFont('Helvetica', 11)

    amounts = [
        ('Basic Salary', payroll.basic_salary),
        ('Allowances', payroll.allowances),
        ('Deductions', payroll.deductions),
    ]

    for label, amount in amounts:
        pdf.drawString(50, y, label)

        pdf.drawRightString(
            width - 50,
            y,
            f'INR {amount:,.2f}'
        )

        y -= 25

    y -= 10

    pdf.line(
        50,
        y,
        width - 50,
        y
    )

    y -= 30

    pdf.setFont('Helvetica-Bold', 14)

    pdf.drawString(
        50,
        y,
        'NET SALARY'
    )

    pdf.drawRightString(
        width - 50,
        y,
        f'INR {payroll.net_salary:,.2f}'
    )

    y -= 60

    pdf.setFont('Helvetica-Oblique', 9)

    pdf.drawString(
        50,
        y,
        'Generated by WorkGuard AI'
    )

    pdf.save()

    return response
