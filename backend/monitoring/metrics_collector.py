"""
Metrics Collector for B2B AI Assistant
Provides Prometheus metrics for comprehensive monitoring
"""

from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, REGISTRY
from prometheus_client.core import CollectorRegistry
from functools import wraps
import time
import psutil
import asyncio
from typing import Callable, Any
import logging

logger = logging.getLogger(__name__)

# Custom registry for application metrics
app_registry = CollectorRegistry()

# System Metrics
system_info = Info(
    'b2b_system_info',
    'B2B AI Assistant system information',
    registry=app_registry
)

cpu_usage_gauge = Gauge(
    'b2b_cpu_usage_percent',
    'CPU usage percentage',
    registry=app_registry
)

memory_usage_gauge = Gauge(
    'b2b_memory_usage_bytes',
    'Memory usage in bytes',
    registry=app_registry
)

disk_usage_gauge = Gauge(
    'b2b_disk_usage_percent',
    'Disk usage percentage',
    registry=app_registry
)

# Application Metrics
active_users_gauge = Gauge(
    'b2b_active_users_total',
    'Number of active users',
    ['tenant_id'],
    registry=app_registry
)

active_sessions_gauge = Gauge(
    'b2b_active_sessions_total',
    'Number of active sessions',
    registry=app_registry
)

# Query Metrics
query_counter = Counter(
    'b2b_queries_total',
    'Total number of queries executed',
    ['tenant_id', 'query_type', 'status'],
    registry=app_registry
)

query_duration_histogram = Histogram(
    'b2b_query_duration_seconds',
    'Query execution duration in seconds',
    ['tenant_id', 'query_type'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0),
    registry=app_registry
)

query_result_size_histogram = Histogram(
    'b2b_query_result_rows',
    'Number of rows returned by queries',
    ['tenant_id', 'query_type'],
    buckets=(0, 10, 100, 1000, 10000, 100000, 1000000),
    registry=app_registry
)

# Database Metrics
db_connections_gauge = Gauge(
    'b2b_database_connections_active',
    'Active database connections',
    ['database', 'tenant_id'],
    registry=app_registry
)

db_connection_pool_gauge = Gauge(
    'b2b_database_pool_size',
    'Database connection pool size',
    ['database'],
    registry=app_registry
)

db_query_cache_hits = Counter(
    'b2b_database_cache_hits_total',
    'Database query cache hits',
    ['tenant_id'],
    registry=app_registry
)

db_query_cache_misses = Counter(
    'b2b_database_cache_misses_total',
    'Database query cache misses',
    ['tenant_id'],
    registry=app_registry
)

# AI/LLM Metrics
llm_requests_counter = Counter(
    'b2b_llm_requests_total',
    'Total LLM API requests',
    ['provider', 'model', 'status'],
    registry=app_registry
)

llm_tokens_counter = Counter(
    'b2b_llm_tokens_total',
    'Total tokens processed',
    ['provider', 'model', 'type'],  # type: prompt/completion
    registry=app_registry
)

llm_response_time_histogram = Histogram(
    'b2b_llm_response_seconds',
    'LLM response time in seconds',
    ['provider', 'model'],
    buckets=(0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0, 60.0),
    registry=app_registry
)

llm_cost_counter = Counter(
    'b2b_llm_cost_dollars',
    'Estimated LLM API cost in dollars',
    ['provider', 'model', 'tenant_id'],
    registry=app_registry
)

# API Metrics
api_requests_counter = Counter(
    'b2b_api_requests_total',
    'Total API requests',
    ['method', 'endpoint', 'status_code'],
    registry=app_registry
)

api_response_time_histogram = Histogram(
    'b2b_api_response_seconds',
    'API response time in seconds',
    ['method', 'endpoint'],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0),
    registry=app_registry
)

api_errors_counter = Counter(
    'b2b_api_errors_total',
    'Total API errors',
    ['method', 'endpoint', 'error_type'],
    registry=app_registry
)

# Cache Metrics
cache_operations_counter = Counter(
    'b2b_cache_operations_total',
    'Cache operations',
    ['operation', 'status'],  # operation: get/set/delete, status: hit/miss/error
    registry=app_registry
)

cache_size_gauge = Gauge(
    'b2b_cache_size_bytes',
    'Cache size in bytes',
    ['cache_type'],
    registry=app_registry
)

