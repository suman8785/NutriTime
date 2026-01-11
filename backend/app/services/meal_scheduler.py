"""
Meal Scheduler Service
Generates dynamic meal slots based on wake/sleep times and disease requirements.
Uses clinical guidelines for optimal meal spacing.
"""

from datetime import datetime, time, timedelta
from typing import List, Dict, Optional, Tuple
from app.db.models.disease import MealType, MealConstraint, TimeWindow

# Disease-specific meal configurations based on clinical guidelines
# Sources: ADA (American Diabetes Association), ICMR (Indian Council of Medical Research)
DISEASE_MEAL_CONFIG = {
    "diabetes_type1": {
        "meal_count": 7,
        "max_fasting_hours": 3,
        "requires_bedtime_snack": True,
        "requires_pre_meal_snack": True,
        "notes": "Frequent small meals to maintain blood glucose. Never skip meals."
    },
    "diabetes_type2": {
        "meal_count": 6,
        "max_fasting_hours": 3.5,
        "requires_bedtime_snack": True,
        "requires_pre_meal_snack": False,
        "notes": "Regular meals to prevent glucose spikes. Monitor carb intake."
    },
    "thyroid_hypothyroid": {
        "meal_count": 5,
        "max_fasting_hours": 4,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "medication_timing": "30-60 min before breakfast on empty stomach",
        "notes": "Regular meals, avoid goitrogens with meals."
    },
    "thyroid_hyperthyroid": {
        "meal_count": 5,
        "max_fasting_hours": 4,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": "Higher calorie needs due to increased metabolism."
    },
    "pcod": {
        "meal_count": 5,
        "max_fasting_hours": 4,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": True,
        "notes": "Low GI foods, balanced meals to manage insulin resistance."
    },
    "ibs": {
        "meal_count": 6,
        "max_fasting_hours": 3.5,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": "Small frequent meals, avoid trigger foods, low FODMAP."
    },
    "jaundice": {
        "meal_count": 6,
        "max_fasting_hours": 3,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": "Very light, easily digestible meals. High fluid intake."
    },
    "anemia": {
        "meal_count": 5,
        "max_fasting_hours": 4,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": "Iron-rich foods with Vitamin C. Avoid tea/coffee with meals."
    },
    "high_bp": {
        "meal_count": 5,
        "max_fasting_hours": 4,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": "DASH diet principles. Low sodium, high potassium."
    },
    "low_bp": {
        "meal_count": 6,
        "max_fasting_hours": 3,
        "requires_bedtime_snack": True,
        "requires_pre_meal_snack": True,
        "notes": "Small frequent meals. Adequate salt and fluids."
    },
    "fatty_liver": {
        "meal_count": 5,
        "max_fasting_hours": 4,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": "Low fat, high fiber. Avoid refined carbs and sugar."
    }
}

# Default configuration for users without specific conditions
DEFAULT_MEAL_CONFIG = {
    "meal_count": 4,
    "max_fasting_hours": 5,
    "requires_bedtime_snack": False,
    "requires_pre_meal_snack": False,
    "notes": "Regular balanced meals."
}

# Meal type templates based on meal count
MEAL_TEMPLATES = {
    4: [MealType.BREAKFAST, MealType.LUNCH, MealType.EVENING_SNACK, MealType.DINNER],
    5: [MealType.BREAKFAST, MealType.MID_MORNING, MealType.LUNCH, MealType.EVENING_SNACK, MealType.DINNER],
    6: [MealType.EARLY_MORNING, MealType.BREAKFAST, MealType.MID_MORNING, MealType.LUNCH, MealType.EVENING_SNACK, MealType.DINNER],
    7: [MealType.EARLY_MORNING, MealType.BREAKFAST, MealType.MID_MORNING, MealType.LUNCH, MealType.EVENING_SNACK, MealType.DINNER, MealType.BEDTIME],
}


