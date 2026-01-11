"""
User Model and Schema Definitions
"""

from pydantic import BaseModel, Field, EmailStr, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from enum import Enum
from bson import ObjectId


class DiseaseType(str, Enum):
    """Supported disease types."""
    DIABETES_TYPE1 = "diabetes_type1"
    DIABETES_TYPE2 = "diabetes_type2"
    THYROID_HYPO = "thyroid_hypothyroid"
    THYROID_HYPER = "thyroid_hyperthyroid"
    PCOD = "pcod"
    PCOS = "pcos"
    IBS = "ibs"
    JAUNDICE = "jaundice"
    ANEMIA = "anemia"
    HIGH_BP = "high_bp"
    LOW_BP = "low_bp"
    FATTY_LIVER = "fatty_liver"


class Gender(str, Enum):
    """Gender options."""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class ActivityLevel(str, Enum):
    """Activity level options."""
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


class DietaryPreference(str, Enum):
    """Dietary preferences."""
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    EGGETARIAN = "eggetarian"
    NON_VEGETARIAN = "non_vegetarian"
    PESCATARIAN = "pescatarian"


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic."""
    
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)
    
    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")


class DiseaseProfile(BaseModel):
    """Disease profile with severity and diagnosis info."""
    disease_type: DiseaseType
    severity: str = Field(default="moderate", description="mild, moderate, severe")
    diagnosed_date: Optional[date] = None
    on_medication: bool = False
    medication_times: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class UserPreferences(BaseModel):
    """User dietary and notification preferences."""
    dietary_preference: DietaryPreference = DietaryPreference.VEGETARIAN
    allergies: List[str] = Field(default_factory=list)
    disliked_foods: List[str] = Field(default_factory=list)
    preferred_cuisines: List[str] = Field(default_factory=list, description="e.g., North Indian, South Indian")
    wake_up_time: str = Field(default="06:30", description="Preferred wake up time HH:MM")
    sleep_time: str = Field(default="22:30", description="Preferred sleep time HH:MM")
    notification_enabled: bool = True
    email_notifications: bool = True
    push_notifications: bool = True


class UserBase(BaseModel):
    """Base user model with common fields."""
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=100)
    
    
class UserCreate(UserBase):
    """User creation model."""
    password: str = Field(..., min_length=8)
    
    @validator('password')
    def password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class UserUpdate(BaseModel):
    """User update model."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    height_cm: Optional[float] = Field(None, ge=100, le=250)
    weight_kg: Optional[float] = Field(None, ge=30, le=300)
    activity_level: Optional[ActivityLevel] = None


class UserProfileUpdate(BaseModel):
    """Complete profile update including diseases and preferences."""
    diseases: Optional[List[DiseaseProfile]] = None
    preferences: Optional[UserPreferences] = None


class UserInDB(UserBase):
    """User model as stored in database."""
    id: Optional[str] = Field(None, alias="_id")
    hashed_password: str
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: ActivityLevel = ActivityLevel.MODERATE
    diseases: List[DiseaseProfile] = Field(default_factory=list)
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    health_score: float = Field(default=70.0, ge=0, le=100)
    streak_days: int = Field(default=0, ge=0)
    total_meals_logged: int = Field(default=0, ge=0)
    is_active: bool = True
    is_verified: bool = False
    is_onboarded: bool = False
    oauth_provider: Optional[str] = None
    oauth_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    
    class Config:
        populate_by_name = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class UserResponse(UserBase):
    """User response model (public data)."""
    id: str
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: ActivityLevel = ActivityLevel.MODERATE
    diseases: List[DiseaseProfile] = Field(default_factory=list)
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    health_score: float = 70.0
    streak_days: int = 0
    is_verified: bool = False
    is_onboarded: bool = False
    created_at: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class TokenData(BaseModel):
    """JWT token payload data."""
    user_id: str
    email: str
    exp: datetime


class Token(BaseModel):
    """Authentication token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginRequest(BaseModel):
    """Login request model."""
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    """Refresh token request model."""
    refresh_token: str
