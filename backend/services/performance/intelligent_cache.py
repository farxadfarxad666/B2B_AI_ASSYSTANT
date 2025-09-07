"""
Intelligent Multi-Layer Caching System
L1: Redis (Hot data - 5 min TTL)
L2: PostgreSQL (Warm data - 1 hour TTL)
L3: S3/MinIO (Cold data - 24 hours TTL)
"""

import json
import hashlib
import pickle
import gzip
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, insert, update, delete
import aioboto3
import structlog
from collections import defaultdict, OrderedDict
import numpy as np

logger = structlog.get_logger()


class CacheLayer(Enum):
    """Cache layer levels"""
    L1_HOT = "l1_hot"      # Redis - 5 minutes
    L2_WARM = "l2_warm"     # PostgreSQL - 1 hour
    L3_COLD = "l3_cold"     # S3 - 24 hours


class DataTemperature(Enum):
    """Data temperature classification"""
    HOT = "hot"           # Accessed in last 5 minutes
    WARM = "warm"         # Accessed in last hour
    COLD = "cold"         # Accessed in last 24 hours
    FROZEN = "frozen"     # Older than 24 hours


@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    key: str
    value: Any
    layer: CacheLayer
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    size_bytes: int = 0
    ttl_seconds: int = 300
    temperature: DataTemperature = DataTemperature.HOT
    compression: bool = False
    
    def update_access(self):
        """Update access statistics"""
        self.last_accessed = datetime.utcnow()
        self.access_count += 1
        self._update_temperature()
    
    def _update_temperature(self):
        """Update data temperature based on access pattern"""
        now = datetime.utcnow()
        time_diff = (now - self.last_accessed).total_seconds()
        
        if time_diff < 300:  # 5 minutes
            self.temperature = DataTemperature.HOT
        elif time_diff < 3600:  # 1 hour
            self.temperature = DataTemperature.WARM
        elif time_diff < 86400:  # 24 hours
            self.temperature = DataTemperature.COLD
        else:
            self.temperature = DataTemperature.FROZEN


@dataclass
class CacheStatistics:
    """Cache performance statistics"""
    total_requests: int = 0
    l1_hits: int = 0
    l2_hits: int = 0
    l3_hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_size_mb: float = 0
    avg_response_time_ms: float = 0
    
    @property
    def hit_rate(self) -> float:
        """Calculate overall hit rate"""
        if self.total_requests == 0:
            return 0
        total_hits = self.l1_hits + self.l2_hits + self.l3_hits
        return (total_hits / self.total_requests) * 100
    
    @property
    def l1_hit_rate(self) -> float:
        """Calculate L1 hit rate"""
        if self.total_requests == 0:
            return 0
        return (self.l1_hits / self.total_requests) * 100


