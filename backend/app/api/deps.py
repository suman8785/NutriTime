"""
API Dependencies
Common dependencies for FastAPI routes including authentication and database access.
"""

from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging

from app.core.jwt import verify_access_token
from app.db.mongodb import get_database, get_collection
from app.db.redis import rate_limit_check
from app.db.models.user import TokenData, UserInDB
from app.config import settings

logger = logging.getLogger(__name__)

# Security scheme
security = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[TokenData]:
    """Get current user if authenticated, otherwise return None."""
    if not credentials:
        return None
    
    token = credentials.credentials
    token_data = verify_access_token(token)
    
    return token_data


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> TokenData:
    """Get current authenticated user. Raises 401 if not authenticated."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    token = credentials.credentials
    token_data = verify_access_token(token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    return token_data


async def get_current_active_user(
    token_data: TokenData = Depends(get_current_user)
) -> UserInDB:
    """Get current user's full profile from database."""
    users_collection = get_collection("users")
    
    user_dict = await users_collection.find_one({"email": token_data.email})
    
    if not user_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Convert ObjectId to string
    user_dict["_id"] = str(user_dict["_id"])
    
    user = UserInDB(**user_dict)
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    
    return user


async def rate_limit_dependency(
    x_forwarded_for: Optional[str] = Header(None),
    token_data: Optional[TokenData] = Depends(get_current_user_optional)
):
    """Rate limiting dependency."""
    # Use user_id if authenticated, otherwise use IP
    if token_data:
        key = f"rate_limit:user:{token_data.user_id}"
    else:
        key = f"rate_limit:ip:{x_forwarded_for or 'unknown'}"
    
    is_allowed, remaining = await rate_limit_check(key)
    
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"X-RateLimit-Remaining": "0"}
        )
    
    return remaining


async def get_verified_user(
    user: UserInDB = Depends(get_current_active_user)
) -> UserInDB:
    """Get current user and verify they have completed verification."""
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required"
        )
    return user


async def get_onboarded_user(
    user: UserInDB = Depends(get_current_active_user)
) -> UserInDB:
    """Get current user and verify they have completed onboarding."""
    if not user.is_onboarded:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please complete onboarding first"
        )
    return user


class RequiredDiseases:
    """Dependency to require user has specified diseases for certain endpoints."""
    
    def __init__(self, allowed_diseases: list = None):
        self.allowed_diseases = allowed_diseases
    
    async def __call__(
        self, 
        user: UserInDB = Depends(get_current_active_user)
    ) -> UserInDB:
        if not user.diseases:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please add your health conditions first"
            )
        
        if self.allowed_diseases:
            user_diseases = [d.disease_type.value for d in user.diseases]
            if not any(d in self.allowed_diseases for d in user_diseases):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"This feature requires one of: {', '.join(self.allowed_diseases)}"
                )
        
        return user
