"""
Health Score Routes
Handles health credit score retrieval and insights.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime, date, timedelta
import logging

from app.db.models.user import UserInDB
from app.db.models.health_score import HealthScoreResponse, WeeklyScoreSummary
from app.api.deps import get_current_active_user
from app.services.health_score import get_health_score_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/current", response_model=HealthScoreResponse)
async def get_current_score(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get current health credit score with insights.
    
    Returns:
    - Current score (0-100)
    - Tier (Gold, Silver, Bronze, Needs Attention)
    - Streak days
    - Today's changes
    - Personalized insights
    - Motivational message
    """
    
    score_service = get_health_score_service()
    return await score_service.get_user_score(str(user.id))


@router.get("/weekly-summary", response_model=WeeklyScoreSummary)
async def get_weekly_summary(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get detailed weekly health score summary.
    
    Includes:
    - Score progression
    - Meal adherence stats
    - Recovery rate
    - Best day
    - Achievements
    - Areas for improvement
    """
    
    score_service = get_health_score_service()
    return await score_service.get_weekly_summary(str(user.id))


@router.get("/history")
async def get_score_history(
    days: int = 30,
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get health score history over time.
    """
    
    from app.db.mongodb import get_collection
    
    changes_collection = get_collection("score_changes")
    start_date = datetime.utcnow() - timedelta(days=days)
    
    changes = await changes_collection.find({
        "user_id": str(user.id),
        "timestamp": {"$gte": start_date}
    }).sort("timestamp", 1).to_list(500)
    
    # Group by date and calculate daily scores
    daily_data = {}
    
    for change in changes:
        date_str = change["timestamp"].date().isoformat()
        if date_str not in daily_data:
            daily_data[date_str] = {
                "date": date_str,
                "changes": [],
                "total_change": 0
            }
        
        daily_data[date_str]["changes"].append({
            "type": change.get("change_type"),
            "points": change.get("points", 0),
            "reason": change.get("reason")
        })
        daily_data[date_str]["total_change"] += change.get("points", 0)
    
    return {
        "days_requested": days,
        "data_points": len(daily_data),
        "history": list(daily_data.values())
    }


@router.get("/breakdown")
async def get_score_breakdown(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get detailed breakdown of how score is calculated.
    """
    
    from app.db.mongodb import get_collection
    from app.db.models.health_score import SCORE_RULES
    
    # Get recent changes grouped by type
    changes_collection = get_collection("score_changes")
    week_ago = datetime.utcnow() - timedelta(days=7)
    
    changes = await changes_collection.find({
        "user_id": str(user.id),
        "timestamp": {"$gte": week_ago}
    }).to_list(200)
    
    # Group by change type
    by_type = {}
    for change in changes:
        change_type = change.get("change_type", "unknown")
        if change_type not in by_type:
            by_type[change_type] = {
                "count": 0,
                "total_points": 0,
                "examples": []
            }
        by_type[change_type]["count"] += 1
        by_type[change_type]["total_points"] += change.get("points", 0)
        if len(by_type[change_type]["examples"]) < 3:
            by_type[change_type]["examples"].append(change.get("reason", ""))
    
    # Add rules info
    breakdown = []
    for change_type, data in by_type.items():
        rule = SCORE_RULES.get(change_type, {})
        breakdown.append({
            "type": change_type,
            "base_points": rule.get("points", 0),
            "count_this_week": data["count"],
            "total_points_this_week": data["total_points"],
            "description": rule.get("description", ""),
            "examples": data["examples"]
        })
    
    return {
        "period": "last_7_days",
        "breakdown": breakdown,
        "rules_explanation": {
            "positive_actions": [
                "Meal on time: +3 points (max 15/day)",
                "Recovery meal taken: +5 points",
                "Consistency bonus: +10 points (weekly)",
                "Streak bonus: +5 points (at milestones)"
            ],
            "negative_actions": [
                "Meal delayed: -1 point",
                "Meal missed: -2 points",
                "Recovery ignored: -5 points (main penalty)",
                "Weekly decay: -2 points (if inactive)"
            ],
            "philosophy": "The scoring is designed to encourage recovery and consistency, not punish occasional misses."
        }
    }


@router.get("/leaderboard")
async def get_leaderboard(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Get anonymized leaderboard (optional feature).
    
    Shows user's rank compared to others with similar conditions.
    """
    
    from app.db.mongodb import get_collection
    
    # Get user's diseases for filtering
    user_diseases = [d.disease_type.value for d in user.diseases]
    
    scores_collection = get_collection("health_scores")
    
    # Get top scorers (anonymized)
    pipeline = [
        {"$sort": {"current_score": -1}},
        {"$limit": 100},
        {"$project": {
            "score": "$current_score",
            "tier": 1,
            "streak_days": 1
        }}
    ]
    
    top_scores = await scores_collection.aggregate(pipeline).to_list(100)
    
    # Find user's rank
    user_score_doc = await scores_collection.find_one({"user_id": str(user.id)})
    user_score = user_score_doc.get("current_score", 70) if user_score_doc else 70
    
    rank = 1
    for score in top_scores:
        if score.get("score", 0) > user_score:
            rank += 1
    
    return {
        "your_rank": rank,
        "total_users": len(top_scores),
        "your_score": user_score,
        "top_10_average": sum(s.get("score", 0) for s in top_scores[:10]) / min(10, len(top_scores)) if top_scores else 70,
        "percentile": round((1 - rank / max(len(top_scores), 1)) * 100, 1)
    }


@router.post("/check-bonuses")
async def check_and_award_bonuses(
    user: UserInDB = Depends(get_current_active_user)
):
    """
    Check and award any applicable bonuses.
    
    Called periodically to check for streak and consistency bonuses.
    """
    
    score_service = get_health_score_service()
    bonuses = await score_service.check_and_award_bonuses(str(user.id))
    
    if bonuses:
        return {
            "bonuses_awarded": len(bonuses),
            "details": [
                {
                    "type": b.change_type.value,
                    "points": b.points,
                    "reason": b.reason
                }
                for b in bonuses
            ]
        }
    
    return {
        "bonuses_awarded": 0,
        "message": "No new bonuses available yet. Keep going!"
    }