class IntelligentCache:
    """
    Multi-layer intelligent caching system with automatic data movement
    between layers based on access patterns and data temperature
    """
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        s3_bucket: str = "cache-bucket",
        s3_endpoint: Optional[str] = None,
        max_memory_mb: int = 512,
        enable_compression: bool = True
    ):
        # Cache layers
        self.redis_client = None  # Will be initialized in init()
        self.s3_session = None    # Will be initialized in init()
        self.s3_bucket = s3_bucket
        self.s3_endpoint = s3_endpoint
        
        # Configuration
        self.redis_url = redis_url
        self.max_memory_mb = max_memory_mb
        self.enable_compression = enable_compression
        
        # TTL configuration (in seconds)
        self.ttl_config = {
            CacheLayer.L1_HOT: 300,     # 5 minutes
            CacheLayer.L2_WARM: 3600,    # 1 hour
            CacheLayer.L3_COLD: 86400    # 24 hours
        }
        
        # Memory management
        self.memory_usage = defaultdict(int)  # layer -> bytes
        self.lru_tracker = OrderedDict()      # LRU tracking
        
        # Statistics
        self.stats = CacheStatistics()
        self.access_patterns = defaultdict(list)  # key -> access times
        
        # Predictive caching
        self.prediction_model = CachePredictionModel()
        
    async def init(self):
        """Initialize cache connections"""
        # Initialize Redis
        self.redis_client = redis.from_url(self.redis_url, decode_responses=False)
        
        # Initialize S3/MinIO
        self.s3_session = aioboto3.Session()
        
        # Create S3 bucket if not exists
        async with self.s3_session.client(
            's3',
            endpoint_url=self.s3_endpoint
        ) as s3:
            try:
                await s3.create_bucket(Bucket=self.s3_bucket)
            except:
                pass  # Bucket might already exist
        
        logger.info("Intelligent cache initialized")
    
    async def get_or_compute(
        self,
        key: str,
        compute_fn: Callable,
        ttl_seconds: Optional[int] = None,
        force_recompute: bool = False
    ) -> Tuple[Any, Dict]:
        """
        Get value from cache or compute if not found
        Returns (value, metadata)
        """
        start_time = datetime.utcnow()
        self.stats.total_requests += 1
        
        if not force_recompute:
            # Check cache layers in order
            result, layer = await self._get_from_cache(key)
            if result is not None:
                # Update statistics and access patterns
                self._update_statistics(layer, start_time)
                self._track_access_pattern(key)
                
                # Promote data if accessed frequently
                await self._promote_if_hot(key, result, layer)
                
                return result, {
                    'cache_hit': True,
                    'layer': layer.value,
                    'response_time_ms': (datetime.utcnow() - start_time).total_seconds() * 1000
                }
        
        # Cache miss - compute value
        self.stats.misses += 1
        logger.info(f"Cache miss for key: {key}")
        
        try:
            result = await compute_fn()
        except Exception as e:
            logger.error(f"Compute function failed: {e}")
            raise
        
        # Store in cache
        ttl = ttl_seconds or self.ttl_config[CacheLayer.L1_HOT]
        await self._store_in_cache(key, result, CacheLayer.L1_HOT, ttl)
        
        # Predict future access patterns
        self.prediction_model.update(key, datetime.utcnow())
        
        # Preemptively cache related data if predicted
        await self._predictive_caching(key)
        
        return result, {
            'cache_hit': False,
            'computed': True,
            'response_time_ms': (datetime.utcnow() - start_time).total_seconds() * 1000
        }
    
    async def _get_from_cache(self, key: str) -> Tuple[Optional[Any], Optional[CacheLayer]]:
        """Get value from cache layers"""
        
        # L1: Redis (Hot)
        try:
            value = await self.redis_client.get(f"l1:{key}")
            if value:
                self.stats.l1_hits += 1
                logger.debug(f"L1 hit for key: {key}")
                return pickle.loads(value), CacheLayer.L1_HOT
        except Exception as e:
            logger.error(f"L1 get error: {e}")
        
        # L2: PostgreSQL (Warm) - would need DB session passed
        # For now, skip L2 as it needs database integration
        
        # L3: S3 (Cold)
        try:
            async with self.s3_session.client(
                's3',
                endpoint_url=self.s3_endpoint
            ) as s3:
                response = await s3.get_object(
                    Bucket=self.s3_bucket,
                    Key=f"l3/{key}"
                )
                data = await response['Body'].read()
                
                # Decompress if needed
                if self.enable_compression:
                    data = gzip.decompress(data)
                
                value = pickle.loads(data)
                self.stats.l3_hits += 1
                logger.debug(f"L3 hit for key: {key}")
                return value, CacheLayer.L3_COLD
                
        except Exception as e:
            if 'NoSuchKey' not in str(e):
                logger.error(f"L3 get error: {e}")
        
        return None, None
    
    async def _store_in_cache(
        self,
        key: str,
        value: Any,
        layer: CacheLayer,
        ttl_seconds: int
    ):
        """Store value in specified cache layer"""
        
        # Serialize value
        serialized = pickle.dumps(value)
        size_bytes = len(serialized)
        
        # Check memory limits
        if await self._should_evict(layer, size_bytes):
            await self._evict_lru(layer, size_bytes)
        
        if layer == CacheLayer.L1_HOT:
            # Store in Redis
            try:
                await self.redis_client.setex(
                    f"l1:{key}",
                    ttl_seconds,
                    serialized
                )
                self.memory_usage[layer] += size_bytes
                logger.debug(f"Stored in L1: {key} ({size_bytes} bytes)")
            except Exception as e:
                logger.error(f"L1 store error: {e}")
        
        elif layer == CacheLayer.L3_COLD:
            # Store in S3
            try:
                data = serialized
                if self.enable_compression:
                    data = gzip.compress(data)
                
                async with self.s3_session.client(
                    's3',
                    endpoint_url=self.s3_endpoint
                ) as s3:
                    await s3.put_object(
                        Bucket=self.s3_bucket,
                        Key=f"l3/{key}",
                        Body=data,
                        Metadata={
                            'created': datetime.utcnow().isoformat(),
                            'ttl': str(ttl_seconds),
                            'compressed': str(self.enable_compression)
                        }
                    )
                logger.debug(f"Stored in L3: {key} ({size_bytes} bytes)")
            except Exception as e:
                logger.error(f"L3 store error: {e}")
        
        # Update LRU tracker
        self.lru_tracker[key] = datetime.utcnow()
        if len(self.lru_tracker) > 10000:  # Limit tracker size
            self.lru_tracker.popitem(last=False)
    
    async def _promote_if_hot(self, key: str, value: Any, current_layer: CacheLayer):
        """Promote data to faster layer if frequently accessed"""
        
        # Check access frequency
        access_times = self.access_patterns[key]
        if len(access_times) < 3:
            return
        
        # Calculate access frequency (accesses per minute)
        recent_accesses = [t for t in access_times if 
                          (datetime.utcnow() - t).total_seconds() < 300]
        
        if len(recent_accesses) >= 5:  # 5+ accesses in 5 minutes
            # Promote to L1 if not already there
            if current_layer != CacheLayer.L1_HOT:
                logger.info(f"Promoting {key} from {current_layer} to L1")
                await self._store_in_cache(
                    key, value, CacheLayer.L1_HOT,
                    self.ttl_config[CacheLayer.L1_HOT]
                )
    
    async def _demote_cold_data(self):
        """Demote cold data to slower layers"""
        
        # Check Redis for cold data
        try:
            cursor = 0
            while True:
                cursor, keys = await self.redis_client.scan(
                    cursor, match="l1:*", count=100
                )
                
                for key_bytes in keys:
                    key = key_bytes.decode() if isinstance(key_bytes, bytes) else key_bytes
                    clean_key = key.replace("l1:", "")
                    
                    # Check last access time
                    if clean_key in self.lru_tracker:
                        last_access = self.lru_tracker[clean_key]
                        age_seconds = (datetime.utcnow() - last_access).total_seconds()
                        
                        if age_seconds > 600:  # Not accessed in 10 minutes
                            # Move to L3
                            value = await self.redis_client.get(key)
                            if value:
                                await self._store_in_cache(
                                    clean_key,
                                    pickle.loads(value),
                                    CacheLayer.L3_COLD,
                                    self.ttl_config[CacheLayer.L3_COLD]
                                )
                                await self.redis_client.delete(key)
                                logger.info(f"Demoted {clean_key} from L1 to L3")
                
                if cursor == 0:
                    break
                    
        except Exception as e:
            logger.error(f"Demotion error: {e}")
    
    async def _should_evict(self, layer: CacheLayer, new_size: int) -> bool:
        """Check if eviction is needed"""
        if layer == CacheLayer.L1_HOT:
            # Check Redis memory
            current_mb = self.memory_usage[layer] / (1024 * 1024)
            new_mb = new_size / (1024 * 1024)
            return (current_mb + new_mb) > self.max_memory_mb
        return False
    
    async def _evict_lru(self, layer: CacheLayer, needed_bytes: int):
        """Evict least recently used items"""
        evicted_bytes = 0
        evicted_count = 0
        
        for key in list(self.lru_tracker.keys()):
            if evicted_bytes >= needed_bytes:
                break
            
            # Remove from cache
            if layer == CacheLayer.L1_HOT:
                size = await self._get_entry_size(f"l1:{key}")
                await self.redis_client.delete(f"l1:{key}")
                evicted_bytes += size
                evicted_count += 1
            
            # Remove from tracker
            del self.lru_tracker[key]
        
        self.stats.evictions += evicted_count
        logger.info(f"Evicted {evicted_count} items ({evicted_bytes} bytes)")
    
    async def _get_entry_size(self, key: str) -> int:
        """Get size of cache entry"""
        try:
            value = await self.redis_client.get(key)
            return len(value) if value else 0
        except:
            return 0
    
    def _update_statistics(self, layer: CacheLayer, start_time: datetime):
        """Update cache statistics"""
        response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Update average response time
        if self.stats.avg_response_time_ms == 0:
            self.stats.avg_response_time_ms = response_time
        else:
            # Exponential moving average
            alpha = 0.1
            self.stats.avg_response_time_ms = (
                alpha * response_time +
                (1 - alpha) * self.stats.avg_response_time_ms
            )
    
    def _track_access_pattern(self, key: str):
        """Track access patterns for predictive caching"""
        now = datetime.utcnow()
        self.access_patterns[key].append(now)
        
        # Keep only recent accesses (last hour)
        cutoff = now - timedelta(hours=1)
        self.access_patterns[key] = [
            t for t in self.access_patterns[key] if t > cutoff
        ]
    
    async def _predictive_caching(self, key: str):
        """Preemptively cache related data based on predictions"""
        
        # Get predicted keys that might be accessed next
        related_keys = self.prediction_model.predict_next_access(key)
        
        for predicted_key, probability in related_keys:
            if probability > 0.7:  # High probability threshold
                # Check if already cached
                exists = await self.redis_client.exists(f"l1:{predicted_key}")
                if not exists:
                    logger.info(f"Predictive caching: {predicted_key} (prob: {probability:.2f})")
                    # Would need to compute and cache the predicted key's value
                    # This requires integration with the compute function
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        
        # Calculate layer sizes
        l1_size_mb = self.memory_usage[CacheLayer.L1_HOT] / (1024 * 1024)
        
        # Count S3 objects
        l3_count = 0
        try:
            async with self.s3_session.client(
                's3',
                endpoint_url=self.s3_endpoint
            ) as s3:
                paginator = s3.get_paginator('list_objects_v2')
                async for page in paginator.paginate(
                    Bucket=self.s3_bucket,
                    Prefix='l3/'
                ):
                    l3_count += len(page.get('Contents', []))
        except:
            pass
        
        return {
            'total_requests': self.stats.total_requests,
            'hit_rate': f"{self.stats.hit_rate:.2f}%",
            'l1_hit_rate': f"{self.stats.l1_hit_rate:.2f}%",
            'l1_hits': self.stats.l1_hits,
            'l2_hits': self.stats.l2_hits,
            'l3_hits': self.stats.l3_hits,
            'misses': self.stats.misses,
            'evictions': self.stats.evictions,
            'l1_size_mb': round(l1_size_mb, 2),
            'l3_objects': l3_count,
            'avg_response_time_ms': round(self.stats.avg_response_time_ms, 2),
            'active_keys': len(self.lru_tracker),
            'memory_limit_mb': self.max_memory_mb
        }
    
    async def clear_cache(self, layer: Optional[CacheLayer] = None):
        """Clear cache (all layers or specific layer)"""
        
        if layer is None or layer == CacheLayer.L1_HOT:
            # Clear Redis
            try:
                await self.redis_client.flushdb()
                self.memory_usage[CacheLayer.L1_HOT] = 0
                logger.info("L1 cache cleared")
            except Exception as e:
                logger.error(f"Failed to clear L1: {e}")
        
        if layer is None or layer == CacheLayer.L3_COLD:
            # Clear S3
            try:
                async with self.s3_session.client(
                    's3',
                    endpoint_url=self.s3_endpoint
                ) as s3:
                    # List and delete all objects
                    paginator = s3.get_paginator('list_objects_v2')
                    async for page in paginator.paginate(
                        Bucket=self.s3_bucket,
                        Prefix='l3/'
                    ):
                        if 'Contents' in page:
                            objects = [{'Key': obj['Key']} for obj in page['Contents']]
                            await s3.delete_objects(
                                Bucket=self.s3_bucket,
                                Delete={'Objects': objects}
                            )
                logger.info("L3 cache cleared")
            except Exception as e:
                logger.error(f"Failed to clear L3: {e}")
        
        # Clear tracking data
        self.lru_tracker.clear()
        self.access_patterns.clear()
        
    async def warmup_cache(self, keys_and_compute_fns: List[Tuple[str, Callable]]):
        """Pre-warm cache with frequently accessed data"""
        
        logger.info(f"Warming up cache with {len(keys_and_compute_fns)} entries")
        
        tasks = []
        for key, compute_fn in keys_and_compute_fns:
            tasks.append(self.get_or_compute(key, compute_fn))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = sum(1 for r in results if not isinstance(r, Exception))
        logger.info(f"Cache warmup complete: {success_count}/{len(keys_and_compute_fns)} successful")
    
    async def close(self):
        """Close all connections"""
        if self.redis_client:
            await self.redis_client.close()
        # S3 session doesn't need explicit closing


