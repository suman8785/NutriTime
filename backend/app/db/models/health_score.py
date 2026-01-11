"""
Health Credit Score Models
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime, date
from enum import Enum


class ScoreTier(str, Enum):
    """Health score tier levels."""
    GOLD = "gold"  # 90-100
    SILVER = "silver"  # 75-89
    BRONZE = "bronze"  # 60-74
    NEEDS_ATTENTION = "needs_attention"  # Below 60


class ScoreChangeType(str, Enum):
    """Types of score changes."""
    MEAL_ON_TIME = "meal_on_time"
    MEAL_DELAYED = "meal_delayed"
    MEAL_MISSED = "meal_missed"
    RECOVERY_TAKEN = "recovery_taken"
    RECOVERY_IGNORED = "recovery_ignored"
    CONSISTENCY_BONUS = "consistency_bonus"
    STREAK_BONUS = "streak_bonus"
    WEEKLY_DECAY = "weekly_decay"
    HIGH_RISK_VIOLATION = "high_risk_violation"
    SYMPTOM_IMPROVEMENT = "symptom_improvement"
    ENERGY_STABILITY = "energy_stability"


class ScoreChange(BaseModel):
    """Individual score change event."""
    id: Optional[str] = None
    user_id: str
    change_type: ScoreChangeType
    points: float = Field(..., description="Can be positive or negative")
    reason: str
    meal_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DailyScoreBreakdown(BaseModel):
    """Score breakdown for a single day."""
    date: date
    starting_score: float
    ending_score: float
    changes: List[ScoreChange]
    meals_on_time: int = 0
    meals_delayed: int = 0
    meals_missed: int = 0
    recovery_taken: int = 0
    total_change: float = 0


class HealthScore(BaseModel):
    """User's health credit score."""
    user_id: str
    current_score: float = Field(default=70.0, ge=0, le=100)
    tier: ScoreTier = ScoreTier.BRONZE
    streak_days: int = 0
    best_streak: int = 0
    total_points_earned: float = 0
    total_points_lost: float = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    # Weekly stats
    weekly_avg: float = 70.0
    weekly_trend: str = "stable"  # improving, stable, declining
    
    # Historical data
    score_history: List[Dict] = Field(default_factory=list)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class WeeklyScoreSummary(BaseModel):
    """Weekly summary of health score."""
    user_id: str
    week_start: date
    week_end: date
    starting_score: float
    ending_score: float
    highest_score: float
    lowest_score: float
    average_score: float
    tier: ScoreTier
    total_meals_planned: int
    meals_on_time: int
    meals_delayed: int
    meals_missed: int
    recovery_rate: float = Field(..., description="Percentage of missed meals recovered")
    consistency_score: float = Field(..., ge=0, le=100)
    
    # Insights
    best_day: str
    needs_improvement: List[str]
    achievements: List[str]
    
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ScoreInsight(BaseModel):
    """Insight about user's health score."""
    category: str = Field(..., description="timing, recovery, consistency, etc.")
    title: str
    description: str
    suggestion: str
    priority: str = Field(default="medium", description="low, medium, high")
    related_disease: Optional[str] = None


class HealthScoreResponse(BaseModel):
    """Response model for health score API."""
    current_score: float
    tier: ScoreTier
    tier_progress: float = Field(..., description="Progress to next tier (0-100)")
    streak_days: int
    today_changes: List[ScoreChange]
    insights: List[ScoreInsight]
    weekly_trend: str
    motivational_message: str


