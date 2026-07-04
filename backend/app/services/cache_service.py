"""
Redis-based caching service for API response caching.
"""
import json
import logging
from typing import Optional, Any

import redis.asyncio as aioredis

from app.config import get_settings

logger = logging.getLogger(__name__)

_redis_client = None


async def _get_redis() -> Optional[aioredis.Redis]:
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    settings = get_settings()
    try:
        _redis_client = aioredis.from_url(
            settings.celery_broker_url,
            decode_responses=True,
        )
        await _redis_client.ping()
        return _redis_client
    except Exception as e:
        logger.warning(f"Redis cache unavailable: {e}")
        return None


async def get_cached(key: str) -> Optional[Any]:
    """Get a cached value by key. Returns None on miss or error."""
    r = await _get_redis()
    if r is None:
        return None
    try:
        data = await r.get(f"cache:{key}")
        if data:
            return json.loads(data)
    except Exception as e:
        logger.warning(f"Cache get failed for {key}: {e}")
    return None


async def set_cached(key: str, value: Any, ttl: int = 300) -> bool:
    """Set a cached value with TTL in seconds."""
    r = await _get_redis()
    if r is None:
        return False
    try:
        await r.setex(f"cache:{key}", ttl, json.dumps(value, default=str))
        return True
    except Exception as e:
        logger.warning(f"Cache set failed for {key}: {e}")
        return False


async def invalidate(pattern: str) -> int:
    """Invalidate all keys matching a pattern. Returns count of deleted keys."""
    r = await _get_redis()
    if r is None:
        return 0
    try:
        keys = []
        async for key in r.scan_iter(f"cache:{pattern}"):
            keys.append(key)
        if keys:
            return await r.delete(*keys)
    except Exception as e:
        logger.warning(f"Cache invalidation failed for {pattern}: {e}")
    return 0


def invalidate_sync(pattern: str) -> int:
    """Synchronous counterpart of :func:`invalidate`.

    Intended for Celery workers where we cannot run an asyncio event loop.
    Opens a short-lived redis connection, SCANs matching keys and DELETEs
    them. Failures are swallowed and logged — cache misses are always safe.
    """
    import redis as sync_redis  # local import keeps the import cost off hot paths

    settings = get_settings()
    try:
        client = sync_redis.from_url(settings.celery_broker_url, decode_responses=True)
        keys = list(client.scan_iter(f"cache:{pattern}"))
        if not keys:
            return 0
        return int(client.delete(*keys))
    except Exception as exc:
        logger.warning("Sync cache invalidation failed for %s: %s", pattern, exc)
        return 0
