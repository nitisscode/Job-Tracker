from django.core.cache import cache

SETTINGS_TTL = 300
OTP_RATE_TTL = 600
OTP_RATE_LIMIT = 5


def settings_cache_key(user_id) -> str:
    return f"user_settings:{user_id}"


def get_cached_settings(user_id):
    return cache.get(settings_cache_key(user_id))


def set_cached_settings(user_id, payload) -> None:
    cache.set(settings_cache_key(user_id), payload, SETTINGS_TTL)


def invalidate_settings_cache(user_id) -> None:
    cache.delete(settings_cache_key(user_id))


def otp_rate_key(email: str) -> str:
    return f"otp_rate:{email.lower()}"


def otp_request_allowed(email: str) -> bool:
    key = otp_rate_key(email)
    current = cache.get(key, 0)
    if current >= OTP_RATE_LIMIT:
        return False
    cache.set(key, current + 1, OTP_RATE_TTL)
    return True