# Scoring rules
SCORE_RULES = {
    # Positive actions
    ScoreChangeType.MEAL_ON_TIME: {
        "points": 3,
        "max_daily": 15,
        "description": "Meal eaten within scheduled window"
    },
    ScoreChangeType.RECOVERY_TAKEN: {
        "points": 5,
        "max_daily": 10,
        "description": "Recovery meal taken after missing a meal"
    },
    ScoreChangeType.CONSISTENCY_BONUS: {
        "points": 10,
        "frequency": "weekly",
        "description": "7-day consistent pattern bonus"
    },
    ScoreChangeType.STREAK_BONUS: {
        "points": 5,
        "frequency": "milestone",
        "milestones": [7, 14, 21, 30],
        "description": "Streak milestone bonus"
    },
    ScoreChangeType.SYMPTOM_IMPROVEMENT: {
        "points": 3,
        "max_daily": 6,
        "description": "Reported symptom reduction"
    },
    ScoreChangeType.ENERGY_STABILITY: {
        "points": 2,
        "max_daily": 4,
        "description": "Stable energy levels reported"
    },
    
    # Negative actions (forgiving approach)
    ScoreChangeType.MEAL_DELAYED: {
        "points": -1,
        "description": "Meal eaten but delayed beyond tolerance"
    },
    ScoreChangeType.MEAL_MISSED: {
        "points": -2,
        "description": "Meal missed without recovery"
    },
    ScoreChangeType.RECOVERY_IGNORED: {
        "points": -5,
        "description": "Recovery advice ignored - this is the main penalty"
    },
    ScoreChangeType.HIGH_RISK_VIOLATION: {
        "points": -3,
        "description": "Eating during high-risk window for disease"
    },
    ScoreChangeType.WEEKLY_DECAY: {
        "points": -2,
        "frequency": "weekly",
        "description": "Weekly inactivity decay"
    },
}


# Tier thresholds and messages
TIER_CONFIG = {
    ScoreTier.GOLD: {
        "min_score": 90,
        "title": "Gold - Excellent!",
        "color": "#FFD700",
        "message": "You're doing amazingly well! Keep up the great work.",
        "benefits": ["Priority support", "Advanced insights", "Custom meal suggestions"]
    },
    ScoreTier.SILVER: {
        "min_score": 75,
        "title": "Silver - Good",
        "color": "#C0C0C0",
        "message": "You're on the right track. A little more consistency will get you to Gold!",
        "benefits": ["Weekly reports", "Meal adjustments"]
    },
    ScoreTier.BRONZE: {
        "min_score": 60,
        "title": "Bronze - Fair",
        "color": "#CD7F32",
        "message": "You're making progress. Focus on meal timing for better results.",
        "benefits": ["Basic insights"]
    },
    ScoreTier.NEEDS_ATTENTION: {
        "min_score": 0,
        "title": "Needs Attention",
        "color": "#FF6B6B",
        "message": "Let's get back on track together. Small steps lead to big changes!",
        "benefits": ["Recovery focused"]
    }
}


# Motivational messages by tier
MOTIVATIONAL_MESSAGES = {
    ScoreTier.GOLD: [
        "You're a health champion! 🏆",
        "Your consistency is inspiring! ⭐",
        "Keep shining! Your health score is excellent! ✨",
        "You've mastered your meal timing! 🎯"
    ],
    ScoreTier.SILVER: [
        "Great progress! You're almost at Gold! 🌟",
        "Keep going, you're doing well! 💪",
        "A few more on-time meals and you'll shine! ✨",
        "Your dedication is paying off! 🎉"
    ],
    ScoreTier.BRONZE: [
        "Every meal on time counts! Keep going! 💫",
        "You're building healthy habits. Don't give up! 🌱",
        "Small wins lead to big victories! 🏅",
        "Your health journey is progressing! 📈"
    ],
    ScoreTier.NEEDS_ATTENTION: [
        "It's okay to have setbacks. Let's try again! 💚",
        "Every journey has bumps. You've got this! 🌈",
        "Start fresh today. One meal at a time! 🌅",
        "We believe in you. Small steps matter! 🚶"
    ]
}


def get_tier_from_score(score: float) -> ScoreTier:
    """Determine tier from score."""
    if score >= 90:
        return ScoreTier.GOLD
    elif score >= 75:
        return ScoreTier.SILVER
    elif score >= 60:
        return ScoreTier.BRONZE
    else:
        return ScoreTier.NEEDS_ATTENTION


def get_tier_config(tier: ScoreTier) -> Dict:
    """Get configuration for a tier."""
    return TIER_CONFIG[tier]


def get_score_rule(change_type: ScoreChangeType) -> Dict:
    """Get scoring rule for a change type."""
    return SCORE_RULES.get(change_type, {"points": 0})
