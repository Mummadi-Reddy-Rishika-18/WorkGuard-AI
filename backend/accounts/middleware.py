
import hashlib

from django.core.cache import cache
from django.http import JsonResponse
from rest_framework.authtoken.models import Token

from .models import Company, CompanyMembership
from .tenant import (
    set_current_company_id,
    reset_current_company_id,
)

class RequireApiTokenMiddleware:
    """Authenticate API requests and attach company membership."""

    PUBLIC_PREFIXES = ("/api/auth/",)

    RATE_LIMIT_WINDOW = 60
    AUTH_RATE_LIMIT = 10
    API_RATE_LIMIT = 120

    def __init__(self, get_response):
        self.get_response = get_response

    def get_client_ip(self, request):
        return request.META.get("REMOTE_ADDR") or "unknown"

    def check_rate_limit(self, request):
        is_auth_request = request.path.startswith(
            self.PUBLIC_PREFIXES
        )

        limit = (
            self.AUTH_RATE_LIMIT
            if is_auth_request
            else self.API_RATE_LIMIT
        )

        category = "auth" if is_auth_request else "api"
        client_ip = self.get_client_ip(request)

        raw_key = f"workguard_rate_{category}_{client_ip}"
        hashed_key = hashlib.sha256(
            raw_key.encode()
        ).hexdigest()

        cache_key = f"wg_rate_{hashed_key}"

        created = cache.add(
            cache_key,
            1,
            timeout=self.RATE_LIMIT_WINDOW,
        )

        if created:
            request_count = 1
        else:
            try:
                request_count = cache.incr(cache_key)
            except ValueError:
                cache.add(
                    cache_key,
                    1,
                    timeout=self.RATE_LIMIT_WINDOW,
                )
                request_count = 1

        if request_count > limit:
            return JsonResponse(
                {
                    "detail": (
                        "Too many requests. Please wait a minute "
                        "before trying again."
                    ),
                    "retry_after": self.RATE_LIMIT_WINDOW,
                },
                status=429,
                headers={
                    "Retry-After": str(self.RATE_LIMIT_WINDOW),
                },
            )

        return None

    def __call__(self, request):
        if not request.path.startswith("/api/"):
            return self.get_response(request)

        if request.method == "OPTIONS":
            return self.get_response(request)

        # Public authentication endpoints.
        if request.path.startswith(self.PUBLIC_PREFIXES):
            rate_limit_response = self.check_rate_limit(request)

            if rate_limit_response is not None:
                return rate_limit_response

            return self.get_response(request)

        # Rate-limit protected API endpoints.
        rate_limit_response = self.check_rate_limit(request)

        if rate_limit_response is not None:
            return rate_limit_response

        authorization = request.headers.get(
            "Authorization",
            "",
        )

        if not authorization.startswith("Token "):
            return JsonResponse(
                {"detail": "Authentication required."},
                status=401,
            )

        token_key = authorization.split(" ", 1)[1].strip()

        if not token_key:
            return JsonResponse(
                {"detail": "Authentication required."},
                status=401,
            )

        try:
            token = Token.objects.select_related("user").get(
                key=token_key,
                user__is_active=True,
            )
        except Token.DoesNotExist:
            return JsonResponse(
                {
                    "detail": (
                        "Invalid or expired authentication token."
                    )
                },
                status=401,
            )

        user = token.user

        # Require verified email for normal accounts.
        if not user.is_superuser:
            profile = getattr(
                user,
                "account_profile",
                None,
            )

            if profile is None or not profile.email_verified:
                return JsonResponse(
                    {
                        "detail": (
                            "Please verify your email before continuing."
                        )
                    },
                    status=403,
                )

        # Find the user's company membership.
        membership = (
            CompanyMembership.objects
            .select_related("company")
            .filter(user=user)
            .first()
        )

        if membership is not None:
            if not membership.is_active:
                return JsonResponse(
                    {
                        "detail": (
                            "Your company account is inactive. "
                            "Contact your company administrator."
                        )
                    },
                    status=403,
                )

            company = membership.company
            company_role = membership.role

        else:
            # Temporary compatibility for existing company owners
            # until the membership migration has been applied.
            company = Company.objects.filter(
                owner=user
            ).first()

            if company is None:
                return JsonResponse(
                    {
                        "detail": (
                            "No company workspace is assigned to this account. "
                            "Contact your company administrator."
                        )
                    },
                    status=403,
                )

            company_role = CompanyMembership.ROLE_ADMIN

        request.user = user
        request.auth = token
        request.company = company
        request.company_membership = membership
        request.company_role = company_role

        context_token = set_current_company_id(company.pk)

        try:
            return self.get_response(request)
        finally:
            reset_current_company_id(context_token)