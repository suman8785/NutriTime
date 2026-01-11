"""
Health Score Engine
Calculates and updates health credit score based on meal adherence and consistency.
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

# Score configuration based on behavioral psychology
SCORE_CONFIG = {
    "base_score": 70,
    "min_score": 0,
    "max_score": 100,
    
    # Points for actions
    "meal_on_time": 3,
    "meal_within_window": 2,
    "meal_late": 1,
    "meal_missed": -5,
    
    # Streaks
    "streak_bonus_per_day": 1,
    "max_streak_bonus": 10,
    
    # Penalties
    "consecutive_miss_penalty": -3,
    
    # Recovery
    "recovery_meal_bonus": 2
}

# Score tiers
SCORE_TIERS = {
    "excellent": {"min": 90, "max": 100, "label": "Excellent", "color": "#22C55E"},
    "good": {"min": 75, "max": 89, "label": "Good", "color": "#84CC16"},
    "fair": {"min": 60, "max": 74, "label": "Fair", "color": "#EAB308"},
    "needs_improvement": {"min": 40, "max": 59, "label": "Needs Improvement", "color": "#F97316"},
    "at_risk": {"min": 0, "max": 39, "label": "At Risk", "color": "#EF4444"}
}


class HealthScoreEngine:
    """Engine for calculating and updating health credit scores."""
    
    def __init__(self):
        self.config = SCORE_CONFIG
        self.tiers = SCORE_TIERS
    
    def get_tier(self, score: float) -> Dict:
        """Get the tier for a given score."""
        score = max(0, min(100, score))
        
        for tier_key, tier_info in self.tiers.items():
            if tier_info["min"] <= score <= tier_info["max"]:
                return {
                    "key": tier_key,
                    "label": tier_info["label"],
                    "color": tier_info["color"],
                    "min": tier_info["min"],
                    "max": tier_info["max"]
                }
        
        return {
            "key": "unknown",
            "label": "Unknown",
            "color": "#6B7280",
            "min": 0,
            "max": 100
        }
    
    def calculate_meal_points(
        self,
        meal_status: str,
        scheduled_time: str,
        actual_time: Optional[str],
        window_start: str,
        window_end: str
    ) -> Tuple[int, str]:
        """
        Calculate points for a meal log.
        
        Returns: (points, reason)
        """
        if meal_status == "skipped" or meal_status == "missed":
            return (self.config["meal_missed"], "Meal missed")
        
        if meal_status == "completed" and actual_time:
            # Parse times
            actual = self._parse_time(actual_time)
            scheduled = self._parse_time(scheduled_time)
            start = self._parse_time(window_start)
            end = self._parse_time(window_end)
            
            if actual and scheduled:
                # On time (within 10 mins of scheduled)
                diff_mins = abs((actual - scheduled).total_seconds() / 60)
                if diff_mins <= 10:
                    return (self.config["meal_on_time"], "Meal on time - great job!")
                
                # Within window
                if actual >= start and actual <= end:
                    return (self.config["meal_within_window"], "Meal within time window")
                
                # Late but completed
                return (self.config["meal_late"], "Meal completed (late)")
        
        return (0, "No score change")
    
    def _parse_time(self, time_str: str) -> Optional[datetime]:
        """Parse time string to datetime."""
        try:
            if "T" in time_str:
                return datetime.fromisoformat(time_str)
            else:
                today = date.today()
                parts = time_str.split(":")
                return datetime(today.year, today.month, today.day, int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            return None
    
    def calculate_streak_bonus(self, streak_days: int) -> int:
        """Calculate bonus points for maintaining a streak."""
        bonus = min(streak_days * self.config["streak_bonus_per_day"], self.config["max_streak_bonus"])
        return bonus
    
    def calculate_daily_score(
        self,
        meals_completed: int,
        meals_on_time: int,
        meals_missed: int,
        total_meals: int,
        streak_days: int
    ) -> Dict:
        """
        Calculate daily score summary.
        
        Returns breakdown of points earned/lost.
        """
        points = 0
        breakdown = []
        
        # Points for on-time meals
        on_time_points = meals_on_time * self.config["meal_on_time"]
        if on_time_points > 0:
            points += on_time_points
            breakdown.append({"type": "earn", "points": on_time_points, "reason": f"{meals_on_time} meals on time"})
        
        # Points for other completed meals
        other_completed = meals_completed - meals_on_time
        if other_completed > 0:
            other_points = other_completed * self.config["meal_within_window"]
            points += other_points
            breakdown.append({"type": "earn", "points": other_points, "reason": f"{other_completed} meals completed"})
        
        # Penalty for missed meals
        if meals_missed > 0:
            miss_penalty = meals_missed * self.config["meal_missed"]
            points += miss_penalty
            breakdown.append({"type": "lose", "points": miss_penalty, "reason": f"{meals_missed} meals missed"})
        
        # Streak bonus
        streak_bonus = self.calculate_streak_bonus(streak_days)
        if streak_bonus > 0:
            points += streak_bonus
            breakdown.append({"type": "earn", "points": streak_bonus, "reason": f"{streak_days}-day streak bonus"})
        
        return {
            "total_points": points,
            "breakdown": breakdown,
            "adherence_rate": (meals_completed / total_meals * 100) if total_meals > 0 else 0
        }
    
    async def update_user_score(
        self,
        user_id: str,
        points_change: int,
        reason: str,
        db_collection
    ) -> Dict:
        """
        Update user's health score in database.
        
        Returns updated score info.
        """
        from bson import ObjectId
        
        # Get current user
        user = await db_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return {"error": "User not found"}
        
        current_score = user.get("health_score", 70)
        new_score = max(0, min(100, current_score + points_change))
        
        # Update user
        await db_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "health_score": new_score,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        tier = self.get_tier(new_score)
        
        logger.info(f"Updated health score for user {user_id}: {current_score} -> {new_score} ({reason})")
        
        return {
            "previous_score": current_score,
            "new_score": new_score,
            "points_change": points_change,
            "reason": reason,
            "tier": tier
        }
    
    async def update_streak(
        self,
        user_id: str,
        completed_today: bool,
        db_collection
    ) -> Dict:
        """
        Update user's streak based on today's meal completion.
        
        Returns updated streak info.
        """
        from bson import ObjectId
        
        user = await db_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return {"error": "User not found"}
        
        current_streak = user.get("streak_days", 0)
        
        if completed_today:
            new_streak = current_streak + 1
        else:
            new_streak = 0  # Reset streak
        
        await db_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "streak_days": new_streak,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        return {
            "previous_streak": current_streak,
            "new_streak": new_streak,
            "streak_broken": not completed_today and current_streak > 0
        }
    
    def get_score_insights(self, score: float, streak: int, adherence_rate: float) -> List[Dict]:
        """
        Generate insights and recommendations based on score.
        
        Returns list of insight objects.
        """
        insights = []
        tier = self.get_tier(score)
        
        # Score-based insights
        if score >= 90:
            insights.append({
                "type": "positive",
                "title": "Outstanding Performance!",
                "message": "You're maintaining excellent meal discipline. Keep it up!"
            })
        elif score >= 75:
            insights.append({
                "type": "positive",
                "title": "Great Progress",
                "message": "You're doing well! A few more on-time meals will boost your score further."
            })
        elif score >= 60:
            insights.append({
                "type": "neutral",
                "title": "Room for Improvement",
                "message": "Try setting reminders 15 minutes before each meal."
            })
        else:
            insights.append({
                "type": "warning",
                "title": "Needs Attention",
                "message": "Consistent meal timing is crucial for your health. Let's work on building better habits."
            })
        
        # Streak insights
        if streak >= 7:
            insights.append({
                "type": "positive",
                "title": f"{streak}-Day Streak!",
                "message": f"You've maintained consistency for {streak} days. That's dedication!"
            })
        elif streak >= 3:
            insights.append({
                "type": "positive",
                "title": "Building Momentum",
                "message": f"You're on a {streak}-day streak. Keep the momentum going!"
            })
        
        # Adherence insights
        if adherence_rate < 70:
            insights.append({
                "type": "tip",
                "title": "Meal Timing Tip",
                "message": "Try preparing meals in advance to avoid missing meal windows."
            })
        
        return insights


# Global engine instance
health_score_engine = HealthScoreEngine()


def get_health_score_engine() -> HealthScoreEngine:
    """Get health score engine instance."""
    return health_score_engine
