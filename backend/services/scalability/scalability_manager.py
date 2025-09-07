"""Scalability Manager - Integration module for all scalability features.

This module integrates connection pooling, load balancing, and async processing
to provide a unified interface for scalable database operations.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, AsyncIterator, Tuple
from uuid import UUID
import structlog
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from .connection_pool_manager import (
    ConnectionPoolManager, PoolConfig, ConnectionPriority, PoolStatistics
)
from .query_load_balancer import (
    QueryLoadBalancer, QueryType, NodeRole, LoadBalancingStrategy,
    DatabaseNode, QueryRoutingDecision
)
from .async_query_processor import (
    AsyncQueryProcessor, ProcessingMode, BatchConfig, StreamConfig,
    QueryResult, QueryStream
)

logger = structlog.get_logger()


@dataclass
class ScalabilityConfig:
    """Configuration for scalability features."""
    
    # Connection pooling
    enable_connection_pooling: bool = True
    pool_min_size: int = 5
    pool_max_size: int = 50
    pool_acquire_timeout: float = 10.0
    pool_recycle_time: int = 3600
    
    # Load balancing
    enable_load_balancing: bool = True
    default_lb_strategy: LoadBalancingStrategy = LoadBalancingStrategy.LEAST_CONNECTIONS
    read_preference: NodeRole = NodeRole.REPLICA
    max_replica_lag_bytes: int = 10_000_000
    sticky_session_ttl: int = 300
    
    # Async processing
    enable_batch_processing: bool = True
    batch_max_size: int = 100
    batch_max_wait_time: float = 1.0
    
    enable_streaming: bool = True
    stream_chunk_size: int = 1000
    stream_buffer_size: int = 10000
    
    # Health and monitoring
    health_check_interval: int = 10
    stats_collection_interval: int = 60
    enable_auto_scaling: bool = True
    scale_up_threshold: float = 0.8
    scale_down_threshold: float = 0.3


class ScalabilityManager:
    """Central manager for all scalability features."""
    
    def __init__(self, config: Optional[ScalabilityConfig] = None):
        self.config = config or ScalabilityConfig()
        
        # Core components
        self.pool_manager = ConnectionPoolManager() if self.config.enable_connection_pooling else None
        self.load_balancer = QueryLoadBalancer() if self.config.enable_load_balancing else None
        self.async_processor = AsyncQueryProcessor(
            BatchConfig(
                max_batch_size=self.config.batch_max_size,
                max_wait_time=self.config.batch_max_wait_time
            ),
            StreamConfig(
                chunk_size=self.config.stream_chunk_size,
                buffer_size=self.config.stream_buffer_size
            )
        ) if (self.config.enable_batch_processing or self.config.enable_streaming) else None
        
        # Database configurations
        self.database_configs: Dict[str, Dict[str, Any]] = {}
        self.database_engines: Dict[str, Any] = {}
        self.active_sessions: Dict[str, AsyncSession] = {}
        
        # Monitoring
        self.query_history: List[Dict[str, Any]] = []
        self.performance_metrics: Dict[str, Any] = {
            'total_queries': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'avg_response_time': 0.0,
            'active_connections': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        
        # Background tasks
        self._monitor_task: Optional[asyncio.Task] = None
        self._auto_scale_task: Optional[asyncio.Task] = None
        
    async def initialize(self):
        """Initialize the scalability manager."""
        logger.info("Initializing scalability manager")
        
        # Initialize components
        if self.pool_manager:
            # Pool manager is already initialized
            pass
        
        if self.load_balancer:
            await self.load_balancer.initialize()
        
        if self.async_processor:
            await self.async_processor.initialize(self._execute_query_internal)
        
        # Start background tasks
        self._monitor_task = asyncio.create_task(self._monitoring_loop())
        
        if self.config.enable_auto_scaling:
            self._auto_scale_task = asyncio.create_task(self._auto_scaling_loop())
        
        logger.info("Scalability manager initialized successfully")
    
    async def add_database(
        self,
        database_id: str,
        connection_url: str,
        role: NodeRole = NodeRole.MASTER,
        host: Optional[str] = None,
        port: Optional[int] = None,
        weight: float = 1.0,
        capabilities: Optional[List[str]] = None
    ):
        """Add a database to the managed cluster."""
        logger.info("Adding database",
                   database_id=database_id,
                   role=role.value)
        
        # Store configuration
        self.database_configs[database_id] = {
            'connection_url': connection_url,
            'role': role,
            'host': host or 'localhost',
            'port': port or 5432,
            'weight': weight,
            'capabilities': capabilities or []
        }
        
        # Create connection pool
        if self.pool_manager:
            pool_config = PoolConfig(
                min_size=self.config.pool_min_size,
                max_size=self.config.pool_max_size,
                acquire_timeout=self.config.pool_acquire_timeout,
                recycle_time=self.config.pool_recycle_time
            )
            await self.pool_manager.create_pool(database_id, connection_url, pool_config)
        else:
            # Create basic engine
            self.database_engines[database_id] = create_async_engine(
                connection_url,
                pool_size=20,
                max_overflow=0
            )
        
        # Add to load balancer
        if self.load_balancer:
            node = DatabaseNode(
                node_id=database_id,
                host=host or 'localhost',
                port=port or 5432,
                role=role,
                weight=weight,
                capabilities=set(capabilities or [])
            )
            self.load_balancer.add_node(node)
        
        logger.info("Database added successfully", database_id=database_id)
    
    async def execute_query(
        self,
        query: str,
        database_id: Optional[str] = None,
        mode: ProcessingMode = ProcessingMode.SINGLE,
        priority: int = 5,
        session_id: Optional[str] = None,
        constraints: Optional[Dict[str, Any]] = None
    ) -> Any:
        """Execute a query with full scalability features."""
        
        start_time = datetime.utcnow()
        self.performance_metrics['total_queries'] += 1
        
        try:
            # Route query if load balancing is enabled
            if self.load_balancer and not database_id:
                routing_decision = await self.load_balancer.route_query(
                    query=query,
                    session_id=session_id,
                    constraints=constraints
                )
                database_id = routing_decision.selected_node.node_id
                
                logger.debug("Query routed",
                           database_id=database_id,
                           strategy=routing_decision.strategy_used.value)
            
            if not database_id:
                # Use first available database
                if self.database_configs:
                    database_id = list(self.database_configs.keys())[0]
                else:
                    raise ValueError("No database configured")
            
            # Process based on mode
            if mode == ProcessingMode.SINGLE:
                result = await self._execute_single_query(query, database_id, priority)
                
            elif mode == ProcessingMode.BATCH and self.async_processor:
                # Submit to batch processor
                request_id = await self.async_processor.submit_query(
                    query=query,
                    database_id=database_id,
                    mode=mode,
                    priority=priority
                )
                # Wait for result
                result = await self.async_processor.wait_for_result(request_id)
                
            elif mode == ProcessingMode.STREAM and self.async_processor:
                # Create stream
                stream_id = await self.async_processor.submit_query(
                    query=query,
                    database_id=database_id,
                    mode=mode,
                    priority=priority
                )
                result = {'stream_id': stream_id, 'type': 'stream'}
                
            else:
                # Fallback to single execution
                result = await self._execute_single_query(query, database_id, priority)
            
            # Update metrics
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            self.performance_metrics['successful_queries'] += 1
            self._update_avg_response_time(execution_time)
            
            # Record in history
            self.query_history.append({
                'query': query[:100],  # Truncate for storage
                'database_id': database_id,
                'execution_time': execution_time,
                'timestamp': datetime.utcnow(),
                'success': True
            })
            
            # Trim history
            if len(self.query_history) > 1000:
                self.query_history = self.query_history[-1000:]
            
            # Release connection in load balancer
            if self.load_balancer and database_id:
                await self.load_balancer.release_connection(
                    database_id,
                    execution_time * 1000  # Convert to ms
                )
            
            return result
            
        except Exception as e:
            self.performance_metrics['failed_queries'] += 1
            
            logger.error("Query execution failed",
                        query=query[:100],
                        database_id=database_id,
                        error=str(e))
            
            # Record failure
            self.query_history.append({
                'query': query[:100],
                'database_id': database_id,
                'execution_time': (datetime.utcnow() - start_time).total_seconds(),
                'timestamp': datetime.utcnow(),
                'success': False,
                'error': str(e)
            })
            
            raise
    
    async def _execute_single_query(
        self,
        query: str,
        database_id: str,
        priority: int
    ) -> Any:
        """Execute a single query on a specific database."""
        
        # Get connection based on priority
        if self.pool_manager:
            # Map numeric priority to enum
            if priority >= 8:
                conn_priority = ConnectionPriority.CRITICAL
            elif priority >= 6:
                conn_priority = ConnectionPriority.HIGH
            elif priority >= 4:
                conn_priority = ConnectionPriority.NORMAL
            else:
                conn_priority = ConnectionPriority.LOW
            
            async with await self.pool_manager.acquire_connection(
                database_id,
                conn_priority
            ) as conn:
                result = await conn.execute(query)
                return result.fetchall()
        else:
            # Use basic engine
            engine = self.database_engines.get(database_id)
            if not engine:
                raise ValueError(f"Database {database_id} not found")
            
            async with engine.connect() as conn:
                result = await conn.execute(query)
                return result.fetchall()
    
    async def _execute_query_internal(
        self,
        query: str,
        database_id: str
    ) -> Any:
        """Internal query execution for async processor."""
        return await self._execute_single_query(query, database_id, 5)
    
    async def stream_query(
        self,
        query: str,
        database_id: Optional[str] = None,
        chunk_size: int = 1000
    ) -> AsyncIterator[List[Dict]]:
        """Execute a query and stream results."""
        
        if not self.async_processor:
            raise RuntimeError("Streaming not enabled")
        
        # Submit streaming query
        stream_id = await self.async_processor.submit_query(
            query=query,
            database_id=database_id or list(self.database_configs.keys())[0],
            mode=ProcessingMode.STREAM
        )
        
        # Read from stream
        async for item in self.async_processor.read_stream(stream_id):
            yield item
    
    async def batch_execute(
        self,
        queries: List[Tuple[str, Optional[str]]],
        priority: int = 5
    ) -> List[QueryResult]:
        """Execute multiple queries as a batch."""
        
        if not self.async_processor:
            # Execute sequentially
            results = []
            for query, db_id in queries:
                try:
                    result = await self.execute_query(query, db_id)
                    results.append(QueryResult(
                        request_id=str(len(results)),
                        success=True,
                        data=result
                    ))
                except Exception as e:
                    results.append(QueryResult(
                        request_id=str(len(results)),
                        success=False,
                        error=str(e)
                    ))
            return results
        
        # Submit all queries to batch processor
        request_ids = []
        for query, db_id in queries:
            request_id = await self.async_processor.submit_query(
                query=query,
                database_id=db_id or list(self.database_configs.keys())[0],
                mode=ProcessingMode.BATCH,
                priority=priority
            )
            request_ids.append(request_id)
        
        # Wait for all results
        results = []
        for request_id in request_ids:
            result = await self.async_processor.wait_for_result(request_id)
            if result:
                results.append(result)
        
        return results
    
    def _update_avg_response_time(self, new_time: float):
        """Update average response time."""
        total = self.performance_metrics['successful_queries']
        if total == 1:
            self.performance_metrics['avg_response_time'] = new_time
        else:
            current_avg = self.performance_metrics['avg_response_time']
            self.performance_metrics['avg_response_time'] = (
                (current_avg * (total - 1) + new_time) / total
            )
    
    async def _monitoring_loop(self):
        """Background task for monitoring."""
        while True:
            try:
                await asyncio.sleep(self.config.stats_collection_interval)
                
                # Collect statistics
                stats = await self.get_statistics()
                
                logger.info("Scalability statistics",
                           total_queries=stats['performance']['total_queries'],
                           avg_response_time=stats['performance']['avg_response_time'],
                           active_connections=stats['connections']['total_active'])
                
                # Check for issues
                if stats['performance']['failed_queries'] > stats['performance']['total_queries'] * 0.1:
                    logger.warning("High failure rate detected",
                                 failure_rate=stats['performance']['failed_queries'] / 
                                            stats['performance']['total_queries'])
                
            except Exception as e:
                logger.error("Monitoring loop error", error=str(e))
    
    async def _auto_scaling_loop(self):
        """Background task for auto-scaling."""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                if not self.pool_manager:
                    continue
                
                # Get pool statistics for each database
                for database_id in self.database_configs.keys():
                    stats = self.pool_manager.get_pool_stats(database_id)
                    if not stats:
                        continue
                    
                    usage_ratio = stats.active_connections / stats.max_size
                    
                    # Scale up if needed
                    if usage_ratio > self.config.scale_up_threshold:
                        new_max = min(stats.max_size + 10, 100)  # Cap at 100
                        logger.info("Scaling up connection pool",
                                  database_id=database_id,
                                  old_max=stats.max_size,
                                  new_max=new_max)
                        
                        # Update pool configuration
                        await self.pool_manager.resize_pool(
                            database_id,
                            max_size=new_max
                        )
                    
                    # Scale down if needed
                    elif usage_ratio < self.config.scale_down_threshold:
                        new_max = max(stats.max_size - 5, self.config.pool_min_size)
                        if new_max < stats.max_size:
                            logger.info("Scaling down connection pool",
                                      database_id=database_id,
                                      old_max=stats.max_size,
                                      new_max=new_max)
                            
                            await self.pool_manager.resize_pool(
                                database_id,
                                max_size=new_max
                            )
                
            except Exception as e:
                logger.error("Auto-scaling error", error=str(e))
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics."""
        stats = {
            'performance': self.performance_metrics.copy(),
            'connections': {},
            'load_balancing': {},
            'async_processing': {},
            'recent_queries': []
        }
        
        # Connection pool statistics
        if self.pool_manager:
            pool_stats = {}
            total_active = 0
            total_idle = 0
            
            for db_id in self.database_configs.keys():
                db_stats = self.pool_manager.get_pool_stats(db_id)
                if db_stats:
                    pool_stats[db_id] = {
                        'active': db_stats.active_connections,
                        'idle': db_stats.idle_connections,
                        'max': db_stats.max_size,
                        'usage_ratio': db_stats.active_connections / db_stats.max_size
                    }
                    total_active += db_stats.active_connections
                    total_idle += db_stats.idle_connections
            
            stats['connections'] = {
                'pools': pool_stats,
                'total_active': total_active,
                'total_idle': total_idle
            }
        
        # Load balancing statistics
        if self.load_balancer:
            lb_stats = self.load_balancer.get_stats()
            stats['load_balancing'] = lb_stats
        
        # Async processing statistics
        if self.async_processor:
            async_stats = self.async_processor.get_stats()
            stats['async_processing'] = async_stats
        
        # Recent query performance
        if self.query_history:
            recent = self.query_history[-10:]
            stats['recent_queries'] = [
                {
                    'query': q['query'],
                    'execution_time': q['execution_time'],
                    'success': q['success'],
                    'timestamp': q['timestamp'].isoformat()
                }
                for q in recent
            ]
        
        return stats
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all components."""
        health = {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'components': {}
        }
        
        # Check connection pools
        if self.pool_manager:
            pool_health = []
            for db_id in self.database_configs.keys():
                stats = self.pool_manager.get_pool_stats(db_id)
                if stats:
                    is_healthy = stats.active_connections < stats.max_size * 0.95
                    pool_health.append(is_healthy)
                    
            health['components']['connection_pools'] = {
                'healthy': all(pool_health),
                'details': f"{sum(pool_health)}/{len(pool_health)} pools healthy"
            }
            
            if not all(pool_health):
                health['status'] = 'degraded'
        
        # Check load balancer
        if self.load_balancer:
            lb_stats = self.load_balancer.get_stats()
            lb_healthy = lb_stats['healthy_nodes'] > 0
            
            health['components']['load_balancer'] = {
                'healthy': lb_healthy,
                'healthy_nodes': lb_stats['healthy_nodes'],
                'total_nodes': lb_stats['total_nodes']
            }
            
            if not lb_healthy:
                health['status'] = 'unhealthy'
        
        # Check async processor
        if self.async_processor:
            async_stats = self.async_processor.get_stats()
            async_healthy = async_stats['failed_queries'] < async_stats['total_queries'] * 0.1
            
            health['components']['async_processor'] = {
                'healthy': async_healthy,
                'active_batches': async_stats['active_batches'],
                'active_streams': async_stats['active_streams']
            }
            
            if not async_healthy:
                health['status'] = 'degraded'
        
        # Overall performance check
        if self.performance_metrics['failed_queries'] > self.performance_metrics['total_queries'] * 0.05:
            health['status'] = 'degraded'
            health['components']['performance'] = {
                'healthy': False,
                'failure_rate': self.performance_metrics['failed_queries'] / 
                              max(self.performance_metrics['total_queries'], 1)
            }
        
        return health
    
    async def shutdown(self):
        """Shutdown the scalability manager."""
        logger.info("Shutting down scalability manager")
        
        # Cancel background tasks
        if self._monitor_task:
            self._monitor_task.cancel()
        if self._auto_scale_task:
            self._auto_scale_task.cancel()
        
        # Shutdown components
        if self.pool_manager:
            await self.pool_manager.shutdown()
        
        if self.load_balancer:
            await self.load_balancer.shutdown()
        
        if self.async_processor:
            await self.async_processor.shutdown()
        
        # Close database engines
        for engine in self.database_engines.values():
            await engine.dispose()
        
        logger.info("Scalability manager shutdown complete")