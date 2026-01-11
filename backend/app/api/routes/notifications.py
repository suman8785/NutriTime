"""
Notifications Routes
Handles notification preferences and Web Push/Email notifications.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
import logging

from app.db.mongodb import get_collection
from app.db.models.user import UserInDB
from app.api.deps import get_current_active_user
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


class PushSubscription(BaseModel):
    """Web Push subscription from browser."""
    endpoint: str
    keys: dict


class NotificationPreferences(BaseModel):
    """User notification preferences."""
    push_enabled: bool = True
    email_enabled: bool = True
    meal_reminders: bool = True
    missed_meal_alerts: bool = True
    daily_summary: bool = True
    weekly_report: bool = True
    reminder_minutes_before: int = 15


class Notification(BaseModel):
    """Notification object."""
    id: Optional[str] = None
    user_id: str
    title: str
    body: str
    type: str  # meal_reminder, missed_alert, score_update, etc.
    data: dict = {}
    read: bool = False
    created_at: datetime = None


@router.post("/subscribe")
async def subscribe_push(
    subscription: PushSubscription,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Subscribe to Web Push notifications.
    
    Saves the push subscription for sending browser notifications.
    """
    
    subscriptions = get_collection("push_subscriptions")
    
    # Check if already subscribed
    existing = await subscriptions.find_one({
        "user_id": str(user.id),
        "endpoint": subscription.endpoint
    })
    
    if existing:
        return {"message": "Already subscribed", "id": str(existing["_id"])}
    
    # Save subscription
    sub_doc = {
        "user_id": str(user.id),
        "endpoint": subscription.endpoint,
        "keys": subscription.keys,
        "created_at": datetime.utcnow(),
        "active": True
    }
    
    result = await subscriptions.insert_one(sub_doc)
    
    logger.info(f"Push subscription added for user {user.email}")
    
    return {
        "message": "Successfully subscribed to push notifications",
        "id": str(result.inserted_id)
    }


@router.delete("/subscribe")
async def unsubscribe_push(
    endpoint: str,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Unsubscribe from Web Push notifications.
    """
    
    subscriptions = get_collection("push_subscriptions")
    
    result = await subscriptions.delete_one({
        "user_id": str(user.id),
        "endpoint": endpoint
    })
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found"
        )
    
    return {"message": "Successfully unsubscribed"}


@router.get("/preferences", response_model=NotificationPreferences)
async def get_preferences(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get user's notification preferences.
    """
    
    prefs_collection = get_collection("notification_preferences")
    
    prefs = await prefs_collection.find_one({"user_id": str(user.id)})
    
    if not prefs:
        # Return defaults
        return NotificationPreferences()
    
    return NotificationPreferences(**prefs)


@router.put("/preferences")
async def update_preferences(
    preferences: NotificationPreferences,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Update notification preferences.
    """
    
    prefs_collection = get_collection("notification_preferences")
    
    await prefs_collection.update_one(
        {"user_id": str(user.id)},
        {"$set": {
            **preferences.dict(),
            "updated_at": datetime.utcnow()
        }},
        upsert=True
    )
    
    return {"message": "Preferences updated successfully"}


@router.get("/list")
async def get_notifications(
    unread_only: bool = False,
    limit: int = 20,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get user's notifications.
    """
    
    notifications = get_collection("notifications")
    
    query = {"user_id": str(user.id)}
    if unread_only:
        query["read"] = False
    
    notifs = await notifications.find(query).sort(
        "created_at", -1
    ).limit(limit).to_list(limit)
    
    return {
        "notifications": [
            {
                "id": str(n["_id"]),
                "title": n.get("title"),
                "body": n.get("body"),
                "type": n.get("type"),
                "read": n.get("read", False),
                "created_at": n.get("created_at")
            }
            for n in notifs
        ],
        "unread_count": await notifications.count_documents({
            "user_id": str(user.id),
            "read": False
        })
    }


@router.post("/mark-read/{notification_id}")
async def mark_as_read(
    notification_id: str,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Mark a notification as read.
    """
    
    from bson import ObjectId
    
    notifications = get_collection("notifications")
    
    result = await notifications.update_one(
        {"_id": ObjectId(notification_id), "user_id": str(user.id)},
        {"$set": {"read": True, "read_at": datetime.utcnow()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    return {"message": "Marked as read"}


@router.post("/mark-all-read")
async def mark_all_read(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Mark all notifications as read.
    """
    
    notifications = get_collection("notifications")
    
    result = await notifications.update_many(
        {"user_id": str(user.id), "read": False},
        {"$set": {"read": True, "read_at": datetime.utcnow()}}
    )
    
    return {
        "message": "All notifications marked as read",
        "count": result.modified_count
    }


@router.get("/vapid-key")
async def get_vapid_public_key():
    """
    Get VAPID public key for Web Push subscription.
    """
    
    if not settings.VAPID_PUBLIC_KEY:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Web Push not configured"
        )
    
    return {"publicKey": settings.VAPID_PUBLIC_KEY}


# Notification creation helper (used by other services)
async def create_notification(
    user_id: str,
    title: str,
    body: str,
    notification_type: str,
    data: dict = None
) -> str:
    """
    Create and store a notification.
    
    Also triggers push notification if subscribed.
    """
    
    notifications = get_collection("notifications")
    
    notif = {
        "user_id": user_id,
        "title": title,
        "body": body,
        "type": notification_type,
        "data": data or {},
        "read": False,
        "created_at": datetime.utcnow()
    }
    
    result = await notifications.insert_one(notif)
    
    # TODO: Trigger push notification via background task
    # await send_push_notification(user_id, title, body, data)
    
    return str(result.inserted_id)


async def create_meal_reminder(
    user_id: str,
    meal_type: str,
    scheduled_time: str
):
    """Create a meal reminder notification."""
    
    return await create_notification(
        user_id=user_id,
        title=f"⏰ {meal_type.replace('_', ' ').title()} Time!",
        body=f"Your {meal_type.replace('_', ' ')} is scheduled for {scheduled_time}. Time to eat!",
        notification_type="meal_reminder",
        data={"meal_type": meal_type, "scheduled_time": scheduled_time}
    )


async def create_missed_meal_alert(
    user_id: str,
    meal_type: str,
    risk_level: str,
    warning: str
):
    """Create a missed meal alert notification."""
    
    emoji = "🚨" if risk_level == "high" else "⚠️"
    
    return await create_notification(
        user_id=user_id,
        title=f"{emoji} Missed {meal_type.replace('_', ' ').title()}",
        body=warning[:100],
        notification_type="missed_alert",
        data={"meal_type": meal_type, "risk_level": risk_level}
    )
