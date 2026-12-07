
from django.http import JsonResponse
from rest_framework.authtoken.models import Token

from .models import Company
from .tenant import set_current_company_id, reset_current_company_id


class RequireApiTokenMiddleware:
    """Authenticate API requests and establish their company data boundary."""

    PUBLIC_PREFIXES = ("/api/auth/",)

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith("/api/"):
            return self.get_response(request)

        if request.path.startswith(self.PUBLIC_PREFIXES):
            return self.get_response(request)

        header = request.headers.get("Authorization", "")

        if not header.startswith("Token "):
            return JsonResponse(
                {"detail": "Authentication required."},
                status=401,
            )

        key = header.split(" ", 1)[1].strip()

        try:
            token = Token.objects.select_related("user").get(
                key=key,
                user__is_active=True,
            )
        except Token.DoesNotExist:
            return JsonResponse(
                {"detail": "Invalid or expired authentication token."},
                status=401,
            )

        user = token.user

        # Superusers do not require email verification.
        if not user.is_superuser:
            profile = getattr(user, "account_profile", None)

            if profile is None or not profile.email_verified:
                return JsonResponse(
                    {"detail": "Please verify your email before continuing."},
                    status=403,
                )

        company = Company.objects.filter(owner=user).first()

        if company is None:
            return JsonResponse(
                {
                    "detail": (
                        "No company workspace is assigned to this account. "
                        "Contact support."
                    )
                },
                status=403,
            )

        request.user = user
        request.auth = token
        request.company = company

        context_token = set_current_company_id(company.pk)

        try:
            return self.get_response(request)
        finally:
            reset_current_company_id(context_token)
