from config.cache import CacheNamespace

PROFILE_TTL = 300
applicant_profile_cache = CacheNamespace("applicant_profile", PROFILE_TTL)


def profile_cache_key(user_id) -> str:
    return applicant_profile_cache.key(user_id)


def get_cached_profile(user_id):
    return applicant_profile_cache.get(user_id)


def set_cached_profile(user_id, payload) -> None:
    applicant_profile_cache.set(user_id, payload)


def invalidate_profile_cache(user_id) -> None:
    applicant_profile_cache.delete(user_id)
