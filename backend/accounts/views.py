
import json
import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError
from email.utils import parseaddr
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from django.core.signing import BadSignature, SignatureExpired
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from rest_framework.authtoken.models import Token

from .models import AccountProfile, Company, CompanyMembership


logger = logging.getLogger(__name__)
User = get_user_model()

SALT = "workguard-account-action"
RESET_SALT = SALT + "-reset"


def read_payload(request):
    try:
        data = json.loads(request.body or "{}")
        return data if isinstance(data, dict) else None
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def frontend_url():
    return getattr(
        settings,
        "FRONTEND_URL",
        "http://localhost:5173",
    ).rstrip("/")


def action_link(action, uid, token):
    return (
        f"{frontend_url()}/?auth_action={action}"
        f"&uid={uid}&token={token}"
    )


def get_uid(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


def send_action_email(subject, message, email):
    """
    Send transactional email through Brevo's HTTP API.

    Render free instances may not allow outbound SMTP connections.
    Brevo's HTTPS API uses port 443 instead.
    """
    api_key = getattr(settings, "BREVO_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError("BREVO_API_KEY is not configured.")

    sender_email = parseaddr(settings.DEFAULT_FROM_EMAIL)[1]
    if not sender_email:
        raise RuntimeError("DEFAULT_FROM_EMAIL is not a valid email address.")

    payload = {
        "sender": {
            "name": "WorkGuard AI",
            "email": sender_email,
        },
        "to": [{"email": email}],
        "subject": subject,
        "textContent": message,
    }

    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=20) as response:
            response_body = response.read().decode("utf-8", errors="replace")
            logger.info("Brevo accepted email. HTTP status: %s", response.status)
            return response_body
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        logger.error(
            "Brevo API returned HTTP %s: %s",
            exc.code,
            error_body,
        )
        raise
    except URLError:
        logger.exception("Unable to connect to the Brevo API.")
        raise


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@csrf_exempt
@require_POST
def register(request):
    data = read_payload(request)

    if data is None:
        return JsonResponse(
            {"detail": "Invalid request. Please send valid JSON."},
            status=400,
        )

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or "@" not in email:
        return JsonResponse(
            {"detail": "Enter a valid email address."},
            status=400,
        )

    if len(email) > 254:
        return JsonResponse(
            {"detail": "Email address is too long."},
            status=400,
        )

    if not password:
        return JsonResponse(
            {"detail": "Password is required."},
            status=400,
        )

    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse(
            {"detail": "An account with this email already exists."},
            status=400,
        )

    try:
        validate_password(password)
    except ValidationError as exc:
        return JsonResponse(
            {"detail": " ".join(exc.messages)},
            status=400,
        )

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
            )

            AccountProfile.objects.create(
                user=user,
                email_verified=False,
            )

            Company.objects.create(
                owner=user,
                name=f"{email.split('@')[0][:120]}'s Workspace",
            )

        uid = get_uid(user)

        verification_token = signing.dumps(
            {"uid": user.pk, "email": email},
            salt=SALT,
        )

        link = action_link("verify", uid, verification_token)

        try:
            send_action_email(
                "Verify your WorkGuard AI email",
                (
                    "Welcome to WorkGuard AI!\n\n"
                    "Please verify your email using this link:\n\n"
                    f"{link}\n\n"
                    "This verification link expires in 24 hours."
                ),
                email,
            )

        except Exception:
            logger.exception("Verification email could not be sent.")

            return JsonResponse(
                {
                    "message": (
                        "Your account was created, but the verification "
                        "email could not be sent. Please check the email "
                        "configuration."
                    )
                },
                status=201,
            )

        return JsonResponse(
            {
                "message": (
                    "Account created successfully. "
                    "Check your email for the verification link."
                )
            },
            status=201,
        )

    except IntegrityError:
        return JsonResponse(
            {"detail": "An account with this email already exists."},
            status=400,
        )

    except Exception:
        logger.exception("WorkGuard registration failed.")

        return JsonResponse(
            {"detail": "Unable to complete registration. Please try again."},
            status=503,
        )


# --------------------------------------------------
# RESEND VERIFICATION EMAIL
# --------------------------------------------------

