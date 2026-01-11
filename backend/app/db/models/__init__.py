"""Database models package initialization."""

from app.db.models.user import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserProfileUpdate,
    UserInDB,
    UserResponse,
    DiseaseType,
    DiseaseProfile,
    UserPreferences,
    Token,
    TokenData,
    LoginRequest,
    RefreshTokenRequest
)
from app.db.models.disease import (
    DiseaseConstraints,
    MealConstraint,
    MealType,
    RiskLevel,
    TimeWindow,
    MissedMealRisk,
    RecoveryPlan,
    DISEASE_CONSTRAINTS,
    get_disease_constraints,
    get_all_disease_codes,
    merge_constraints
)
from app.db.models.diet_plan import (
    MealStatus,
    FoodItem,
    MealPlan,
    MealLog,
    DailyPlan,
    WeeklyDietPlan,
    MissedMealAlert,
    RecoveryMealPlan,
    DietPlanRequest,
    MealCompletionRequest,
    MealMissedRequest,
    RecoveryChoiceRequest
)
from app.db.models.health_score import (
    ScoreTier,
    ScoreChangeType,
    ScoreChange,
    DailyScoreBreakdown,
    HealthScore,
    WeeklyScoreSummary,
    ScoreInsight,
    HealthScoreResponse,
    SCORE_RULES,
    TIER_CONFIG,
    get_tier_from_score,
    get_tier_config,
    get_score_rule
)

__all__ = [
    # User models
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserProfileUpdate",
    "UserInDB",
    "UserResponse",
    "DiseaseType",
    "DiseaseProfile",
    "UserPreferences",
    "Token",
    "TokenData",
    "LoginRequest",
    "RefreshTokenRequest",
    
    # Disease models
    "DiseaseConstraints",
    "MealConstraint",
    "MealType",
    "RiskLevel",
    "TimeWindow",
    "MissedMealRisk",
    "RecoveryPlan",
    "DISEASE_CONSTRAINTS",
    "get_disease_constraints",
    "get_all_disease_codes",
    "merge_constraints",
    
    # Diet plan models
    "MealStatus",
    "FoodItem",
    "MealPlan",
    "MealLog",
    "DailyPlan",
    "WeeklyDietPlan",
    "MissedMealAlert",
    "RecoveryMealPlan",
    "DietPlanRequest",
    "MealCompletionRequest",
    "MealMissedRequest",
    "RecoveryChoiceRequest",
    
    # Health score models
    "ScoreTier",
    "ScoreChangeType",
    "ScoreChange",
    "DailyScoreBreakdown",
    "HealthScore",
    "WeeklyScoreSummary",
    "ScoreInsight",
    "HealthScoreResponse",
    "SCORE_RULES",
    "TIER_CONFIG",
    "get_tier_from_score",
    "get_tier_config",
    "get_score_rule"
]
