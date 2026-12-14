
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


User = get_user_model()


def _membership(request):
    """Return the authenticated user's active company membership."""

    user = request.user

    # Support DRF token authentication from the frontend.
    if not user.is_authenticated:
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "token":
            return None

        try:
            token = Token.objects.select_related("user").get(
                key=parts[1]
            )
            user = token.user

        except Token.DoesNotExist:
            return None

    return (
        CompanyMembership.objects
        .select_related("company", "user")
        .filter(user=user, is_active=True)
        .first()
    )


@csrf_exempt
@require_http_methods(["GET", "POST"])
def team_members(request):
    """
    List or create accounts inside the authenticated user's company.

    Admin:
        Can view team accounts.
        Can create Employee and HR Manager accounts.

    HR Manager:
        Can view team accounts.
        Can create Employee accounts only.

    Employee:
        Cannot view or create team accounts.
    """

    membership = _membership(request)

    if membership is not None:
        company = membership.company
        current_role = membership.role
    elif getattr(request, "company_role", None) == CompanyMembership.ROLE_ADMIN:
        company = request.company
        current_role = CompanyMembership.ROLE_ADMIN
    else:
        return JsonResponse(
            {"detail": "An active company membership is required."},
            status=403
        )

    # -------------------------
    # GET: List company accounts
    # -------------------------
    if request.method == "GET":

        if current_role not in (
            CompanyMembership.ROLE_ADMIN,
            CompanyMembership.ROLE_HR
        ):
            return JsonResponse(
                {
                    "detail": (
                        "Only Admin and HR Manager can view team accounts."
                    )
                },
                status=403
            )

        rows = (
            CompanyMembership.objects
            .filter(company=company)
            .select_related("user")
            .order_by("created_at")
        )

        members = []

        for row in rows:
            members.append({
                "id": row.pk,
                "name": (
                    row.user.get_full_name()
                    or row.user.email
                    or row.user.username
                ),
                "email": row.user.email,
                "role": row.role,
                "active": row.is_active,
                "created_at": row.created_at.isoformat(),
            })

        return JsonResponse({
            "current_role": current_role,
            "members": members,
        })

    # -------------------------
    # POST: Create a team account
    # -------------------------
    if current_role not in (
        CompanyMembership.ROLE_ADMIN,
        CompanyMembership.ROLE_HR
    ):
        return JsonResponse(
            {
                "detail": (
                    "You do not have permission to create team accounts."
                )
            },
            status=403
        )

    try:
        payload = json.loads(request.body or b"{}")

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"detail": "Send valid JSON."},
            status=400
        )

    if not isinstance(payload, dict):
        return JsonResponse(
            {"detail": "The request must contain a JSON object."},
            status=400
        )

    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    role = str(payload.get("role", "")).strip()
    employee_code = str(payload.get("employee_id", "")).strip()

    # HR Managers can create Employees only.
    allowed_roles = {
        CompanyMembership.ROLE_EMPLOYEE
    }

    # Only Admins can create HR Managers.
    if current_role == CompanyMembership.ROLE_ADMIN:
        allowed_roles.add(CompanyMembership.ROLE_HR)

    if role not in allowed_roles:
        return JsonResponse(
            {
                "detail": (
                    "Admins can create HR Manager or Employee accounts. "
                    "HR Managers can create Employee accounts only."
                )
            },
            status=403
        )

    if not name or not email:
        return JsonResponse(
            {"detail": "Name and email are required."},
            status=400
        )

    try:
        validate_email(email)

    except ValidationError:
        return JsonResponse(
            {"detail": "Enter a valid email address."},
            status=400
        )

    # Prevent duplicate accounts.
    if (
        User.objects.filter(email__iexact=email).exists()
        or User.objects.filter(username__iexact=email).exists()
    ):
        return JsonResponse(
            {"detail": "An account with this email already exists."},
            status=400
        )

    # Employee accounts must be linked to an existing employee.
    if role == CompanyMembership.ROLE_EMPLOYEE:

        if not employee_code:
            return JsonResponse(
                {
                    "detail": (
                        "Enter the existing Employee ID "
                        "to link this login account."
                    )
                },
                status=400
            )

        employee = Employee.objects.filter(
            company=company,
            employee_id=employee_code
        ).first()

        if employee is None:
            return JsonResponse(
                {
                    "detail": (
                        "The Employee ID was not found "
                        "in this company."
                    )
                },
                status=400
            )

        if (employee.email or "").strip().lower() != email:
            return JsonResponse(
                {
                    "detail": (
                        "The email must match the existing employee "
                        "record in this company."
                    )
                },
                status=400
            )

    # Generate a temporary password.
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    temporary_password = "".join(
        secrets.choice(alphabet) for _ in range(16)
    )

    try:
        with transaction.atomic():

            user = User.objects.create_user(
                username=email,
                email=email,
                password=temporary_password
            )

            name_parts = name.split(" ", 1)

            user.first_name = name_parts[0]
            user.last_name = (
                name_parts[1] if len(name_parts) > 1 else ""
            )

            user.save(
                update_fields=["first_name", "last_name"]
            )

            AccountProfile.objects.create(
                user=user,
                email_verified=True
            )

            CompanyMembership.objects.create(
                company=company,
                user=user,
                role=role,
                is_active=True
            )

    except IntegrityError:
        return JsonResponse(
            {
                "detail": (
                    "Could not create this account because "
                    "the email or membership is already in use."
                )
            },
            status=400
        )

    return JsonResponse(
        {
            "message": f"{role} account created successfully.",
            "member": {
                "id": user.pk,
                "name": name,
                "email": email,
                "role": role,
            },
            "temporary_password": temporary_password,
            "password_note": (
                "Copy this temporary password now and share it securely. "
                "It is shown only once."
            ),
        },
        status=201
    )
