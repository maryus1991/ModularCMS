"""Lightweight cache-backed rate limiter using Django's existing default cache."""
from __future__ import annotations

import hashlib

from django.core.cache import cache


def get_client_ip(request) -> str:
    """Return client IP from REMOTE_ADDR (do not blindly trust spoofable headers)."""
    return (request.META.get("REMOTE_ADDR") or "unknown").strip()


def is_rate_limited(
    request,
    *,
    scope: str,
    limit: int,
    window_seconds: int = 60,
    identifier: str | None = None,
) -> bool:
    """Return True if the request exceeds ``limit`` requests within ``window_seconds``."""
    raw_id = identifier if identifier is not None else get_client_ip(request)
    digest = hashlib.sha256(f"{scope}:{raw_id}".encode("utf-8")).hexdigest()[:32]
    key = f"rl:{scope}:{digest}"

    added = cache.add(key, 1, timeout=window_seconds)
    if added:
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window_seconds)
        return False
    return count > limit
