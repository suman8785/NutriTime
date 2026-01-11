"""
Diet Plan Routes
Handles diet plan generation and management.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from datetime import datetime, date, timedelta
from typing import Optional, List
import logging

from app.db.mongodb import get_collection
from app.db.redis import cache_get, cache_set, cache_delete
from app.db.models.user import UserInDB
from app.db.models.diet_plan import (
    WeeklyDietPlan, DailyPlan, DietPlanRequest
)
from app.api.deps import get_current_active_user, get_onboarded_user
from app.services.diet_engine import get_diet_engine

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/generate", response_model=WeeklyDietPlan)
async def generate_diet_plan(
    request: DietPlanRequest = None,
    user: UserInDB = Depends(get_onboarded_user)
):
    """
    Generate a new 7-day diet plan for the user.
    
    - Plan is personalized based on user's diseases and preferences
    - Meal timings are disease-specific
    - Foods are selected from Indian cuisine
    """
    
    if not user.diseases:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please add your health conditions before generating a diet plan"
        )
    
    # Determine start date
    start_date = request.start_date if request and request.start_date else date.today()
    
    # Check for existing plan
    if not (request and request.regenerate_existing):
        diet_plans = get_collection("diet_plans")
        existing = await diet_plans.find_one({
            "user_id": str(user.id),
            "week_start": {"$lte": start_date.isoformat()},
            "week_end": {"$gte": start_date.isoformat()}
        })
        
        if existing:
            existing["id"] = str(existing["_id"])
            return WeeklyDietPlan(**existing)
    
    # Generate new plan
    diet_engine = get_diet_engine()
    plan = diet_engine.generate_weekly_plan(user, start_date)
    
    # Save to database
    # Save to database
    diet_plans = get_collection("diet_plans")
    
    # Convert to dict and handle date serialization for MongoDB
    from fastapi.encoders import jsonable_encoder
    plan_dict = jsonable_encoder(plan)
    
    # Remove id if None so MongoDB generates it
    if "id" in plan_dict and plan_dict["id"] is None:
        del plan_dict["id"]
        
    result = await diet_plans.insert_one(plan_dict)
    plan_dict["id"] = str(result.inserted_id)
    
    # Invalidate cache
    await cache_delete(f"diet_plan:{user.id}")
    
    logger.info(f"Generated diet plan for user {user.email}")
    
    return WeeklyDietPlan(**plan_dict)


@router.get("/current", response_model=WeeklyDietPlan)
async def get_current_plan(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get user's current active diet plan.
    """
    
    # Try cache first
    cache_key = f"diet_plan:{user.id}"
    cached = await cache_get(cache_key)
    if cached:
        return WeeklyDietPlan(**cached)
    
    diet_plans = get_collection("diet_plans")
    today = date.today().isoformat()
    
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today},
        "week_end": {"$gte": today}
    })
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active diet plan found. Please generate a new plan."
        )
    
    plan["id"] = str(plan["_id"])
    
    # Cache for 1 hour
    await cache_set(cache_key, plan, ttl=3600)
    
    return WeeklyDietPlan(**plan)


@router.get("/today", response_model=DailyPlan)
async def get_today_plan(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get today's diet plan with all meals.
    """
    
    diet_plans = get_collection("diet_plans")
    today = date.today()
    
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today.isoformat()},
        "week_end": {"$gte": today.isoformat()}
    })
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active diet plan found"
        )
    
    # Find today's plan
    for day in plan.get("days", []):
        if day.get("date") == today.isoformat():
            return DailyPlan(**day)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Today's plan not found in weekly plan"
    )


@router.get("/day/{date_str}", response_model=DailyPlan)
async def get_day_plan(
    date_str: str,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get diet plan for a specific date.
    
    - **date_str**: Date in YYYY-MM-DD format
    """
    
    try:
        target_date = date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    
    diet_plans = get_collection("diet_plans")
    
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": date_str},
        "week_end": {"$gte": date_str}
    })
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No diet plan found for {date_str}"
        )
    
    for day in plan.get("days", []):
        if day.get("date") == date_str:
            return DailyPlan(**day)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Day plan not found for {date_str}"
    )


@router.get("/history")
async def get_plan_history(
    limit: int = Query(4, ge=1, le=12),
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get user's diet plan history.
    """
    
    diet_plans = get_collection("diet_plans")
    
    plans = await diet_plans.find(
        {"user_id": str(user.id)}
    ).sort("week_start", -1).limit(limit).to_list(limit)
    
    return {
        "plans": [
            {
                "id": str(p["_id"]),
                "week_start": p["week_start"],
                "week_end": p["week_end"],
                "disease_codes": p.get("disease_codes", []),
                "created_at": p.get("created_at")
            }
            for p in plans
        ]
    }


@router.delete("/{plan_id}")
async def delete_plan(
    plan_id: str,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Delete a diet plan.
    """
    
    from bson import ObjectId
    
    diet_plans = get_collection("diet_plans")
    
    result = await diet_plans.delete_one({
        "_id": ObjectId(plan_id),
        "user_id": str(user.id)
    })
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plan not found or unauthorized"
        )
    
    # Invalidate cache
    await cache_delete(f"diet_plan:{user.id}")
    
    return {"message": "Plan deleted successfully"}
