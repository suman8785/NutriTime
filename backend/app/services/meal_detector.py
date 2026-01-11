"""
Missed Meal Detection and Re-evaluation Engine
Critical service for detecting missed meals and generating recovery plans.
"""

from datetime import datetime, timedelta, date, time
from typing import List, Dict, Optional, Tuple, Any
import logging

from app.db.mongodb import get_collection
from app.db.models.user import UserInDB
from app.db.models.disease import (
    MealType, RiskLevel, MissedMealRisk, RecoveryPlan,
    get_disease_constraints, DISEASE_CONSTRAINTS
)
from app.db.models.diet_plan import (
    MealPlan, MealStatus, MealLog, MissedMealAlert,
    RecoveryMealPlan, FoodItem, WeeklyDietPlan
)

logger = logging.getLogger(__name__)


class MealDetector:
    """Service for detecting missed and delayed meals."""
    
    def __init__(self):
        self.tolerance_buffer_minutes = 15  # Extra buffer before alerting
    
    async def check_meal_status(
        self,
        user: UserInDB,
        meal: MealPlan,
        diet_plan_id: str
    ) -> Tuple[MealStatus, Optional[MissedMealAlert]]:
        """
        Check if a meal has been completed, missed, or is still pending.
        
        Returns: (status, alert if missed/delayed)
        """
        current_time = datetime.now()
        meal_logs = get_collection("meal_logs")
        
        # Check if meal was already logged
        existing_log = await meal_logs.find_one({
            "user_id": str(user.id),
            "meal_id": meal.id,
            "diet_plan_id": diet_plan_id
        })
        
        if existing_log:
            return MealStatus(existing_log["status"]), None
        
        # Parse scheduled time
        scheduled_dt = self._parse_time_to_datetime(meal.scheduled_time, current_time.date())
        window_end_dt = self._parse_time_to_datetime(meal.window_end, current_time.date())
        max_delay_time = window_end_dt + timedelta(minutes=meal.max_delay_minutes)
        
        # Determine status
        if current_time < scheduled_dt:
            return MealStatus.SCHEDULED, None
        
        elif current_time <= window_end_dt:
            # Within window but not logged - might be delayed
            return MealStatus.SCHEDULED, None
        
        elif current_time <= max_delay_time:
            # Past window but within tolerance
            delay_minutes = int((current_time - scheduled_dt).total_seconds() / 60)
            alert = await self._create_delay_alert(user, meal, delay_minutes)
            return MealStatus.DELAYED, alert
        
        else:
            # Meal missed
            delay_minutes = int((current_time - scheduled_dt).total_seconds() / 60)
            alert = await self._create_missed_alert(user, meal, delay_minutes)
            return MealStatus.MISSED, alert
    
    async def _create_delay_alert(
        self,
        user: UserInDB,
        meal: MealPlan,
        delay_minutes: int
    ) -> MissedMealAlert:
        """Create alert for delayed meal."""
        
        disease_codes = [d.disease_type.value for d in user.diseases]
        risk_assessment = self._assess_risk(meal.meal_type, disease_codes, delay_minutes)
        
        return MissedMealAlert(
            user_id=str(user.id),
            meal_id=meal.id,
            meal_type=meal.meal_type,
            scheduled_time=meal.scheduled_time,
            detected_at=datetime.now(),
            delay_minutes=delay_minutes,
            risk_level=risk_assessment["level"],
            disease_specific_warning=risk_assessment["warning"],
            immediate_action=risk_assessment["action"],
            recovery_options=self._get_recovery_options(meal.meal_type, disease_codes, "delayed"),
            is_acknowledged=False
        )
    
    async def _create_missed_alert(
        self,
        user: UserInDB,
        meal: MealPlan,
        delay_minutes: int
    ) -> MissedMealAlert:
        """Create alert for missed meal."""
        
        disease_codes = [d.disease_type.value for d in user.diseases]
        risk_assessment = self._assess_risk(meal.meal_type, disease_codes, delay_minutes, is_missed=True)
        
        return MissedMealAlert(
            user_id=str(user.id),
            meal_id=meal.id,
            meal_type=meal.meal_type,
            scheduled_time=meal.scheduled_time,
            detected_at=datetime.now(),
            delay_minutes=delay_minutes,
            risk_level=risk_assessment["level"],
            disease_specific_warning=risk_assessment["warning"],
            immediate_action=risk_assessment["action"],
            recovery_options=self._get_recovery_options(meal.meal_type, disease_codes, "missed"),
            is_acknowledged=False
        )
    
    def _assess_risk(
        self,
        meal_type: MealType,
        disease_codes: List[str],
        delay_minutes: int,
        is_missed: bool = False
    ) -> Dict[str, Any]:
        """Assess risk level based on disease and meal type."""
        
        risk_assessments = []
        
        for code in disease_codes:
            constraints = get_disease_constraints(code)
            if not constraints:
                continue
            
            max_fasting = constraints.max_fasting_hours * 60
            
            # Calculate risk level
            if is_missed:
                if code in ["diabetes_type1", "low_bp"]:
                    level = RiskLevel.HIGH if delay_minutes > 60 else RiskLevel.MODERATE
                elif code in ["diabetes_type2", "pcod"]:
                    level = RiskLevel.MODERATE
                else:
                    level = RiskLevel.LOW
            else:
                if delay_minutes > max_fasting / 2:
                    level = RiskLevel.MODERATE
                else:
                    level = RiskLevel.LOW
            
            # Get warning message
            if is_missed:
                warning = constraints.warning_messages.get("missed_meal", 
                    f"Missing meals is not recommended with {constraints.disease_name}")
            else:
                warning = constraints.warning_messages.get("delayed_meal",
                    f"Delayed meals may affect {constraints.disease_name} management")
            
            # Get action
            recovery = constraints.recovery_strategies.get(f"missed_{meal_type.value}",
                constraints.recovery_strategies.get("missed_meal", "Have a light snack now"))
            
            risk_assessments.append({
                "disease": code,
                "level": level,
                "warning": warning,
                "action": recovery
            })
        
        # Return highest risk
        if not risk_assessments:
            return {
                "level": RiskLevel.LOW.value,
                "warning": "Please try to eat on time for better health",
                "action": "Have something light to eat"
            }
        
        # Sort by risk level (critical > high > moderate > low)
        risk_order = {RiskLevel.CRITICAL: 0, RiskLevel.HIGH: 1, RiskLevel.MODERATE: 2, RiskLevel.LOW: 3}
        risk_assessments.sort(key=lambda x: risk_order.get(x["level"], 4))
        
        highest = risk_assessments[0]
        
        # Combine warnings if multiple diseases
        if len(risk_assessments) > 1:
            all_warnings = " | ".join([r["warning"] for r in risk_assessments[:2]])
            highest["warning"] = all_warnings
        
        return {
            "level": highest["level"].value,
            "warning": highest["warning"],
            "action": highest["action"]
        }
    
    def _get_recovery_options(
        self,
        meal_type: MealType,
        disease_codes: List[str],
        situation: str  # "delayed" or "missed"
    ) -> List[Dict]:
        """Get recovery options for missed/delayed meal."""
        
        options = []
        
        if situation == "delayed":
            options.append({
                "id": "eat_now",
                "title": "Eat now",
                "description": "Have the planned meal now (within next 15 minutes)",
                "recommended": True,
                "impact": "Best option - minimal disruption to your plan"
            })
            options.append({
                "id": "skip_adjust",
                "title": "Skip and adjust",
                "description": "Skip this meal and we'll adjust remaining meals",
                "recommended": False,
                "impact": "We'll recalculate your day's nutrition"
            })
        
        else:  # missed
            # Get emergency foods for diseases
            emergency_foods = []
            for code in disease_codes:
                constraints = get_disease_constraints(code)
                if constraints:
                    emergency_foods.extend(constraints.emergency_foods)
            
            emergency_foods = list(set(emergency_foods))[:5]
            
            options.append({
                "id": "recovery_snack",
                "title": "Have recovery snack now",
                "description": f"Quick options: {', '.join(emergency_foods) if emergency_foods else 'Light snack'}",
                "recommended": True,
                "impact": "Stabilizes energy, minimal Health Score impact"
            })
            options.append({
                "id": "adjust_next",
                "title": "Adjust next meal",
                "description": "We'll add missed nutrients to your next meal",
                "recommended": False,
                "impact": "Next meal will be slightly larger"
            })
            options.append({
                "id": "skip_entirely",
                "title": "Skip entirely",
                "description": "Not recommended, but we'll adjust your day",
                "recommended": False,
                "impact": "⚠️ Some Health Score penalty may apply"
            })
        
        return options
    
    def _parse_time_to_datetime(self, time_str: str, date_obj: date) -> datetime:
        """Parse time string to datetime."""
        try:
            hour, minute = map(int, time_str.split(":"))
            return datetime.combine(date_obj, time(hour, minute))
        except:
            return datetime.combine(date_obj, time(8, 0))  # Default to 8 AM


