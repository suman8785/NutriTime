"""
Meal Routes
Handles meal logging, missed meal detection, and recovery.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from datetime import datetime, date, timedelta
from typing import Optional, List
import logging

from app.db.mongodb import get_collection
from app.db.redis import cache_delete
from app.db.models.user import UserInDB
from app.db.models.disease import MealType
from app.db.models.diet_plan import (
    MealPlan, MealLog, MealStatus, MissedMealAlert,
    RecoveryMealPlan, MealCompletionRequest, 
    MealMissedRequest, RecoveryChoiceRequest
)
from app.api.deps import get_current_active_user
from app.services.meal_detector import get_meal_detector, get_reeval_engine
from app.services.health_score import get_health_score_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/complete")
async def complete_meal(
    request: MealCompletionRequest,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Mark a meal as completed.
    
    - Records the actual time eaten
    - Calculates delay if any
    - Updates Health Credit Score
    """
    
    meal_logs = get_collection("meal_logs")
    diet_plans = get_collection("diet_plans")
    
    # Get the meal from diet plan
    today = date.today().isoformat()
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today},
        "week_end": {"$gte": today}
    })
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active diet plan found"
        )
    
    # Find the meal
    meal_found = None
    for day in plan.get("days", []):
        for meal in day.get("meals", []):
            if meal.get("id") == request.meal_id or meal.get("meal_type") == request.meal_id:
                meal_found = meal
                break
    
    if not meal_found:
        # Try to find by meal_type for today
        for day in plan.get("days", []):
            if day.get("date") == today:
                for meal in day.get("meals", []):
                    if meal.get("meal_type") == request.meal_id:
                        meal_found = meal
                        break
    
    # Calculate delay
    scheduled_time = meal_found.get("scheduled_time", "12:00") if meal_found else "12:00"
    actual_time = request.actual_time
    
    delay_minutes = 0
    try:
        scheduled = datetime.strptime(scheduled_time, "%H:%M")
        actual = datetime.strptime(actual_time, "%H:%M")
        delay_minutes = max(0, int((actual - scheduled).total_seconds() / 60))
    except:
        pass
    
    # Determine status
    if delay_minutes <= 30:
        meal_status = MealStatus.COMPLETED
    else:
        meal_status = MealStatus.DELAYED
    
    # Create meal log
    meal_log = MealLog(
        user_id=str(user.id),
        diet_plan_id=str(plan["_id"]),
        meal_id=request.meal_id,
        meal_type=MealType(meal_found.get("meal_type", "lunch")) if meal_found else MealType.LUNCH,
        scheduled_time=scheduled_time,
        actual_time=actual_time,
        status=meal_status,
        delay_minutes=delay_minutes,
        foods_eaten=request.foods_eaten,
        foods_skipped=request.foods_skipped,
        user_notes=request.notes,
        energy_level=request.energy_level,
        mood=request.mood,
        symptoms=request.symptoms,
        created_at=datetime.utcnow()
    )
    
    # Save log
    result = await meal_logs.insert_one(meal_log.dict())
    
    # Update health score
    score_service = get_health_score_service()
    new_score, change = await score_service.record_meal_event(str(user.id), meal_log)
    
    # Update user stats
    users_collection = get_collection("users")
    from bson import ObjectId
    await users_collection.update_one(
        {"_id": ObjectId(user.id)},
        {"$inc": {"total_meals_logged": 1}}
    )
    
    logger.info(f"Meal completed by {user.email}: {meal_log.meal_type}")
    
    return {
        "message": "Meal logged successfully",
        "log_id": str(result.inserted_id),
        "status": meal_status.value,
        "delay_minutes": delay_minutes,
        "score_change": {
            "type": change.change_type.value,
            "points": change.points,
            "new_score": new_score
        }
    }


