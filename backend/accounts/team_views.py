import json
import secrets
import string
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from employees.models import Employee
from .models import AccountProfile, CompanyMembership
from .permissions import MODULE_PERMISSION_LABELS, audit_event

User = get_user_model()

def _company_role(request):
    membership = CompanyMembership.objects.select_related("company").filter(user=request.user, is_active=True).first()
    if membership:
        return membership.company, membership.role
    return getattr(request, "company", None), getattr(request, "company_role", None)

@csrf_exempt
@require_http_methods(["GET", "POST"])
def team_members(request):
    company, role = _company_role(request)
    if company is None:
        return JsonResponse({"detail": "An active company workspace is required."}, status=403)
    if request.method == "GET":
        if role != CompanyMembership.ROLE_OWNER:
            return JsonResponse({"detail": "Only the Owner can view team accounts."}, status=403)
        rows = CompanyMembership.objects.filter(company=company).select_related("user").order_by("created_at")
        return JsonResponse({"current_role": role, "members": [{
            "id": row.pk, "name": row.user.get_full_name() or row.user.email or row.user.username,
            "email": row.user.email, "role": row.role,
            "active": row.is_active and row.user.is_active, "module_permissions": row.module_permissions or [], "created_at": row.created_at.isoformat()
        } for row in rows]})
    if role != CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "Only the Owner can create Manager and Employee accounts."}, status=403)
    try:
        data = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"detail": "Send valid JSON."}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"detail": "The request must contain a JSON object."}, status=400)
    name, email = str(data.get("name", "")).strip(), str(data.get("email", "")).strip().lower()
    role_to_create, employee_code = str(data.get("role", "")).strip(), str(data.get("employee_id", "")).strip()
    if role_to_create not in (CompanyMembership.ROLE_MANAGER, CompanyMembership.ROLE_EMPLOYEE):
        return JsonResponse({"detail": "Choose Manager or Employee."}, status=400)
    if not name or not email:
        return JsonResponse({"detail": "Name and email are required."}, status=400)
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({"detail": "Enter a valid email address."}, status=400)
    if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
        return JsonResponse({"detail": "An account with this email already exists."}, status=400)
    if role_to_create == CompanyMembership.ROLE_EMPLOYEE:
        employee = Employee.objects.filter(company=company, employee_id=employee_code).first()
        if not employee:
            return JsonResponse({"detail": "The Employee ID was not found in this company."}, status=400)
        if (employee.email or "").strip().lower() != email:
            return JsonResponse({"detail": "The email must match the existing employee record in this company."}, status=400)
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    temporary_password = "".join(secrets.choice(alphabet) for _ in range(18))
    try:
        with transaction.atomic():
            user = User.objects.create_user(username=email, email=email, password=temporary_password)
            parts = name.split(" ", 1)
            user.first_name, user.last_name = parts[0], parts[1] if len(parts) > 1 else ""
            user.save(update_fields=["first_name", "last_name"])
            AccountProfile.objects.create(user=user, email_verified=True, must_change_password=True)
            CompanyMembership.objects.create(company=company, user=user, role=role_to_create, is_active=True, module_permissions=[])
    except IntegrityError:
        return JsonResponse({"detail": "Could not create this account because the email or membership is already in use."}, status=400)
    return JsonResponse({"message": f"{role_to_create} account created successfully.", "member": {"id": user.pk, "name": name, "email": email, "role": role_to_create}, "temporary_password": temporary_password, "password_note": "Copy this temporary password now and share it securely. It is shown only once. The user must change it at first login."}, status=201)

@csrf_exempt
@require_http_methods(["POST"])
def set_member_status(request, membership_id):
    company, role = _company_role(request)
    if company is None or role != CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "Only the Owner can enable or disable team accounts."}, status=403)
    try:
        data = json.loads(request.body or b"{}")
        active = data.get("active")
        if not isinstance(active, bool):
            raise ValueError
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError, AttributeError):
        return JsonResponse({"detail": "Provide active as true or false."}, status=400)
    member = CompanyMembership.objects.select_related("user").filter(pk=membership_id, company=company).first()
    if member is None:
        return JsonResponse({"detail": "Team member not found."}, status=404)
    if member.user_id == request.user.pk or member.user_id == company.owner_id or member.role == CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "The Owner account cannot be disabled from team management."}, status=400)
    member.is_active = active
    member.save(update_fields=["is_active"])
    member.user.is_active = active
    member.user.save(update_fields=["is_active"])
    if not active:
        Token.objects.filter(user=member.user).delete()
    return JsonResponse({"message": "Account enabled successfully." if active else "Account disabled successfully.", "active": active})

