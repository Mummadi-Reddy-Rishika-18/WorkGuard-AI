import hashlib

from django.core.cache import cache
from django.http import JsonResponse
from rest_framework.authtoken.models import Token

from employees.models import Employee
from .models import Company, CompanyMembership
from .tenant import (
    set_current_company_id,
    reset_current_company_id,
    set_current_employee_id,
    reset_current_employee_id,
    set_current_manager_id,
    reset_current_manager_id,
)


class RequireApiTokenMiddleware:
    """Authenticate API calls, establish tenant context and enforce roles."""

    PUBLIC_AUTH_PATHS = {
        "/api/auth/register/",
        "/api/auth/verify-email/",
        "/api/auth/login/",
        "/api/auth/password-reset/",
        "/api/auth/password-reset-confirm/",
    }
    RATE_LIMIT_WINDOW = 60
    AUTH_RATE_LIMIT = 20
    API_RATE_LIMIT = 300

    OWNER = CompanyMembership.ROLE_OWNER
    MANAGER = CompanyMembership.ROLE_MANAGER
    EMPLOYEE = CompanyMembership.ROLE_EMPLOYEE

    def __init__(self, get_response):
        self.get_response = get_response

    def check_rate_limit(self, request, is_auth=False):
        limit = self.AUTH_RATE_LIMIT if is_auth else self.API_RATE_LIMIT
        category = "auth" if is_auth else "api"
        ip = request.META.get("REMOTE_ADDR") or "unknown"
        digest = hashlib.sha256(
            f"workguard_rate_{category}_{ip}".encode()
        ).hexdigest()
        key = f"wg_rate_{digest}"

        if cache.add(key, 1, timeout=self.RATE_LIMIT_WINDOW):
            count = 1
        else:
            try:
                count = cache.incr(key)
            except ValueError:
                cache.add(key, 1, timeout=self.RATE_LIMIT_WINDOW)
                count = 1

        if count > limit:
            return JsonResponse(
                {"detail": "Too many requests. Please wait a minute before trying again."},
                status=429,
                headers={"Retry-After": str(self.RATE_LIMIT_WINDOW)},
            )
        return None

    @staticmethod
    def employee_route_allowed(path, method):
        if path == "/api/me/":
            return method in ("GET", "PATCH")
        if path == "/api/auth/notifications/":
            return method in ("GET", "POST")

        if path in (
            "/api/attendance/",
            "/api/leaves/",
            "/api/compliance/",
            "/api/payroll/my/",
        ):
            return method == "GET"

        if path == "/api/leaves/create/":
            return method == "POST"

        if path.startswith("/api/leaves/update/"):
            return method == "POST"

        if path.startswith("/api/payroll/salary-slip/"):
            return method == "GET"
        if path == "/api/dashboard/assistant/ask/":
            return method == "POST"

        if path.startswith("/api/automation/"):
            return False

        if path == "/api/automation/workflows/":
            return method in ("GET", "POST")
        if path.startswith("/api/automation/workflows/"):
            return method in ("GET", "PUT", "DELETE", "POST")
        if path == "/api/automation/reviews/":
            return method == "GET"
        if path.startswith("/api/automation/reviews/"):
            return method == "POST"

        return False

    @staticmethod
    def module_permission_for_request(path, method):
        if path == "/api/inventory/":
            return "inventory.view" if method == "GET" else ("inventory.manage_products" if method == "POST" else None)
        if path.startswith("/api/inventory/") and path.rstrip("/").split("/")[-1].isdigit():
            return "inventory.manage_products" if method == "PUT" else None
        if path == "/api/inventory/movement/":
            return "inventory.stock_update" if method == "POST" else None
        if path == "/api/inventory/suppliers/":
            return "inventory.manage_suppliers" if method in ("GET", "POST") else None
        if path == "/api/sales/":
            return "sales.view" if method == "GET" else ("sales.create_invoice" if method == "POST" else None)
        if path == "/api/sales/analytics/":
            return "sales.view_analytics" if method == "GET" else None
        if path.startswith("/api/sales/") and path.endswith("/invoice/pdf/"):
            return "sales.view" if method == "GET" else None
        if path == "/api/sales/refunds/":
            return "sales.refund" if method in ("GET", "POST") else None
        if path.startswith("/api/sales/refunds/") and path.endswith("/review/"):
            return "sales.refund" if method == "POST" else None
        if path.startswith("/api/sales/") and path.endswith("/refund/"):
            return "sales.refund" if method == "POST" else None
        return None

    @staticmethod
    def manager_route_allowed(path, method):
        if path == "/api/me/":
            return method == "GET"
        if path == "/api/auth/notifications/":
            return method in ("GET", "POST")

        if path == "/api/employees/":
            return method == "GET"
        if path == "/api/employees/create/":
            return method == "POST"
        if path.startswith("/api/employees/update/"):
            return method in ("PUT", "PATCH", "POST")
        if path == "/api/attendance/":
            return method == "GET"
        if path == "/api/attendance/create/":
            return method == "POST"
        if path.startswith("/api/attendance/update/"):
            return method == "POST"
        if path.startswith("/api/attendance/delete/"):
            return method == "POST"

        if path == "/api/leaves/":
            return method == "GET"
        if path == "/api/leaves/create/":
            return method == "POST"
        if path.startswith("/api/leaves/update/"):
            return method == "POST"
        if path.startswith("/api/leaves/status/"):
            return method == "POST"
        if path.startswith("/api/leaves/delete/"):
            return method in ("POST", "DELETE")

        if path in ("/api/dashboard/stats/", "/api/dashboard/analytics/"):
            return method == "GET"
        if path == "/api/dashboard/assistant/ask/":
            return method == "POST"

        if path == "/api/automation/workflows/":
            return method in ("GET", "POST")
        if path.startswith("/api/automation/workflows/"):
            return method in ("GET", "PUT", "DELETE", "POST")
        if path == "/api/automation/reviews/":
            return method == "GET"
        if path.startswith("/api/automation/reviews/"):
            return method == "POST"

        if path.startswith("/api/reports/"):
            allowed_report = any(
                f"/{name}/" in path
                for name in ("attendance", "leaves")
            )
            return method == "GET" and allowed_report

        return False

    def __call__(self, request):
        if not request.path.startswith("/api/") or request.method == "OPTIONS":
            return self.get_response(request)

        if request.path in self.PUBLIC_AUTH_PATHS:
            limited = self.check_rate_limit(request, is_auth=True)
            return limited or self.get_response(request)

        limited = self.check_rate_limit(request)
        if limited:
            return limited

        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Token "):
            return JsonResponse({"detail": "Authentication required."}, status=401)

        token_key = authorization.split(" ", 1)[1].strip()
        try:
            token = Token.objects.select_related("user").get(
                key=token_key,
                user__is_active=True,
            )
        except Token.DoesNotExist:
            return JsonResponse(
                {"detail": "Invalid or expired authentication token."},
                status=401,
            )

        user = token.user
        profile = getattr(user, "account_profile", None)
        if not user.is_superuser and (
            profile is None or not profile.email_verified
        ):
            return JsonResponse(
                {"detail": "Please verify your email before continuing."},
                status=403,
            )

        membership = CompanyMembership.objects.select_related("company").filter(
            user=user
        ).first()

        if membership:
            if not membership.is_active:
                return JsonResponse(
                    {"detail": "Your company account is inactive. Contact your company owner."},
                    status=403,
                )
            company, role = membership.company, membership.role
        else:
            company = Company.objects.filter(owner=user).first()
            if company is None:
                return JsonResponse(
                    {"detail": "No company workspace is assigned to this account."},
                    status=403,
                )
            role = self.OWNER

        if role not in (self.OWNER, self.MANAGER, self.EMPLOYEE):
            return JsonResponse(
                {"detail": "This account role is not supported. Contact your company owner."},
                status=403,
            )

        request.user = user
        request.auth = token
        request.company = company
        request.company_membership = membership
        request.company_role = role

        allowed_password_routes = {
            "/api/auth/change-password/",
            "/api/auth/logout/",
            "/api/me/",
        }
        if profile and profile.must_change_password and request.path not in allowed_password_routes:
            return JsonResponse(
                {
                    "detail": "Change your temporary password before using WorkGuard AI.",
                    "must_change_password": True,
                },
                status=403,
            )

        if request.path in ("/api/auth/logout/", "/api/auth/change-password/"):
            return self.get_response(request)

        # Inventory and Sales APIs are granted per membership by the Owner.
        # Every route and HTTP method is mapped to one explicit capability.
        is_module_route = request.path.startswith(("/api/inventory/", "/api/sales/"))
        if is_module_route:
            from .permissions import has_module_permission
            required_permission = self.module_permission_for_request(request.path, request.method)
            if not required_permission or not has_module_permission(request, required_permission):
                return JsonResponse(
                    {"detail": "You do not have permission for this Inventory or Sales action."},
                    status=403,
                )

        enabled_modules = set(company.enabled_modules or ["workforce"])
        if request.path.startswith("/api/inventory/") and "inventory" not in enabled_modules:
            return JsonResponse(
                {"detail": "Inventory is disabled for this business. Enable it in Business Settings."},
                status=403,
            )
        if request.path.startswith("/api/sales/") and "sales" not in enabled_modules:
            return JsonResponse(
                {"detail": "Sales is disabled for this business. Enable it in Business Settings."},
                status=403,
            )

        company_token = set_current_company_id(company.pk)
        employee_token = None
        manager_token = set_current_manager_id(user.pk) if role == self.MANAGER else None
        try:
            if role == self.EMPLOYEE:
                employee = Employee.objects.filter(
                    company=company,
                    email__iexact=user.email,
                ).first()
                if employee is None:
                    return JsonResponse(
                        {"detail": "Your login is not linked to an employee record. Contact your company owner."},
                        status=403,
                    )

                request.employee = employee
                employee_token = set_current_employee_id(employee.pk)

                if not is_module_route and not self.employee_route_allowed(request.path, request.method):
                    return JsonResponse(
                        {"detail": "You do not have permission to access this company-management feature."},
                        status=403,
                    )
            else:
                request.employee = None

            if role == self.MANAGER and not is_module_route and not self.manager_route_allowed(
                request.path, request.method
            ):
                return JsonResponse(
                    {"detail": "Managers do not have permission to access this feature."},
                    status=403,
                )

            return self.get_response(request)
        finally:
            if employee_token is not None:
                reset_current_employee_id(employee_token)
            if manager_token is not None:
                reset_current_manager_id(manager_token)
            reset_current_company_id(company_token)
