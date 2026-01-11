"""
SHAP Explainability Layer
Provides feature importance and explanations for ML predictions.
"""

import numpy as np
from typing import Dict, List, Optional, Any, Callable
import logging

# Note: In production, use:
# import shap

logger = logging.getLogger(__name__)


class SimpleSHAPExplainer:
    """
    Simplified SHAP-like explainer for model interpretability.
    
    In production, use the actual SHAP library:
    ```python
    import shap
    explainer = shap.Explainer(model)
    shap_values = explainer(X)
    ```
    
    This simplified version uses permutation-based importance.
    """
    
    def __init__(
        self,
        model_fn: Callable,
        feature_names: List[str],
        baseline: Optional[np.ndarray] = None
    ):
        """
        Args:
            model_fn: Function that takes input and returns prediction
            feature_names: Names of input features
            baseline: Reference values for features (default: zeros)
        """
        self.model_fn = model_fn
        self.feature_names = feature_names
        self.n_features = len(feature_names)
        self.baseline = baseline if baseline is not None else np.zeros(self.n_features)
    
    def explain(
        self,
        x: np.ndarray,
        n_samples: int = 100
    ) -> Dict[str, Any]:
        """
        Compute feature importances using permutation.
        
        Args:
            x: Input to explain (1D array)
            n_samples: Number of samples for Monte Carlo estimates
            
        Returns:
            Dict with feature importances and explanation
        """
        
        x = np.array(x).flatten()
        
        # Get baseline prediction
        baseline_pred = self.model_fn(self.baseline)
        if isinstance(baseline_pred, dict):
            baseline_pred = baseline_pred.get('constraint_score', 0) if 'constraint_score' in baseline_pred else list(baseline_pred.values())[0]
        
        # Get actual prediction
        actual_pred = self.model_fn(x)
        if isinstance(actual_pred, dict):
            actual_pred = actual_pred.get('constraint_score', 0) if 'constraint_score' in actual_pred else list(actual_pred.values())[0]
        
        # Compute marginal contributions
        contributions = np.zeros(self.n_features)
        
        for i in range(self.n_features):
            # Create perturbed versions
            x_without = x.copy()
            x_without[i] = self.baseline[i]
            
            pred_without = self.model_fn(x_without)
            if isinstance(pred_without, dict):
                pred_without = pred_without.get('constraint_score', 0) if 'constraint_score' in pred_without else list(pred_without.values())[0]
            
            contributions[i] = actual_pred - pred_without
        
        # Normalize to sum to prediction difference
        total_diff = actual_pred - baseline_pred
        if np.abs(contributions.sum()) > 1e-6:
            contributions = contributions * total_diff / contributions.sum()
        
        # Rank features
        sorted_indices = np.argsort(np.abs(contributions))[::-1]
        
        return {
            'baseline_prediction': float(baseline_pred),
            'actual_prediction': float(actual_pred),
            'prediction_difference': float(total_diff),
            'feature_importance': {
                self.feature_names[i]: float(contributions[i])
                for i in range(self.n_features)
            },
            'ranked_features': [
                {
                    'feature': self.feature_names[i],
                    'importance': float(contributions[i]),
                    'value': float(x[i]),
                    'direction': 'positive' if contributions[i] > 0 else 'negative'
                }
                for i in sorted_indices
            ],
            'top_positive': [
                self.feature_names[i] for i in sorted_indices 
                if contributions[i] > 0
            ][:3],
            'top_negative': [
                self.feature_names[i] for i in sorted_indices 
                if contributions[i] < 0
            ][:3]
        }


