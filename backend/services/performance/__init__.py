"""
Performance Optimization Module
Intelligent caching and query optimization
"""

from .intelligent_cache import (
    IntelligentCache,
    CacheLayer,
    DataTemperature,
    CacheEntry,
    CacheStatistics,
    get_intelligent_cache
)

from .query_optimization_engine import (
    QueryOptimizationEngine,
    OptimizationType,
    IndexType,
    QueryPlan,
    IndexRecommendation,
    MaterializedViewRecommendation,
    OptimizationReport,
    get_optimization_engine
)

__all__ = [
    # Intelligent Cache
    'IntelligentCache',
    'CacheLayer',
    'DataTemperature',
    'CacheEntry',
    'CacheStatistics',
    'get_intelligent_cache',
    
    # Query Optimization
    'QueryOptimizationEngine',
    'OptimizationType',
    'IndexType',
    'QueryPlan',
    'IndexRecommendation',
    'MaterializedViewRecommendation',
    'OptimizationReport',
    'get_optimization_engine'
]