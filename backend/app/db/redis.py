"""
Redis Cache Connection and Management
"""

import redis.asyncio as redis
from redis.asyncio import Redis
import logging
import json
from typing import Optional, Any
from datetime import timedelta

from app.config import settings

logger = logging.getLogger(__name__)


class RedisCache:
    """Redis cache manager."""
    
    client: Optional[Redis] = None


redis_cache = RedisCache()


async def connect_to_redis() -> None:
    """Establish connection to Redis."""
    try:
        logger.info(f"Connecting to Redis at {settings.REDIS_URL}")
        redis_cache.client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        
        # Verify connection
        await redis_cache.client.ping()
        logger.info("Successfully connected to Redis")
        
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        # Redis is optional, so we don't raise
        redis_cache.client = None


async def close_redis_connection() -> None:
    """Close Redis connection."""
    if redis_cache.client:
        await redis_cache.client.close()
        logger.info("Redis connection closed")


def get_redis() -> Optional[Redis]:
    """Get Redis client instance."""
    return redis_cache.client


async def cache_get(key: str) -> Optional[Any]:
    """Get value from cache."""
    if not redis_cache.client:
        return None
    
    try:
        value = await redis_cache.client.get(key)
        if value:
            return json.loads(value)
        return None
    except Exception as e:
        logger.warning(f"Cache get error for {key}: {e}")
        return None


async def cache_set(
    key: str, 
    value: Any, 
    ttl: Optional[int] = None
) -> bool:
    """Set value in cache with optional TTL."""
    if not redis_cache.client:
        return False
    
    try:
        ttl = ttl or settings.REDIS_CACHE_TTL
        await redis_cache.client.setex(
            key,
            timedelta(seconds=ttl),
            json.dumps(value, default=str)
        )
        return True
    except Exception as e:
        logger.warning(f"Cache set error for {key}: {e}")
        return False


async def cache_delete(key: str) -> bool:
    """Delete value from cache."""
    if not redis_cache.client:
        return False
    
    try:
        await redis_cache.client.delete(key)
        return True
    except Exception as e:
        logger.warning(f"Cache delete error for {key}: {e}")
        return False


async def cache_delete_pattern(pattern: str) -> int:
    """Delete all keys matching pattern."""
    if not redis_cache.client:
        return 0
    
    try:
        keys = []
        async for key in redis_cache.client.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            await redis_cache.client.delete(*keys)
        return len(keys)
    except Exception as e:
        logger.warning(f"Cache delete pattern error for {pattern}: {e}")
        return 0


async def cache_get_or_set(
    key: str,
    getter_func,
    ttl: Optional[int] = None
) -> Any:
    """Get from cache or compute and cache value."""
    # Try cache first
    cached = await cache_get(key)
    if cached is not None:
        return cached
    
    # Compute value
    value = await getter_func() if callable(getter_func) else getter_func
    
    # Cache it
    await cache_set(key, value, ttl)
    
    return value


# Rate limiting helpers
async def rate_limit_check(
    key: str,
    max_requests: int = None,
    window_seconds: int = None
) -> tuple[bool, int]:
    """
    Check rate limit for a key.
    Returns (is_allowed, remaining_requests).
    """
    if not redis_cache.client:
        return True, max_requests or settings.RATE_LIMIT_REQUESTS
    
    max_requests = max_requests or settings.RATE_LIMIT_REQUESTS
    window_seconds = window_seconds or settings.RATE_LIMIT_WINDOW
    
    try:
        current = await redis_cache.client.incr(key)
        
        if current == 1:
            await redis_cache.client.expire(key, window_seconds)
        
        remaining = max(0, max_requests - current)
        is_allowed = current <= max_requests
        
        return is_allowed, remaining
        
    except Exception as e:
        logger.warning(f"Rate limit check error for {key}: {e}")
        return True, max_requests


# Session management
async def store_session(user_id: str, session_data: dict, ttl: int = 86400) -> bool:
    """Store user session data."""
    key = f"session:{user_id}"
    return await cache_set(key, session_data, ttl)


async def get_session(user_id: str) -> Optional[dict]:
    """Get user session data."""
    key = f"session:{user_id}"
    return await cache_get(key)


async def delete_session(user_id: str) -> bool:
    """Delete user session."""
    key = f"session:{user_id}"
    return await cache_delete(key)
