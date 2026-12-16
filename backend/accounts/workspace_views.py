import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Company, CompanyMembership


MODULES = {"hr", "inventory", "sales", "projects"}
BUSINESS_TYPES = {key for key, _label in Company.BUSINESS_TYPES}


def _payload(request):
    try:
        value = json.loads(request.body or b"{}")
        return value if isinstance(value, dict) else None
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


@csrf_exempt
@require_http_methods(["GET", "PUT"])
def workspace_settings(request):
    """Read workspace configuration; only company Admins may change it."""
    company = getattr(request, "company", None)
    role = getattr(request, "company_role", None)
    if company is None:
        return JsonResponse({"detail": "Company workspace not found."}, status=403)

    if request.method == "PUT" and role != CompanyMembership.ROLE_ADMIN:
        return JsonResponse({"detail": "Only the company Admin can change workspace settings."}, status=403)

    if request.method == "PUT":
        data = _payload(request)
        if data is None:
            return JsonResponse({"detail": "Send a valid JSON object."}, status=400)

        name = str(data.get("name", company.name)).strip()
        business_type = str(data.get("business_type", company.business_type)).strip()
        enabled_modules = data.get("enabled_modules", company.enabled_modules)

        if not name or len(name) > 150:
            return JsonResponse({"detail": "Workspace name must contain 1–150 characters."}, status=400)
        if business_type not in BUSINESS_TYPES:
            return JsonResponse({"detail": "Select a supported business type."}, status=400)
        if not isinstance(enabled_modules, list) or any(not isinstance(item, str) for item in enabled_modules):
            return JsonResponse({"detail": "enabled_modules must be a list of module names."}, status=400)

        selected = set(enabled_modules)
        if not selected.issubset(MODULES):
            return JsonResponse({"detail": "One or more selected modules are not supported."}, status=400)
        selected.add("hr")  # HR is the core WorkGuard module and cannot be disabled.
        if "sales" in selected:
            selected.add("inventory")  # Sales requires products and stock from Inventory.

        company.name = name
        company.business_type = business_type
        company.enabled_modules = sorted(selected)
        company.save(update_fields=["name", "business_type", "enabled_modules"])
    
    return JsonResponse({
        "company": {
            "id": company.pk,
            "name": company.name,
            "business_type": company.business_type,
            "enabled_modules": company.enabled_modules or ["hr"],
        },
        "available_modules": [
            {"key": "hr", "name": "HR & Workforce", "required": True},
            {"key": "inventory", "name": "Inventory", "required": False},
            {"key": "sales", "name": "Sales", "required": False},
            {"key": "projects", "name": "Projects", "required": False},
        ],
        "role": role,
    })