# Task/Job Metrics
celery_tasks_counter = Counter(
    'b2b_celery_tasks_total',
    'Total Celery tasks',
    ['task_name', 'status'],
    registry=app_registry
)

celery_task_duration_histogram = Histogram(
    'b2b_celery_task_duration_seconds',
    'Celery task execution duration',
    ['task_name'],
    buckets=(0.1, 1.0, 10.0, 60.0, 300.0, 600.0, 3600.0),
    registry=app_registry
)

# Federation Metrics
federation_queries_counter = Counter(
    'b2b_federation_queries_total',
    'Total federated queries',
    ['source_db', 'target_db', 'status'],
    registry=app_registry
)

federation_latency_histogram = Histogram(
    'b2b_federation_latency_seconds',
    'Federation query latency',
    ['source_db', 'target_db'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0),
    registry=app_registry
)

# Security Metrics
auth_attempts_counter = Counter(
    'b2b_auth_attempts_total',
    'Authentication attempts',
    ['method', 'status'],
    registry=app_registry
)

security_events_counter = Counter(
    'b2b_security_events_total',
    'Security events',
    ['event_type', 'severity'],
    registry=app_registry
)

# Business Metrics
tenant_usage_gauge = Gauge(
    'b2b_tenant_usage_queries',
    'Tenant query usage',
    ['tenant_id', 'plan'],
    registry=app_registry
)

tenant_storage_gauge = Gauge(
    'b2b_tenant_storage_bytes',
    'Tenant storage usage in bytes',
    ['tenant_id'],
    registry=app_registry
)