class CachePredictionModel:
    """
    Simple prediction model for cache access patterns
    Uses Markov chain to predict next likely cache access
    """
    
    def __init__(self):
        self.transition_matrix = defaultdict(lambda: defaultdict(int))
        self.access_history = []
        self.key_correlations = defaultdict(set)
    
    def update(self, key: str, timestamp: datetime):
        """Update model with new access"""
        
        # Add to history
        self.access_history.append((key, timestamp))
        
        # Update transition matrix
        if len(self.access_history) > 1:
            prev_key = self.access_history[-2][0]
            self.transition_matrix[prev_key][key] += 1
        
        # Keep history bounded
        if len(self.access_history) > 10000:
            self.access_history = self.access_history[-5000:]
    
    def predict_next_access(self, current_key: str) -> List[Tuple[str, float]]:
        """Predict next likely cache accesses"""
        
        predictions = []
        
        if current_key in self.transition_matrix:
            transitions = self.transition_matrix[current_key]
            total = sum(transitions.values())
            
            if total > 0:
                for next_key, count in transitions.items():
                    probability = count / total
                    predictions.append((next_key, probability))
        
        # Sort by probability
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        return predictions[:5]  # Top 5 predictions


# Global instance
intelligent_cache = None

async def get_intelligent_cache() -> IntelligentCache:
    """Get or create intelligent cache instance"""
    global intelligent_cache
    if intelligent_cache is None:
        intelligent_cache = IntelligentCache()
        await intelligent_cache.init()
    return intelligent_cache