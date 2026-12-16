import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import CompanyMembership

AVAILABLE_MODULES = {
    "workforce": "Workforce Management",
    "inventory": "Inventory",
    "sales": "Sales & Billing",
}

@csrf_exempt
def business_settings(request):
    company = request.company
    if request.method == "GET":
        return JsonResponse({"company": {"id": company.id, "name": company.name, "business_type": company.business_type, "enabled_modules": company.enabled_modules or ["workforce"]}, "business_types": [{"value": value, "label": label} for value, label in company.BUSINESS_TYPES], "available_modules": [{"key": key, "label": label} for key, label in AVAILABLE_MODULES.items()]})
    if request.method != "PATCH":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    if request.company_role != CompanyMembership.ROLE_ADMIN:
        return JsonResponse({"detail": "Only the business owner or Admin can change business settings."}, status=403)
    try:
        data = json.loads(request.body or "{}")
        if "name" in data:
            name = str(data["name"]).strip()
            if not name or len(name) > 150: raise ValueError
            company.name = name
        if "business_type" in data:
            if data["business_type"] not in dict(Company.BUSINESS_TYPES): raise ValueError
            company.business_type = data["business_type"]
        if "enabled_modules" in data:
            modules = data["enabled_modules"]
            if not isinstance(modules, list) or any(module not in AVAILABLE_MODULES for module in modules): raise ValueError
            selected = set(modules) | {"workforce"}
            # Sales invoices deduct inventory, so Sales always requires Inventory.
            if "sales" in selected:
                selected.add("inventory")
            company.enabled_modules = sorted(selected)
        company.save(update_fields=["name", "business_type", "enabled_modules"])
        return JsonResponse({"message": "Business settings saved.", "company": {"id": company.id, "name": company.name, "business_type": company.business_type, "enabled_modules": company.enabled_modules}})
    except (ValueError, TypeError, KeyError):
        return JsonResponse({"detail": "Invalid business settings."}, status=400)
