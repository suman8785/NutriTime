"""Database package initialization."""

from app.db.mongodb import (
    connect_to_mongodb,
    close_mongodb_connection,
    get_database,
    get_collection,
    mongodb
)
from app.db.redis import (
    connect_to_redis,
    close_redis_connection,
    get_redis,
    cache_get,
    cache_set,
    cache_delete,
    redis_cache
)

__all__ = [
    "connect_to_mongodb",
    "close_mongodb_connection",
    "get_database",
    "get_collection",
    "mongodb",
    "connect_to_redis",
    "close_redis_connection",
    "get_redis",
    "cache_get",
    "cache_set",
    "cache_delete",
    "redis_cache"
]
