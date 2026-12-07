import json
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.mail import send_mail
from django.core.signing import BadSignature, SignatureExpired
from django.http import JsonResponse
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework.authtoken.models import Token
from .models import AccountProfile, Company

User = get_user_model()
SALT = 'workguard-account-action'

def payload(request):
    try:
        return json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return None

def action_link(request, action, uid, token):
    origin = request.headers.get('Origin', 'http://localhost:5173').rstrip('/')
    return f'{origin}/?auth_action={action}&uid={uid}&token={token}'

@csrf_exempt
@require_POST
def register(request):
    data = payload(request)
    if data is None:
        return JsonResponse({'detail': 'Invalid JSON.'}, status=400)
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if not email or '@' not in email:
        return JsonResponse({'detail': 'Enter a valid email address.'}, status=400)
    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse({'detail': 'An account with this email already exists.'}, status=400)
    try:
        validate_password(password)
    except Exception as exc:
        return JsonResponse({'detail': ' '.join(exc.messages)}, status=400)
    user = User.objects.create_user(username=email, email=email, password=password, is_active=True)
    AccountProfile.objects.create(user=user, email_verified=False)
    Company.objects.create(
        owner=user,
        name=f"{email.split('@')[0][:120]}'s Workspace",
    )
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = signing.dumps({'uid': user.pk, 'email': email}, salt=SALT)
    link = action_link(request, 'verify', uid, token)
    send_mail('Verify your WorkGuard AI email', f'Welcome to WorkGuard AI. Verify your email using this link:\n\n{link}', settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
    return JsonResponse({'message': 'Account created. Check your email for the verification link.'}, status=201)

@csrf_exempt
@require_POST
def verify_email(request):
    data = payload(request) or {}
    try:
        uid = force_str(urlsafe_base64_decode(data.get('uid', '')))
        user_id = int(uid)
        info = signing.loads(data.get('token', ''), salt=SALT, max_age=60 * 60 * 24)
        user = User.objects.get(pk=user_id, email=info['email'])
        if int(info['uid']) != user_id:
            raise ValueError('Invalid verification token')
        profile, _ = AccountProfile.objects.get_or_create(user=user)
        profile.email_verified = True
        profile.save(update_fields=['email_verified'])
        return JsonResponse({'message': 'Email verified. You can now log in.'})
    except (ValueError, TypeError, KeyError, User.DoesNotExist, BadSignature, SignatureExpired):
        return JsonResponse({'detail': 'Verification link is invalid or expired.'}, status=400)

@csrf_exempt
@require_POST
def login(request):
    data = payload(request) or {}
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))

    user = authenticate(request, username=email, password=password)

    if user is None:
        return JsonResponse(
            {'detail': 'Incorrect email or password.'},
            status=400,
        )

    # Superusers do not require email verification.
    if not user.is_superuser:
        profile, _ = AccountProfile.objects.get_or_create(user=user)

        if not profile.email_verified:
            return JsonResponse(
                {'detail': 'Please verify your email before logging in.'},
                status=403,
            )

    token, _ = Token.objects.get_or_create(user=user)

    return JsonResponse({
        'token': token.key,
        'user': {
            'id': user.pk,
            'email': user.email,
            'name': user.get_full_name() or user.email,
        },
    })
@csrf_exempt
@require_POST
def logout(request):
    header = request.headers.get('Authorization', '')
    if header.startswith('Token '):
        Token.objects.filter(key=header.split(' ', 1)[1].strip()).delete()
    return JsonResponse({'message': 'Logged out successfully.'})

@csrf_exempt
@require_POST
def password_reset_request(request):
    data = payload(request) or {}
    email = str(data.get('email', '')).strip().lower()
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    # Same response whether the account exists or not, to avoid account enumeration.
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = signing.dumps({'uid': user.pk, 'email': user.email}, salt=SALT + '-reset')
        link = action_link(request, 'reset', uid, token)
        send_mail('Reset your WorkGuard AI password', f'Reset your password using this link (valid for 1 hour):\n\n{link}', settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
    return JsonResponse({'message': 'If an account exists for that email, a password reset link has been sent.'})

@csrf_exempt
@require_POST
def password_reset_confirm(request):
    data = payload(request) or {}
    try:
        uid = int(force_str(urlsafe_base64_decode(data.get('uid', ''))))
        info = signing.loads(data.get('token', ''), salt=SALT + '-reset', max_age=60 * 60)
        user = User.objects.get(pk=uid, email=info['email'], is_active=True)
        if int(info['uid']) != uid:
            raise ValueError('Invalid reset token')
        password = str(data.get('password', ''))
        validate_password(password, user=user)
        user.set_password(password)
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()
        return JsonResponse({'message': 'Password changed. Please log in again.'})
    except (ValueError, TypeError, KeyError, User.DoesNotExist, BadSignature, SignatureExpired) as exc:
        return JsonResponse({'detail': 'Reset link is invalid or expired.'}, status=400)
    except Exception as exc:
        return JsonResponse({'detail': ' '.join(getattr(exc, 'messages', ['Unable to reset password.']))}, status=400)