@router.post("/missed")
async def report_missed_meal(
    request: MealMissedRequest,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Report a missed meal and get recovery options.
    
    - Creates alert with disease-specific warning
    - Returns recovery options
    - Optionally triggers plan re-evaluation
    """
    
    diet_plans = get_collection("diet_plans")
    alerts_collection = get_collection("meal_alerts")
    
    # Get today's plan
    today = date.today().isoformat()
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today},
        "week_end": {"$gte": today}
    })
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active diet plan found"
        )
    
    # Find meal and remaining meals
    meal_found = None
    remaining_meals = []
    in_remaining = False
    
    for day in plan.get("days", []):
        if day.get("date") == today:
            for meal in day.get("meals", []):
                if meal.get("meal_type") == request.meal_id or meal.get("id") == request.meal_id:
                    meal_found = MealPlan(**meal)
                    in_remaining = True
                elif in_remaining:
                    remaining_meals.append(MealPlan(**meal))
    
    if not meal_found:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meal not found in today's plan"
        )
    
    # Create missed meal alert
    detector = get_meal_detector()
    meal_found.id = request.meal_id
    status_result, alert = await detector._create_missed_alert(
        user, 
        meal_found, 
        60  # Assume 1 hour delay
    )
    
    # Save alert
    if alert:
        alert_dict = alert.dict()
        result = await alerts_collection.insert_one(alert_dict)
        alert.id = str(result.inserted_id)
    
    # Log the missed meal
    meal_logs = get_collection("meal_logs")
    meal_log = MealLog(
        user_id=str(user.id),
        diet_plan_id=str(plan["_id"]),
        meal_id=request.meal_id,
        meal_type=meal_found.meal_type,
        scheduled_time=meal_found.scheduled_time,
        status=MealStatus.MISSED,
        delay_minutes=60,
        user_notes=request.reason,
        created_at=datetime.utcnow()
    )
    await meal_logs.insert_one(meal_log.dict())
    
    # Update health score (will get recovery bonus if they take recovery)
    score_service = get_health_score_service()
    new_score, change = await score_service.record_meal_event(str(user.id), meal_log)
    
    logger.info(f"Missed meal reported by {user.email}: {meal_found.meal_type}")
    
    return {
        "alert": alert.dict() if alert else None,
        "remaining_meals_count": len(remaining_meals),
        "will_take_recovery": request.will_take_recovery,
        "score_impact": {
            "change": change.points,
            "new_score": new_score,
            "message": "Take recovery meal to earn bonus points!"
        }
    }


@router.post("/recovery")
async def choose_recovery(
    request: RecoveryChoiceRequest,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    User chooses recovery option after missed meal.
    
    - Recalculates remaining meals for the day
    - Awards recovery bonus if taken
    - Returns adjusted meal plan
    """
    
    alerts_collection = get_collection("meal_alerts")
    diet_plans = get_collection("diet_plans")
    
    # Get the alert
    from bson import ObjectId
    alert = await alerts_collection.find_one({
        "_id": ObjectId(request.alert_id),
        "user_id": str(user.id)
    })
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    # Get recovery option
    recovery_options = alert.get("recovery_options", [])
    if request.recovery_option_index >= len(recovery_options):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid recovery option"
        )
    
    chosen_option = recovery_options[request.recovery_option_index]
    
    # Get today's plan and remaining meals
    today = date.today().isoformat()
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today},
        "week_end": {"$gte": today}
    })
    
    remaining_meals = []
    missed_meal = None
    
    for day in plan.get("days", []):
        if day.get("date") == today:
            for meal in day.get("meals", []):
                if meal.get("meal_type") == alert.get("meal_type"):
                    missed_meal = MealPlan(**meal)
                elif missed_meal is not None:
                    remaining_meals.append(MealPlan(**meal))
    
    # Re-evaluate if recovery chosen
    recovery_plan = None
    if chosen_option.get("id") in ["recovery_snack", "eat_now", "adjust_next"]:
        reeval = get_reeval_engine()
        recovery_plan = await reeval.recalculate_day(
            user,
            missed_meal,
            chosen_option.get("id"),
            remaining_meals
        )
        
        # Award recovery bonus
        score_service = get_health_score_service()
        new_score, bonus = await score_service.record_recovery_action(
            str(user.id),
            took_recovery=True,
            missed_meal_id=alert.get("meal_id")
        )
    else:
        # Skip entirely - no bonus
        score_service = get_health_score_service()
        new_score, penalty = await score_service.record_recovery_action(
            str(user.id),
            took_recovery=False,
            missed_meal_id=alert.get("meal_id")
        )
    
    # Mark alert as acknowledged
    await alerts_collection.update_one(
        {"_id": ObjectId(request.alert_id)},
        {"$set": {
            "is_acknowledged": True,
            "acknowledged_at": datetime.utcnow(),
            "recovery_choice": chosen_option.get("id")
        }}
    )
    
    logger.info(f"Recovery chosen by {user.email}: {chosen_option.get('id')}")
    
    return {
        "message": "Recovery plan activated",
        "chosen_option": chosen_option,
        "recovery_plan": recovery_plan.dict() if recovery_plan else None,
        "score_update": {
            "new_score": new_score,
            "bonus_earned": chosen_option.get("id") != "skip_entirely"
        }
    }


