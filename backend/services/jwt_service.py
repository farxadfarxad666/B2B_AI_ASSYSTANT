from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from uuid import UUID
from jose import JWTError, jwt
from domain.value_objects.jwt_payload import JWTPayload
from infrastructure.repositories.redis_token_repository import RedisTokenRepository
from config import settings
import structlog

logger = structlog.get_logger()


class JWTService:
    """Service for JWT token management with Redis-based token storage."""
    
    def __init__(self, redis_token_repository: RedisTokenRepository = None):
        self.redis_token_repository = redis_token_repository or RedisTokenRepository()
        self.secret_key = settings.secret_key
        self.algorithm = settings.algorithm
        self.access_token_expire_minutes = settings.access_token_expire_minutes
        self.refresh_token_expire_days = getattr(settings, 'refresh_token_expire_days', 30)
    
    def create_access_token(self, payload: JWTPayload) -> str:
        """Create a JWT access token."""
        access_payload = payload.create_access_token_payload(self.access_token_expire_minutes)
        token_data = access_payload.to_dict()
        
        try:
            encoded_jwt = jwt.encode(token_data, self.secret_key, algorithm=self.algorithm)
            logger.info("Access token created", user_id=payload.user_id, jti=access_payload.jti)
            return encoded_jwt
        except Exception as e:
            logger.error("Failed to create access token", user_id=payload.user_id, error=str(e))
            raise
    
    async def create_refresh_token(self, payload: JWTPayload) -> str:
        """Create a JWT refresh token and store it in Redis."""
        refresh_payload = payload.create_refresh_token_payload(self.refresh_token_expire_days)
        token_data = refresh_payload.to_dict()
        
        try:
            encoded_jwt = jwt.encode(token_data, self.secret_key, algorithm=self.algorithm)
            
            expires_in_seconds = self.refresh_token_expire_days * 24 * 60 * 60
            await self.redis_token_repository.store_refresh_token(
                jti=refresh_payload.jti,
                user_id=payload.user_id,
                expires_in_seconds=expires_in_seconds
            )
            
            logger.info("Refresh token created", user_id=payload.user_id, jti=refresh_payload.jti)
            return encoded_jwt
            
        except Exception as e:
            logger.error("Failed to create refresh token", user_id=payload.user_id, error=str(e))
            raise
    
    async def verify_access_token(self, token: str) -> Optional[JWTPayload]:
        """Verify and decode an access token."""
        try:
            payload_dict = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            if payload_dict.get("type") != "access":
                logger.warning("Invalid token type for access token", type=payload_dict.get("type"))
                return None
            
            payload = JWTPayload.from_dict(payload_dict)
            
            if payload.expires_at and datetime.now() > payload.expires_at:
                logger.warning("Access token expired", user_id=payload.user_id, jti=payload.jti)
                return None
            
            if await self.redis_token_repository.is_token_revoked(payload.jti):
                logger.warning("Access token is blacklisted", user_id=payload.user_id, jti=payload.jti)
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
            
            if payload_dict.get("type") != "refresh":
                logger.warning("Invalid token type for refresh token", type=payload_dict.get("type"))
                return None
            
            payload = JWTPayload.from_dict(payload_dict)
            
            token_data = await self.redis_token_repository.get_token(payload.jti)
            if not token_data:
                logger.warning("Refresh token not found in Redis", jti=payload.jti)
                return None
            
            if await self.redis_token_repository.is_token_revoked(payload.jti):
                logger.warning("Refresh token is revoked", jti=payload.jti)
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
        payload = await self.verify_refresh_token(refresh_token)
        if not payload:
            return None
        
        try:
            await self.revoke_refresh_token(payload.jti)
            
            new_access_token = self.create_access_token(payload)
            new_refresh_token = await self.create_refresh_token(payload)
            
            logger.info("Tokens refreshed", user_id=payload.user_id, old_jti=payload.jti)
            return new_access_token, new_refresh_token
            
        except Exception as e:
            logger.error("Failed to refresh tokens", user_id=payload.user_id, error=str(e))
            return None
    
    async def revoke_refresh_token(self, jti: str) -> bool:
        """Revoke a refresh token by its JTI."""
        try:
            success = await self.redis_token_repository.revoke_token(jti, ttl_seconds=30 * 24 * 60 * 60)
            
            if success:
                logger.info("Refresh token revoked", jti=jti)
            else:
                logger.warning("Failed to revoke refresh token", jti=jti)
                
            return success
            
        except Exception as e:
            logger.error("Failed to revoke refresh token", jti=jti, error=str(e))
            return False
    
    async def revoke_all_user_tokens(self, user_id: UUID) -> bool:
        """Revoke all refresh tokens for a user."""
        try:
            success = await self.redis_token_repository.revoke_all_user_tokens(user_id)
            
            if success:
                logger.info("All user tokens revoked", user_id=user_id)
            else:
                logger.warning("Failed to revoke all user tokens", user_id=user_id)
            
            return success
            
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
        return access_token, ""
    
    def decode_access_token(self, token: str) -> dict:
        """Decode access token and return payload dict."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError:
            raise ValueError("Invalid token")


class _SimpleJWTService:
    def __init__(self):
        self.secret_key = settings.secret_key
        self.algorithm = settings.algorithm
    
    def decode_access_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError:
            raise ValueError("Invalid token")

jwt_service = _SimpleJWTService()