@csrf_exempt
@require_http_methods(["POST"])
def set_member_password(request, membership_id):
    company, role = _company_role(request)
    if company is None or role != CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "Only the Owner can set team account passwords."}, status=403)
    try:
        data = json.loads(request.body or b"{}")
        password = str(data.get("password", ""))
    except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
        return JsonResponse({"detail": "Send a valid JSON password."}, status=400)
    if not password:
        return JsonResponse({"detail": "Enter a password."}, status=400)
    member = CompanyMembership.objects.select_related("user").filter(
        pk=membership_id, company=company
    ).first()
    if member is None:
        return JsonResponse({"detail": "Team member not found."}, status=404)
    if member.role == CompanyMembership.ROLE_OWNER or member.user_id == company.owner_id:
        return JsonResponse({"detail": "The Owner password cannot be changed here."}, status=400)
    from django.contrib.auth.password_validation import validate_password
    try:
        validate_password(password, user=member.user)
    except ValidationError as exc:
        return JsonResponse({"detail": " ".join(exc.messages)}, status=400)
    member.user.set_password(password)
    member.user.save(update_fields=["password"])
    profile, _ = AccountProfile.objects.get_or_create(user=member.user)
    profile.must_change_password = True
    profile.save(update_fields=["must_change_password"])
    Token.objects.filter(user=member.user).delete()
    audit_event(request, "TEAM_PASSWORD_RESET", "CompanyMembership", member.pk, {
        "member_email": member.user.email,
        "changed_by_owner": True,
    })
    return JsonResponse({
        "message": "Password set successfully. The team member must change it after their next login."
    })


@csrf_exempt
@require_http_methods(["GET", "POST"])
def manager_assignments(request):
    company, role = _company_role(request)
    if company is None or role != CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "Only the Owner can manage employee assignments."}, status=403)

    if request.method == "GET":
        employees = Employee.objects.filter(company=company).select_related("manager").order_by("full_name")
        managers = CompanyMembership.objects.filter(
            company=company,
            role=CompanyMembership.ROLE_MANAGER,
            is_active=True,
            user__is_active=True,
        ).select_related("user").order_by("created_at")
        return JsonResponse({
            "managers": [{
                "id": item.user_id,
                "name": item.user.get_full_name() or item.user.email,
                "email": item.user.email,
            } for item in managers],
            "employees": [{
                "id": item.pk,
                "employee_id": item.employee_id,
                "name": item.full_name,
                "manager_id": item.manager_id,
            } for item in employees],
        })

    try:
        data = json.loads(request.body or b"{}")
        employee_id = int(data.get("employee_id"))
        manager_id = data.get("manager_id")
        if manager_id in ("", None):
            manager = None
        else:
            manager_membership = CompanyMembership.objects.select_related("user").filter(
                company=company,
                user_id=int(manager_id),
                role=CompanyMembership.ROLE_MANAGER,
                is_active=True,
                user__is_active=True,
            ).first()
            if manager_membership is None:
                return JsonResponse({"detail": "Select an active Manager from this company."}, status=400)
            manager = manager_membership.user

        employee = Employee.objects.filter(company=company, pk=employee_id).first()
        if employee is None:
            return JsonResponse({"detail": "Employee not found in this company."}, status=404)

        employee.manager = manager
        employee.save(update_fields=["manager"])
        return JsonResponse({
            "message": "Employee assignment updated successfully.",
            "employee_id": employee.pk,
            "manager_id": manager.pk if manager else None,
        })
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError):
        return JsonResponse({"detail": "Provide a valid employee_id and manager_id."}, status=400)


