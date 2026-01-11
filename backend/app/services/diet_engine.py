"""
Diet Generation Engine
Core service for generating personalized disease-aware diet plans.
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Any
import random
import logging

from app.db.models.user import UserInDB, DiseaseProfile, DietaryPreference
from app.db.models.disease import (
    DiseaseConstraints, MealConstraint, MealType,
    get_disease_constraints, merge_constraints, DISEASE_CONSTRAINTS
)
from app.db.models.diet_plan import (
    FoodItem, MealPlan, DailyPlan, WeeklyDietPlan
)

logger = logging.getLogger(__name__)


# Indian food database organized by category and dietary preference
FOOD_DATABASE = {
    "grains": {
        "vegetarian": [
            {"name": "Whole wheat roti", "name_hindi": "गेहूं की रोटी", "quantity": "2 pieces"},
            {"name": "Brown rice", "name_hindi": "ब्राउन राइस", "quantity": "1 bowl"},
            {"name": "Multigrain roti", "name_hindi": "मल्टीग्रेन रोटी", "quantity": "2 pieces"},
            {"name": "Oats porridge", "name_hindi": "ओट्स दलिया", "quantity": "1 bowl"},
            {"name": "Daliya (broken wheat)", "name_hindi": "दलिया", "quantity": "1 bowl"},
            {"name": "Jowar roti", "name_hindi": "ज्वार की रोटी", "quantity": "2 pieces"},
            {"name": "Bajra roti", "name_hindi": "बाजरे की रोटी", "quantity": "2 pieces"},
            {"name": "Quinoa pulao", "name_hindi": "क्विनोआ पुलाव", "quantity": "1 bowl"},
            {"name": "Poha", "name_hindi": "पोहा", "quantity": "1 plate"},
            {"name": "Upma", "name_hindi": "उपमा", "quantity": "1 bowl"},
            {"name": "Idli", "name_hindi": "इडली", "quantity": "3 pieces"},
            {"name": "Dosa (no oil)", "name_hindi": "डोसा", "quantity": "1 piece"},
        ],
        "non_vegetarian": [
            {"name": "Whole wheat roti", "name_hindi": "गेहूं की रोटी", "quantity": "2 pieces"},
            {"name": "Brown rice", "name_hindi": "ब्राउन राइस", "quantity": "1 bowl"},
        ]
    },
    "proteins": {
        "vegetarian": [
            {"name": "Paneer (grilled)", "name_hindi": "पनीर", "quantity": "100g"},
            {"name": "Tofu curry", "name_hindi": "टोफू करी", "quantity": "1 bowl"},
            {"name": "Moong dal", "name_hindi": "मूंग दाल", "quantity": "1 bowl"},
            {"name": "Masoor dal", "name_hindi": "मसूर दाल", "quantity": "1 bowl"},
            {"name": "Chana dal", "name_hindi": "चना दाल", "quantity": "1 bowl"},
            {"name": "Rajma curry", "name_hindi": "राजमा", "quantity": "1 bowl"},
            {"name": "Chole (chickpeas)", "name_hindi": "छोले", "quantity": "1 bowl"},
            {"name": "Sprouts salad", "name_hindi": "अंकुरित सलाद", "quantity": "1 bowl"},
            {"name": "Mixed dal", "name_hindi": "मिक्स दाल", "quantity": "1 bowl"},
            {"name": "Soybean curry", "name_hindi": "सोयाबीन", "quantity": "1 bowl"},
        ],
        "eggetarian": [
            {"name": "Boiled eggs", "name_hindi": "उबले अंडे", "quantity": "2 pieces"},
            {"name": "Egg bhurji", "name_hindi": "अंडा भुर्जी", "quantity": "2 eggs"},
            {"name": "Egg white omelette", "name_hindi": "अंडे की सफेदी", "quantity": "3 eggs"},
            {"name": "Paneer (grilled)", "name_hindi": "पनीर", "quantity": "100g"},
            {"name": "Moong dal", "name_hindi": "मूंग दाल", "quantity": "1 bowl"},
        ],
        "non_vegetarian": [
            {"name": "Grilled chicken breast", "name_hindi": "ग्रिल्ड चिकन", "quantity": "150g"},
            {"name": "Fish curry", "name_hindi": "मछली करी", "quantity": "1 piece"},
            {"name": "Grilled fish", "name_hindi": "ग्रिल्ड मछली", "quantity": "150g"},
            {"name": "Chicken curry (low oil)", "name_hindi": "चिकन करी", "quantity": "1 bowl"},
            {"name": "Egg curry", "name_hindi": "अंडा करी", "quantity": "2 eggs"},
            {"name": "Moong dal", "name_hindi": "मूंग दाल", "quantity": "1 bowl"},
        ]
    },
    "vegetables": {
        "all": [
            {"name": "Palak sabzi", "name_hindi": "पालक", "quantity": "1 bowl"},
            {"name": "Methi sabzi", "name_hindi": "मेथी", "quantity": "1 bowl"},
            {"name": "Lauki sabzi", "name_hindi": "लौकी", "quantity": "1 bowl"},
            {"name": "Tori sabzi", "name_hindi": "तोरी", "quantity": "1 bowl"},
            {"name": "Bhindi (okra)", "name_hindi": "भिंडी", "quantity": "1 bowl"},
            {"name": "Karela sabzi", "name_hindi": "करेला", "quantity": "1 bowl"},
            {"name": "Mixed vegetable", "name_hindi": "मिक्स सब्जी", "quantity": "1 bowl"},
            {"name": "Cabbage sabzi", "name_hindi": "पत्ता गोभी", "quantity": "1 bowl"},
            {"name": "Cauliflower sabzi", "name_hindi": "फूल गोभी", "quantity": "1 bowl"},
            {"name": "Baingan bharta", "name_hindi": "बैंगन भर्ता", "quantity": "1 bowl"},
            {"name": "Cucumber salad", "name_hindi": "खीरा सलाद", "quantity": "1 bowl"},
            {"name": "Green salad", "name_hindi": "हरा सलाद", "quantity": "1 plate"},
            {"name": "Beetroot salad", "name_hindi": "चुकंदर सलाद", "quantity": "1 bowl"},
        ]
    },
    "dairy": {
        "vegetarian": [
            {"name": "Curd (dahi)", "name_hindi": "दही", "quantity": "1 bowl"},
            {"name": "Buttermilk (chaas)", "name_hindi": "छाछ", "quantity": "1 glass"},
            {"name": "Low-fat milk", "name_hindi": "दूध", "quantity": "1 glass"},
            {"name": "Paneer", "name_hindi": "पनीर", "quantity": "50g"},
        ],
        "vegan": [
            {"name": "Coconut yogurt", "name_hindi": "नारियल दही", "quantity": "1 bowl"},
            {"name": "Almond milk", "name_hindi": "बादाम दूध", "quantity": "1 glass"},
            {"name": "Soy milk", "name_hindi": "सोय दूध", "quantity": "1 glass"},
        ]
    },
    "snacks": {
        "healthy": [
            {"name": "Handful of almonds", "name_hindi": "बादाम", "quantity": "10 pieces"},
            {"name": "Walnuts", "name_hindi": "अखरोट", "quantity": "5 pieces"},
            {"name": "Roasted chana", "name_hindi": "भुना चना", "quantity": "1 bowl"},
            {"name": "Makhana (fox nuts)", "name_hindi": "मखाना", "quantity": "1 bowl"},
            {"name": "Mixed seeds", "name_hindi": "मिक्स बीज", "quantity": "2 tbsp"},
            {"name": "Fruit bowl", "name_hindi": "फलों का कटोरा", "quantity": "1 bowl"},
            {"name": "Apple", "name_hindi": "सेब", "quantity": "1 medium"},
            {"name": "Papaya", "name_hindi": "पपीता", "quantity": "1 bowl"},
            {"name": "Guava", "name_hindi": "अमरूद", "quantity": "1 medium"},
            {"name": "Orange", "name_hindi": "संतरा", "quantity": "1 medium"},
            {"name": "Pear", "name_hindi": "नाशपाती", "quantity": "1 medium"},
            {"name": "Moong dal chilla", "name_hindi": "मूंग दाल चीला", "quantity": "2 pieces"},
            {"name": "Vegetable soup", "name_hindi": "सब्जी का सूप", "quantity": "1 bowl"},
        ]
    },
    "beverages": {
        "healthy": [
            {"name": "Green tea", "name_hindi": "ग्रीन टी", "quantity": "1 cup"},
            {"name": "Herbal tea", "name_hindi": "हर्बल चाय", "quantity": "1 cup"},
            {"name": "Warm water with lemon", "name_hindi": "नींबू पानी", "quantity": "1 glass"},
            {"name": "Coconut water", "name_hindi": "नारियल पानी", "quantity": "1 glass"},
            {"name": "Vegetable juice", "name_hindi": "सब्जी का जूस", "quantity": "1 glass"},
            {"name": "Buttermilk", "name_hindi": "छाछ", "quantity": "1 glass"},
        ]
    },
    "breakfast_specials": {
        "vegetarian": [
            {"name": "Besan chilla", "name_hindi": "बेसन चीला", "quantity": "2 pieces"},
            {"name": "Vegetable poha", "name_hindi": "सब्जी पोहा", "quantity": "1 plate"},
            {"name": "Masala oats", "name_hindi": "मसाला ओट्स", "quantity": "1 bowl"},
            {"name": "Vegetable upma", "name_hindi": "सब्जी उपमा", "quantity": "1 bowl"},
            {"name": "Ragi dosa", "name_hindi": "रागी डोसा", "quantity": "2 pieces"},
            {"name": "Moong dal cheela", "name_hindi": "मूंग दाल चीला", "quantity": "2 pieces"},
            {"name": "Stuffed paratha (low oil)", "name_hindi": "स्टफ्ड पराठा", "quantity": "1 piece"},
            {"name": "Idli sambar", "name_hindi": "इडली सांभर", "quantity": "3 idlis"},
        ]
    },
    "early_morning": {
        "all": [
            {"name": "Warm water with honey & lemon", "name_hindi": "शहद नींबू पानी", "quantity": "1 glass"},
            {"name": "Soaked almonds", "name_hindi": "भीगे बादाम", "quantity": "5 pieces"},
            {"name": "Methi seeds water", "name_hindi": "मेथी पानी", "quantity": "1 glass"},
            {"name": "Amla juice", "name_hindi": "आंवला जूस", "quantity": "30ml"},
            {"name": "Jeera water", "name_hindi": "जीरा पानी", "quantity": "1 glass"},
        ]
    },
    "bedtime": {
        "all": [
            {"name": "Warm turmeric milk", "name_hindi": "हल्दी दूध", "quantity": "1 glass"},
            {"name": "Chamomile tea", "name_hindi": "कैमोमाइल चाय", "quantity": "1 cup"},
            {"name": "Soaked walnuts", "name_hindi": "भीगे अखरोट", "quantity": "2 pieces"},
        ]
    }
}

# Disease-specific food modifiers
DISEASE_FOOD_MODIFIERS = {
    "diabetes_type1": {
        "prefer": ["low_gi", "high_fiber", "protein"],
        "avoid": ["sugar", "refined_carbs", "high_gi"],
        "portion_adjust": 0.8
    },
    "diabetes_type2": {
        "prefer": ["low_gi", "high_fiber", "whole_grains"],
        "avoid": ["sugar", "white_rice", "maida"],
        "portion_adjust": 0.85
    },
    "thyroid_hypothyroid": {
        "prefer": ["iodine_rich", "selenium", "protein"],
        "avoid": ["soy", "raw_cruciferous", "gluten_excess"],
        "notes": "Take medication 1 hour before breakfast"
    },
    "pcod": {
        "prefer": ["low_gi", "anti_inflammatory", "omega3"],
        "avoid": ["dairy_excess", "sugar", "refined_carbs"],
        "portion_adjust": 0.9
    },
    "ibs": {
        "prefer": ["low_fodmap", "soluble_fiber", "probiotics"],
        "avoid": ["high_fodmap", "spicy", "caffeine"],
        "portion_adjust": 0.7  # Smaller portions
    },
    "jaundice": {
        "prefer": ["easily_digestible", "low_fat", "high_fluid"],
        "avoid": ["fatty", "fried", "spicy", "alcohol"],
        "portion_adjust": 0.6  # Very small portions
    },
    "anemia": {
        "prefer": ["iron_rich", "vitamin_c", "b12"],
        "avoid": ["tea_with_meals", "coffee_with_meals"],
        "notes": "Add lemon to iron-rich foods"
    },
    "high_bp": {
        "prefer": ["low_sodium", "potassium_rich", "dash_diet"],
        "avoid": ["salt", "pickles", "processed"],
        "portion_adjust": 0.9
    },
    "low_bp": {
        "prefer": ["salt_moderate", "fluids", "small_frequent"],
        "avoid": ["large_meals", "alcohol"],
        "portion_adjust": 0.7
    },
    "fatty_liver": {
        "prefer": ["low_fat", "high_fiber", "antioxidants"],
        "avoid": ["fatty", "fried", "sugar", "alcohol"],
        "portion_adjust": 0.85
    }
}


class DietEngine:
    """Engine for generating personalized diet plans."""
    
    def __init__(self):
        self.food_db = FOOD_DATABASE
        self.disease_modifiers = DISEASE_FOOD_MODIFIERS
    
    def generate_weekly_plan(
        self,
        user: UserInDB,
        start_date: Optional[date] = None
    ) -> WeeklyDietPlan:
        """Generate a 7-day rolling diet plan for the user."""
        
        if start_date is None:
            start_date = date.today()
        
        # Get user's disease codes
        disease_codes = [d.disease_type.value for d in user.diseases]
        
        # Get user's wake/sleep times from preferences
        wake_time = user.preferences.wake_up_time if user.preferences else "06:30"
        sleep_time = user.preferences.sleep_time if user.preferences else "22:30"
        
        # Generate dynamic meal schedule using meal_scheduler
        from app.services.meal_scheduler import calculate_meal_slots
        meal_constraints = calculate_meal_slots(wake_time, sleep_time, disease_codes)
        
        dietary_pref = user.preferences.dietary_preference.value if user.preferences else "vegetarian"
        allergies = user.preferences.allergies if user.preferences else []
        
        # Generate daily plans
        days = []
        for i in range(7):
            current_date = start_date + timedelta(days=i)
            day_plan = self._generate_daily_plan(
                current_date,
                meal_constraints,
                dietary_pref,
                disease_codes,
                user,
                allergies
            )
            days.append(day_plan)
        
        return WeeklyDietPlan(
            user_id=str(user.id),
            week_start=start_date,
            week_end=start_date + timedelta(days=6),
            days=days,
            disease_codes=disease_codes,
            dietary_preference=dietary_pref,
            personalization_notes=self._get_personalization_notes(disease_codes),
            ml_model_version="1.0.0",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
    
    def _generate_daily_plan(
        self,
        plan_date: date,
        meal_constraints: List,
        dietary_pref: str,
        disease_codes: List[str],
        user: UserInDB,
        allergies: List[str] = None
    ) -> DailyPlan:
        """Generate plan for a single day."""
        
        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        day_name = day_names[plan_date.weekday()]
        
        meals = []
        for meal_constraint in meal_constraints:
            meal = self._generate_meal(
                meal_constraint,
                dietary_pref,
                disease_codes,
                plan_date,
                allergies or []
            )
            meals.append(meal)
        
        # Generate daily notes based on diseases
        daily_notes = self._get_daily_notes(disease_codes, day_name)
        
        # Hydration reminders
        hydration = [
            "Drink at least 8-10 glasses of water today",
            "Have warm water 30 minutes before meals",
        ]
        if "anemia" in disease_codes:
            hydration.append("Avoid tea/coffee 1 hour before and 2 hours after iron-rich meals")
        
        return DailyPlan(
            date=plan_date,
            day_name=day_name,
            meals=meals,
            daily_notes=daily_notes,
            hydration_reminders=hydration,
            exercise_suggestion=self._get_exercise_suggestion(disease_codes),
            special_considerations=self._get_special_considerations(disease_codes, plan_date)
        )
    
    def _generate_meal(
        self,
        constraint: MealConstraint,
        dietary_pref: str,
        disease_codes: List[str],
        plan_date: date,
        allergies: List[str] = None
    ) -> MealPlan:
        """Generate a single meal based on constraints."""
        
        foods = []
        meal_type = constraint.meal_type
        
        # Select foods based on meal type
        if meal_type == MealType.EARLY_MORNING:
            foods = self._select_foods("early_morning", dietary_pref, disease_codes, 1, allergies)
        
        elif meal_type == MealType.BREAKFAST:
            foods.extend(self._select_foods("breakfast_specials", dietary_pref, disease_codes, 1, allergies))
            foods.extend(self._select_foods("beverages", dietary_pref, disease_codes, 1, allergies))
        
        elif meal_type == MealType.MID_MORNING:
            foods = self._select_foods("snacks", dietary_pref, disease_codes, 2, allergies)
        
        elif meal_type == MealType.LUNCH:
            foods.extend(self._select_foods("grains", dietary_pref, disease_codes, 1, allergies))
            foods.extend(self._select_foods("proteins", dietary_pref, disease_codes, 1, allergies))
            foods.extend(self._select_foods("vegetables", dietary_pref, disease_codes, 1, allergies))
            foods.extend(self._select_foods("dairy", dietary_pref, disease_codes, 1, allergies))
        
        elif meal_type == MealType.EVENING_SNACK:
            foods = self._select_foods("snacks", dietary_pref, disease_codes, 2, allergies)
        
        elif meal_type == MealType.DINNER:
            foods.extend(self._select_foods("grains", dietary_pref, disease_codes, 1, allergies))
            foods.extend(self._select_foods("proteins", dietary_pref, disease_codes, 1, allergies))
            foods.extend(self._select_foods("vegetables", dietary_pref, disease_codes, 1, allergies))
        
        elif meal_type == MealType.BEDTIME:
            foods = self._select_foods("bedtime", dietary_pref, disease_codes, 1, allergies)
        
        # Get disease-specific warnings
        warnings = self._get_meal_warnings(meal_type, disease_codes)
        
        return MealPlan(
            meal_type=meal_type,
            scheduled_time=constraint.time_window.optimal,
            window_start=constraint.time_window.start,
            window_end=constraint.time_window.end,
            max_delay_minutes=constraint.max_delay_minutes,
            foods=foods,
            portion_guidance=constraint.portion_size,
            pre_meal_note=self._get_pre_meal_note(meal_type, disease_codes),
            post_meal_note=self._get_post_meal_note(meal_type, disease_codes),
            disease_warnings=warnings,
            is_required=constraint.required
        )
    
    def _select_foods(
        self,
        category: str,
        dietary_pref: str,
        disease_codes: List[str],
        count: int,
        allergies: List[str] = None
    ) -> List[FoodItem]:
        """Select foods from a category."""
        
        foods = []
        
        if category not in self.food_db:
            return foods
        
        category_foods = self.food_db[category]
        
        # Get appropriate food list
        if "all" in category_foods:
            available = category_foods["all"]
        elif dietary_pref in category_foods:
            available = category_foods[dietary_pref]
        elif "vegetarian" in category_foods:
            available = category_foods["vegetarian"]
        elif "healthy" in category_foods:
            available = category_foods["healthy"]
        else:
            available = list(category_foods.values())[0] if category_foods else []
        
        # Filter based on disease restrictions
        available = self._filter_by_diseases(available, disease_codes)
        
        # Filter based on allergies
        if allergies:
            available = self._filter_by_allergies(available, allergies)
        
        # Randomly select
        if available:
            selected = random.sample(available, min(count, len(available)))
            for food in selected:
                food_item = FoodItem(
                    name=food["name"],
                    name_hindi=food.get("name_hindi"),
                    quantity=food["quantity"],
                    category=category,
                    is_optional=False,
                    alternatives=self._get_alternatives(food, available)
                )
                foods.append(food_item)
        
        return foods
    
    def _filter_by_diseases(
        self,
        foods: List[Dict],
        disease_codes: List[str]
    ) -> List[Dict]:
        """Filter foods based on disease restrictions."""
        
        # Get all foods to avoid
        foods_to_avoid = set()
        for code in disease_codes:
            constraints = get_disease_constraints(code)
            if constraints:
                foods_to_avoid.update(f.lower() for f in constraints.foods_to_avoid)
        
        # Filter foods
        filtered = []
        for food in foods:
            food_name_lower = food["name"].lower()
            should_avoid = False
            for avoid in foods_to_avoid:
                if avoid in food_name_lower:
                    should_avoid = True
                    break
            if not should_avoid:
                filtered.append(food)
        
        return filtered if filtered else foods  # Return original if all filtered
    
    def _filter_by_allergies(
        self,
        foods: List[Dict],
        allergies: List[str]
    ) -> List[Dict]:
        """Filter foods based on user allergies."""
        if not allergies:
            return foods
        
        allergy_set = set(a.lower() for a in allergies)
        
        filtered = []
        for food in foods:
            food_name_lower = food["name"].lower()
            should_avoid = False
            for allergy in allergy_set:
                if allergy in food_name_lower:
                    should_avoid = True
                    break
            if not should_avoid:
                filtered.append(food)
        
        return filtered if filtered else foods
    
    def _get_alternatives(
        self,
        selected_food: Dict,
        available_foods: List[Dict]
    ) -> List[str]:
        """Get alternative food options."""
        alternatives = []
        for food in available_foods:
            if food["name"] != selected_food["name"]:
                alternatives.append(food["name"])
                if len(alternatives) >= 3:
                    break
        return alternatives
    
    def _get_meal_warnings(
        self,
        meal_type: MealType,
        disease_codes: List[str]
    ) -> List[str]:
        """Get disease-specific warnings for a meal."""
        warnings = []
        
        for code in disease_codes:
            constraints = get_disease_constraints(code)
            if not constraints:
                continue
            
            if meal_type == MealType.BREAKFAST:
                if code == "thyroid_hypothyroid":
                    warnings.append("⚠️ Ensure thyroid medication was taken 30-60 mins before")
            
            elif meal_type == MealType.DINNER:
                if code in ["pcod", "fatty_liver"]:
                    warnings.append("⚠️ Try to finish dinner before 8 PM")
            
            elif meal_type == MealType.BEDTIME:
                if code == "diabetes_type1":
                    warnings.append("⚠️ This snack helps prevent nocturnal hypoglycemia")
        
        return warnings
    
    def _get_pre_meal_note(
        self,
        meal_type: MealType,
        disease_codes: List[str]
    ) -> Optional[str]:
        """Get note to show before meal."""
        
        if meal_type == MealType.LUNCH or meal_type == MealType.DINNER:
            return "🥤 Drink a glass of water 20-30 minutes before eating"
        
        if meal_type == MealType.BREAKFAST:
            if "thyroid_hypothyroid" in disease_codes:
                return "💊 Take thyroid medication 30-60 minutes before breakfast"
        
        return None
    
    def _get_post_meal_note(
        self,
        meal_type: MealType,
        disease_codes: List[str]
    ) -> Optional[str]:
        """Get note to show after meal."""
        
        if "ibs" in disease_codes:
            return "🚶 Take a short 10-minute walk after eating"
        
        if meal_type == MealType.LUNCH:
            return "💡 Avoid lying down for at least 30 minutes"
        
        return None
    
    def _get_daily_notes(
        self,
        disease_codes: List[str],
        day_name: str
    ) -> List[str]:
        """Get daily notes based on diseases."""
        notes = []
        
        for code in disease_codes:
            if code == "diabetes_type1":
                notes.append("📊 Monitor blood sugar before and 2 hours after meals")
            elif code == "diabetes_type2":
                notes.append("🚶 30 minutes of walking recommended today")
            elif code == "thyroid_hypothyroid":
                notes.append("💊 Remember: Medication on empty stomach, breakfast after 30-60 min")
            elif code == "anemia":
                notes.append("🍋 Add vitamin C to iron-rich meals for better absorption")
            elif code == "high_bp":
                notes.append("🧘 Practice stress-reduction techniques today")
        
        return notes
    
    def _get_exercise_suggestion(
        self,
        disease_codes: List[str]
    ) -> str:
        """Get exercise suggestion based on diseases."""
        
        if "low_bp" in disease_codes:
            return "Light walking for 15-20 minutes. Avoid strenuous exercise. Stay hydrated."
        
        if "jaundice" in disease_codes:
            return "Rest recommended. Light stretching only if feeling good."
        
        if any(d in disease_codes for d in ["diabetes_type1", "diabetes_type2", "pcod"]):
            return "30 minutes of moderate walking or yoga. Best done 1-2 hours after meals."
        
        return "30 minutes of walking or light exercise recommended."
    
    def _get_special_considerations(
        self,
        disease_codes: List[str],
        plan_date: date
    ) -> List[str]:
        """Get special considerations for the day."""
        considerations = []
        
        # Weekend specific
        if plan_date.weekday() >= 5:
            considerations.append("🌟 Weekend tip: Maintain regular meal timings even on holidays")
        
        for code in disease_codes:
            if code == "diabetes_type1":
                considerations.append("🩸 Keep glucose tablets handy for emergencies")
            elif code == "low_bp":
                considerations.append("🧂 Keep ORS or salted lemonade ready")
        
        return considerations
    
    def _get_personalization_notes(
        self,
        disease_codes: List[str]
    ) -> List[str]:
        """Get personalization notes for the weekly plan."""
        notes = [
            "This plan is tailored to your health conditions",
            "Meal timings are optimized for your disease management",
            "Portions are adjusted based on your needs"
        ]
        
        if len(disease_codes) > 1:
            notes.append("Multiple conditions considered - most restrictive guidelines applied")
        
        return notes


# Global engine instance
diet_engine = DietEngine()


def get_diet_engine() -> DietEngine:
    """Get diet engine instance."""
    return diet_engine