class ReEvaluationEngine:
    """Engine for re-evaluating diet plan after missed meals."""
    
    def __init__(self):
        self.detector = MealDetector()
    
    async def recalculate_day(
        self,
        user: UserInDB,
        missed_meal: MealPlan,
        recovery_choice: str,
        remaining_meals: List[MealPlan]
    ) -> RecoveryMealPlan:
        """
        Recalculate remaining meals after a missed meal.
        
        This is the core recovery logic that adjusts the day's plan.
        """
        
        disease_codes = [d.disease_type.value for d in user.diseases]
        current_time = datetime.now()
        
        # Get foods to eat now based on recovery choice
        foods_to_eat_now = self._get_immediate_foods(missed_meal, disease_codes, recovery_choice)
        
        # Adjust remaining meals
        adjusted_meals = self._adjust_remaining_meals(
            remaining_meals,
            missed_meal,
            disease_codes,
            recovery_choice
        )
        
        # Get foods to avoid for rest of day
        foods_to_avoid = self._get_foods_to_avoid_today(disease_codes, missed_meal.meal_type)
        
        # Build explanation
        explanation = self._build_explanation(
            missed_meal.meal_type,
            disease_codes,
            recovery_choice,
            len(adjusted_meals)
        )
        
        # Calculate next check time
        next_check = self._get_next_check_time(remaining_meals, current_time)
        
        recovery_plan = RecoveryMealPlan(
            user_id=str(user.id),
            original_meal_id=missed_meal.id,
            missed_meal_type=missed_meal.meal_type,
            trigger_time=current_time,
            explanation=explanation,
            adjusted_meals=adjusted_meals,
            foods_to_eat_now=foods_to_eat_now,
            foods_to_avoid_today=foods_to_avoid,
            hydration_advice=self._get_hydration_advice(disease_codes),
            activity_advice=self._get_activity_advice(disease_codes, missed_meal.meal_type),
            next_check_time=next_check,
            created_at=current_time
        )
        
        # Save recovery plan
        recovery_collection = get_collection("recovery_plans")
        await recovery_collection.insert_one(recovery_plan.dict())
        
        return recovery_plan
    
    def _get_immediate_foods(
        self,
        missed_meal: MealPlan,
        disease_codes: List[str],
        recovery_choice: str
    ) -> List[FoodItem]:
        """Get foods user should eat immediately."""
        
        if recovery_choice == "skip_entirely":
            return []
        
        foods = []
        
        # Get emergency foods from diseases
        for code in disease_codes:
            constraints = get_disease_constraints(code)
            if not constraints:
                continue
            
            for emergency_food in constraints.emergency_foods[:2]:
                foods.append(FoodItem(
                    name=emergency_food,
                    quantity="as needed",
                    category="emergency",
                    disease_notes=f"Recommended for {constraints.disease_name}"
                ))
        
        # If recovery snack chosen, add quick options
        if recovery_choice == "recovery_snack":
            foods.extend([
                FoodItem(
                    name="Glass of water",
                    quantity="1 glass",
                    category="hydration",
                    is_optional=False
                ),
                FoodItem(
                    name="Handful of nuts",
                    quantity="10-15 pieces",
                    category="snack",
                    is_optional=True,
                    alternatives=["Apple", "Banana", "Dates"]
                )
            ])
        
        return foods
    
    def _adjust_remaining_meals(
        self,
        remaining_meals: List[MealPlan],
        missed_meal: MealPlan,
        disease_codes: List[str],
        recovery_choice: str
    ) -> List[MealPlan]:
        """Adjust remaining meals based on recovery strategy."""
        
        adjusted = []
        
        for i, meal in enumerate(remaining_meals):
            adjusted_meal = meal.copy()
            
            if recovery_choice == "adjust_next" and i == 0:
                # First remaining meal gets extra nutrition
                adjusted_meal.portion_guidance = "slightly_larger"
                adjusted_meal.pre_meal_note = (
                    f"📌 This meal is slightly larger to compensate for missed {missed_meal.meal_type.value}"
                )
                
                # Add some foods from missed meal if compatible
                for food in missed_meal.foods[:1]:
                    food_copy = food.copy()
                    food_copy.quantity = "smaller portion"
                    food_copy.is_optional = True
                    food_copy.disease_notes = "Added from missed meal"
                    adjusted_meal.foods.append(food_copy)
            
            elif recovery_choice == "skip_entirely":
                # Slightly increase all remaining meals
                adjusted_meal.portion_guidance = "normal_plus"
                if i == 0:
                    adjusted_meal.pre_meal_note = "📌 Focus on eating this meal on time"
            
            # Adjust timing if needed
            if i == 0:
                # Don't eat too close to missed meal time
                current_time = datetime.now()
                scheduled = self._parse_time(adjusted_meal.scheduled_time)
                if scheduled and (scheduled - current_time).total_seconds() < 30 * 60:
                    # Delay by 30 minutes
                    new_time = current_time + timedelta(minutes=30)
                    adjusted_meal.scheduled_time = new_time.strftime("%H:%M")
                    adjusted_meal.disease_warnings.append(
                        "⏰ Timing adjusted to allow proper digestion"
                    )
            
            adjusted.append(adjusted_meal)
        
        return adjusted
    
    def _get_foods_to_avoid_today(
        self,
        disease_codes: List[str],
        missed_meal_type: MealType
    ) -> List[str]:
        """Get foods to avoid for rest of the day."""
        
        avoid = [
            "Heavy fried foods",
            "Excessive sugar",
            "Large portions"
        ]
        
        for code in disease_codes:
            constraints = get_disease_constraints(code)
            if constraints:
                avoid.extend(constraints.foods_to_avoid[:3])
        
        # Add meal-specific avoidances
        if missed_meal_type == MealType.BREAKFAST:
            avoid.append("Skipping lunch - very important today")
        elif missed_meal_type == MealType.LUNCH:
            avoid.append("Heavy dinner - keep it light")
        
        return list(set(avoid))
    
    def _build_explanation(
        self,
        meal_type: MealType,
        disease_codes: List[str],
        recovery_choice: str,
        adjusted_count: int
    ) -> str:
        """Build human-readable explanation of the recovery plan."""
        
        explanations = [
            f"You missed your {meal_type.value.replace('_', ' ')}."
        ]
        
        # Disease-specific explanations
        for code in disease_codes:
            constraints = get_disease_constraints(code)
            if constraints:
                if "diabetes" in code:
                    explanations.append(
                        "For better blood sugar control, we've adjusted your remaining meals."
                    )
                elif code == "thyroid_hypothyroid":
                    explanations.append(
                        "To maintain your energy levels, please follow the adjusted plan."
                    )
                elif code == "low_bp":
                    explanations.append(
                        "To prevent dizziness, please eat the recommended recovery foods."
                    )
                break  # One explanation is enough
        
        # Recovery choice explanation
        if recovery_choice == "recovery_snack":
            explanations.append(
                "We've recommended a quick recovery snack to stabilize your energy."
            )
        elif recovery_choice == "adjust_next":
            explanations.append(
                f"Your next meal has been adjusted to include missed nutrients."
            )
        elif recovery_choice == "skip_entirely":
            explanations.append(
                f"We've distributed the missed nutrition across {adjusted_count} remaining meals."
            )
        
        explanations.append(
            "Your Health Score impact is minimized by following this recovery plan. 💚"
        )
        
        return " ".join(explanations)
    
    def _get_hydration_advice(self, disease_codes: List[str]) -> str:
        """Get hydration advice based on diseases."""
        
        if "low_bp" in disease_codes:
            return "🥤 Drink salted lemonade or ORS to maintain blood pressure"
        elif "jaundice" in disease_codes:
            return "🥤 Increase fluid intake - coconut water and fresh juices recommended"
        elif any("diabetes" in d for d in disease_codes):
            return "💧 Drink plenty of water. Avoid sugary drinks."
        else:
            return "💧 Stay hydrated. Drink at least 2 glasses of water in the next hour."
    
    def _get_activity_advice(
        self,
        disease_codes: List[str],
        missed_meal_type: MealType
    ) -> Optional[str]:
        """Get activity advice after missed meal."""
        
        if missed_meal_type == MealType.BREAKFAST:
            if any("diabetes" in d for d in disease_codes):
                return "🚶 Avoid strenuous exercise until you've eaten. Light walking is okay."
            return "Take it easy until you've had your recovery snack."
        
        if "low_bp" in disease_codes:
            return "🛋️ Rest for a few minutes. Avoid standing for long periods."
        
        return None
    
    def _get_next_check_time(
        self,
        remaining_meals: List[MealPlan],
        current_time: datetime
    ) -> str:
        """Calculate when to next check on the user."""
        
        if remaining_meals:
            next_meal = remaining_meals[0]
            return next_meal.scheduled_time
        else:
            # End of day - check tomorrow morning
            return "07:00"
    
    def _parse_time(self, time_str: str) -> Optional[datetime]:
        """Parse time string to datetime today."""
        try:
            hour, minute = map(int, time_str.split(":"))
            return datetime.combine(date.today(), time(hour, minute))
        except:
            return None


# Global instances
meal_detector = MealDetector()
reeval_engine = ReEvaluationEngine()


def get_meal_detector() -> MealDetector:
    """Get meal detector instance."""
    return meal_detector


def get_reeval_engine() -> ReEvaluationEngine:
    """Get re-evaluation engine instance."""
    return reeval_engine
