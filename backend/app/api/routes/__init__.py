"""Routes package initialization."""

from app.api.routes import auth, users, diet, meals, health_score, notifications

__all__ = [
    "auth",
    "users",
    "diet",
    "meals",
    "health_score",
    "notifications"
]
