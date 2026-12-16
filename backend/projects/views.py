import json
from decimal import Decimal, InvalidOperation
from datetime import date
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from accounts.models import CompanyMembership
from .models import Project


def _context(request):
    company = getattr(request, "company", None)
    if company is None:
        return None, JsonResponse({"detail": "Company workspace not found."}, status=403)
    if "projects" not in (company.enabled_modules or []):
        return None, JsonResponse({"detail": "Projects is not enabled for this workspace. Ask your Admin to enable it in Workspace Settings."}, status=403)
    if getattr(request, "company_role", None) not in (CompanyMembership.ROLE_ADMIN, CompanyMembership.ROLE_HR):
        return None, JsonResponse({"detail": "Only Admin and HR Manager accounts can access project management."}, status=403)
    return company, None


def _payload(request):
    try:
        value = json.loads(request.body or b"{}")
        return value if isinstance(value, dict) else None
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _serialize(item):
    return {"id": item.pk, "name": item.name, "description": item.description, "status": item.status,
            "start_date": item.start_date.isoformat() if item.start_date else None,
            "due_date": item.due_date.isoformat() if item.due_date else None, "budget": str(item.budget),
            "owner_id": item.owner_id, "owner_name": item.owner.get_full_name() or item.owner.email if item.owner else None,
            "created_at": item.created_at.isoformat(), "updated_at": item.updated_at.isoformat()}


def _values(data):
    name = str(data.get("name", "")).strip()
    description = str(data.get("description", "")).strip()
    status = str(data.get("status", Project.STATUS_PLANNING)).strip()
    if not name or len(name) > 160:
        raise ValueError("Project name is required and must be under 160 characters.")
    if status not in dict(Project.STATUS_CHOICES):
        raise ValueError("Choose a valid project status.")
    try:
        budget = Decimal(str(data.get("budget", "0")))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Enter a valid project budget.")
    if budget < 0 or not budget.is_finite():
        raise ValueError("Project budget cannot be negative.")
    dates = {}
    for key in ("start_date", "due_date"):
        raw = data.get(key) or None
        try:
            dates[key] = date.fromisoformat(str(raw)) if raw else None
        except ValueError:
            raise ValueError(f"Enter a valid {key.replace('_', ' ')}.")
    if dates["start_date"] and dates["due_date"] and dates["due_date"] < dates["start_date"]:
        raise ValueError("Due date cannot be earlier than the start date.")
    return {"name": name, "description": description, "status": status, "budget": budget, **dates}


@csrf_exempt
@require_http_methods(["GET", "POST"])
def project_list(request):
    company, error = _context(request)
    if error:
        return error
    if request.method == "GET":
        records = Project.objects.filter(company=company).select_related("owner")
        return JsonResponse({"projects": [_serialize(item) for item in records], "total": records.count()})
    data = _payload(request)
    if data is None:
        return JsonResponse({"detail": "Send a valid JSON object."}, status=400)
    try:
        item = Project.objects.create(company=company, owner=request.user, **_values(data))
    except ValueError as exc:
        return JsonResponse({"detail": str(exc)}, status=400)
    return JsonResponse({"message": "Project created successfully.", "project": _serialize(item)}, status=201)


@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def project_detail(request, project_id):
    company, error = _context(request)
    if error:
        return error
    item = Project.objects.filter(company=company, pk=project_id).select_related("owner").first()
    if item is None:
        return JsonResponse({"detail": "Project not found."}, status=404)
    if request.method == "DELETE":
        item.delete()
        return JsonResponse({"message": "Project deleted successfully."})
    data = _payload(request)
    if data is None:
        return JsonResponse({"detail": "Send a valid JSON object."}, status=400)
    try:
        values = _values(data)
    except ValueError as exc:
        return JsonResponse({"detail": str(exc)}, status=400)
    for key, value in values.items():
        setattr(item, key, value)
    item.save()
    return JsonResponse({"message": "Project updated successfully.", "project": _serialize(item)})
