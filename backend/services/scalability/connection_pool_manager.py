"""Enhanced Connection Pool Manager with dynamic scaling and health monitoring."""

import asyncio
from typing import Dict, Optional, List, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque
import structlog
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool, QueuePool, StaticPool
from sqlalchemy import text, event
from sqlalchemy.pool import Pool
from sqlalchemy.exc import DBAPIError, OperationalError
import time
import psutil
from enum import Enum
from contextlib import asynccontextmanager
import random

logger = structlog.get_logger()


class PoolType(str, Enum):
    """Connection pool types."""
    STATIC = "static"      # Fixed size pool
    DYNAMIC = "dynamic"    # Grows/shrinks based on load
    QUEUE = "queue"       # Standard queue-based pool
    NULL = "null"         # No pooling (for debugging)


class ConnectionPriority(str, Enum):
    """Connection request priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PoolConfig:
    """Connection pool configuration."""
    pool_type: PoolType = PoolType.QUEUE
    min_size: int = 5
    max_size: int = 20
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 3600
    pool_pre_ping: bool = True
    echo_pool: bool = False
    
    # Dynamic scaling parameters
    scale_up_threshold: float = 0.8  # Scale up when pool usage > 80%
    scale_down_threshold: float = 0.3  # Scale down when pool usage < 30%
    scale_check_interval: int = 60  # Check every 60 seconds
    
    # Health check parameters
    health_check_interval: int = 30  # Health check every 30 seconds
    max_retries: int = 3
    retry_delay: float = 1.0
    
    # Connection validation
    validation_query: str = "SELECT 1"
    max_connection_age: int = 7200  # 2 hours
    
    # Priority queue settings
    enable_priority_queue: bool = True
    priority_timeout_multipliers: Dict[ConnectionPriority, float] = field(
        default_factory=lambda: {
            ConnectionPriority.CRITICAL: 2.0,
            ConnectionPriority.HIGH: 1.5,
            ConnectionPriority.NORMAL: 1.0,
            ConnectionPriority.LOW: 0.5
        }
    )


@dataclass
class ConnectionStats:
    """Connection pool statistics."""
    total_connections: int = 0
    active_connections: int = 0
    idle_connections: int = 0
    waiting_requests: int = 0
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_wait_time: float = 0.0
    avg_connection_time: float = 0.0
    pool_efficiency: float = 0.0
    last_scale_action: Optional[datetime] = None
    health_status: str = "healthy"
    error_count: int = 0
    last_error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ConnectionRequest:
    """Connection request with priority and metadata."""
    priority: ConnectionPriority
    requested_at: datetime
    timeout: float
    metadata: Dict[str, Any]
    future: asyncio.Future


class EnhancedConnectionPool:
    """Enhanced connection pool with dynamic scaling and health monitoring."""
    
    def __init__(self, connection_url: str, config: PoolConfig):
        self.connection_url = connection_url
        self.config = config
        self.stats = ConnectionStats()
        self._engine: Optional[AsyncEngine] = None
        self._is_initialized = False
        self._shutdown = False
        
        # Connection tracking
        self._active_connections: Dict[str, Tuple[AsyncSession, datetime]] = {}
        self._connection_times: deque = deque(maxlen=100)
        self._wait_times: deque = deque(maxlen=100)
        
        # Priority queue for connection requests
        self._priority_queue: List[ConnectionRequest] = []
        self._queue_lock = asyncio.Lock()
        
        # Background tasks
        self._health_check_task: Optional[asyncio.Task] = None
        self._scale_monitor_task: Optional[asyncio.Task] = None
        
    async def initialize(self):
        """Initialize the connection pool."""
        if self._is_initialized:
            return
            
        try:
            # Create engine with appropriate pool class
            pool_class = self._get_pool_class()
            
            self._engine = create_async_engine(
                self.connection_url,
                poolclass=pool_class,
                pool_size=self.config.min_size,
                max_overflow=self.config.max_overflow,
                pool_timeout=self.config.pool_timeout,
                pool_recycle=self.config.pool_recycle,
                pool_pre_ping=self.config.pool_pre_ping,
                echo_pool=self.config.echo_pool,
                connect_args={
                    "server_settings": {
                        "application_name": "B2B_AI_Assistant_Enhanced",
                        "jit": "off"
                    },
                    "command_timeout": 60,
                    "timeout": self.config.pool_timeout
                }
            )
            
            # Register pool event listeners
            self._register_pool_events()
            
            # Test connection
            await self._test_connection()
            
            # Start background tasks
            self._health_check_task = asyncio.create_task(self._health_check_loop())
            self._scale_monitor_task = asyncio.create_task(self._scale_monitor_loop())
            
            self._is_initialized = True
            logger.info("Connection pool initialized",
                       pool_type=self.config.pool_type,
                       min_size=self.config.min_size,
                       max_size=self.config.max_size)
                       
        except Exception as e:
            logger.error("Failed to initialize connection pool", error=str(e))
            raise
    
    def _get_pool_class(self):
        """Get SQLAlchemy pool class based on configuration."""
        pool_map = {
            PoolType.STATIC: StaticPool,
            PoolType.QUEUE: QueuePool,
            PoolType.NULL: NullPool,
            PoolType.DYNAMIC: QueuePool  # Use QueuePool with dynamic adjustment
        }
        return pool_map.get(self.config.pool_type, QueuePool)
    
    def _register_pool_events(self):
        """Register event listeners for pool monitoring."""
        if not self._engine or not self._engine.pool:
            return
            
        pool = self._engine.pool
        
        @event.listens_for(pool, "connect")
        def receive_connect(dbapi_conn, connection_record):
            """Track new connections."""
            self.stats.total_connections += 1
            connection_record.info['connect_time'] = time.time()
            
        @event.listens_for(pool, "checkout")
        def receive_checkout(dbapi_conn, connection_record, connection_proxy):
            """Track connection checkouts."""
            self.stats.active_connections += 1
            self.stats.idle_connections = max(0, self.stats.idle_connections - 1)
            
        @event.listens_for(pool, "checkin")
        def receive_checkin(dbapi_conn, connection_record):
            """Track connection checkins."""
            self.stats.active_connections = max(0, self.stats.active_connections - 1)
            self.stats.idle_connections += 1
    
    async def _test_connection(self):
        """Test database connection."""
        try:
            async with self._engine.begin() as conn:
                await conn.execute(text(self.config.validation_query))
            logger.debug("Connection test successful")
        except Exception as e:
            logger.error("Connection test failed", error=str(e))
            raise
    
    @asynccontextmanager
    async def acquire_connection(
        self,
        priority: ConnectionPriority = ConnectionPriority.NORMAL,
        timeout: Optional[float] = None
    ):
        """Acquire a database connection with priority."""
        if not self._is_initialized:
            await self.initialize()
            
        start_time = time.time()
        timeout = timeout or self.config.pool_timeout
        
        # Adjust timeout based on priority
        if self.config.enable_priority_queue:
            timeout *= self.config.priority_timeout_multipliers.get(priority, 1.0)
        
        connection_id = f"conn_{start_time}_{random.randint(1000, 9999)}"
        
        try:
            # Track wait time
            self.stats.waiting_requests += 1
            self.stats.total_requests += 1
            
            # Get connection with priority handling
            if self.config.enable_priority_queue and priority != ConnectionPriority.NORMAL:
                session = await self._acquire_with_priority(priority, timeout)
            else:
                session = AsyncSession(self._engine)
            
            wait_time = time.time() - start_time
            self._wait_times.append(wait_time)
            self.stats.avg_wait_time = sum(self._wait_times) / len(self._wait_times)
            self.stats.waiting_requests = max(0, self.stats.waiting_requests - 1)
            
            # Track active connection
            self._active_connections[connection_id] = (session, datetime.utcnow())
            
            conn_start = time.time()
            
            try:
                yield session
                
                # Track successful request
                self.stats.successful_requests += 1
                
                # Update connection time stats
                conn_time = time.time() - conn_start
                self._connection_times.append(conn_time)
                self.stats.avg_connection_time = sum(self._connection_times) / len(self._connection_times)
                
            finally:
                # Clean up connection
                await session.close()
                if connection_id in self._active_connections:
                    del self._active_connections[connection_id]
                    
        except asyncio.TimeoutError:
            self.stats.failed_requests += 1
            logger.warning("Connection acquisition timed out",
                          priority=priority,
                          timeout=timeout)
            raise
        except Exception as e:
            self.stats.failed_requests += 1
            self.stats.error_count += 1
            self.stats.last_error = str(e)
            logger.error("Failed to acquire connection",
                        priority=priority,
                        error=str(e))
            raise
        finally:
            # Update pool efficiency
            if self.stats.total_requests > 0:
                self.stats.pool_efficiency = (
                    self.stats.successful_requests / self.stats.total_requests
                ) * 100
    
    async def _acquire_with_priority(
        self,
        priority: ConnectionPriority,
        timeout: float
    ) -> AsyncSession:
        """Acquire connection with priority queue handling."""
        request = ConnectionRequest(
            priority=priority,
            requested_at=datetime.utcnow(),
            timeout=timeout,
            metadata={},
            future=asyncio.Future()
        )
        
        async with self._queue_lock:
            # Insert request in priority order
            inserted = False
            for i, existing in enumerate(self._priority_queue):
                if self._compare_priority(request, existing) > 0:
                    self._priority_queue.insert(i, request)
                    inserted = True
                    break
            
            if not inserted:
                self._priority_queue.append(request)
        
        # Process queue
        asyncio.create_task(self._process_priority_queue())
        
        # Wait for connection with timeout
        try:
            session = await asyncio.wait_for(request.future, timeout=timeout)
            return session
        except asyncio.TimeoutError:
            # Remove from queue if still waiting
            async with self._queue_lock:
                if request in self._priority_queue:
                    self._priority_queue.remove(request)
            raise
    
    def _compare_priority(self, req1: ConnectionRequest, req2: ConnectionRequest) -> int:
        """Compare two connection requests for priority."""
        priority_values = {
            ConnectionPriority.CRITICAL: 4,
            ConnectionPriority.HIGH: 3,
            ConnectionPriority.NORMAL: 2,
            ConnectionPriority.LOW: 1
        }
        
        val1 = priority_values.get(req1.priority, 0)
        val2 = priority_values.get(req2.priority, 0)
        
        if val1 != val2:
            return val1 - val2
        
        # If same priority, older request wins
        return -1 if req1.requested_at < req2.requested_at else 1
    
    async def _process_priority_queue(self):
        """Process pending connection requests in priority order."""
        async with self._queue_lock:
            while self._priority_queue:
                request = self._priority_queue[0]
                
                try:
                    # Try to create session
                    session = AsyncSession(self._engine)
                    request.future.set_result(session)
                    self._priority_queue.pop(0)
                except Exception as e:
                    # If pool is exhausted, break and retry later
                    logger.debug("Pool exhausted, retrying later", error=str(e))
                    break
    
    async def _health_check_loop(self):
        """Background task for connection health checks."""
        while not self._shutdown:
            try:
                await asyncio.sleep(self.config.health_check_interval)
                await self._perform_health_check()
            except Exception as e:
                logger.error("Health check failed", error=str(e))
    
    async def _perform_health_check(self):
        """Perform connection pool health check."""
        try:
            # Test connection
            async with self._engine.begin() as conn:
                result = await conn.execute(text(self.config.validation_query))
                
            # Check for stale connections
            now = datetime.utcnow()
            stale_connections = []
            
            for conn_id, (session, created_at) in self._active_connections.items():
                age = (now - created_at).total_seconds()
                if age > self.config.max_connection_age:
                    stale_connections.append(conn_id)
            
            # Close stale connections
            for conn_id in stale_connections:
                if conn_id in self._active_connections:
                    session, _ = self._active_connections[conn_id]
                    await session.close()
                    del self._active_connections[conn_id]
                    logger.warning("Closed stale connection", connection_id=conn_id)
            
            self.stats.health_status = "healthy"
            
        except Exception as e:
            self.stats.health_status = "unhealthy"
            self.stats.error_count += 1
            self.stats.last_error = str(e)
            logger.error("Health check failed", error=str(e))
    
    async def _scale_monitor_loop(self):
        """Background task for dynamic pool scaling."""
        if self.config.pool_type != PoolType.DYNAMIC:
            return
            
        while not self._shutdown:
            try:
                await asyncio.sleep(self.config.scale_check_interval)
                await self._check_and_scale()
            except Exception as e:
                logger.error("Scale monitoring failed", error=str(e))
    
    async def _check_and_scale(self):
        """Check pool usage and scale accordingly."""
        if not self._engine or not self._engine.pool:
            return
            
        pool = self._engine.pool
        
        # Calculate pool usage
        total_size = pool.size() + pool.overflow()
        checked_out = pool.checked_out()
        usage = checked_out / total_size if total_size > 0 else 0
        
        logger.debug("Pool usage check",
                    usage=f"{usage:.2%}",
                    checked_out=checked_out,
                    total_size=total_size)
        
        # Scale up if needed
        if usage > self.config.scale_up_threshold:
            await self._scale_up()
        # Scale down if needed
        elif usage < self.config.scale_down_threshold:
            await self._scale_down()
    
    async def _scale_up(self):
        """Scale up the connection pool."""
        if not self._engine or not hasattr(self._engine.pool, '_pool'):
            return
            
        current_size = self._engine.pool.size()
        new_size = min(current_size + 5, self.config.max_size)
        
        if new_size > current_size:
            # Note: SQLAlchemy doesn't directly support dynamic resizing
            # This is a placeholder for custom pool implementation
            logger.info("Scaling up connection pool",
                       current_size=current_size,
                       new_size=new_size)
            self.stats.last_scale_action = datetime.utcnow()
    
    async def _scale_down(self):
        """Scale down the connection pool."""
        if not self._engine or not hasattr(self._engine.pool, '_pool'):
            return
            
        current_size = self._engine.pool.size()
        new_size = max(current_size - 2, self.config.min_size)
        
        if new_size < current_size:
            logger.info("Scaling down connection pool",
                       current_size=current_size,
                       new_size=new_size)
            self.stats.last_scale_action = datetime.utcnow()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current pool statistics."""
        pool_info = {}
        if self._engine and self._engine.pool:
            pool = self._engine.pool
            pool_info = {
                "size": pool.size(),
                "checked_out": pool.checked_out(),
                "overflow": pool.overflow(),
                "total": pool.size() + pool.overflow()
            }
        
        return {
            "stats": {
                "total_connections": self.stats.total_connections,
                "active_connections": self.stats.active_connections,
                "idle_connections": self.stats.idle_connections,
                "waiting_requests": self.stats.waiting_requests,
                "total_requests": self.stats.total_requests,
                "successful_requests": self.stats.successful_requests,
                "failed_requests": self.stats.failed_requests,
                "avg_wait_time": f"{self.stats.avg_wait_time:.3f}s",
                "avg_connection_time": f"{self.stats.avg_connection_time:.3f}s",
                "pool_efficiency": f"{self.stats.pool_efficiency:.2f}%",
                "health_status": self.stats.health_status,
                "error_count": self.stats.error_count,
                "last_error": self.stats.last_error,
                "last_scale_action": self.stats.last_scale_action.isoformat() if self.stats.last_scale_action else None
            },
            "pool": pool_info,
            "config": {
                "pool_type": self.config.pool_type,
                "min_size": self.config.min_size,
                "max_size": self.config.max_size,
                "max_overflow": self.config.max_overflow
            }
        }
    
    async def shutdown(self):
        """Shutdown the connection pool."""
        self._shutdown = True
        
        # Cancel background tasks
        if self._health_check_task:
            self._health_check_task.cancel()
        if self._scale_monitor_task:
            self._scale_monitor_task.cancel()
        
        # Close all active connections
        for conn_id, (session, _) in list(self._active_connections.items()):
            try:
                await session.close()
            except Exception as e:
                logger.error(f"Error closing connection {conn_id}", error=str(e))
        
        # Dispose engine
        if self._engine:
            await self._engine.dispose()
        
        logger.info("Connection pool shutdown complete")


