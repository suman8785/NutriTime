"""
MongoDB Database Connection and Management
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import IndexModel, ASCENDING, DESCENDING
import logging
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class MongoDB:
    """MongoDB connection manager."""
    
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


mongodb = MongoDB()


async def connect_to_mongodb() -> None:
    """Establish connection to MongoDB."""
    try:
        logger.info(f"Connecting to MongoDB at {settings.MONGODB_URL}")
        mongodb.client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            maxPoolSize=50,
            minPoolSize=10,
            serverSelectionTimeoutMS=5000
        )
        mongodb.db = mongodb.client[settings.MONGODB_DB_NAME]
        
        # Verify connection
        await mongodb.client.admin.command("ping")
        logger.info("Successfully connected to MongoDB")
        
        # Create indexes
        await create_indexes()
        
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise


async def close_mongodb_connection() -> None:
    """Close MongoDB connection."""
    if mongodb.client:
        mongodb.client.close()
        logger.info("MongoDB connection closed")


async def create_indexes() -> None:
    """Create database indexes for optimal query performance."""
    from pymongo.errors import OperationFailure
    
    async def safe_create_indexes(collection, indexes):
        """Create indexes ignoring conflicts with existing ones."""
        for index in indexes:
            try:
                await collection.create_indexes([index])
            except OperationFailure as e:
                if "IndexKeySpecsConflict" in str(e) or e.code == 86:
                    logger.warning(f"Index already exists (skipping): {e}")
                else:
                    raise
    
    try:
        # Users collection indexes
        await safe_create_indexes(mongodb.db.users, [
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("created_at", DESCENDING)]),
        ])
        
        # Diet plans collection indexes
        await safe_create_indexes(mongodb.db.diet_plans, [
            IndexModel([("user_id", ASCENDING), ("date", DESCENDING)]),
            IndexModel([("user_id", ASCENDING), ("week_start", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
        ])
        
        # Meals collection indexes
        await safe_create_indexes(mongodb.db.meals, [
            IndexModel([("user_id", ASCENDING), ("date", ASCENDING), ("meal_type", ASCENDING)]),
            IndexModel([("user_id", ASCENDING), ("scheduled_time", ASCENDING)]),
            IndexModel([("status", ASCENDING)]),
        ])
        
        # Health scores collection indexes
        await safe_create_indexes(mongodb.db.health_scores, [
            IndexModel([("user_id", ASCENDING), ("date", DESCENDING)]),
        ])
        
        # Meal logs collection indexes
        await safe_create_indexes(mongodb.db.meal_logs, [
            IndexModel([("user_id", ASCENDING), ("timestamp", DESCENDING)]),
            IndexModel([("meal_id", ASCENDING)]),
        ])
        
        # Notifications collection indexes
        await safe_create_indexes(mongodb.db.notifications, [
            IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("user_id", ASCENDING), ("read", ASCENDING)]),
        ])
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create indexes: {e}")
        # Don't raise - allow app to start even if indexes fail
        logger.warning("Continuing without some indexes")


def get_database() -> AsyncIOMotorDatabase:
    """Get database instance."""
    if mongodb.db is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongodb first.")
    return mongodb.db


def get_collection(name: str):
    """Get a collection by name."""
    db = get_database()
    return db[name]