@csrf_exempt
@require_POST
def resend_verification_email(request):
    data = read_payload(request)

    if data is None:
        return JsonResponse({"detail": "Invalid request data."}, status=400)

    email = str(data.get("email", "")).strip().lower()
    if not email or "@" not in email:
        return JsonResponse({"detail": "Enter a valid email address."}, status=400)

    # Always return a generic response to avoid revealing registered accounts.
    generic_message = (
        "If this account exists and still needs verification, "
        "a new verification email has been sent."
    )

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is None:
        return JsonResponse({"message": generic_message})

    profile, _ = AccountProfile.objects.get_or_create(user=user)
    if profile.email_verified:
        return JsonResponse({"message": generic_message})

    try:
        uid = get_uid(user)
        verification_token = signing.dumps(
            {"uid": user.pk, "email": user.email},
            salt=SALT,
        )
        link = action_link("verify", uid, verification_token)

        send_action_email(
            "Verify your WorkGuard AI email",
            (
                "Please verify your WorkGuard AI email using this link:\\n\\n"
                f"{link}\\n\\n"
                "This verification link expires in 24 hours."
            ),
            user.email,
        )
    except Exception:
        logger.exception("Resend verification email failed.")
        return JsonResponse(
            {"detail": "Unable to send the verification email right now. Please try again later."},
            status=503,
        )

    return JsonResponse({"message": generic_message})


# --------------------------------------------------
# VERIFY EMAIL
# --------------------------------------------------

@csrf_exempt
@require_POST
def verify_email(request):
    data = read_payload(request)

    if data is None:
        return JsonResponse(
            {"detail": "Invalid request data."},
            status=400,
        )

    try:
        uid_value = force_str(
            urlsafe_base64_decode(data.get("uid", ""))
        )

        user_id = int(uid_value)

        info = signing.loads(
            data.get("token", ""),
            salt=SALT,
            max_age=60 * 60 * 24,
        )

        if int(info["uid"]) != user_id:
            raise ValueError("Invalid verification token.")

        user = User.objects.get(
            pk=user_id,
            email=info["email"],
        )

        profile, _ = AccountProfile.objects.get_or_create(user=user)

        if not profile.email_verified:
            profile.email_verified = True
            profile.save(update_fields=["email_verified"])

        return JsonResponse(
            {
                "message": (
                    "Email verified successfully. You can now log in."
                )
            }
        )

    except (
        ValueError,
        TypeError,
        KeyError,
        User.DoesNotExist,
        BadSignature,
        SignatureExpired,
    ):
        return JsonResponse(
            {"detail": "Verification link is invalid or expired."},
            status=400,
        )


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@csrf_exempt
@require_POST
def login(request):
    data = read_payload(request)

    if data is None:
        return JsonResponse(
            {"detail": "Invalid request data."},
            status=400,
        )

    email = str(data.get("email", "")).strip()
    password = str(data.get("password", ""))

    if not email or not password:
        return JsonResponse(
            {"detail": "Enter your email and password."},
            status=400,
        )

    # First, search using the email address.
    user = User.objects.filter(
        email__iexact=email
    ).first()

    # If not found, also check the username.
    if user is None:
        user = User.objects.filter(
            username__iexact=email
        ).first()

    # Check the password against the stored Django password hash.
    if user is None or not user.check_password(password):
        logger.warning(
            "Login failed for supplied email: %s",
            email,
        )

        return JsonResponse(
            {"detail": "Incorrect email or password."},
            status=400,
        )

    if not user.is_active:
        return JsonResponse(
            {"detail": "This account is disabled. Contact support."},
            status=403,
        )

    if not user.is_superuser:
        profile, _ = AccountProfile.objects.get_or_create(
            user=user
        )

        if not profile.email_verified:
            return JsonResponse(
                {
                    "detail": (
                        "Please verify your email before logging in. "
                        "Check your inbox for the verification link."
                    )
                },
                status=403,
            )

    token, _ = Token.objects.get_or_create(user=user)
    membership = CompanyMembership.objects.select_related("company").filter(user=user, is_active=True).first()
    company = membership.company if membership else Company.objects.filter(owner=user).first()
    profile = getattr(user, "account_profile", None)
    return JsonResponse({
        "token": token.key,
        "user": {"id": user.pk, "email": user.email, "name": user.get_full_name() or user.email},
        "company": {"id": company.pk, "name": company.name} if company else None,
        "role": membership.role if membership else (CompanyMembership.ROLE_OWNER if company else None),
        "must_change_password": bool(profile and profile.must_change_password),
    })


