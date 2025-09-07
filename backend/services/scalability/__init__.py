"""Scalability module for enterprise-grade database operations.

This module provides horizontal scaling capabilities including:
- Advanced connection pool management with dynamic scaling
- Intelligent query load balancing across database nodes
- Asynchronous query processing with batch and streaming support
- Unified scalability management interface
"""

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
    # Connection Pool Manager
    'ConnectionPoolManager',
    'PoolConfig',
    'ConnectionPriority',
    'PoolStatistics',
    
    # Query Load Balancer
    'QueryLoadBalancer',
    'QueryType',
    'NodeRole',
    'LoadBalancingStrategy',
    'DatabaseNode',
    'QueryRoutingDecision',
    
    # Async Query Processor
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
    
    # Scalability Manager
    'ScalabilityManager',
    'ScalabilityConfig'
]

# Version info
__version__ = '1.0.0'
__author__ = 'B2B AI Assistant Team'