@router.get("/status/{meal_type}")
async def check_meal_status(
    meal_type: str,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Check status of a specific meal for today.
    
    Returns whether meal is pending, completed, delayed, or missed.
    """
    
    meal_logs = get_collection("meal_logs")
    diet_plans = get_collection("diet_plans")
    
    today = date.today().isoformat()
    
    # Get log for this meal today
    log = await meal_logs.find_one({
        "user_id": str(user.id),
        "meal_type": meal_type,
        "created_at": {
            "$gte": datetime.combine(date.today(), datetime.min.time()),
            "$lte": datetime.combine(date.today(), datetime.max.time())
        }
    })
    
    if log:
        return {
            "meal_type": meal_type,
            "status": log.get("status"),
            "actual_time": log.get("actual_time"),
            "delay_minutes": log.get("delay_minutes", 0),
            "logged": True
        }
    
    # Get scheduled time from plan
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today},
        "week_end": {"$gte": today}
    })
    
    scheduled_time = "12:00"
    if plan:
        for day in plan.get("days", []):
            if day.get("date") == today:
                for meal in day.get("meals", []):
                    if meal.get("meal_type") == meal_type:
                        scheduled_time = meal.get("scheduled_time", "12:00")
                        break
    
    # Check if past scheduled time
    current_time = datetime.now()
    try:
        scheduled = datetime.combine(date.today(), 
            datetime.strptime(scheduled_time, "%H:%M").time())
        if current_time > scheduled + timedelta(hours=1):
            status = "missed"
        elif current_time > scheduled:
            status = "delayed"
        else:
            status = "pending"
    except:
        status = "pending"
    
    return {
        "meal_type": meal_type,
        "status": status,
        "scheduled_time": scheduled_time,
        "logged": False
    }


@router.get("/today-status")
async def get_today_status(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get status of all meals for today.
    """
    
    meal_logs = get_collection("meal_logs")
    diet_plans = get_collection("diet_plans")
    
    today = date.today().isoformat()
    
    # Get today's plan
    plan = await diet_plans.find_one({
        "user_id": str(user.id),
        "week_start": {"$lte": today},
        "week_end": {"$gte": today}
    })
    
    if not plan:
        return {"meals": [], "message": "No active plan"}
    
    # Get all logs for today
    logs = await meal_logs.find({
        "user_id": str(user.id),
        "created_at": {
            "$gte": datetime.combine(date.today(), datetime.min.time()),
            "$lte": datetime.combine(date.today(), datetime.max.time())
        }
    }).to_list(20)
    
    logs_by_type = {log["meal_type"]: log for log in logs}
    
    meal_statuses = []
    for day in plan.get("days", []):
        if day.get("date") == today:
            for meal in day.get("meals", []):
                meal_type = meal.get("meal_type")
                log = logs_by_type.get(meal_type)
                
                if log:
                    meal_statuses.append({
                        "meal_type": meal_type,
                        "scheduled_time": meal.get("scheduled_time"),
                        "status": log.get("status"),
                        "actual_time": log.get("actual_time"),
                        "logged": True
                    })
                else:
                    meal_statuses.append({
                        "meal_type": meal_type,
                        "scheduled_time": meal.get("scheduled_time"),
                        "status": "pending",
                        "logged": False
                    })
    
    # Calculate completion stats
    completed = sum(1 for m in meal_statuses if m["logged"] and m["status"] in ["completed", "delayed"])
    total = len(meal_statuses)
    
    return {
        "date": today,
        "meals": meal_statuses,
        "completed": completed,
        "total": total,
        "completion_rate": round(completed / total * 100, 1) if total > 0 else 0
    }


@router.get("/history")
async def get_meal_history(
    days: int = Query(7, ge=1, le=30),
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get meal history for the past N days.
    """
    
    meal_logs = get_collection("meal_logs")
    
    start_date = datetime.now() - timedelta(days=days)
    
    logs = await meal_logs.find({
        "user_id": str(user.id),
        "created_at": {"$gte": start_date}
    }).sort("created_at", -1).to_list(100)
    
    # Group by date
    by_date = {}
    for log in logs:
        date_str = log["created_at"].date().isoformat()
        if date_str not in by_date:
            by_date[date_str] = []
        by_date[date_str].append({
            "meal_type": log.get("meal_type"),
            "status": log.get("status"),
            "actual_time": log.get("actual_time"),
            "energy_level": log.get("energy_level")
        })
    
    return {
        "days_requested": days,
        "days_with_data": len(by_date),
        "history": by_date
    }


@router.get("/alerts/pending")
async def get_pending_alerts(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get pending (unacknowledged) meal alerts.
    """
    
    alerts_collection = get_collection("meal_alerts")
    
    alerts = await alerts_collection.find({
        "user_id": str(user.id),
        "is_acknowledged": False
    }).sort("detected_at", -1).to_list(10)
    
    return {
        "count": len(alerts),
        "alerts": [
            {
                "id": str(a["_id"]),
                "meal_type": a.get("meal_type"),
                "scheduled_time": a.get("scheduled_time"),
                "risk_level": a.get("risk_level"),
                "warning": a.get("disease_specific_warning"),
                "action": a.get("immediate_action"),
                "recovery_options": a.get("recovery_options", [])
            }
            for a in alerts
        ]
    }
