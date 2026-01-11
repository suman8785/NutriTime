"""
Disease Model and Constraint Definitions
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Tuple
from enum import Enum
from datetime import time


class RiskLevel(str, Enum):
    """Risk severity levels."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class MealType(str, Enum):
    """Types of meals."""
    EARLY_MORNING = "early_morning"
    BREAKFAST = "breakfast"
    MID_MORNING = "mid_morning"
    LUNCH = "lunch"
    AFTERNOON = "afternoon"
    AFTERNOON_SNACK = "afternoon_snack"
    EVENING_SNACK = "evening_snack"
    DINNER = "dinner"
    BEDTIME = "bedtime"


class TimeWindow(BaseModel):
    """Time window for meals."""
    start: str = Field(..., description="Start time HH:MM")
    end: str = Field(..., description="End time HH:MM")
    optimal: str = Field(..., description="Optimal time HH:MM")


class MealConstraint(BaseModel):
    """Constraints for a specific meal type."""
    meal_type: MealType
    time_window: TimeWindow
    max_delay_minutes: int = Field(default=30, description="Maximum allowed delay")
    required: bool = Field(default=True, description="Whether this meal is mandatory")
    portion_size: str = Field(default="medium", description="small, medium, large")


class DiseaseConstraints(BaseModel):
    """Complete constraints for a disease type."""
    disease_code: str
    disease_name: str
    description: str
    
    # Meal timing
    meal_schedule: List[MealConstraint]
    max_fasting_hours: float = Field(default=5.0, description="Maximum hours between meals")
    min_meal_gap_minutes: int = Field(default=120, description="Minimum gap between meals")
    
    # High-risk windows
    high_risk_windows: List[TimeWindow] = Field(default_factory=list)
    risk_explanations: Dict[str, str] = Field(default_factory=dict)
    
    # Food recommendations
    recommended_foods: List[str] = Field(default_factory=list)
    foods_to_avoid: List[str] = Field(default_factory=list)
    foods_to_limit: List[str] = Field(default_factory=list)
    
    # Nutritional focus (not calorie counting)
    focus_nutrients: List[str] = Field(default_factory=list)
    avoid_nutrients: List[str] = Field(default_factory=list)
    
    # Missed meal recovery
    recovery_strategies: Dict[str, str] = Field(default_factory=dict)
    emergency_foods: List[str] = Field(default_factory=list)
    
    # Warnings
    warning_messages: Dict[str, str] = Field(default_factory=dict)
    
    class Config:
        json_encoders = {
            time: lambda v: v.strftime("%H:%M")
        }


class MissedMealRisk(BaseModel):
    """Risk assessment for a missed meal."""
    meal_type: MealType
    disease_code: str
    risk_level: RiskLevel
    risk_explanation: str
    immediate_action: str
    recovery_options: List[str]
    time_sensitivity: str = Field(description="How urgently action is needed")


class RecoveryPlan(BaseModel):
    """Recovery plan after missed meal."""
    original_meal: MealType
    missed_at: str
    detected_at: str
    risk_assessment: MissedMealRisk
    adjusted_schedule: List[Dict]
    explanation: str
    foods_to_eat_now: List[str]
    foods_to_avoid_today: List[str]