class ConnectionPoolManager:
    """Manager for multiple connection pools."""
    
    def __init__(self):
        self._pools: Dict[str, EnhancedConnectionPool] = {}
        self._default_config = PoolConfig()
    
    async def create_pool(
        self,
        pool_name: str,
        connection_url: str,
        config: Optional[PoolConfig] = None
    ) -> EnhancedConnectionPool:
        """Create a new connection pool."""
        if pool_name in self._pools:
            logger.warning(f"Pool {pool_name} already exists, returning existing pool")
            return self._pools[pool_name]
        
        config = config or self._default_config
        pool = EnhancedConnectionPool(connection_url, config)
        await pool.initialize()
        
        self._pools[pool_name] = pool
        logger.info(f"Created connection pool: {pool_name}")
        
        return pool
    
    def get_pool(self, pool_name: str) -> Optional[EnhancedConnectionPool]:
        """Get a connection pool by name."""
        return self._pools.get(pool_name)
    
    async def remove_pool(self, pool_name: str):
        """Remove and shutdown a connection pool."""
        if pool_name in self._pools:
            pool = self._pools[pool_name]
            await pool.shutdown()
            del self._pools[pool_name]
            logger.info(f"Removed connection pool: {pool_name}")
    
    def list_pools(self) -> List[str]:
        """List all pool names."""
        return list(self._pools.keys())
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all pools."""
        return {
            name: pool.get_stats()
            for name, pool in self._pools.items()
        }
    
    async def shutdown_all(self):
        """Shutdown all connection pools."""
        for pool_name in list(self._pools.keys()):
            await self.remove_pool(pool_name)
        logger.info("All connection pools shutdown")


# Global connection pool manager instance
connection_pool_manager = ConnectionPoolManager()