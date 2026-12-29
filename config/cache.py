from django.core.cache import cache


class CacheNamespace:
    """Read, write, and remove entries stored under one key prefix."""

    def __init__(self, prefix: str, ttl: int):
        self.prefix = prefix
        self.ttl = ttl
        self.store = cache

    def key(self, identifier) -> str:
        return f"{self.prefix}:{identifier}"

    def get(self, identifier):
        return self.store.get(self.key(identifier))

    def set(self, identifier, value) -> None:
        self.store.set(self.key(identifier), value, self.ttl)

    def delete(self, identifier) -> None:
        self.store.delete(self.key(identifier))
