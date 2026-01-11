"""
Health Credit Score Service
Calculates and manages user health scores with behavioral psychology principles.
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
import random
import logging

from app.db.mongodb import get_collection
from app.db.redis import cache_get, cache_set, cache_delete
from app.db.models.user import UserInDB
from app.db.models.diet_plan import MealStatus, MealLog
from app.db.models.health_score import (
    ScoreTier, ScoreChangeType, ScoreChange, HealthScore,
    DailyScoreBreakdown, WeeklyScoreSummary, ScoreInsight,
    HealthScoreResponse,
    SCORE_RULES, TIER_CONFIG, MOTIVATIONAL_MESSAGES,
    get_tier_from_score, get_tier_config, get_score_rule
)

logger = logging.getLogger(__name__)


class HealthScoreService:
    """
    Service for calculating and managing Health Credit Scores.
    
    Behavioral Psychology Principles:
    1. Positive reinforcement > Punishment
    2. Recovery behavior is rewarded more than perfection
    3. Consistency over short bursts
    4. Avoiding guilt spirals with gentle penalties
    5. Streak-based motivation
    """
    
    def __init__(self):
        self.base_score = 70.0
        self.min_score = 0.0
        self.max_score = 100.0
    
    async def get_user_score(self, user_id: str) -> HealthScoreResponse:
        """Get current health score with insights."""
        
        # Try cache first
        cache_key = f"health_score:{user_id}"
        cached = await cache_get(cache_key)
        if cached:
            return HealthScoreResponse(**cached)
        
        # Get from database
        scores_collection = get_collection("health_scores")
        score_doc = await scores_collection.find_one({"user_id": user_id})
        
        if not score_doc:
            # Initialize new score
            score_doc = await self._initialize_score(user_id)
        
        # Get today's changes
        today_changes = await self._get_today_changes(user_id)
        
        # Generate insights
        insights = await self._generate_insights(user_id, score_doc)
        
        # Get tier and progress
        current_score = score_doc["current_score"]
        tier = get_tier_from_score(current_score)
        tier_progress = self._calculate_tier_progress(current_score, tier)
        
        # Get motivational message
        message = self._get_motivational_message(tier, score_doc.get("streak_days", 0))
        
        response = HealthScoreResponse(
            current_score=current_score,
            tier=tier,
            tier_progress=tier_progress,
            streak_days=score_doc.get("streak_days", 0),
            today_changes=today_changes,
            insights=insights,
            weekly_trend=score_doc.get("weekly_trend", "stable"),
            motivational_message=message
        )
        
        # Cache for 5 minutes
        await cache_set(cache_key, response.dict(), ttl=300)
        
        return response
    
    async def record_meal_event(
        self,
        user_id: str,
        meal_log: MealLog
    ) -> Tuple[float, ScoreChange]:
        """
        Record a meal event and update score accordingly.
        
        Returns: (new_score, change_record)
        """
        
        change_type = self._determine_change_type(meal_log)
        rule = get_score_rule(change_type)
        points = rule.get("points", 0)
        
        # Apply modifiers based on behavior
        points = self._apply_behavioral_modifiers(points, meal_log, change_type)
        
        # Create change record
        change = ScoreChange(
            user_id=user_id,
            change_type=change_type,
            points=points,
            reason=self._get_change_reason(change_type, meal_log),
            meal_id=meal_log.meal_id if meal_log else None,
            timestamp=datetime.utcnow()
        )
        
        # Update score
        new_score = await self._apply_score_change(user_id, change)
        
        # Invalidate cache
        await cache_delete(f"health_score:{user_id}")
        
        return new_score, change
    
    async def record_recovery_action(
        self,
        user_id: str,
        took_recovery: bool,
        missed_meal_id: str
    ) -> Tuple[float, ScoreChange]:
        """Record whether user took recovery action after missed meal."""
        
        if took_recovery:
            change_type = ScoreChangeType.RECOVERY_TAKEN
            reason = "Great job taking the recovery meal! Your body thanks you. 🌟"
        else:
            change_type = ScoreChangeType.RECOVERY_IGNORED
            reason = "Recovery advice was not followed. Please try to follow recovery plans."
        
        rule = get_score_rule(change_type)
        points = rule.get("points", 0)
        
        change = ScoreChange(
            user_id=user_id,
            change_type=change_type,
            points=points,
            reason=reason,
            meal_id=missed_meal_id,
            timestamp=datetime.utcnow()
        )
        
        new_score = await self._apply_score_change(user_id, change)
        await cache_delete(f"health_score:{user_id}")
        
        return new_score, change
    
    async def check_and_award_bonuses(self, user_id: str) -> List[ScoreChange]:
        """Check and award any applicable bonuses (streak, consistency)."""
        
        bonuses = []
        scores_collection = get_collection("health_scores")
        score_doc = await scores_collection.find_one({"user_id": user_id})
        
        if not score_doc:
            return bonuses
        
        streak_days = score_doc.get("streak_days", 0)
        
        # Check streak milestones
        milestone_days = [7, 14, 21, 30, 60, 90]
        for milestone in milestone_days:
            if streak_days == milestone:
                bonus = ScoreChange(
                    user_id=user_id,
                    change_type=ScoreChangeType.STREAK_BONUS,
                    points=5 + (milestone // 7),  # More points for longer streaks
                    reason=f"🎉 {milestone}-day streak milestone achieved!",
                    timestamp=datetime.utcnow()
                )
                await self._apply_score_change(user_id, bonus)
                bonuses.append(bonus)
                break
        
        # Check weekly consistency
        if streak_days > 0 and streak_days % 7 == 0:
            consistency = await self._check_weekly_consistency(user_id)
            if consistency >= 0.8:  # 80% adherence
                bonus = ScoreChange(
                    user_id=user_id,
                    change_type=ScoreChangeType.CONSISTENCY_BONUS,
                    points=10,
                    reason="🌟 7-day consistency bonus! You're doing amazing!",
                    timestamp=datetime.utcnow()
                )
                await self._apply_score_change(user_id, bonus)
                bonuses.append(bonus)
        
        return bonuses
    
    async def apply_weekly_decay(self, user_id: str) -> Optional[ScoreChange]:
        """Apply weekly decay if user was inactive."""
        
        meal_logs = get_collection("meal_logs")
        
        # Check activity in last 7 days
        week_ago = datetime.utcnow() - timedelta(days=7)
        activity_count = await meal_logs.count_documents({
            "user_id": user_id,
            "created_at": {"$gte": week_ago}
        })
        
        if activity_count == 0:
            decay = ScoreChange(
                user_id=user_id,
                change_type=ScoreChangeType.WEEKLY_DECAY,
                points=-2,
                reason="Weekly inactivity. Let's get back on track! 💪",
                timestamp=datetime.utcnow()
            )
            await self._apply_score_change(user_id, decay)
            
            # Reset streak
            scores_collection = get_collection("health_scores")
            await scores_collection.update_one(
                {"user_id": user_id},
                {"$set": {"streak_days": 0}}
            )
            
            return decay
        
        return None
    
    async def get_weekly_summary(self, user_id: str) -> WeeklyScoreSummary:
        """Generate weekly score summary with insights."""
        
        scores_collection = get_collection("health_scores")
        changes_collection = get_collection("score_changes")
        meal_logs = get_collection("meal_logs")
        
        # Get date range
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        # Get all changes this week
        changes = await changes_collection.find({
            "user_id": user_id,
            "timestamp": {
                "$gte": datetime.combine(week_start, datetime.min.time()),
                "$lte": datetime.combine(week_end, datetime.max.time())
            }
        }).to_list(1000)
        
        # Get meal logs
        meal_log_list = await meal_logs.find({
            "user_id": user_id,
            "created_at": {
                "$gte": datetime.combine(week_start, datetime.min.time()),
                "$lte": datetime.combine(week_end, datetime.max.time())
            }
        }).to_list(1000)
        
        # Calculate stats
        meals_on_time = sum(1 for m in meal_log_list if m.get("status") == "completed" and m.get("delay_minutes", 0) <= 30)
        meals_delayed = sum(1 for m in meal_log_list if m.get("status") == "delayed" or m.get("delay_minutes", 0) > 30)
        meals_missed = sum(1 for m in meal_log_list if m.get("status") == "missed")
        
        recovery_taken = sum(1 for c in changes if c.get("change_type") == "recovery_taken")
        recovery_needed = meals_missed
        recovery_rate = (recovery_taken / recovery_needed * 100) if recovery_needed > 0 else 100
        
        # Get current score
        score_doc = await scores_collection.find_one({"user_id": user_id})
        current_score = score_doc.get("current_score", 70) if score_doc else 70
        
        # Calculate consistency score
        total_meals = len(meal_log_list)
        consistency = (meals_on_time / total_meals * 100) if total_meals > 0 else 0
        
        # Generate insights
        best_day = self._find_best_day(meal_log_list)
        needs_improvement = self._identify_improvements(meal_log_list, changes)
        achievements = self._identify_achievements(changes, score_doc)
        
        return WeeklyScoreSummary(
            user_id=user_id,
            week_start=week_start,
            week_end=week_end,
            starting_score=current_score - sum(c.get("points", 0) for c in changes),
            ending_score=current_score,
            highest_score=max([current_score] + [c.get("points", 0) for c in changes]),
            lowest_score=min([current_score] + [c.get("points", 0) for c in changes]),
            average_score=current_score,
            tier=get_tier_from_score(current_score),
            total_meals_planned=total_meals,
            meals_on_time=meals_on_time,
            meals_delayed=meals_delayed,
            meals_missed=meals_missed,
            recovery_rate=round(recovery_rate, 1),
            consistency_score=round(consistency, 1),
            best_day=best_day,
            needs_improvement=needs_improvement,
            achievements=achievements
        )
    
    # Private methods
    
    async def _initialize_score(self, user_id: str) -> Dict:
        """Initialize a new health score for user."""
        
        scores_collection = get_collection("health_scores")
        
        score_doc = {
            "user_id": user_id,
            "current_score": self.base_score,
            "tier": ScoreTier.BRONZE.value,
            "streak_days": 0,
            "best_streak": 0,
            "total_points_earned": 0,
            "total_points_lost": 0,
            "weekly_avg": self.base_score,
            "weekly_trend": "stable",
            "score_history": [],
            "last_updated": datetime.utcnow()
        }
        
        await scores_collection.insert_one(score_doc)
        return score_doc
    
    async def _apply_score_change(
        self,
        user_id: str,
        change: ScoreChange
    ) -> float:
        """Apply a score change and update database."""
        
        scores_collection = get_collection("health_scores")
        changes_collection = get_collection("score_changes")
        
        # Get current score
        score_doc = await scores_collection.find_one({"user_id": user_id})
        if not score_doc:
            score_doc = await self._initialize_score(user_id)
        
        current_score = score_doc.get("current_score", self.base_score)
        new_score = max(self.min_score, min(self.max_score, current_score + change.points))
        
        # Update score document
        update = {
            "current_score": new_score,
            "tier": get_tier_from_score(new_score).value,
            "last_updated": datetime.utcnow()
        }
        
        if change.points > 0:
            update["total_points_earned"] = score_doc.get("total_points_earned", 0) + change.points
        else:
            update["total_points_lost"] = score_doc.get("total_points_lost", 0) + abs(change.points)
        
        await scores_collection.update_one(
            {"user_id": user_id},
            {"$set": update}
        )
        
        # Save change record
        await changes_collection.insert_one(change.dict())
        
        logger.info(f"Score updated for {user_id}: {current_score} -> {new_score} ({change.change_type})")
        
        return new_score
    
    async def _get_today_changes(self, user_id: str) -> List[ScoreChange]:
        """Get all score changes for today."""
        
        changes_collection = get_collection("score_changes")
        
        today_start = datetime.combine(date.today(), datetime.min.time())
        today_end = datetime.combine(date.today(), datetime.max.time())
        
        changes = await changes_collection.find({
            "user_id": user_id,
            "timestamp": {"$gte": today_start, "$lte": today_end}
        }).to_list(50)
        
        return [ScoreChange(**c) for c in changes]
    
    async def _generate_insights(
        self,
        user_id: str,
        score_doc: Dict
    ) -> List[ScoreInsight]:
        """Generate personalized insights based on user's patterns."""
        
        insights = []
        
        # Analyze recent patterns
        meal_logs = get_collection("meal_logs")
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        recent_logs = await meal_logs.find({
            "user_id": user_id,
            "created_at": {"$gte": week_ago}
        }).to_list(100)
        
        if not recent_logs:
            insights.append(ScoreInsight(
                category="getting_started",
                title="Start Your Journey",
                description="Log your first meal to begin tracking your health progress.",
                suggestion="Head to the dashboard and mark your meals as you eat them.",
                priority="high"
            ))
            return insights
        
        # Timing analysis
        delayed_count = sum(1 for log in recent_logs if log.get("delay_minutes", 0) > 30)
        if delayed_count > len(recent_logs) * 0.3:
            insights.append(ScoreInsight(
                category="timing",
                title="Meal Timing Could Be Better",
                description=f"You've had {delayed_count} delayed meals this week.",
                suggestion="Try setting 15-minute reminders before your scheduled meal times.",
                priority="medium"
            ))
        else:
            insights.append(ScoreInsight(
                category="timing",
                title="Great Meal Timing! 🎯",
                description="You're eating most meals on time.",
                suggestion="Keep it up! Consistency is key to managing your health.",
                priority="low"
            ))
        
        # Recovery analysis
        missed_count = sum(1 for log in recent_logs if log.get("status") == "missed")
        recovery_count = sum(1 for log in recent_logs if log.get("recovery_taken"))
        
        if missed_count > 0 and recovery_count < missed_count:
            insights.append(ScoreInsight(
                category="recovery",
                title="Recovery Opportunities",
                description="Taking recovery meals after missing a meal helps stabilize your health.",
                suggestion="When you miss a meal, always take the suggested recovery snack.",
                priority="high"
            ))
        
        # Streak motivation
        streak = score_doc.get("streak_days", 0)
        if streak > 0:
            next_milestone = next((m for m in [7, 14, 21, 30] if m > streak), 30)
            days_to_milestone = next_milestone - streak
            insights.append(ScoreInsight(
                category="streak",
                title=f"🔥 {streak}-Day Streak!",
                description=f"Only {days_to_milestone} days to your next milestone!",
                suggestion="Keep logging your meals on time to maintain your streak.",
                priority="low"
            ))
        
        return insights[:5]  # Return max 5 insights
    
    def _determine_change_type(self, meal_log: MealLog) -> ScoreChangeType:
        """Determine the type of score change based on meal log."""
        
        if meal_log.status == MealStatus.COMPLETED:
            if meal_log.delay_minutes <= 15:
                return ScoreChangeType.MEAL_ON_TIME
            else:
                return ScoreChangeType.MEAL_DELAYED
        elif meal_log.status == MealStatus.MISSED:
            return ScoreChangeType.MEAL_MISSED
        elif meal_log.recovery_taken:
            return ScoreChangeType.RECOVERY_TAKEN
        else:
            return ScoreChangeType.MEAL_ON_TIME
    
    def _apply_behavioral_modifiers(
        self,
        points: float,
        meal_log: MealLog,
        change_type: ScoreChangeType
    ) -> float:
        """Apply behavioral modifiers to points."""
        
        # Bonus for reporting energy level and mood
        if meal_log.energy_level and meal_log.mood:
            points += 0.5
        
        # Forgiving approach: reduce penalty for first miss of the day
        # (This would require tracking daily misses)
        
        return points
    
    def _get_change_reason(
        self,
        change_type: ScoreChangeType,
        meal_log: MealLog
    ) -> str:
        """Get human-readable reason for score change."""
        
        reasons = {
            ScoreChangeType.MEAL_ON_TIME: f"✅ {meal_log.meal_type.value.replace('_', ' ').title()} eaten on time",
            ScoreChangeType.MEAL_DELAYED: f"⏰ {meal_log.meal_type.value.replace('_', ' ').title()} was {meal_log.delay_minutes} minutes late",
            ScoreChangeType.MEAL_MISSED: f"❌ {meal_log.meal_type.value.replace('_', ' ').title()} was missed",
            ScoreChangeType.RECOVERY_TAKEN: "🌟 Recovery meal taken - great job!",
            ScoreChangeType.RECOVERY_IGNORED: "Recovery advice not followed",
        }
        
        return reasons.get(change_type, "Score adjustment")
    
    def _calculate_tier_progress(self, score: float, tier: ScoreTier) -> float:
        """Calculate progress within current tier (0-100)."""
        
        tier_ranges = {
            ScoreTier.GOLD: (90, 100),
            ScoreTier.SILVER: (75, 90),
            ScoreTier.BRONZE: (60, 75),
            ScoreTier.NEEDS_ATTENTION: (0, 60)
        }
        
        min_score, max_score = tier_ranges[tier]
        range_size = max_score - min_score
        
        if range_size == 0:
            return 100
        
        progress = ((score - min_score) / range_size) * 100
        return max(0, min(100, progress))
    
    def _get_motivational_message(self, tier: ScoreTier, streak: int) -> str:
        """Get a motivational message based on tier and streak."""
        
        messages = MOTIVATIONAL_MESSAGES.get(tier, [])
        
        if streak >= 7:
            messages = [m + f" {streak}-day streak! 🔥" for m in messages]
        
        return random.choice(messages) if messages else "Keep going! 💪"
    
    async def _check_weekly_consistency(self, user_id: str) -> float:
        """Check meal consistency for the past week."""
        
        meal_logs = get_collection("meal_logs")
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        logs = await meal_logs.find({
            "user_id": user_id,
            "created_at": {"$gte": week_ago}
        }).to_list(100)
        
        if not logs:
            return 0
        
        on_time = sum(1 for log in logs if log.get("status") == "completed" and log.get("delay_minutes", 0) <= 30)
        return on_time / len(logs)
    
    def _find_best_day(self, meal_logs: List[Dict]) -> str:
        """Find the day with best meal adherence."""
        
        days = {}
        for log in meal_logs:
            day = log.get("created_at", datetime.now()).strftime("%A")
            if day not in days:
                days[day] = {"total": 0, "on_time": 0}
            days[day]["total"] += 1
            if log.get("status") == "completed" and log.get("delay_minutes", 0) <= 30:
                days[day]["on_time"] += 1
        
        if not days:
            return "Monday"
        
        best = max(days.items(), key=lambda x: x[1]["on_time"] / max(x[1]["total"], 1))
        return best[0]
    
    def _identify_improvements(
        self,
        meal_logs: List[Dict],
        changes: List[Dict]
    ) -> List[str]:
        """Identify areas needing improvement."""
        
        improvements = []
        
        missed = sum(1 for log in meal_logs if log.get("status") == "missed")
        if missed > 3:
            improvements.append(f"Reduce missed meals (had {missed} this week)")
        
        late_dinners = sum(1 for log in meal_logs 
                          if log.get("meal_type") == "dinner" 
                          and log.get("delay_minutes", 0) > 60)
        if late_dinners > 2:
            improvements.append("Try to have dinner on time")
        
        return improvements[:3]
    
    def _identify_achievements(
        self,
        changes: List[Dict],
        score_doc: Dict
    ) -> List[str]:
        """Identify achievements for the week."""
        
        achievements = []
        
        on_time = sum(1 for c in changes if c.get("change_type") == "meal_on_time")
        if on_time >= 15:
            achievements.append(f"🎯 {on_time} meals eaten on time!")
        
        streak = score_doc.get("streak_days", 0) if score_doc else 0
        if streak >= 7:
            achievements.append(f"🔥 {streak}-day streak!")
        
        recoveries = sum(1 for c in changes if c.get("change_type") == "recovery_taken")
        if recoveries >= 2:
            achievements.append(f"💪 Took {recoveries} recovery meals")
        
        return achievements


# Global service instance
health_score_service = HealthScoreService()


def get_health_score_service() -> HealthScoreService:
    """Get health score service instance."""
    return health_score_service
