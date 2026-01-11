"""
OAuth 2.0 Integration for Google Authentication
"""

from typing import Optional, Dict, Any
from httpx import AsyncClient
from urllib.parse import urlencode
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class OAuthClient:
    """OAuth client for handling external authentication."""
    
    # Google OAuth endpoints
    GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
    GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
    
    @staticmethod
    def get_google_auth_url(state: str) -> str:
        """Generate Google OAuth authorization URL."""
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.OAUTH_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "consent"
        }
        return f"{OAuthClient.GOOGLE_AUTH_URL}?{urlencode(params)}"
    
    @staticmethod
    async def exchange_code_for_token(code: str) -> Optional[Dict[str, Any]]:
        """Exchange authorization code for access token."""
        try:
            async with AsyncClient() as client:
                response = await client.post(
                    OAuthClient.GOOGLE_TOKEN_URL,
                    data={
                        "client_id": settings.GOOGLE_CLIENT_ID,
                        "client_secret": settings.GOOGLE_CLIENT_SECRET,
                        "code": code,
                        "redirect_uri": settings.OAUTH_REDIRECT_URI,
                        "grant_type": "authorization_code"
                    }
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Token exchange failed: {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"OAuth token exchange error: {e}")
            return None
    
    @staticmethod
    async def get_user_info(access_token: str) -> Optional[Dict[str, Any]]:
        """Get user information from Google."""
        try:
            async with AsyncClient() as client:
                response = await client.get(
                    OAuthClient.GOOGLE_USERINFO_URL,
                    headers={"Authorization": f"Bearer {access_token}"}
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Failed to get user info: {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"OAuth user info error: {e}")
            return None
    
    @staticmethod
    async def authenticate_with_google(code: str) -> Optional[Dict[str, Any]]:
        """Complete Google OAuth flow and return user data."""
        # Exchange code for token
        token_data = await OAuthClient.exchange_code_for_token(code)
        if not token_data:
            return None
        
        access_token = token_data.get("access_token")
        if not access_token:
            return None
        
        # Get user info
        user_info = await OAuthClient.get_user_info(access_token)
        if not user_info:
            return None
        
        return {
            "id": user_info.get("id"),
            "email": user_info.get("email"),
            "name": user_info.get("name"),
            "picture": user_info.get("picture"),
            "verified_email": user_info.get("verified_email", False)
        }


# Export OAuth client instance
oauth_client = OAuthClient()
