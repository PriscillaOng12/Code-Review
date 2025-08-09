"""Redis cache manager.

Provides a connection pool for accessing Redis. Using aioredis allows
non-blocking cache operations. The connection is initialised lazily
when first used. A global pool is used by microservices and the
orchestrator to share state and queue tasks. Functions in this
module offer simple wrappers for setting and retrieving values from
the cache. In production you may wish to add expiration policies or
advanced data structures such as streams or lists for queue
management.
"""

import asyncio
from typing import Any, Optional

import aioredis

from .config import get_settings

_redis_pool: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    """Return a singleton Redis connection.

    A singleton connection avoids creating a new connection on every
    request. On cold starts (e.g. in a serverless environment) the
    connection is created on demand. Subsequent calls reuse the
    existing connection.
    """
    global _redis_pool
    if _redis_pool is None:
        settings = get_settings()
        _redis_pool = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_pool


async def cache_set(key: str, value: Any, expire: int = 3600) -> None:
    """Set a value in the cache with optional expiration."""
    redis = await get_redis()
    await redis.set(key, value, ex=expire)


async def cache_get(key: str) -> Optional[str]:
    """Get a value from the cache. Returns None if the key does not exist."""
    redis = await get_redis()
    return await redis.get(key)