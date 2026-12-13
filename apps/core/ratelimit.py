"""Small fixed-window rate limiter on the Django cache (uploads, chat messages)."""

import time

from django.core.cache import cache


def allow(key: str, limit: int, period_seconds: int) -> bool:
    """Count one hit for `key`; False once `limit` hits happened in the current window."""
    window = int(time.time() // period_seconds)
    cache_key = f"rl:{key}:{window}"
    added = cache.add(cache_key, 1, timeout=period_seconds + 5)
    if added:
        return True
    try:
        count = cache.incr(cache_key)
    except ValueError:  # expired between add and incr
        cache.set(cache_key, 1, timeout=period_seconds + 5)
        return True
    return count <= limit