@csrf_exempt
@require_http_methods(["PATCH"])
def set_member_module_permissions(request, membership_id):
    company, role = _company_role(request)
    if company is None or role != CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "Only the Owner can manage module permissions."}, status=403)
    try:
        data = json.loads(request.body or b"{}")
        permissions = data.get("permissions")
        if not isinstance(permissions, list) or any(not isinstance(item, str) for item in permissions):
            raise ValueError
        if len(set(permissions)) != len(permissions) or any(item not in MODULE_PERMISSION_LABELS for item in permissions):
            return JsonResponse({"detail": "One or more module permissions are invalid."}, status=400)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError, AttributeError):
        return JsonResponse({"detail": "Provide permissions as a list of valid permission keys."}, status=400)
    member = CompanyMembership.objects.select_related("user").filter(pk=membership_id, company=company).first()
    if member is None:
        return JsonResponse({"detail": "Team member not found."}, status=404)
    if member.role == CompanyMembership.ROLE_OWNER or member.user_id == company.owner_id:
        return JsonResponse({"detail": "Owner permissions cannot be changed."}, status=400)
    enabled = set(company.enabled_modules or ["workforce"])
    for permission in permissions:
        module = permission.split(".", 1)[0]
        if module not in enabled:
            return JsonResponse({"detail": f"Enable the {module} module in Business Settings before assigning its permissions."}, status=400)
    previous = member.module_permissions or []
    granted = set(permissions)
    # Operational permissions imply the minimum read capability needed by the UI.
    if granted.intersection({"inventory.manage_products", "inventory.stock_update", "inventory.manage_suppliers"}):
        granted.add("inventory.view")
    if granted.intersection({"sales.create_invoice", "sales.view_analytics", "sales.refund", "sales.override_price"}):
        granted.update({"sales.view", "inventory.view"})
    if "sales.override_price" in granted:
        granted.add("sales.create_invoice")
    if "sales.refund" in granted:
        granted.add("sales.view")
    member.module_permissions = sorted(granted)
    member.save(update_fields=["module_permissions"])
    audit_event(request, "MODULE_PERMISSIONS_UPDATED", "CompanyMembership", member.pk, {
        "member_email": member.user.email,
        "role": member.role,
        "previous_permissions": previous,
        "new_permissions": member.module_permissions,
    })
    return JsonResponse({"message": "Module permissions updated successfully.", "member_id": member.pk, "permissions": member.module_permissions})


@csrf_exempt
@require_http_methods(["GET"])
def audit_logs(request):
    company, role = _company_role(request)
    if company is None or role != CompanyMembership.ROLE_OWNER:
        return JsonResponse({"detail": "Only the Owner can view audit logs."}, status=403)
    from .models import AuditLog
    rows = AuditLog.objects.filter(company=company).select_related("actor")
    action = request.GET.get("action", "").strip()
    entity_type = request.GET.get("entity_type", "").strip()
    date_from = request.GET.get("from", "").strip()
    date_to = request.GET.get("to", "").strip()
    if action:
        rows = rows.filter(action__icontains=action[:80])
    if entity_type:
        rows = rows.filter(entity_type__iexact=entity_type[:80])
    if date_from:
        from django.utils.dateparse import parse_date
        parsed_from = parse_date(date_from)
        if parsed_from is None:
            return JsonResponse({"detail": "Use YYYY-MM-DD for the from date."}, status=400)
        rows = rows.filter(created_at__date__gte=parsed_from)
    if date_to:
        from django.utils.dateparse import parse_date
        parsed_to = parse_date(date_to)
        if parsed_to is None:
            return JsonResponse({"detail": "Use YYYY-MM-DD for the to date."}, status=400)
        rows = rows.filter(created_at__date__lte=parsed_to)
    try:
        limit = min(max(int(request.GET.get("limit", 200)), 1), 500)
    except (TypeError, ValueError):
        return JsonResponse({"detail": "Limit must be a number between 1 and 500."}, status=400)
    rows = rows[:limit]
    return JsonResponse({"logs": [{
        "id": row.pk,
        "action": row.action,
        "entity_type": row.entity_type,
        "entity_id": row.entity_id,
        "details": row.details,
        "actor": (row.actor.get_full_name() or row.actor.email) if row.actor else "Deleted user",
        "created_at": row.created_at.isoformat(),
        "ip_address": row.ip_address,
    } for row in rows]})