class ModelExplainer:
    """
    High-level explainer for diet app models.
    
    Purpose: Generate human-readable explanations for ML predictions.
    """
    
    def __init__(self):
        self.constraint_feature_names = [
            'disease_type', 'hour_of_day', 'minute', 'meal_type'
        ]
        
        self.user_feature_names = [
            'disease_diabetes_t1', 'disease_diabetes_t2', 'disease_thyroid_hypo',
            'disease_thyroid_hyper', 'disease_pcod', 'disease_pcos', 'disease_ibs',
            'disease_jaundice', 'disease_anemia', 'disease_high_bp', 
            'disease_low_bp', 'disease_fatty_liver'
        ]
        
        self.timing_feature_names = [
            'hour_sin', 'hour_cos', 'minute_sin', 'minute_cos'
        ]
    
    def explain_constraint_prediction(
        self,
        disease_code: str,
        hour: int,
        minute: int,
        meal_type: str,
        prediction: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Explain why a particular constraint score was given.
        
        Returns human-readable explanation of the prediction.
        """
        
        constraint_score = prediction.get('constraint_score', 0)
        risk_level = prediction.get('risk_level', 'unknown')
        delay_tolerance = prediction.get('delay_tolerance_minutes', 30)
        
        explanations = []
        
        # Time-based explanations
        if constraint_score > 0.8:
            explanations.append(f"This is an optimal time for {meal_type.replace('_', ' ')}.")
        elif constraint_score > 0.5:
            explanations.append(f"This is an acceptable time for {meal_type.replace('_', ' ')}, though not optimal.")
        else:
            explanations.append(f"This timing is not recommended for {meal_type.replace('_', ' ')}.")
        
        # Disease-specific explanations
        disease_explanations = {
            'diabetes_type1': {
                'high_risk': "With Type 1 Diabetes, meal timing is crucial for insulin management.",
                'morning': "Morning meals should be within 30 minutes of waking for blood sugar control.",
                'evening': "Evening meals should be before 8 PM to maintain overnight glucose stability."
            },
            'diabetes_type2': {
                'high_risk': "For Type 2 Diabetes, consistent meal timing helps insulin sensitivity.",
                'morning': "A good breakfast timing helps manage morning glucose spikes.",
                'evening': "Eating late can worsen insulin resistance."
            },
            'thyroid_hypothyroid': {
                'high_risk': "Thyroid medication absorption requires specific meal timing.",
                'morning': "Breakfast should be 30-60 minutes after thyroid medication.",
                'evening': "Early dinner supports thyroid function."
            },
            'low_bp': {
                'high_risk': "With low BP, meal timing prevents postprandial hypotension.",
                'morning': "Having something soon after waking helps stabilize BP.",
                'evening': "Smaller, more frequent meals are better than large dinners."
            }
        }
        
        if disease_code in disease_explanations:
            disease_exp = disease_explanations[disease_code]
            if risk_level in ['high', 'critical']:
                explanations.append(disease_exp.get('high_risk', ''))
            if 5 <= hour <= 10:
                explanations.append(disease_exp.get('morning', ''))
            elif 18 <= hour <= 22:
                explanations.append(disease_exp.get('evening', ''))
        
        # Risk level explanation
        risk_explanations = {
            'low': "No immediate risk at this time.",
            'moderate': "Some caution advised at this timing.",
            'high': "This timing may negatively affect your condition.",
            'critical': "This timing could be harmful. Please adjust."
        }
        explanations.append(risk_explanations.get(risk_level, ''))
        
        # Delay tolerance explanation
        explanations.append(f"You have up to {delay_tolerance} minutes flexibility from scheduled time.")
        
        return {
            'summary': explanations[0],
            'detailed_explanations': [e for e in explanations if e],
            'confidence': constraint_score,
            'risk_level': risk_level,
            'recommendation': self._get_recommendation(constraint_score, risk_level, meal_type)
        }
    
    def _get_recommendation(
        self,
        constraint_score: float,
        risk_level: str,
        meal_type: str
    ) -> str:
        """Generate actionable recommendation."""
        
        if constraint_score > 0.8:
            return f"✅ Great time for {meal_type.replace('_', ' ')}! Go ahead and eat."
        elif constraint_score > 0.5:
            if risk_level == 'moderate':
                return f"⚠️ Acceptable timing. Try to eat within next 30 minutes."
            return f"👍 OK to eat now, but optimal time was earlier."
        else:
            if risk_level in ['high', 'critical']:
                return f"🚫 Not recommended now. Wait or have a light snack instead."
            return f"⏰ Consider adjusting meal timing for better results."
    
    def explain_user_preferences(
        self,
        preferences: Dict[str, float],
        disease_codes: List[str]
    ) -> Dict[str, Any]:
        """Explain predicted food preferences."""
        
        # Sort preferences
        sorted_prefs = sorted(
            preferences.get('food_preferences', {}).items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        top_recommended = [cat for cat, score in sorted_prefs[:3]]
        avoid = [cat for cat, score in sorted_prefs if score < 0.4]
        
        explanations = []
        
        # Disease-based preference explanations
        if 'diabetes_type1' in disease_codes or 'diabetes_type2' in disease_codes:
            if 'proteins' in top_recommended:
                explanations.append("High protein preference helps stabilize blood sugar.")
            if 'grains' in avoid:
                explanations.append("Lower grain preference due to carb management needs.")
        
        if 'anemia' in disease_codes:
            if 'proteins' in top_recommended:
                explanations.append("Protein-rich foods are important for iron absorption.")
        
        if 'ibs' in disease_codes:
            explanations.append("Preferences favor low-FODMAP friendly options.")
        
        return {
            'top_preferences': top_recommended,
            'should_limit': avoid,
            'explanations': explanations,
            'timing_insights': self._explain_timing_preferences(
                preferences.get('timing_preferences', {})
            )
        }
    
    def _explain_timing_preferences(
        self,
        timing_prefs: Dict[str, float]
    ) -> List[str]:
        """Explain timing preferences."""
        
        insights = []
        
        sorted_timing = sorted(timing_prefs.items(), key=lambda x: x[1], reverse=True)
        
        if sorted_timing:
            best_meal = sorted_timing[0][0]
            insights.append(f"You're most consistent with {best_meal.replace('_', ' ')}.")
            
            worst_meal = sorted_timing[-1][0]
            insights.append(f"{worst_meal.replace('_', ' ').title()} needs more attention.")
        
        return insights


class ConstraintExplainer:
    """Explainer specifically for constraint predictions."""
    
    def __init__(self, predictor):
        """
        Args:
            predictor: ConstraintPredictor instance
        """
        self.predictor = predictor
        self.model_explainer = ModelExplainer()
    
    def explain_prediction(
        self,
        disease_code: str,
        hour: int,
        minute: int,
        meal_type: str
    ) -> Dict[str, Any]:
        """
        Get prediction with full explanation.
        """
        
        # Get prediction
        prediction = self.predictor.predict(disease_code, hour, minute, meal_type)
        
        # Get explanation
        explanation = self.model_explainer.explain_constraint_prediction(
            disease_code, hour, minute, meal_type, prediction
        )
        
        return {
            'prediction': prediction,
            'explanation': explanation,
            'shap_summary': self._approximate_feature_importance(
                disease_code, hour, minute, meal_type, prediction
            )
        }
    
    def _approximate_feature_importance(
        self,
        disease_code: str,
        hour: int,
        minute: int,
        meal_type: str,
        prediction: Dict
    ) -> Dict[str, float]:
        """Approximate feature importance without full SHAP."""
        
        # Simple heuristic-based importance
        constraint_score = prediction.get('constraint_score', 0.5)
        
        # Time matters more when score is low
        time_importance = (1 - constraint_score) * 0.4
        
        # Disease always matters
        disease_importance = 0.3
        
        # Meal type importance
        meal_importance = 0.3 - time_importance * 0.5
        
        return {
            'disease_type': disease_importance,
            'time_of_day': time_importance,
            'meal_type': meal_importance,
            'interpretation': self._interpret_importance(
                disease_importance, time_importance, meal_importance
            )
        }
    
    def _interpret_importance(
        self,
        disease: float,
        time: float,
        meal: float
    ) -> str:
        """Interpret feature importance."""
        
        if time > disease and time > meal:
            return "The timing of this meal is the main factor affecting the recommendation."
        elif disease > time and disease > meal:
            return "Your health condition is the primary driver of this recommendation."
        else:
            return "The meal type significantly influences the recommendation."


# Factory functions
def get_model_explainer() -> ModelExplainer:
    """Get model explainer instance."""
    return ModelExplainer()


def create_constraint_explainer(predictor) -> ConstraintExplainer:
    """Create constraint explainer with given predictor."""
    return ConstraintExplainer(predictor)
