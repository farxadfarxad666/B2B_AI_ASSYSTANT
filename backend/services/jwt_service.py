from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from uuid import UUID
from jose import JWTError, jwt
from domain.entities.refresh_token import RefreshToken
from domain.value_objects.jwt_payload import JWTPayload
from infrastructure.repositories.refresh_token_repository import RefreshTokenRepository
from config import settings
import structlog

logger = structlog.get_logger()


class JWTService:
    """Service for JWT token management with access/refresh tokens and JTI revocation."""
    
    def __init__(self, refresh_token_repository: RefreshTokenRepository):
        self.refresh_token_repository = refresh_token_repository
        self.secret_key = settings.secret_key
        self.algorithm = settings.algorithm
        self.access_token_expire_minutes = settings.access_token_expire_minutes
        self.refresh_token_expire_days = getattr(settings, 'refresh_token_expire_days', 30)
    
    def create_access_token(self, payload: JWTPayload) -> str:
        """Create a JWT access token."""
        # Create access token payload with short expiration
        access_payload = payload.create_access_token_payload(self.access_token_expire_minutes)
        token_data = access_payload.to_dict()
        
        try:
            encoded_jwt = jwt.encode(token_data, self.secret_key, algorithm=self.algorithm)
            logger.info("Access token created", user_id=payload.user_id, jti=access_payload.jti)
            return encoded_jwt
        except Exception as e:
            logger.error("Failed to create access token", user_id=payload.user_id, error=str(e))
            raise
    
    async def create_refresh_token(self, payload: JWTPayload) -> tuple[str, RefreshToken]:
        """Create a JWT refresh token and store it in the database."""
        # Create refresh token payload with long expiration
        refresh_payload = payload.create_refresh_token_payload(self.refresh_token_expire_days)
        token_data = refresh_payload.to_dict()
        
        try:
            # Create the refresh token entity
            refresh_token_entity = RefreshToken.create_for_user(
                user_id=payload.user_id,
                jti=refresh_payload.jti,
                expires_in_days=self.refresh_token_expire_days
            )
            
            # Store in database
            await self.refresh_token_repository.create(refresh_token_entity)
            
            # Create the JWT
            encoded_jwt = jwt.encode(token_data, self.secret_key, algorithm=self.algorithm)
            
            logger.info("Refresh token created", user_id=payload.user_id, jti=refresh_payload.jti)
            return encoded_jwt, refresh_token_entity
            
        except Exception as e:
            logger.error("Failed to create refresh token", user_id=payload.user_id, error=str(e))
            raise
    
    async def verify_access_token(self, token: str) -> Optional[JWTPayload]:
        """Verify and decode an access token."""
        try:
            payload_dict = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Check if it's an access token
            if payload_dict.get("type") != "access":
                logger.warning("Invalid token type for access token", type=payload_dict.get("type"))
                return None
            
            payload = JWTPayload.from_dict(payload_dict)
            
            # Check if token is expired (jose library handles this, but explicit check)
            if payload.expires_at and datetime.utcnow() > payload.expires_at:
                logger.warning("Access token expired", user_id=payload.user_id, jti=payload.jti)
                return None
            
            return payload
            
        except JWTError as e:
            logger.warning("Invalid access token", error=str(e))
            return None
        except Exception as e:
            logger.error("Error verifying access token", error=str(e))
            return None
    
    async def verify_refresh_token(self, token: str) -> Optional[JWTPayload]:
        """Verify and decode a refresh token, checking for revocation."""
        try:
            payload_dict = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Check if it's a refresh token
            if payload_dict.get("type") != "refresh":
                logger.warning("Invalid token type for refresh token", type=payload_dict.get("type"))
                return None
            
            payload = JWTPayload.from_dict(payload_dict)
            
            # Check if token exists in database and is valid
            refresh_token_entity = await self.refresh_token_repository.get_by_jti(payload.jti)
            if not refresh_token_entity:
                logger.warning("Refresh token not found in database", jti=payload.jti)
                return None
            
            if not refresh_token_entity.is_valid():
                logger.warning("Refresh token is revoked or expired", jti=payload.jti)
                return None
            
            return payload
            
        except JWTError as e:
            logger.warning("Invalid refresh token", error=str(e))
            return None
        except Exception as e:
            logger.error("Error verifying refresh token", error=str(e))
            return None
    
    async def refresh_access_token(self, refresh_token: str) -> Optional[tuple[str, str]]:
        """Create new access and refresh tokens using a valid refresh token."""
        # Verify the refresh token
        payload = await self.verify_refresh_token(refresh_token)
        if not payload:
            return None
        
        try:
            # Revoke the old refresh token
            await self.revoke_refresh_token(payload.jti)
            
            # Create new tokens
            new_access_token = self.create_access_token(payload)
            new_refresh_token, _ = await self.create_refresh_token(payload)
            
            logger.info("Tokens refreshed", user_id=payload.user_id, old_jti=payload.jti)
            return new_access_token, new_refresh_token
            
        except Exception as e:
            logger.error("Failed to refresh tokens", user_id=payload.user_id, error=str(e))
            return None
    
    async def revoke_refresh_token(self, jti: str) -> bool:
        """Revoke a refresh token by its JTI."""
        try:
            refresh_token_entity = await self.refresh_token_repository.get_by_jti(jti)
            if not refresh_token_entity:
                logger.warning("Attempted to revoke non-existent refresh token", jti=jti)
                return False
            
            refresh_token_entity.revoke()
            await self.refresh_token_repository.update(refresh_token_entity)
            
            logger.info("Refresh token revoked", jti=jti)
            return True
            
        except Exception as e:
            logger.error("Failed to revoke refresh token", jti=jti, error=str(e))
            return False
    
    async def revoke_all_user_tokens(self, user_id: UUID) -> bool:
        """Revoke all refresh tokens for a user."""
        try:
            user_tokens = await self.refresh_token_repository.get_active_tokens_for_user(user_id)
            
            for token in user_tokens:
                token.revoke()
                await self.refresh_token_repository.update(token)
            
            logger.info("All user tokens revoked", user_id=user_id, count=len(user_tokens))
            return True
            
        except Exception as e:
            logger.error("Failed to revoke all user tokens", user_id=user_id, error=str(e))
            return False
    
    async def cleanup_expired_tokens(self) -> int:
        """Clean up expired refresh tokens from the database."""
        try:
            count = await self.refresh_token_repository.delete_expired_tokens()
            logger.info("Expired tokens cleaned up", count=count)
            return count
            
        except Exception as e:
            logger.error("Failed to cleanup expired tokens", error=str(e))
            return 0
    
    def create_token_pair(self, payload: JWTPayload) -> tuple[str, str]:
        """Create both access and refresh tokens for a user."""
        access_token = self.create_access_token(payload)
        # Note: This is a simplified version - in real usage, you'd await the refresh token creation
        return access_token, ""  # Placeholder for refresh token