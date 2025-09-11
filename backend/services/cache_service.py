import json
import hashlib
import redis.asyncio as redis
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from uuid import UUID
from config import settings
import structlog
from monitoring.metrics import CacheMetrics

logger = structlog.get_logger()


class CacheService:
    """Redis-based cache service for card execution results."""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    
    def _get_cache_key(self, card_id: int, params: Dict[str, Any]) -> str:
        """Generate cache key for card execution results."""
        params_str = json.dumps(params, sort_keys=True) if params else "{}"
        params_hash = hashlib.md5(params_str.encode()).hexdigest()
        return f"card_result:{card_id}:{params_hash}"
    
    async def get_card_result(self, card_id: int, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get cached card execution result."""
        try:
            cache_key = self._get_cache_key(card_id, params)
            cached_data = await self.redis_client.get(cache_key)
            
            if cached_data:
                result = json.loads(cached_data)
                logger.info("Cache hit for card result", card_id=card_id, cache_key=cache_key)
                CacheMetrics.record_hit("card_result")
                return result
            
            logger.debug("Cache miss for card result", card_id=card_id, cache_key=cache_key)
            CacheMetrics.record_miss("card_result")
            return None
            
        except Exception as e:
            logger.error("Failed to get card result from cache", card_id=card_id, error=str(e))
            CacheMetrics.record_miss("card_result")
            return None
    
    async def set_card_result(
        self, 
        card_id: int, 
        params: Dict[str, Any], 
        result: Dict[str, Any], 
        ttl_seconds: int = 300
    ) -> bool:
        """Cache card execution result."""
        try:
            cache_key = self._get_cache_key(card_id, params)
            
            # Add timestamp and metadata to cached result
            cached_result = {
                **result,
                "_cached_at": datetime.utcnow().isoformat(),
                "_card_id": card_id,
                "_params": params
            }
            
            await self.redis_client.setex(
                cache_key,
                ttl_seconds,
                json.dumps(cached_result)
            )
            
            logger.info("Card result cached", 
                       card_id=card_id, 
                       cache_key=cache_key, 
                       ttl_seconds=ttl_seconds)
            return True
            
        except Exception as e:
            logger.error("Failed to cache card result", card_id=card_id, error=str(e))
            return False
    
    async def invalidate_card_cache(self, card_id: int) -> bool:
        """Invalidate all cached results for a card."""
        try:
            # Find all keys for this card
            pattern = f"card_result:{card_id}:*"
            keys = []
            
            # Scan for keys with the pattern
            cursor = 0
            while True:
                cursor, batch = await self.redis_client.scan(cursor, match=pattern, count=100)
                keys.extend(batch)
                if cursor == 0:
                    break
            
            if keys:
                await self.redis_client.delete(*keys)
                logger.info("Card cache invalidated", card_id=card_id, keys_deleted=len(keys))
            
            return True
            
        except Exception as e:
            logger.error("Failed to invalidate card cache", card_id=card_id, error=str(e))
            return False
    
    async def get(self, key: str) -> Optional[str]:
        """Get a value from cache by key."""
        try:
            value = await self.redis_client.get(key)
            if value:
                logger.debug("Cache hit", key=key)
                CacheMetrics.record_hit("generic")
            else:
                logger.debug("Cache miss", key=key)
                CacheMetrics.record_miss("generic")
            return value
        except Exception as e:
            logger.error("Failed to get from cache", key=key, error=str(e))
            CacheMetrics.record_miss("generic")
            return None
    
    async def set(self, key: str, value: str, ttl: int = 3600) -> bool:
        """Set a value in cache with optional TTL."""
        try:
            await self.redis_client.setex(key, ttl, value)
            logger.debug("Value cached", key=key, ttl=ttl)
            return True
        except Exception as e:
            logger.error("Failed to set cache", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete a key from cache."""
        try:
            result = await self.redis_client.delete(key)
            logger.debug("Cache key deleted", key=key, deleted=result > 0)
            return result > 0
        except Exception as e:
            logger.error("Failed to delete from cache", key=key, error=str(e))
            return False
    
    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern."""
        try:
            keys = []
            cursor = 0
            while True:
                cursor, batch = await self.redis_client.scan(cursor, match=pattern, count=100)
                keys.extend(batch)
                if cursor == 0:
                    break
            
            if keys:
                result = await self.redis_client.delete(*keys)
                logger.debug("Pattern keys deleted", pattern=pattern, deleted=result)
                return result
            
            return 0
        except Exception as e:
            logger.error("Failed to delete pattern from cache", pattern=pattern, error=str(e))
            return 0
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            # Get all card result keys
            pattern = "card_result:*"
            keys = []
            
            cursor = 0
            while True:
                cursor, batch = await self.redis_client.scan(cursor, match=pattern, count=100)
                keys.extend(batch)
                if cursor == 0:
                    break
            
            stats = {
                "total_cached_results": len(keys),
                "pattern": pattern,
                "redis_connected": await self._check_redis_connection()
            }
            
            return stats
            
        except Exception as e:
            logger.error("Failed to get cache stats", error=str(e))
            return {"error": str(e)}
    
    async def _check_redis_connection(self) -> bool:
        """Check if Redis connection is healthy."""
        try:
            await self.redis_client.ping()
            return True
        except:
            return False
    
    async def close(self):
        """Close Redis connection."""
        try:
            await self.redis_client.close()
        except Exception as e:
            logger.error("Failed to close cache service Redis connection", error=str(e))


# Singleton instance
cache_service = CacheService()