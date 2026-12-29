from config.cache import CacheNamespace

SETTINGS_TTL = 300
user_settings_cache = CacheNamespace("user_settings", SETTINGS_TTL)


def settings_cache_key(user_id) -> str:
    return user_settings_cache.key(user_id)


def get_cached_settings(user_id):
    return user_settings_cache.get(user_id)


def set_cached_settings(user_id, payload) -> None:
    user_settings_cache.set(user_id, payload)


def invalidate_settings_cache(user_id) -> None:
    user_settings_cache.delete(user_id)