def parse_time(time_str: str) -> time:
    """Parse time string (HH:MM) to time object."""
    try:
        parts = time_str.split(":")
        return time(int(parts[0]), int(parts[1]))
    except (ValueError, IndexError):
        return time(6, 30)  # Default wake time


def time_to_minutes(t: time) -> int:
    """Convert time to minutes from midnight."""
    return t.hour * 60 + t.minute


def minutes_to_time(minutes: int) -> time:
    """Convert minutes from midnight to time."""
    # Handle next day overflow
    minutes = minutes % (24 * 60)
    return time(minutes // 60, minutes % 60)


def format_time(t: time) -> str:
    """Format time as HH:MM string."""
    return t.strftime("%H:%M")


def get_merged_meal_config(disease_codes: List[str]) -> Dict:
    """
    Merge meal configurations for multiple diseases.
    Uses the most restrictive (highest meal count, lowest fasting hours).
    """
    if not disease_codes:
        return DEFAULT_MEAL_CONFIG.copy()
    
    merged = {
        "meal_count": 4,
        "max_fasting_hours": 5,
        "requires_bedtime_snack": False,
        "requires_pre_meal_snack": False,
        "notes": []
    }
    
    for code in disease_codes:
        config = DISEASE_MEAL_CONFIG.get(code, DEFAULT_MEAL_CONFIG)
        merged["meal_count"] = max(merged["meal_count"], config.get("meal_count", 4))
        merged["max_fasting_hours"] = min(merged["max_fasting_hours"], config.get("max_fasting_hours", 5))
        merged["requires_bedtime_snack"] = merged["requires_bedtime_snack"] or config.get("requires_bedtime_snack", False)
        merged["requires_pre_meal_snack"] = merged["requires_pre_meal_snack"] or config.get("requires_pre_meal_snack", False)
        if config.get("notes"):
            merged["notes"].append(f"{code}: {config['notes']}")
    
    return merged


def calculate_meal_slots(
    wake_time: str,
    sleep_time: str,
    disease_codes: List[str]
) -> List[MealConstraint]:
    """
    Calculate optimal meal slots based on wake/sleep times and disease requirements.
    
    Clinical Guidelines Applied:
    - First meal within 30-60 minutes of waking
    - Last meal 2-3 hours before sleep
    - Disease-specific meal frequency
    - Equal spacing between meals where possible
    
    Args:
        wake_time: Wake up time as HH:MM
        sleep_time: Sleep time as HH:MM
        disease_codes: List of user's disease codes
    
    Returns:
        List of MealConstraint objects with optimal timing
    """
    wake = parse_time(wake_time)
    sleep = parse_time(sleep_time)
    
    config = get_merged_meal_config(disease_codes)
    meal_count = config["meal_count"]
    
    # Calculate awake period in minutes
    wake_mins = time_to_minutes(wake)
    sleep_mins = time_to_minutes(sleep)
    
    # Handle overnight (sleep before midnight, wake after)
    if sleep_mins <= wake_mins:
        sleep_mins += 24 * 60
    
    awake_minutes = sleep_mins - wake_mins
    
    # First meal: 30-45 mins after wake
    first_meal_offset = 30
    
    # Last meal: 2-3 hours before sleep (based on disease - diabetes needs later snack)
    last_meal_before_sleep = 120 if config["requires_bedtime_snack"] else 150
    
    # Usable eating window
    eating_window = awake_minutes - first_meal_offset - last_meal_before_sleep
    
    # Get meal types for this count
    meal_types = MEAL_TEMPLATES.get(meal_count, MEAL_TEMPLATES[5])
    
    # Adjust for bedtime snack
    if config["requires_bedtime_snack"] and MealType.BEDTIME not in meal_types:
        meal_types = list(meal_types) + [MealType.BEDTIME]
    
    actual_meal_count = len(meal_types)
    
    # Calculate interval between meals
    if actual_meal_count > 1:
        interval = eating_window / (actual_meal_count - 1)
    else:
        interval = eating_window
    
    # Ensure minimum interval based on disease
    min_interval = config["max_fasting_hours"] * 60
    if interval > min_interval:
        interval = min_interval
    
    # Generate meal constraints
    constraints = []
    current_time_mins = wake_mins + first_meal_offset
    
    for i, meal_type in enumerate(meal_types):
        # Calculate optimal time
        if meal_type == MealType.BEDTIME:
            # Bedtime snack is 30 mins before sleep
            optimal_mins = sleep_mins - 30
        elif i == 0:
            optimal_mins = current_time_mins
        else:
            optimal_mins = wake_mins + first_meal_offset + int(i * interval)
        
        # Ensure we don't go past sleep time
        if optimal_mins > sleep_mins - 30:
            optimal_mins = sleep_mins - 60
        
        # Create time window (±30 mins flexibility)
        window_start = optimal_mins - 30
        window_end = optimal_mins + 30
        
        # Ensure window is within waking hours
        window_start = max(window_start, wake_mins + 15)
        window_end = min(window_end, sleep_mins - 30)
        
        optimal_time = minutes_to_time(optimal_mins)
        start_time = minutes_to_time(window_start)
        end_time = minutes_to_time(window_end)
        
        # Determine if meal is required based on type and disease
        is_required = meal_type in [MealType.BREAKFAST, MealType.LUNCH, MealType.DINNER]
        if config["requires_bedtime_snack"] and meal_type == MealType.BEDTIME:
            is_required = True
        
        # Max delay varies by disease
        max_delay = 30 if config["max_fasting_hours"] <= 3 else 45
        
        constraint = MealConstraint(
            meal_type=meal_type,
            time_window=TimeWindow(
                start=format_time(start_time),
                end=format_time(end_time),
                optimal=format_time(optimal_time)
            ),
            required=is_required,
            portion_size=get_portion_guidance(meal_type, disease_codes),
            max_delay_minutes=max_delay
        )
        
        constraints.append(constraint)
    
    return constraints


def get_portion_guidance(meal_type: MealType, disease_codes: List[str]) -> str:
    """Get portion size guidance based on meal type and diseases."""
    
    # Base portions
    portions = {
        MealType.EARLY_MORNING: "very_small",
        MealType.BREAKFAST: "medium",
        MealType.MID_MORNING: "small",
        MealType.LUNCH: "large",
        MealType.AFTERNOON: "small",
        MealType.AFTERNOON_SNACK: "small",
        MealType.EVENING_SNACK: "small",
        MealType.DINNER: "medium",
        MealType.BEDTIME: "very_small"
    }
    
    base_portion = portions.get(meal_type, "medium")
    
    # Adjust for diseases
    if any(d in disease_codes for d in ["jaundice", "ibs"]):
        # Reduce all portions
        if base_portion == "large":
            return "medium"
        elif base_portion == "medium":
            return "small"
    
    if any(d in disease_codes for d in ["diabetes_type1", "diabetes_type2", "low_bp"]):
        # Smaller, more frequent - reduce main meals
        if base_portion == "large":
            return "medium"
    
    return base_portion


def get_meal_schedule_summary(
    wake_time: str,
    sleep_time: str,
    disease_codes: List[str]
) -> Dict:
    """
    Get a summary of the meal schedule for display purposes.
    
    Returns dict with:
    - meal_count: Total number of meals
    - meals: List of {type, time, is_required}
    - notes: Disease-specific notes
    """
    constraints = calculate_meal_slots(wake_time, sleep_time, disease_codes)
    config = get_merged_meal_config(disease_codes)
    
    meals = []
    for c in constraints:
        meals.append({
            "type": c.meal_type.value,
            "time": c.time_window.optimal,
            "window": f"{c.time_window.start} - {c.time_window.end}",
            "is_required": c.required,
            "portion": c.portion_size
        })
    
    return {
        "meal_count": len(meals),
        "max_fasting_hours": config["max_fasting_hours"],
        "meals": meals,
        "notes": config.get("notes", [])
    }