@csrf_exempt
@require_POST
def change_password(request):
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Token "):
        return JsonResponse({"detail": "Authentication required."}, status=401)
    try:
        token = Token.objects.select_related("user").get(key=authorization.split(" ", 1)[1].strip(), user__is_active=True)
    except Token.DoesNotExist:
        return JsonResponse({"detail": "Invalid or expired authentication token."}, status=401)
    data = read_payload(request)
    if data is None:
        return JsonResponse({"detail": "Send valid JSON."}, status=400)
    user = token.user
    if not user.check_password(str(data.get("current_password", ""))):
        return JsonResponse({"detail": "Current temporary password is incorrect."}, status=400)
    password = str(data.get("new_password", ""))
    if not password or password != str(data.get("confirm_password", "")):
        return JsonResponse({"detail": "New password and confirmation must match."}, status=400)
    try:
        validate_password(password, user=user)
    except ValidationError as exc:
        return JsonResponse({"detail": " ".join(exc.messages)}, status=400)
    user.set_password(password)
    user.save(update_fields=["password"])
    profile, _ = AccountProfile.objects.get_or_create(user=user)
    profile.must_change_password = False
    profile.save(update_fields=["must_change_password"])
    return JsonResponse({"message": "Password changed successfully.", "must_change_password": False})


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@csrf_exempt
@require_POST
def logout(request):
    authorization = request.headers.get("Authorization", "")

    if authorization.startswith("Token "):
        token_key = authorization.split(" ", 1)[1].strip()

        if token_key:
            Token.objects.filter(key=token_key).delete()

    return JsonResponse(
        {"message": "Logged out successfully."}
    )


# --------------------------------------------------
# PASSWORD RESET REQUEST
# --------------------------------------------------

@csrf_exempt
@require_POST
def password_reset_request(request):
    data = read_payload(request)

    if data is None:
        return JsonResponse(
            {"detail": "Invalid request data."},
            status=400,
        )

    email = str(data.get("email", "")).strip().lower()

    if not email:
        return JsonResponse(
            {"detail": "Enter your email address."},
            status=400,
        )

    user = User.objects.filter(
        email__iexact=email,
        is_active=True,
    ).first()

    if user:
        try:
            uid = get_uid(user)

            reset_token = signing.dumps(
                {
                    "uid": user.pk,
                    "email": user.email,
                    "password_hash": user.password,
                },
                salt=RESET_SALT,
            )

            link = action_link("reset", uid, reset_token)

            send_action_email(
                "Reset your WorkGuard AI password",
                (
                    "We received a request to reset your password.\n\n"
                    "Use this link to choose a new password:\n\n"
                    f"{link}\n\n"
                    "This link expires in one hour. "
                    "If you did not request this, ignore this email."
                ),
                user.email,
            )

        except Exception:
            logger.exception(
                "Password reset email could not be sent."
            )

    return JsonResponse(
        {
            "message": (
                "If an account exists for that email, "
                "a password reset link has been sent."
            )
        }
    )


# --------------------------------------------------
# PASSWORD RESET CONFIRM
# --------------------------------------------------

@csrf_exempt
@require_POST
def password_reset_confirm(request):
    data = read_payload(request)

    if data is None:
        return JsonResponse(
            {"detail": "Invalid request data."},
            status=400,
        )

    try:
        uid = int(
            force_str(
                urlsafe_base64_decode(data.get("uid", ""))
            )
        )

        info = signing.loads(
            data.get("token", ""),
            salt=RESET_SALT,
            max_age=60 * 60,
        )

        if int(info["uid"]) != uid:
            raise ValueError("Invalid reset token.")

        user = User.objects.get(
            pk=uid,
            email=info["email"],
            is_active=True,
        )

        if info.get("password_hash") != user.password:
            raise ValueError("Reset link has already been used.")

        password = str(data.get("password", ""))

        if not password:
            return JsonResponse(
                {"detail": "Enter your new password."},
                status=400,
            )

        validate_password(password, user=user)

        user.set_password(password)
        user.save(update_fields=["password"])

        Token.objects.filter(user=user).delete()

        return JsonResponse(
            {
                "message": (
                    "Password changed successfully. "
                    "Please log in again."
                )
            }
        )

    except ValidationError as exc:
        return JsonResponse(
            {"detail": " ".join(exc.messages)},
            status=400,
        )

    except (
        ValueError,
        TypeError,
        KeyError,
        User.DoesNotExist,
        BadSignature,
        SignatureExpired,
    ):
        return JsonResponse(
            {
                "detail": (
                    "Reset link is invalid, expired, or already used."
                )
            },
            status=400,
        )

    except Exception:
        logger.exception("Unexpected password reset error.")

        return JsonResponse(
            {"detail": "Unable to reset password. Please try again."},
            status=500,
        )
