import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from .cache import invalidate_settings_cache, otp_request_allowed
from .models import EmailOTP, User, UserSettings

OTP_HASHER = "pbkdf2_otp_sha256"
OTP_TTL_MINUTES = 10
OTP_MAX_ATTEMPTS = 5


def issue_tokens(user: User) -> dict[str, str]:
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def serialize_settings(settings_obj: UserSettings) -> dict:
    return {
        "theme": settings_obj.theme,
        "timezone": settings_obj.timezone,
        "default_page_size": settings_obj.default_page_size,
        "email_notifications": settings_obj.email_notifications,
        "default_job_status": settings_obj.default_job_status,
        "autofill_enabled": settings_obj.autofill_enabled,
    }


@transaction.atomic
def register_user(*, email: str, password: str, first_name: str = "", last_name: str = "") -> User:
    email = User.objects.normalize_email(email)
    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError({"email": "An account with this email already exists."})
    user = User(email=email, first_name=first_name, last_name=last_name)
    validate_password(password, user=user)
    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )
    UserSettings.objects.create(user=user)
    return user


def authenticate_password(*, email: str, password: str) -> User | None:
    try:
        user = User.objects.get(email__iexact=email)
    except User.DoesNotExist:
        return None
    if not user.is_active or not user.check_password(password):
        return None
    return user


def _generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def request_login_otp(*, email: str) -> None:
    email = User.objects.normalize_email(email)
    if not otp_request_allowed(email):
        raise ValidationError({"detail": "Too many OTP requests. Try again later."})

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is None:
        return

    code = _generate_otp_code()
    EmailOTP.objects.filter(
        user=user,
        purpose=EmailOTP.Purpose.LOGIN,
        consumed_at__isnull=True,
    ).update(consumed_at=timezone.now())
    EmailOTP.objects.create(
        user=user,
        code_hash=make_password(code, hasher=OTP_HASHER),
        purpose=EmailOTP.Purpose.LOGIN,
        expires_at=timezone.now() + timedelta(minutes=OTP_TTL_MINUTES),
    )
    send_mail(
        subject="Your JobTracker login code",
        message=f"Your JobTracker login code is {code}. It expires in {OTP_TTL_MINUTES} minutes.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def verify_login_otp(*, email: str, code: str) -> User:
    email = User.objects.normalize_email(email)
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is None:
        raise ValidationError({"detail": "Invalid or expired code."})

    otp = (
        EmailOTP.objects.filter(
            user=user,
            purpose=EmailOTP.Purpose.LOGIN,
            consumed_at__isnull=True,
        )
        .order_by("-created_at")
        .first()
    )
    if otp is None or otp.expires_at < timezone.now():
        raise ValidationError({"detail": "Invalid or expired code."})

    if otp.attempts >= OTP_MAX_ATTEMPTS:
        otp.consumed_at = timezone.now()
        otp.save(update_fields=["consumed_at"])
        raise ValidationError({"detail": "Invalid or expired code."})

    if not check_password(code, otp.code_hash):
        otp.attempts += 1
        update_fields = ["attempts"]
        if otp.attempts >= OTP_MAX_ATTEMPTS:
            otp.consumed_at = timezone.now()
            update_fields.append("consumed_at")
        otp.save(update_fields=update_fields)
        raise ValidationError({"detail": "Invalid or expired code."})

    otp.consumed_at = timezone.now()
    otp.save(update_fields=["consumed_at"])
    return user


def get_or_create_settings(user: User) -> UserSettings:
    settings_obj, _ = UserSettings.objects.get_or_create(user=user)
    return settings_obj


def update_settings(user: User, **fields) -> UserSettings:
    settings_obj = get_or_create_settings(user)
    for key, value in fields.items():
        setattr(settings_obj, key, value)
    settings_obj.save()
    invalidate_settings_cache(user.id)
    return settings_obj
