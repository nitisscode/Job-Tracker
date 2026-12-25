from django.core.cache import cache

STATS_TTL = 30


def stats_cache_key(user_id) -> str:
    return f"dashboard_stats:{user_id}"


def get_cached_stats(user_id):
    return cache.get(stats_cache_key(user_id))


def set_cached_stats(user_id, payload) -> None:
    cache.set(stats_cache_key(user_id), payload, STATS_TTL)


def invalidate_stats_cache(user_id) -> None:
    cache.delete(stats_cache_key(user_id))
