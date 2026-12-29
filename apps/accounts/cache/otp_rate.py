import hashlib

from config.cache import CacheNamespace

OTP_RATE_TTL = 600
OTP_RATE_LIMIT = 5
otp_rate_cache = CacheNamespace("otp_rate", OTP_RATE_TTL)


def otp_rate_key(email: str) -> str:
    return otp_rate_cache.key(hashlib.sha256(email.lower().encode()).hexdigest())


def otp_request_allowed(email: str) -> bool:
    store = otp_rate_cache.store
    key = otp_rate_key(email)
    store.add(key, 0, OTP_RATE_TTL)
    try:
        count = store.incr(key)
    except ValueError:
        # The counter expired between add and incr.
        store.set(key, 1, OTP_RATE_TTL)
        count = 1
    return count <= OTP_RATE_LIMIT