# Pre-defined disease constraints
DISEASE_CONSTRAINTS: Dict[str, DiseaseConstraints] = {
    "diabetes_type1": DiseaseConstraints(
        disease_code="diabetes_type1",
        disease_name="Type 1 Diabetes",
        description="Autoimmune condition requiring insulin management with strict meal timing",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.EARLY_MORNING,
                time_window=TimeWindow(start="06:00", end="06:30", optimal="06:15"),
                max_delay_minutes=15,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="07:00", end="08:30", optimal="07:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:00", end="11:00", optimal="10:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:00", end="13:30", optimal="12:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:00", end="17:00", optimal="16:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="19:00", end="20:00", optimal="19:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.BEDTIME,
                time_window=TimeWindow(start="21:30", end="22:00", optimal="21:45"),
                max_delay_minutes=15,
                required=True,
                portion_size="small"
            ),
        ],
        max_fasting_hours=4.0,
        min_meal_gap_minutes=90,
        high_risk_windows=[
            TimeWindow(start="02:00", end="04:00", optimal="03:00"),
            TimeWindow(start="10:00", end="12:00", optimal="11:00"),
        ],
        risk_explanations={
            "02:00-04:00": "Nocturnal hypoglycemia risk - liver glucose production drops",
            "10:00-12:00": "Mid-morning dip - insulin action peaks from breakfast dose"
        },
        recommended_foods=[
            "Whole wheat roti", "Brown rice", "Oats", "Moong dal", "Palak",
            "Methi", "Karela", "Lauki", "Almonds", "Walnuts", "Curd",
            "Paneer", "Egg whites", "Fish", "Chicken breast"
        ],
        foods_to_avoid=[
            "White rice", "Maida products", "Sugar", "Honey", "Jaggery",
            "Mango", "Banana", "Grapes", "Potato chips", "Packaged juices",
            "Soft drinks", "Sweets", "Fried foods"
        ],
        foods_to_limit=[
            "Potato", "Sweet potato", "Corn", "White bread", "Pasta"
        ],
        focus_nutrients=["Fiber", "Protein", "Complex carbs", "Healthy fats"],
        avoid_nutrients=["Simple sugars", "Refined carbs", "Trans fats"],
        recovery_strategies={
            "missed_breakfast": "Have a small protein-rich snack within 30 mins. Adjust mid-morning snack timing.",
            "missed_lunch": "Eat a light meal immediately. Monitor blood sugar closely for next 4 hours.",
            "missed_dinner": "Have a balanced snack. Increase bedtime snack slightly."
        },
        emergency_foods=["Glucose tablets", "Apple juice (small)", "Crackers with peanut butter"],
        warning_messages={
            "delayed_meal": "⚠️ Delaying meals with Type 1 Diabetes can cause blood sugar fluctuations. Your insulin timing is synced with meals.",
            "missed_meal": "🚨 Missing meals is risky with Type 1 Diabetes. It can cause hypoglycemia. Please eat something immediately.",
            "late_night": "⏰ Eating too late can affect overnight blood sugar control."
        }
    ),
    
    "diabetes_type2": DiseaseConstraints(
        disease_code="diabetes_type2",
        disease_name="Type 2 Diabetes",
        description="Metabolic condition requiring consistent meal timing for blood sugar management",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="07:00", end="09:00", optimal="08:00"),
                max_delay_minutes=45,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:30", end="11:30", optimal="11:00"),
                max_delay_minutes=30,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:30", end="14:00", optimal="13:00"),
                max_delay_minutes=45,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:30", end="17:30", optimal="17:00"),
                max_delay_minutes=30,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="19:00", end="20:30", optimal="19:30"),
                max_delay_minutes=45,
                required=True,
                portion_size="medium"
            ),
        ],
        max_fasting_hours=5.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="22:00", end="06:00", optimal="00:00"),
        ],
        risk_explanations={
            "22:00-06:00": "Late night eating disrupts insulin sensitivity and promotes fat storage"
        },
        recommended_foods=[
            "Multigrain roti", "Brown rice", "Quinoa", "Daliya", "Moong dal",
            "Masoor dal", "Green vegetables", "Salads", "Sprouts", "Paneer",
            "Tofu", "Grilled chicken", "Fish", "Nuts", "Seeds"
        ],
        foods_to_avoid=[
            "White rice (excess)", "Maida", "Sugar", "Sweets", "Desserts",
            "Fried foods", "Packaged snacks", "Sugary drinks"
        ],
        foods_to_limit=[
            "Potato", "White bread", "Fruit juices", "Dried fruits"
        ],
        focus_nutrients=["Fiber", "Protein", "Low GI carbs"],
        avoid_nutrients=["High GI foods", "Added sugars", "Saturated fats"],
        recovery_strategies={
            "missed_breakfast": "Have a fiber-rich snack. Keep lunch on time with extra vegetables.",
            "missed_lunch": "Eat a light balanced meal. Have dinner slightly earlier.",
            "missed_dinner": "Have a light protein-rich snack. Do not sleep hungry."
        },
        emergency_foods=["Handful of nuts", "Vegetable sticks", "Greek yogurt"],
        warning_messages={
            "delayed_meal": "⚠️ Delayed meals can cause blood sugar spikes later. Try to maintain regular timings.",
            "missed_meal": "⚠️ Missing meals may lead to overeating later and blood sugar spikes.",
            "late_night": "🌙 Late night eating is particularly harmful for Type 2 Diabetes. It worsens insulin resistance."
        }
    ),

    "thyroid_hypothyroid": DiseaseConstraints(
        disease_code="thyroid_hypothyroid",
        disease_name="Hypothyroidism",
        description="Underactive thyroid requiring consistent meal timing and medication coordination",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.EARLY_MORNING,
                time_window=TimeWindow(start="06:00", end="06:30", optimal="06:00"),
                max_delay_minutes=15,
                required=True,
                portion_size="small"  # Just medication + water
            ),
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="07:30", end="08:30", optimal="08:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:00", end="13:00", optimal="12:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:00", end="17:00", optimal="16:30"),
                max_delay_minutes=30,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="18:30", end="19:30", optimal="19:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
        ],
        max_fasting_hours=5.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="06:00", end="07:30", optimal="06:30"),
        ],
        risk_explanations={
            "06:00-07:30": "Thyroid medication must be taken on empty stomach. No food for 30-60 minutes after."
        },
        recommended_foods=[
            "Iodized salt", "Seafood", "Eggs", "Dairy", "Lean meats",
            "Whole grains", "Fruits", "Vegetables", "Nuts", "Seeds"
        ],
        foods_to_avoid=[
            "Soy products (excess)", "Raw cruciferous vegetables (excess)",
            "Processed foods", "Sugary foods"
        ],
        foods_to_limit=[
            "Cabbage", "Broccoli", "Cauliflower", "Kale (raw)", "Coffee (near medication)"
        ],
        focus_nutrients=["Iodine", "Selenium", "Zinc", "Protein"],
        avoid_nutrients=["Goitrogens (raw)", "Excess fiber (near medication)"],
        recovery_strategies={
            "missed_medication_window": "Take medication as soon as remembered. Adjust breakfast timing accordingly.",
            "missed_breakfast": "Ensure medication was taken. Have a light snack.",
            "missed_lunch": "Eat a balanced meal. Keep dinner on time."
        },
        emergency_foods=["Nuts", "Boiled eggs", "Fruit"],
        warning_messages={
            "early_eating": "⚠️ Eating too soon after thyroid medication reduces absorption. Wait at least 30-60 minutes.",
            "missed_meal": "⚠️ Regular meals help maintain energy with hypothyroidism. Skipping can worsen fatigue.",
            "goitrogen_warning": "ℹ️ Cook cruciferous vegetables to reduce goitrogen content."
        }
    ),

    "pcod": DiseaseConstraints(
        disease_code="pcod",
        disease_name="PCOD/PCOS",
        description="Hormonal disorder requiring low GI diet with consistent meal timing",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="08:00", end="09:30", optimal="08:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="11:00", end="11:30", optimal="11:15"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:30", end="14:00", optimal="13:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:00", end="17:00", optimal="16:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="18:30", end="20:00", optimal="19:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
        ],
        max_fasting_hours=4.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="21:00", end="06:00", optimal="00:00"),
        ],
        risk_explanations={
            "21:00-06:00": "Late night snacking worsens insulin resistance and hormonal imbalance"
        },
        recommended_foods=[
            "Leafy greens", "Berries", "Fatty fish", "Nuts", "Seeds",
            "Whole grains", "Legumes", "Lean proteins", "Anti-inflammatory spices",
            "Turmeric", "Cinnamon", "Green tea"
        ],
        foods_to_avoid=[
            "Refined carbs", "Sugary foods", "Processed foods", "Dairy (excess)",
            "Red meat (excess)", "Fried foods", "Caffeine (excess)"
        ],
        foods_to_limit=[
            "White rice", "White bread", "Potatoes", "High GI fruits"
        ],
        focus_nutrients=["Fiber", "Omega-3", "Antioxidants", "Low GI carbs"],
        avoid_nutrients=["High GI foods", "Saturated fats", "Added sugars"],
        recovery_strategies={
            "missed_breakfast": "Don't skip! Have a protein-rich snack immediately.",
            "missed_lunch": "Eat a light meal with protein and vegetables.",
            "missed_snack": "Can be skipped if lunch and dinner are well-timed."
        },
        emergency_foods=["Handful of almonds", "Apple slices", "Greek yogurt"],
        warning_messages={
            "delayed_meal": "⚠️ Irregular eating worsens insulin resistance in PCOD.",
            "missed_meal": "⚠️ Skipping meals can trigger hormonal fluctuations.",
            "late_night": "🚫 Strict no eating after 9 PM for better hormone regulation."
        }
    ),

    "ibs": DiseaseConstraints(
        disease_code="ibs",
        disease_name="Irritable Bowel Syndrome",
        description="Digestive disorder requiring small, frequent meals and trigger avoidance",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="07:30", end="09:00", optimal="08:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:30", end="11:00", optimal="10:45"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:00", end="13:30", optimal="12:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.AFTERNOON_SNACK,
                time_window=TimeWindow(start="15:00", end="15:30", optimal="15:15"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="17:00", end="17:30", optimal="17:15"),
                max_delay_minutes=20,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="18:00", end="19:30", optimal="18:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
        ],
        max_fasting_hours=5.0,
        min_meal_gap_minutes=90,
        high_risk_windows=[
            TimeWindow(start="immediately_after_meals", end="30_min", optimal="post_meal"),
        ],
        risk_explanations={
            "post_meal": "Large meals can trigger IBS symptoms. Small, frequent meals are key."
        },
        recommended_foods=[
            "Rice", "Oats", "Bananas", "Papaya", "Cooked vegetables",
            "Lean proteins", "Ginger", "Peppermint tea", "Probiotics"
        ],
        foods_to_avoid=[
            "Dairy (if lactose intolerant)", "Beans", "Cabbage", "Onions",
            "Garlic", "Spicy foods", "Caffeine", "Alcohol", "Carbonated drinks"
        ],
        foods_to_limit=[
            "High FODMAP foods", "Raw vegetables", "Fatty foods"
        ],
        focus_nutrients=["Soluble fiber", "Probiotics", "Easy-digest proteins"],
        avoid_nutrients=["High FODMAPs", "Insoluble fiber (excess)", "Artificial sweeteners"],
        recovery_strategies={
            "missed_meal": "Have a very light snack. Avoid heavy compensation.",
            "overeating": "Take a gentle walk. Have peppermint tea.",
            "trigger_eaten": "Stay hydrated. Rest. Next meal should be bland."
        },
        emergency_foods=["Rice crackers", "Banana", "Plain toast"],
        warning_messages={
            "large_meal": "⚠️ Large meals can trigger IBS flare-ups. Stick to small portions.",
            "trigger_warning": "⚠️ This food may trigger IBS symptoms. Consider alternatives.",
            "stress_eating": "🧘 Stress worsens IBS. Eat mindfully and slowly."
        }
    ),

    "jaundice": DiseaseConstraints(
        disease_code="jaundice",
        disease_name="Jaundice (Recovery)",
        description="Liver condition requiring light, easily digestible meals",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.EARLY_MORNING,
                time_window=TimeWindow(start="06:30", end="07:00", optimal="06:45"),
                max_delay_minutes=15,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="08:00", end="09:00", optimal="08:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:30", end="11:00", optimal="10:45"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:00", end="13:00", optimal="12:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:00", end="16:30", optimal="16:15"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="18:00", end="19:00", optimal="18:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
        ],
        max_fasting_hours=4.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="any_time", end="any_time", optimal="heavy_fat"),
        ],
        risk_explanations={
            "heavy_fat": "Fatty foods stress the recovering liver significantly"
        },
        recommended_foods=[
            "Sugarcane juice", "Coconut water", "Lemon water", "Barley water",
            "Khichdi", "Moong dal", "Rice", "Boiled vegetables", "Papaya",
            "Watermelon", "Pomegranate", "Buttermilk"
        ],
        foods_to_avoid=[
            "Oily foods", "Fried foods", "Red meat", "Alcohol", "Butter",
            "Ghee (excess)", "Cream", "Cheese", "Processed foods", "Spicy foods"
        ],
        foods_to_limit=[
            "Eggs (initially)", "Non-veg (initially)", "Strong spices"
        ],
        focus_nutrients=["Easily digestible carbs", "Fluids", "Light proteins"],
        avoid_nutrients=["Fats", "Heavy proteins", "Alcohol"],
        recovery_strategies={
            "missed_meal": "Have fresh fruit juice or coconut water immediately.",
            "low_energy": "Increase fluid intake. Have sugarcane juice.",
            "nausea": "Sip lemon water. Have very light foods."
        },
        emergency_foods=["Coconut water", "Sugarcane juice", "Watermelon"],
        warning_messages={
            "fat_warning": "⚠️ Your liver is recovering. Avoid fatty foods strictly.",
            "missed_meal": "⚠️ Regular light meals are essential for recovery.",
            "progress": "💚 Stick to the diet for faster recovery."
        }
    ),

    "anemia": DiseaseConstraints(
        disease_code="anemia",
        disease_name="Anemia",
        description="Blood condition requiring iron-rich diet with proper absorption timing",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="08:00", end="09:30", optimal="08:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="11:00", end="11:30", optimal="11:15"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:30", end="14:00", optimal="13:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="large"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:30", end="17:30", optimal="17:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="19:00", end="20:30", optimal="19:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
        ],
        max_fasting_hours=5.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="with_iron_foods", end="2_hours_after", optimal="tea_coffee"),
        ],
        risk_explanations={
            "tea_coffee": "Tea/coffee with or near iron-rich meals blocks absorption by 60-70%"
        },
        recommended_foods=[
            "Spinach", "Beetroot", "Pomegranate", "Dates", "Jaggery",
            "Organ meats", "Red meat", "Eggs", "Legumes", "Fortified cereals",
            "Vitamin C foods (with iron)", "Amla", "Lemon"
        ],
        foods_to_avoid=[
            "Tea with meals", "Coffee with meals", "Calcium supplements with iron foods"
        ],
        foods_to_limit=[
            "Dairy (near iron-rich meals)", "Phytate-rich foods (near iron)"
        ],
        focus_nutrients=["Iron", "Vitamin C", "Vitamin B12", "Folate"],
        avoid_nutrients=["Iron blockers (tannins, phytates, calcium) near iron foods"],
        recovery_strategies={
            "missed_iron_meal": "Have iron-rich food in next meal with vitamin C.",
            "low_energy": "Immediate iron-rich snack like dates or beetroot juice.",
            "dizziness": "Rest and have iron supplement if prescribed."
        },
        emergency_foods=["Dates", "Beetroot juice", "Pomegranate"],
        warning_messages={
            "tea_timing": "⚠️ Avoid tea/coffee 1 hour before and 2 hours after iron-rich meals.",
            "missed_meal": "⚠️ Consistent iron intake is crucial. Don't skip meals.",
            "absorption_tip": "💡 Add lemon or amla to iron-rich foods for better absorption."
        }
    ),

    "high_bp": DiseaseConstraints(
        disease_code="high_bp",
        disease_name="High Blood Pressure (Hypertension)",
        description="Cardiovascular condition requiring low sodium diet with regular meal timing",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="07:00", end="08:30", optimal="07:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:30", end="11:00", optimal="10:45"),
                max_delay_minutes=20,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:00", end="13:30", optimal="12:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:00", end="17:00", optimal="16:30"),
                max_delay_minutes=30,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="18:30", end="20:00", optimal="19:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
        ],
        max_fasting_hours=5.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="high_sodium", end="any_time", optimal="any_time"),
        ],
        risk_explanations={
            "high_sodium": "High sodium intake directly raises blood pressure"
        },
        recommended_foods=[
            "Bananas", "Leafy greens", "Potatoes", "Tomatoes", "Oranges",
            "Oats", "Whole grains", "Fish", "Nuts", "Seeds", "Low-fat dairy",
            "Garlic", "Beetroot"
        ],
        foods_to_avoid=[
            "Pickles", "Papad", "Processed foods", "Canned foods", "Salty snacks",
            "Excess salt", "Alcohol", "Caffeine (excess)", "Red meat"
        ],
        foods_to_limit=[
            "Salt", "Cheese", "Ready-to-eat foods", "Restaurant foods"
        ],
        focus_nutrients=["Potassium", "Magnesium", "Fiber", "Omega-3"],
        avoid_nutrients=["Sodium", "Saturated fats", "Trans fats"],
        recovery_strategies={
            "high_sodium_eaten": "Drink plenty of water. Have potassium-rich foods.",
            "missed_meal": "Have a DASH-compliant snack. Avoid compensatory overeating.",
            "stress_eating": "Practice mindful eating. Stress raises BP too."
        },
        emergency_foods=["Banana", "Unsalted nuts", "Fresh fruit"],
        warning_messages={
            "sodium_warning": "⚠️ High sodium detected in this meal. Consider alternatives.",
            "missed_meal": "⚠️ Skipping meals can lead to overeating and BP spikes.",
            "dash_tip": "💡 Follow DASH diet: rich in fruits, vegetables, whole grains."
        }
    ),

    "low_bp": DiseaseConstraints(
        disease_code="low_bp",
        disease_name="Low Blood Pressure (Hypotension)",
        description="Cardiovascular condition requiring small frequent meals and adequate fluids",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.EARLY_MORNING,
                time_window=TimeWindow(start="06:30", end="07:00", optimal="06:45"),
                max_delay_minutes=15,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="08:00", end="09:00", optimal="08:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:30", end="11:00", optimal="10:45"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:30", end="13:30", optimal="13:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.AFTERNOON,
                time_window=TimeWindow(start="15:00", end="15:30", optimal="15:15"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="17:00", end="17:30", optimal="17:15"),
                max_delay_minutes=20,
                required=True,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="19:00", end="20:00", optimal="19:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="small"
            ),
        ],
        max_fasting_hours=3.0,
        min_meal_gap_minutes=90,
        high_risk_windows=[
            TimeWindow(start="after_meals", end="30_min", optimal="post_meal"),
            TimeWindow(start="morning", end="rising", optimal="wake_up"),
        ],
        risk_explanations={
            "post_meal": "Large meals can cause postprandial hypotension",
            "wake_up": "BP is lowest in morning. Eat soon after waking."
        },
        recommended_foods=[
            "Adequate salt", "Fluids", "Coffee", "Small meals", "Lean proteins",
            "Complex carbs", "Beetroot", "Pomegranate", "Raisins", "Almonds"
        ],
        foods_to_avoid=[
            "Large meals", "Alcohol", "Very hot foods"
        ],
        foods_to_limit=[
            "Heavy carb-only meals"
        ],
        focus_nutrients=["Fluids", "Salt", "B vitamins", "Folate"],
        avoid_nutrients=["Alcohol"],
        recovery_strategies={
            "dizziness": "Sit down. Drink water with salt. Eat something salty.",
            "missed_meal": "Eat immediately. Have something salty.",
            "post_meal_dip": "Lie down briefly. Avoid strenuous activity."
        },
        emergency_foods=["Salted lemonade", "ORS", "Salty snack"],
        warning_messages={
            "large_meal": "⚠️ Large meals can drop BP further. Eat smaller portions.",
            "missed_meal": "🚨 Skipping meals is especially risky with low BP.",
            "hydration": "💧 Stay well hydrated. Dehydration worsens low BP."
        }
    ),

    "fatty_liver": DiseaseConstraints(
        disease_code="fatty_liver",
        disease_name="Fatty Liver Disease",
        description="Liver condition requiring low fat diet with weight management focus",
        meal_schedule=[
            MealConstraint(
                meal_type=MealType.BREAKFAST,
                time_window=TimeWindow(start="07:30", end="09:00", optimal="08:00"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.MID_MORNING,
                time_window=TimeWindow(start="10:30", end="11:00", optimal="10:45"),
                max_delay_minutes=20,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.LUNCH,
                time_window=TimeWindow(start="12:00", end="13:30", optimal="12:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
            MealConstraint(
                meal_type=MealType.EVENING_SNACK,
                time_window=TimeWindow(start="16:00", end="17:00", optimal="16:30"),
                max_delay_minutes=30,
                required=False,
                portion_size="small"
            ),
            MealConstraint(
                meal_type=MealType.DINNER,
                time_window=TimeWindow(start="18:00", end="19:30", optimal="18:30"),
                max_delay_minutes=30,
                required=True,
                portion_size="medium"
            ),
        ],
        max_fasting_hours=5.0,
        min_meal_gap_minutes=120,
        high_risk_windows=[
            TimeWindow(start="21:00", end="06:00", optimal="night"),
        ],
        risk_explanations={
            "night": "Late night eating promotes fat accumulation in liver"
        },
        recommended_foods=[
            "Green tea", "Coffee (moderate)", "Leafy greens", "Fatty fish",
            "Olive oil", "Nuts", "Whole grains", "Garlic", "Turmeric",
            "Fruits", "Vegetables"
        ],
        foods_to_avoid=[
            "Alcohol", "Fried foods", "Sugary foods", "White bread",
            "Refined carbs", "Red meat (excess)", "Full-fat dairy"
        ],
        foods_to_limit=[
            "Saturated fats", "Added sugars", "Processed foods"
        ],
        focus_nutrients=["Fiber", "Omega-3", "Antioxidants", "Vitamin E"],
        avoid_nutrients=["Saturated fats", "Trans fats", "Added sugars", "Alcohol"],
        recovery_strategies={
            "fatty_meal_eaten": "Next meals should be very light. Increase vegetables.",
            "missed_meal": "Have a light salad or fruit. Avoid fatty compensation.",
            "late_night_craving": "Have green tea or water. Avoid eating."
        },
        emergency_foods=["Green tea", "Fresh fruit", "Vegetable sticks"],
        warning_messages={
            "fat_warning": "⚠️ Fatty foods worsen liver condition. Choose lean options.",
            "alcohol_warning": "🚫 Alcohol is strictly prohibited with fatty liver.",
            "late_eating": "⚠️ No eating after 9 PM. Your liver needs rest."
        }
    ),
}


def get_disease_constraints(disease_code: str) -> Optional[DiseaseConstraints]:
    """Get constraints for a specific disease."""
    return DISEASE_CONSTRAINTS.get(disease_code)


def get_all_disease_codes() -> List[str]:
    """Get all supported disease codes."""
    return list(DISEASE_CONSTRAINTS.keys())


def merge_constraints(disease_codes: List[str]) -> DiseaseConstraints:
    """
    Merge constraints from multiple diseases.
    Takes the most restrictive constraint for each parameter.
    """
    if not disease_codes:
        raise ValueError("At least one disease code required")
    
    if len(disease_codes) == 1:
        return DISEASE_CONSTRAINTS[disease_codes[0]]
    
    # Start with first disease
    merged = DISEASE_CONSTRAINTS[disease_codes[0]].copy()
    
    for code in disease_codes[1:]:
        other = DISEASE_CONSTRAINTS.get(code)
        if not other:
            continue
        
        # Take minimum fasting hours
        merged.max_fasting_hours = min(merged.max_fasting_hours, other.max_fasting_hours)
        
        # Merge foods to avoid
        merged.foods_to_avoid = list(set(merged.foods_to_avoid + other.foods_to_avoid))
        
        # Merge high-risk windows
        merged.high_risk_windows.extend(other.high_risk_windows)
        
        # Merge warnings
        merged.warning_messages.update(other.warning_messages)
    
    return merged
