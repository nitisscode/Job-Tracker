from config.cache import CacheNamespace

STATS_TTL = 30
dashboard_stats_cache = CacheNamespace("dashboard_stats", STATS_TTL)


def stats_cache_key(user_id) -> str:
    return dashboard_stats_cache.key(user_id)


def get_cached_stats(user_id):
    return dashboard_stats_cache.get(user_id)


def set_cached_stats(user_id, payload) -> None:
    dashboard_stats_cache.set(user_id, payload)


def invalidate_stats_cache(user_id) -> None:
    dashboard_stats_cache.delete(user_id)