class MetricsCollector:
    """Central metrics collector for the B2B AI Assistant"""
    
    def __init__(self):
        self.start_time = time.time()
        self._update_system_info()
        
    def _update_system_info(self):
        """Update system information"""
        system_info.info({
            'version': '1.0.0',
            'environment': 'production',
            'python_version': '3.11'
        })
    
    async def collect_system_metrics(self):
        """Collect system-level metrics"""
        while True:
            try:
                # CPU metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                cpu_usage_gauge.set(cpu_percent)
                
                # Memory metrics
                memory = psutil.virtual_memory()
                memory_usage_gauge.set(memory.used)
                
                # Disk metrics
                disk = psutil.disk_usage('/')
                disk_usage_gauge.set(disk.percent)
                
                await asyncio.sleep(10)  # Update every 10 seconds
                
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
                await asyncio.sleep(10)
    
    def track_query(self, tenant_id: str, query_type: str = "unknown"):
        """Decorator to track query metrics"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                start_time = time.time()
                status = "success"
                
                try:
                    result = await func(*args, **kwargs)
                    
                    # Track result size if applicable
                    if hasattr(result, '__len__'):
                        query_result_size_histogram.labels(
                            tenant_id=tenant_id,
                            query_type=query_type
                        ).observe(len(result))
                    
                    return result
                    
                except Exception as e:
                    status = "error"
                    raise e
                    
                finally:
                    duration = time.time() - start_time
                    
                    # Update metrics
                    query_counter.labels(
                        tenant_id=tenant_id,
                        query_type=query_type,
                        status=status
                    ).inc()
                    
                    query_duration_histogram.labels(
                        tenant_id=tenant_id,
                        query_type=query_type
                    ).observe(duration)
            
            @wraps(func)
            def sync_wrapper(*args, **kwargs) -> Any:
                start_time = time.time()
                status = "success"
                
                try:
                    result = func(*args, **kwargs)
                    
                    if hasattr(result, '__len__'):
                        query_result_size_histogram.labels(
                            tenant_id=tenant_id,
                            query_type=query_type
                        ).observe(len(result))
                    
                    return result
                    
                except Exception as e:
                    status = "error"
                    raise e
                    
                finally:
                    duration = time.time() - start_time
                    
                    query_counter.labels(
                        tenant_id=tenant_id,
                        query_type=query_type,
                        status=status
                    ).inc()
                    
                    query_duration_histogram.labels(
                        tenant_id=tenant_id,
                        query_type=query_type
                    ).observe(duration)
            
            return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        return decorator
    
    def track_api_request(self, method: str, endpoint: str):
        """Decorator to track API request metrics"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                start_time = time.time()
                status_code = 200
                
                try:
                    result = await func(*args, **kwargs)
                    
                    # Extract status code if available
                    if hasattr(result, 'status_code'):
                        status_code = result.status_code
                    
                    return result
                    
                except Exception as e:
                    status_code = 500
                    api_errors_counter.labels(
                        method=method,
                        endpoint=endpoint,
                        error_type=type(e).__name__
                    ).inc()
                    raise e
                    
                finally:
                    duration = time.time() - start_time
                    
                    api_requests_counter.labels(
                        method=method,
                        endpoint=endpoint,
                        status_code=str(status_code)
                    ).inc()
                    
                    api_response_time_histogram.labels(
                        method=method,
                        endpoint=endpoint
                    ).observe(duration)
            
            return async_wrapper
        return decorator
    
    def track_llm_request(self, provider: str, model: str):
        """Track LLM API requests"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                start_time = time.time()
                status = "success"
                
                try:
                    result = await func(*args, **kwargs)
                    
                    # Track token usage if available
                    if hasattr(result, 'usage'):
                        llm_tokens_counter.labels(
                            provider=provider,
                            model=model,
                            type="prompt"
                        ).inc(result.usage.get('prompt_tokens', 0))
                        
                        llm_tokens_counter.labels(
                            provider=provider,
                            model=model,
                            type="completion"
                        ).inc(result.usage.get('completion_tokens', 0))
                    
                    return result
                    
                except Exception as e:
                    status = "error"
                    raise e
                    
                finally:
                    duration = time.time() - start_time
                    
                    llm_requests_counter.labels(
                        provider=provider,
                        model=model,
                        status=status
                    ).inc()
                    
                    llm_response_time_histogram.labels(
                        provider=provider,
                        model=model
                    ).observe(duration)
            
            return async_wrapper
        return decorator
    
    def track_cache_operation(self, operation: str):
        """Track cache operations"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                status = "hit"
                
                try:
                    result = await func(*args, **kwargs)
                    
                    if result is None and operation == "get":
                        status = "miss"
                    
                    return result
                    
                except Exception as e:
                    status = "error"
                    raise e
                    
                finally:
                    cache_operations_counter.labels(
                        operation=operation,
                        status=status
                    ).inc()
            
            return async_wrapper
        return decorator
    
    def track_celery_task(self, task_name: str):
        """Track Celery task execution"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                start_time = time.time()
                status = "success"
                
                try:
                    result = func(*args, **kwargs)
                    return result
                    
                except Exception as e:
                    status = "error"
                    raise e
                    
                finally:
                    duration = time.time() - start_time
                    
                    celery_tasks_counter.labels(
                        task_name=task_name,
                        status=status
                    ).inc()
                    
                    celery_task_duration_histogram.labels(
                        task_name=task_name
                    ).observe(duration)
            
            return wrapper
        return decorator
    
    def update_active_users(self, tenant_id: str, count: int):
        """Update active users count for a tenant"""
        active_users_gauge.labels(tenant_id=tenant_id).set(count)
    
    def update_active_sessions(self, count: int):
        """Update active sessions count"""
        active_sessions_gauge.set(count)
    
    def update_db_connections(self, database: str, tenant_id: str, count: int):
        """Update database connection count"""
        db_connections_gauge.labels(
            database=database,
            tenant_id=tenant_id
        ).set(count)
    
    def track_federation_query(self, source_db: str, target_db: str, status: str, latency: float):
        """Track federation query metrics"""
        federation_queries_counter.labels(
            source_db=source_db,
            target_db=target_db,
            status=status
        ).inc()
        
        if status == "success":
            federation_latency_histogram.labels(
                source_db=source_db,
                target_db=target_db
            ).observe(latency)
    
    def track_auth_attempt(self, method: str, status: str):
        """Track authentication attempts"""
        auth_attempts_counter.labels(
            method=method,
            status=status
        ).inc()
    
    def track_security_event(self, event_type: str, severity: str):
        """Track security events"""
        security_events_counter.labels(
            event_type=event_type,
            severity=severity
        ).inc()
    
    def update_tenant_usage(self, tenant_id: str, plan: str, query_count: int):
        """Update tenant usage metrics"""
        tenant_usage_gauge.labels(
            tenant_id=tenant_id,
            plan=plan
        ).set(query_count)
    
    def update_tenant_storage(self, tenant_id: str, bytes_used: int):
        """Update tenant storage metrics"""
        tenant_storage_gauge.labels(tenant_id=tenant_id).set(bytes_used)
    
    def get_metrics(self) -> bytes:
        """Generate Prometheus metrics"""
        return generate_latest(app_registry)


# Global metrics collector instance
metrics_collector = MetricsCollector()