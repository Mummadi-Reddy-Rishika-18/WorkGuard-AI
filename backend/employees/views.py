import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404

from accounts.models import CompanyMembership
from .models import Employee


def employee_queryset(request):
    # TenantManager scopes this queryset to the current company and,
    # for managers, only employees assigned to that manager.
    return Employee.objects.filter(company=request.company).order_by("id")


def employee_list(request):
    if request.method != "GET":
        return JsonResponse({"error": "Only GET method is allowed"}, status=405)

    data = []
    for employee in employee_queryset(request):
        data.append({
            "id": employee.id,
            "employee_id": employee.employee_id,
            "full_name": employee.full_name,
            "email": employee.email,
            "phone": employee.phone,
            "department": employee.department,
            "designation": employee.designation,
            "joining_date": employee.joining_date.isoformat() if employee.joining_date else "",
            "monthly_salary": str(employee.monthly_salary) if request.company_role == "Owner" else None,
            "status": employee.status,
        })
    return JsonResponse({"employees": data})


def resolve_manager(request, manager_id=None):
    if request.company_role == "Manager":
        return request.user
    if not manager_id:
        return None
    membership = CompanyMembership.objects.filter(
        company=request.company,
        user_id=manager_id,
        role=CompanyMembership.ROLE_MANAGER,
        is_active=True,
    ).first()
    if membership is None:
        raise ValueError("Selected manager does not belong to this company.")
    return membership.user


@csrf_exempt
def employee_create(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed"}, status=405)
    try:
        body = json.loads(request.body or "{}")
        if not isinstance(body, dict):
            return JsonResponse({"error": "Invalid JSON data"}, status=400)

        required = [
            "employee_id", "full_name", "email", "phone",
            "department", "designation", "joining_date",
        ]
        if request.company_role == "Owner":
            required.append("monthly_salary")
        missing = [field for field in required if not body.get(field)]
        if missing:
            return JsonResponse({"error": f"{missing[0]} is required"}, status=400)

        manager = resolve_manager(request, body.get("manager_id"))
        employee = Employee.objects.create(
            company=request.company,
            manager=manager,
            employee_id=str(body["employee_id"]).strip(),
            full_name=str(body["full_name"]).strip(),
            email=str(body["email"]).strip(),
            phone=str(body["phone"]).strip(),
            department=str(body["department"]).strip(),
            designation=str(body["designation"]).strip(),
            joining_date=body["joining_date"],
            # Managers may create assigned employee records, but salary is
            # reserved for the Owner and starts at zero until the Owner sets it.
            monthly_salary=body["monthly_salary"] if request.company_role == "Owner" else "0.00",
            status=body.get("status", "Active"),
        )
        return JsonResponse({"message": "Employee created successfully", "id": employee.id}, status=201)
    except (ValueError, TypeError, KeyError) as error:
        return JsonResponse({"error": str(error)}, status=400)
    except Exception as error:
        return JsonResponse({"error": str(error)}, status=400)


@csrf_exempt
def employee_update(request, employee_id):
    if request.method not in ("PUT", "PATCH", "POST"):
        return JsonResponse({"error": "Only PUT, PATCH or POST methods are allowed"}, status=405)

    employee = get_object_or_404(employee_queryset(request), pk=employee_id)
    try:
        body = json.loads(request.body or "{}")
        if not isinstance(body, dict):
            return JsonResponse({"error": "Invalid JSON data"}, status=400)

        if request.company_role != "Owner" and "monthly_salary" in body:
            return JsonResponse(
                {"error": "Only the Owner can change employee salary."},
                status=403,
            )

        editable = (
            "employee_id", "full_name", "email", "phone", "department",
            "designation", "joining_date", "status",
        )
        if request.company_role == "Owner":
            editable = editable + ("monthly_salary",)

        for field in editable:
            if field in body:
                setattr(employee, field, body[field])

        if request.company_role == "Owner" and "manager_id" in body:
            employee.manager = resolve_manager(request, body.get("manager_id"))
        elif request.company_role == "Manager":
            employee.manager = request.user

        employee.full_clean()
        employee.save()
        return JsonResponse({"message": "Employee updated successfully", "id": employee.id})
    except (ValueError, TypeError) as error:
        return JsonResponse({"error": str(error)}, status=400)
    except Exception as error:
        return JsonResponse({"error": str(error)}, status=400)


@csrf_exempt
def employee_delete(request, employee_id):
    if request.method != "DELETE":
        return JsonResponse({"error": "Only DELETE method is allowed"}, status=405)

    if request.company_role != "Owner":
        return JsonResponse(
            {"error": "Only the Owner can delete employee records."},
            status=403,
        )

    employee = get_object_or_404(employee_queryset(request), pk=employee_id)
    employee.delete()
    return JsonResponse({"message": "Employee deleted successfully"})
