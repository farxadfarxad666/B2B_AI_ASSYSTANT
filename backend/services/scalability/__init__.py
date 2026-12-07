"""Scalability module for enterprise-grade database operations."""

from .connection_pool_manager import (
    ConnectionPoolManager,
    PoolConfig,
    ConnectionPriority,
    PoolStatistics
)

from .query_load_balancer import (
    QueryLoadBalancer,
    QueryType,
    NodeRole,
    LoadBalancingStrategy,
    DatabaseNode,
    QueryRoutingDecision
)

from .async_query_processor import (
    AsyncQueryProcessor,
    ProcessingMode,
    BatchStrategy,
    BatchConfig,
    StreamConfig,
    QueryRequest,
    QueryResult,
    QueryBatch,
    QueryStream,
    QueryPipeline
)

from .scalability_manager import (
    ScalabilityManager,
    ScalabilityConfig
)

__all__ = [
    'ConnectionPoolManager',
    'PoolConfig',
    'ConnectionPriority',
    'PoolStatistics',
    
    'QueryLoadBalancer',
    'QueryType',
    'NodeRole',
    'LoadBalancingStrategy',
    'DatabaseNode',
    'QueryRoutingDecision',
    
    'AsyncQueryProcessor',
    'ProcessingMode',
    'BatchStrategy',
    'BatchConfig',
    'StreamConfig',
    'QueryRequest',
    'QueryResult',
    'QueryBatch',
    'QueryStream',
    'QueryPipeline',
    
    'ScalabilityManager',
    'ScalabilityConfig'
]

__version__ = '1.0.0'
__author__ = 'B2B AI Assistant Team'