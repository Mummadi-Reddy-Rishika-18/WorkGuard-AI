from django.http import JsonResponse


def current_user(request):
    employee = getattr(request, "employee", None)
    return JsonResponse({
        "user": {
            "id": request.user.pk,
            "name": request.user.get_full_name() or request.user.email or request.user.username,
            "email": request.user.email,
        },
        "company": {"id": request.company.pk, "name": request.company.name},
        "role": request.company_role,
        "employee": ({
            "id": employee.pk,
            "employee_id": employee.employee_id,
            "full_name": employee.full_name,
            "email": employee.email,
            "phone": employee.phone,
            "department": employee.department,
            "designation": employee.designation,
            "joining_date": employee.joining_date.isoformat() if employee.joining_date else "",
            "monthly_salary": str(employee.monthly_salary),
            "status": employee.status,
        } if employee else None),
    })
