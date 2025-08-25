import json
import redis.asyncio as redis
from datetime import datetime, timedelta
from typing import Optional, Set
from uuid import UUID
from config import settings
import structlog

logger = structlog.get_logger()


class RedisTokenRepository:
    """Redis-based token storage for JWT tokens."""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    
    def _get_token_key(self, jti: str) -> str:
        """Get Redis key for token storage."""
        return f"token:{jti}"
    
    def _get_revoked_key(self, jti: str) -> str:
        """Get Redis key for revoked token tracking."""
        return f"revoked:{jti}"
    
    def _get_user_tokens_key(self, user_id: UUID) -> str:
        """Get Redis key for user's active tokens."""
        return f"user_tokens:{user_id}"
    
    async def store_refresh_token(self, jti: str, user_id: UUID, expires_in_seconds: int) -> bool:
        """Store refresh token in Redis with expiration."""
        try:
            token_key = self._get_token_key(jti)
            user_tokens_key = self._get_user_tokens_key(user_id)
            
            # Store token with user info
            token_data = {
                "user_id": str(user_id),
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(seconds=expires_in_seconds)).isoformat()
            }
            
            # Use pipeline for atomic operations
            pipe = self.redis_client.pipeline()
            pipe.setex(token_key, expires_in_seconds, json.dumps(token_data))
            pipe.sadd(user_tokens_key, jti)
            pipe.expire(user_tokens_key, expires_in_seconds)
            await pipe.execute()
            
            logger.info("Refresh token stored in Redis", jti=jti, user_id=user_id)
            return True
            
        except Exception as e:
            logger.error("Failed to store refresh token in Redis", jti=jti, error=str(e))
            return False
    
    async def get_token(self, jti: str) -> Optional[dict]:
        """Get token data from Redis."""
        try:
            token_key = self._get_token_key(jti)
            data = await self.redis_client.get(token_key)
            
            if data:
                return json.loads(data)
            return None
            
        except Exception as e:
            logger.error("Failed to get token from Redis", jti=jti, error=str(e))
            return None
    
    async def is_token_revoked(self, jti: str) -> bool:
        """Check if token is revoked."""
        try:
            revoked_key = self._get_revoked_key(jti)
            return await self.redis_client.exists(revoked_key) > 0
            
        except Exception as e:
            logger.error("Failed to check token revocation", jti=jti, error=str(e))
            return True  # Assume revoked on error for security
    
    async def revoke_token(self, jti: str, ttl_seconds: int = None) -> bool:
        """Revoke a token by adding it to revoked set."""
        try:
            revoked_key = self._get_revoked_key(jti)
            token_key = self._get_token_key(jti)
            
            # Get token data to find user_id
            token_data = await self.get_token(jti)
            
            pipe = self.redis_client.pipeline()
            
            # Mark as revoked
            if ttl_seconds:
                pipe.setex(revoked_key, ttl_seconds, "1")
            else:
                pipe.set(revoked_key, "1")
            
            # Remove from active tokens
            pipe.delete(token_key)
            
            # Remove from user's token set
            if token_data and "user_id" in token_data:
                user_tokens_key = self._get_user_tokens_key(UUID(token_data["user_id"]))
                pipe.srem(user_tokens_key, jti)
            
            await pipe.execute()
            
            logger.info("Token revoked in Redis", jti=jti)
            return True
            
        except Exception as e:
            logger.error("Failed to revoke token in Redis", jti=jti, error=str(e))
            return False
    
    async def revoke_all_user_tokens(self, user_id: UUID) -> bool:
        """Revoke all tokens for a user."""
        try:
            user_tokens_key = self._get_user_tokens_key(user_id)
            
            # Get all user tokens
            token_jtis = await self.redis_client.smembers(user_tokens_key)
            
            if not token_jtis:
                return True
            
            pipe = self.redis_client.pipeline()
            
            # Revoke each token
            for jti in token_jtis:
                revoked_key = self._get_revoked_key(jti)
                token_key = self._get_token_key(jti)
                
                pipe.setex(revoked_key, 86400 * 30, "1")  # Keep revoked status for 30 days
                pipe.delete(token_key)
            
            # Clear user's token set
            pipe.delete(user_tokens_key)
            
            await pipe.execute()
            
            logger.info("All user tokens revoked", user_id=user_id, count=len(token_jtis))
            return True
            
        except Exception as e:
            logger.error("Failed to revoke all user tokens", user_id=user_id, error=str(e))
            return False
    
    async def cleanup_expired_tokens(self) -> int:
        """Cleanup expired tokens (Redis handles TTL automatically)."""
        # Redis handles TTL automatically, but we can clean up revoked tokens older than 30 days
        try:
            # This is optional - Redis will clean up expired keys automatically
            logger.info("Token cleanup completed (Redis handles TTL automatically)")
            return 0
            
        except Exception as e:
            logger.error("Failed to cleanup tokens", error=str(e))
            return 0
    
    async def close(self):
        """Close Redis connection."""
        try:
            await self.redis_client.close()
        except Exception as e:
            logger.error("Failed to close Redis connection", error=str(e))