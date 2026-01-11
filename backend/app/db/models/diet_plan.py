"""
Diet Plan and Meal Models
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date, time
from enum import Enum
from app.db.models.disease import MealType


class MealStatus(str, Enum):
    """Status of a meal."""
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    MISSED = "missed"
    DELAYED = "delayed"
    SKIPPED = "skipped"
    RESCHEDULED = "rescheduled"


class FoodItem(BaseModel):
    """Individual food item in a meal."""
    name: str
    name_hindi: Optional[str] = None
    quantity: str = Field(..., description="e.g., '1 bowl', '2 rotis', '1 glass'")
    category: str = Field(..., description="e.g., 'grain', 'protein', 'vegetable'")
    preparation: Optional[str] = Field(None, description="e.g., 'boiled', 'grilled'")
    is_optional: bool = False
    alternatives: List[str] = Field(default_factory=list)
    disease_notes: Optional[str] = Field(None, description="Disease-specific note")


class MealPlan(BaseModel):
    """Plan for a single meal."""
    id: Optional[str] = None
    meal_type: MealType
    scheduled_time: str = Field(..., description="Scheduled time HH:MM")
    window_start: str = Field(..., description="Earliest acceptable time")
    window_end: str = Field(..., description="Latest acceptable time")
    max_delay_minutes: int = 30
    foods: List[FoodItem]
    portion_guidance: str = Field(default="medium", description="small, medium, large")
    pre_meal_note: Optional[str] = Field(None, description="Note to show before meal")
    post_meal_note: Optional[str] = Field(None, description="Note to show after meal")
    disease_warnings: List[str] = Field(default_factory=list)
    is_required: bool = True


class MealLog(BaseModel):
    """Log entry for a completed/missed meal."""
    id: Optional[str] = None
    user_id: str
    diet_plan_id: str
    meal_id: str
    meal_type: MealType
    scheduled_time: str
    actual_time: Optional[str] = None
    status: MealStatus
    delay_minutes: int = 0
    foods_eaten: List[str] = Field(default_factory=list)
    foods_skipped: List[str] = Field(default_factory=list)
    user_notes: Optional[str] = None
    energy_level: Optional[int] = Field(None, ge=1, le=5, description="1-5 scale")
    mood: Optional[str] = Field(None, description="happy, neutral, tired, etc.")
    symptoms: List[str] = Field(default_factory=list)
    recovery_taken: bool = False
    recovery_foods: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DailyPlan(BaseModel):
    """Diet plan for a single day."""
    date: date
    day_name: str
    meals: List[MealPlan]
    daily_notes: List[str] = Field(default_factory=list)
    hydration_reminders: List[str] = Field(default_factory=list)
    exercise_suggestion: Optional[str] = None
    special_considerations: List[str] = Field(default_factory=list)


class WeeklyDietPlan(BaseModel):
    """Complete weekly diet plan."""
    id: Optional[str] = None
    user_id: str
    week_start: date
    week_end: date
    days: List[DailyPlan]
    disease_codes: List[str]
    dietary_preference: str
    personalization_notes: List[str] = Field(default_factory=list)
    ml_model_version: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class MissedMealAlert(BaseModel):
    """Alert for a missed or delayed meal."""
    id: Optional[str] = None
    user_id: str
    meal_id: str
    meal_type: MealType
    scheduled_time: str
    detected_at: datetime
    delay_minutes: int
    risk_level: str = Field(..., description="low, moderate, high, critical")
    disease_specific_warning: str
    immediate_action: str
    recovery_options: List[Dict[str, Any]]
    is_acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    recovery_choice: Optional[str] = None


class RecoveryMealPlan(BaseModel):
    """Adjusted plan after missed meal."""
    id: Optional[str] = None
    user_id: str
    original_meal_id: str
    missed_meal_type: MealType
    trigger_time: datetime
    explanation: str
    adjusted_meals: List[MealPlan]
    foods_to_eat_now: List[FoodItem]
    foods_to_avoid_today: List[str]
    hydration_advice: str
    activity_advice: Optional[str] = None
    next_check_time: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DietPlanRequest(BaseModel):
    """Request to generate a diet plan."""
    start_date: Optional[date] = None
    include_preferences: bool = True
    regenerate_existing: bool = False


class MealCompletionRequest(BaseModel):
    """Request to mark a meal as completed."""
    meal_id: str
    actual_time: str
    foods_eaten: List[str] = Field(default_factory=list)
    foods_skipped: List[str] = Field(default_factory=list)
    energy_level: Optional[int] = Field(None, ge=1, le=5)
    mood: Optional[str] = None
    symptoms: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class MealMissedRequest(BaseModel):
    """Request to report a missed meal."""
    meal_id: str
    reason: Optional[str] = None
    will_take_recovery: bool = True


class RecoveryChoiceRequest(BaseModel):
    """User's choice for recovery meal."""
    alert_id: str
    recovery_option_index: int
    custom_foods: List[str] = Field(default_factory=list)
