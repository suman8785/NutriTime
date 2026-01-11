"""
User Routes
Handles user profile, disease management, and preferences.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime, date
from typing import List, Optional
from pydantic import BaseModel, Field
import logging

from app.db.mongodb import get_collection
from app.db.models.user import (
    UserResponse, UserUpdate, UserProfileUpdate,
    DiseaseProfile, UserPreferences, UserInDB
)
from app.db.models.disease import get_all_disease_codes, get_disease_constraints
from app.api.deps import get_current_user, get_current_active_user

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get current user's profile.
    """
    return UserResponse(
        id=str(user.id) if user.id else "",
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        date_of_birth=user.date_of_birth,
        gender=user.gender,
        height_cm=user.height_cm,
        weight_kg=user.weight_kg,
        activity_level=user.activity_level,
        diseases=user.diseases,
        preferences=user.preferences,
        health_score=user.health_score,
        streak_days=user.streak_days,
        is_verified=user.is_verified,
        is_onboarded=user.is_onboarded,
        created_at=user.created_at
    )


@router.patch("/me", response_model=UserResponse)
async def update_user_profile(
    update_data: UserUpdate,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Update current user's basic profile information.
    """
    users_collection = get_collection("users")
    
    # Build update dict with only provided fields
    update_dict = {}
    for field, value in update_data.dict(exclude_unset=True).items():
        if value is not None:
            update_dict[field] = value
    
    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update"
        )
    
    update_dict["updated_at"] = datetime.utcnow()
    
    from bson import ObjectId
    await users_collection.update_one(
        {"_id": ObjectId(user.id)},
        {"$set": update_dict}
    )
    
    # Fetch updated user
    updated_user = await users_collection.find_one({"_id": ObjectId(user.id)})
    updated_user["_id"] = str(updated_user["_id"])
    
    logger.info(f"Profile updated for user: {user.email}")
    
    return UserResponse(**updated_user)


@router.get("/diseases")
async def get_supported_diseases():
    """
    Get list of all supported diseases with their details.
    """
    diseases = []
    for code in get_all_disease_codes():
        constraints = get_disease_constraints(code)
        if constraints:
            diseases.append({
                "code": code,
                "name": constraints.disease_name,
                "description": constraints.description,
                "max_fasting_hours": constraints.max_fasting_hours,
                "meal_count": len(constraints.meal_schedule)
            })
    
    return {"diseases": diseases}


@router.get("/diseases/{disease_code}")
async def get_disease_details(disease_code: str):
    """
    Get detailed information about a specific disease.
    """
    constraints = get_disease_constraints(disease_code)
    
    if not constraints:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Disease '{disease_code}' not found"
        )
    
    return {
        "code": constraints.disease_code,
        "name": constraints.disease_name,
        "description": constraints.description,
        "meal_schedule": [m.dict() for m in constraints.meal_schedule],
        "max_fasting_hours": constraints.max_fasting_hours,
        "high_risk_windows": [w.dict() for w in constraints.high_risk_windows],
        "recommended_foods": constraints.recommended_foods,
        "foods_to_avoid": constraints.foods_to_avoid,
        "foods_to_limit": constraints.foods_to_limit,
        "warning_messages": constraints.warning_messages
    }


@router.post("/me/diseases")
async def add_user_disease(
    disease: DiseaseProfile,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Add a disease to user's profile.
    """
    # Validate disease code
    if not get_disease_constraints(disease.disease_type.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported disease: {disease.disease_type}"
        )
    
    # Check if already added
    existing_diseases = [d.disease_type for d in user.diseases]
    if disease.disease_type in existing_diseases:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Disease already added to profile"
        )
    
    users_collection = get_collection("users")
    
    from bson import ObjectId
    await users_collection.update_one(
        {"_id": ObjectId(user.id)},
        {
            "$push": {"diseases": disease.dict()},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )
    
    logger.info(f"Disease added for user {user.email}: {disease.disease_type}")
    
    return {"message": "Disease added successfully", "disease": disease}


@router.delete("/me/diseases/{disease_type}")
async def remove_user_disease(
    disease_type: str,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Remove a disease from user's profile.
    """
    users_collection = get_collection("users")
    
    from bson import ObjectId
    result = await users_collection.update_one(
        {"_id": ObjectId(user.id)},
        {
            "$pull": {"diseases": {"disease_type": disease_type}},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Disease not found in profile"
        )
    
    logger.info(f"Disease removed for user {user.email}: {disease_type}")
    
    return {"message": "Disease removed successfully"}


@router.put("/me/preferences")
async def update_user_preferences(
    preferences: UserPreferences,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Update user's dietary and notification preferences.
    """
    users_collection = get_collection("users")
    
    from bson import ObjectId
    await users_collection.update_one(
        {"_id": ObjectId(user.id)},
        {
            "$set": {
                "preferences": preferences.dict(),
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    logger.info(f"Preferences updated for user: {user.email}")
    
    return {"message": "Preferences updated successfully", "preferences": preferences}


class OnboardingRequest(BaseModel):
    """Complete onboarding request with all required data."""
    # Profile (required)
    date_of_birth: date
    gender: str
    # Profile (optional)
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    activity_level: Optional[str] = None
    # Diseases
    diseases: List[str] = Field(default_factory=list)
    # Preferences
    dietary_preference: str = "vegetarian"
    allergies: List[str] = Field(default_factory=list)
    # Schedule
    wake_up_time: str = "06:30"
    sleep_time: str = "22:30"


@router.post("/me/onboarding/complete")
async def complete_onboarding(
    data: OnboardingRequest,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Complete user onboarding with all profile data.
    
    This endpoint:
    1. Validates required fields (date_of_birth, gender)
    2. Adds all diseases
    3. Sets preferences
    4. Marks user as onboarded
    5. Returns updated user profile
    """
    from bson import ObjectId
    from app.db.models.user import Gender, DietaryPreference, ActivityLevel
    
    # Validate gender
    try:
        gender_enum = Gender(data.gender)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid gender. Must be one of: male, female, other"
        )
    
    # Validate dietary preference
    try:
        diet_enum = DietaryPreference(data.dietary_preference)
    except ValueError:
        diet_enum = DietaryPreference.VEGETARIAN
    
    # Validate activity level
    activity_enum = ActivityLevel.MODERATE
    if data.activity_level:
        try:
            activity_enum = ActivityLevel(data.activity_level)
        except ValueError:
            pass
    
    # Validate diseases
    valid_diseases = []
    for disease_code in data.diseases:
        constraints = get_disease_constraints(disease_code)
        if constraints:
            valid_diseases.append({
                "disease_type": disease_code,
                "severity": "moderate",
                "on_medication": False,
                "medication_times": []
            })
        else:
            logger.warning(f"Unknown disease code: {disease_code}")
    
    if not valid_diseases:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select at least one valid health condition"
        )
    
    # Build preferences object
    preferences = {
        "dietary_preference": diet_enum.value,
        "allergies": data.allergies,
        "disliked_foods": [],
        "preferred_cuisines": [],
        "wake_up_time": data.wake_up_time,
        "sleep_time": data.sleep_time,
        "notification_enabled": True,
        "email_notifications": True,
        "push_notifications": True
    }
    
    # Build update document
    # Convert date to datetime for MongoDB compatibility
    dob_datetime = datetime.combine(data.date_of_birth, datetime.min.time())
    
    update_doc = {
        "date_of_birth": dob_datetime,
        "gender": gender_enum.value,
        "activity_level": activity_enum.value,
        "diseases": valid_diseases,
        "preferences": preferences,
        "is_onboarded": True,
        "updated_at": datetime.utcnow()
    }
    
    # Add optional fields if provided
    if data.weight_kg:
        update_doc["weight_kg"] = data.weight_kg
    if data.height_cm:
        update_doc["height_cm"] = data.height_cm
    
    users_collection = get_collection("users")
    
    # Update user in database
    await users_collection.update_one(
        {"_id": ObjectId(user.id)},
        {"$set": update_doc}
    )
    
    # Fetch and return updated user
    updated_user = await users_collection.find_one({"_id": ObjectId(user.id)})
    updated_user["id"] = str(updated_user["_id"])
    
    logger.info(f"Onboarding completed for user: {user.email}, diseases: {[d['disease_type'] for d in valid_diseases]}")
    
    return {
        "message": "Onboarding completed successfully",
        "user": UserResponse(**updated_user)
    }


@router.get("/me/stats")
async def get_user_stats(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get user's health statistics summary.
    """
    meal_logs = get_collection("meal_logs")
    
    from bson import ObjectId
    
    # Count meals by status
    pipeline = [
        {"$match": {"user_id": str(user.id)}},
        {"$group": {
            "_id": "$status",
            "count": {"$sum": 1}
        }}
    ]
    
    status_counts = {}
    async for doc in meal_logs.aggregate(pipeline):
        status_counts[doc["_id"]] = doc["count"]
    
    total_meals = sum(status_counts.values())
    completed_meals = status_counts.get("completed", 0)
    missed_meals = status_counts.get("missed", 0)
    
    adherence_rate = (completed_meals / total_meals * 100) if total_meals > 0 else 0
    
    return {
        "health_score": user.health_score,
        "streak_days": user.streak_days,
        "total_meals_logged": total_meals,
        "meals_completed": completed_meals,
        "meals_missed": missed_meals,
        "adherence_rate": round(adherence_rate, 1),
        "diseases_count": len(user.diseases),
        "member_since": user.created_at
    }
