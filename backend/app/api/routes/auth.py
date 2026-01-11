"""
Authentication Routes
Handles user registration, login, OAuth, and token management.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from fastapi.responses import RedirectResponse
from datetime import datetime
from typing import Optional
import logging

from app.db.mongodb import get_collection
from app.db.redis import cache_set, cache_get, cache_delete
from app.db.models.user import (
    UserCreate, UserResponse, UserInDB, Token,
    LoginRequest, RefreshTokenRequest
)
from app.core.security import get_password_hash, verify_password, generate_random_token
from app.core.jwt import create_tokens, verify_refresh_token
from app.core.oauth import oauth_client
from app.api.deps import get_current_user
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate):
    """
    Register a new user account.
    
    - **email**: Valid email address (must be unique)
    - **password**: Minimum 8 characters with uppercase, lowercase, and digit
    - **full_name**: User's full name (2-100 characters)
    """
    users_collection = get_collection("users")
    
    # Check if email already exists
    existing_user = await users_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user document
    user_dict = {
        "email": user_data.email,
        "full_name": user_data.full_name,
        "hashed_password": get_password_hash(user_data.password),
        "is_active": True,
        "is_verified": False,
        "is_onboarded": False,
        "health_score": 70.0,
        "streak_days": 0,
        "total_meals_logged": 0,
        "diseases": [],
        "preferences": {},
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    # Insert user
    result = await users_collection.insert_one(user_dict)
    user_dict["_id"] = str(result.inserted_id)
    
    logger.info(f"New user registered: {user_data.email}")
    
    # Generate verification token (would send email in production)
    verification_token = generate_random_token()
    await cache_set(f"verify:{verification_token}", user_dict["_id"], ttl=86400)
    
    return UserResponse(
        id=user_dict["_id"],
        email=user_dict["email"],
        full_name=user_dict["full_name"],
        created_at=user_dict["created_at"],
        is_verified=False,
        is_onboarded=False
    )


@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest):
    """
    Login with email and password.
    
    Returns access and refresh tokens.
    """
    users_collection = get_collection("users")
    
    # Find user
    user = await users_collection.find_one({"email": login_data.email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(login_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if active
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    # Update last login
    await users_collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"last_login": datetime.utcnow()}}
    )
    
    # Create tokens
    tokens = create_tokens(str(user["_id"]), user["email"])
    
    logger.info(f"User logged in: {login_data.email}")
    
    return Token(**tokens)


@router.post("/refresh", response_model=Token)
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh access token using refresh token.
    """
    token_data = verify_refresh_token(request.refresh_token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    # Verify user still exists and is active
    users_collection = get_collection("users")
    user = await users_collection.find_one({"email": token_data.email})
    
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Create new tokens
    tokens = create_tokens(str(user["_id"]), user["email"])
    
    return Token(**tokens)


@router.post("/logout")
async def logout(
    response: Response,
    token_data = Depends(get_current_user)
):
    """
    Logout user (invalidate session on client side).
    
    Note: JWT tokens are stateless. Client should discard tokens.
    For additional security, implement token blacklisting with Redis.
    """
    # Optionally blacklist token in Redis
    # await cache_set(f"blacklist:{token_data.user_id}", True, ttl=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    
    logger.info(f"User logged out: {token_data.email}")
    
    return {"message": "Successfully logged out"}


@router.get("/google")
async def google_auth(redirect_url: Optional[str] = Query(None)):
    """
    Initiate Google OAuth flow.
    
    Redirects to Google authorization page.
    """
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth not configured"
        )
    
    # Generate state for CSRF protection
    state = generate_random_token(16)
    
    # Store redirect URL in cache
    if redirect_url:
        await cache_set(f"oauth_redirect:{state}", redirect_url, ttl=600)
    
    auth_url = oauth_client.get_google_auth_url(state)
    
    return {"auth_url": auth_url}


@router.get("/google/callback")
async def google_callback(
    code: str = Query(...),
    state: str = Query(...)
):
    """
    Handle Google OAuth callback.
    
    Creates user account if new, or logs in existing user.
    """
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth not configured"
        )
    
    # Exchange code for user info
    google_user = await oauth_client.authenticate_with_google(code)
    
    if not google_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to authenticate with Google"
        )
    
    users_collection = get_collection("users")
    
    # Check if user exists
    user = await users_collection.find_one({"email": google_user["email"]})
    
    if user:
        # Update OAuth info if needed
        if not user.get("oauth_provider"):
            await users_collection.update_one(
                {"_id": user["_id"]},
                {"$set": {
                    "oauth_provider": "google",
                    "oauth_id": google_user["id"],
                    "is_verified": True,
                    "updated_at": datetime.utcnow()
                }}
            )
    else:
        # Create new user
        user_dict = {
            "email": google_user["email"],
            "full_name": google_user["name"],
            "hashed_password": "",  # No password for OAuth users
            "oauth_provider": "google",
            "oauth_id": google_user["id"],
            "is_active": True,
            "is_verified": True,  # OAuth users are auto-verified
            "is_onboarded": False,
            "health_score": 70.0,
            "streak_days": 0,
            "total_meals_logged": 0,
            "diseases": [],
            "preferences": {},
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        result = await users_collection.insert_one(user_dict)
        user = user_dict
        user["_id"] = result.inserted_id
        
        logger.info(f"New OAuth user registered: {google_user['email']}")
    
    # Create tokens
    tokens = create_tokens(str(user["_id"]), user["email"])
    
    # Get redirect URL from cache
    redirect_url = await cache_get(f"oauth_redirect:{state}")
    await cache_delete(f"oauth_redirect:{state}")
    
    if redirect_url:
        # Redirect with tokens as query params (for frontend handling)
        redirect_with_tokens = f"{redirect_url}?access_token={tokens['access_token']}&refresh_token={tokens['refresh_token']}"
        return RedirectResponse(url=redirect_with_tokens)
    
    return Token(**tokens)


@router.get("/verify/{token}")
async def verify_email(token: str):
    """
    Verify email address with token.
    """
    # Get user ID from cache
    user_id = await cache_get(f"verify:{token}")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )
    
    users_collection = get_collection("users")
    
    from bson import ObjectId
    result = await users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"is_verified": True, "updated_at": datetime.utcnow()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Delete verification token
    await cache_delete(f"verify:{token}")
    
    logger.info(f"Email verified for user: {user_id}")
    
    return {"message": "Email verified successfully"}


@router.post("/forgot-password")
async def forgot_password(email: str):
    """
    Request password reset.
    
    In production, this would send a reset email.
    """
    users_collection = get_collection("users")
    
    user = await users_collection.find_one({"email": email})
    
    # Always return success to prevent email enumeration
    if user:
        reset_token = generate_random_token()
        await cache_set(f"reset:{reset_token}", str(user["_id"]), ttl=3600)
        
        # TODO: Send email with reset link
        logger.info(f"Password reset requested for: {email}")
    
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(token: str, new_password: str):
    """
    Reset password with token.
    """
    # Get user ID from cache
    user_id = await cache_get(f"reset:{token}")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    users_collection = get_collection("users")
    
    from bson import ObjectId
    result = await users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {
            "hashed_password": get_password_hash(new_password),
            "updated_at": datetime.utcnow()
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Delete reset token
    await cache_delete(f"reset:{token}")
    
    logger.info(f"Password reset for user: {user_id}")
    
    return {"message": "Password reset successfully"}
