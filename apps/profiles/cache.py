from django.core.cache import cache

PROFILE_TTL = 300


def profile_cache_key(user_id) -> str:
    return f"applicant_profile:{user_id}"


def get_cached_profile(user_id):
    return cache.get(profile_cache_key(user_id))


def set_cached_profile(user_id, payload) -> None:
    cache.set(profile_cache_key(user_id), payload, PROFILE_TTL)


def invalidate_profile_cache(user_id) -> None:
    cache.delete(profile_cache_key(user_id))
