import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def current_user(request):
    employee = getattr(request, "employee", None)
    if request.method == "PATCH":
        if request.company_role != "Employee" or employee is None:
            return JsonResponse({"detail": "Only employees can update their own permitted profile fields."}, status=403)
        try:
            data = json.loads(request.body or "{}")
            if not isinstance(data, dict) or set(data) - {"phone"}:
                return JsonResponse({"detail": "Only the phone field can be updated here."}, status=400)
            phone = str(data.get("phone", employee.phone) or "").strip()
            if len(phone) > 20:
                return JsonResponse({"detail": "Phone number must not exceed 20 characters."}, status=400)
            employee.phone = phone
            employee.save(update_fields=["phone"])
        except (ValueError, TypeError, json.JSONDecodeError):
            return JsonResponse({"detail": "Send valid JSON."}, status=400)
    profile = getattr(request.user, "account_profile", None)
    return JsonResponse({
        "user": {"id": request.user.pk, "name": request.user.get_full_name() or request.user.email or request.user.username, "email": request.user.email},
        "company": {"id": request.company.pk, "name": request.company.name},
        "enabled_modules": request.company.enabled_modules or ["workforce"],
        "role": request.company_role,
        "module_permissions": (request.company_membership.module_permissions or []) if request.company_membership else [],
        "must_change_password": bool(profile and profile.must_change_password),
        "employee": ({"id": employee.pk, "employee_id": employee.employee_id, "full_name": employee.full_name, "email": employee.email, "phone": employee.phone, "department": employee.department, "designation": employee.designation, "joining_date": employee.joining_date.isoformat() if employee.joining_date else "", "monthly_salary": str(employee.monthly_salary), "status": employee.status} if employee else None),
    })
