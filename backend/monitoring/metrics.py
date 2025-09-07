"""Prometheus metrics configuration for FastAPI application."""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
import time
import structlog

# Try to import prometheus and psutil, but make them optional
try:
    from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
    from prometheus_client import REGISTRY
    import psutil
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False
    # Create dummy classes to prevent errors
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def inc(self, *args): pass
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def observe(self, *args): pass
        def time(self): return self
        def __enter__(self): return self
        def __exit__(self, *args): pass
    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def set(self, *args): pass
        def inc(self): pass
        def dec(self): pass

logger = structlog.get_logger()

# HTTP metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

http_requests_in_progress = Gauge(
    'http_requests_in_progress',
    'Number of HTTP requests in progress'
)

# Business metrics
database_queries_total = Counter(
    'database_queries_total',
    'Total database queries executed',
    ['operation', 'table', 'status']
)

database_query_duration_seconds = Histogram(
    'database_query_duration_seconds',
    'Database query duration in seconds',
    ['operation', 'table']
)

ai_requests_total = Counter(
    'ai_requests_total',
    'Total AI service requests',
    ['service', 'model', 'status']
)

ai_request_duration_seconds = Histogram(
    'ai_request_duration_seconds',
    'AI request duration in seconds',
    ['service', 'model']
)

active_connections = Gauge(
    'active_database_connections',
    'Number of active database connections',
    ['database']
)

authentication_attempts = Counter(
    'authentication_attempts_total',
    'Total authentication attempts',
    ['type', 'status']
)

# System metrics
system_cpu_usage = Gauge('system_cpu_usage_percent', 'System CPU usage percentage')
system_memory_usage = Gauge('system_memory_usage_percent', 'System memory usage percentage')
system_disk_usage = Gauge('system_disk_usage_percent', 'System disk usage percentage')

# Error metrics
application_errors_total = Counter(
    'application_errors_total',
    'Total application errors',
    ['error_type', 'endpoint']
)

# Cache metrics
cache_hits = Counter('cache_hits_total', 'Total cache hits', ['cache_type'])
cache_misses = Counter('cache_misses_total', 'Total cache misses', ['cache_type'])


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Middleware to collect HTTP metrics for Prometheus."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        http_requests_in_progress.inc()
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # Record metrics
            http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status=response.status_code
            ).inc()
            
            http_request_duration_seconds.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration)
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            
            # Record error metrics
            http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status=500
            ).inc()
            
            application_errors_total.labels(
                error_type=type(e).__name__,
                endpoint=request.url.path
            ).inc()
            
            logger.error("Request failed", 
                        method=request.method,
                        path=request.url.path,
                        error=str(e))
            raise
            
        finally:
            http_requests_in_progress.dec()


def update_system_metrics():
    """Update system resource metrics."""
    if not METRICS_AVAILABLE:
        return
    
    try:
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        system_cpu_usage.set(cpu_percent)
        
        # Memory usage
        memory = psutil.virtual_memory()
        system_memory_usage.set(memory.percent)
        
        # Disk usage
        disk = psutil.disk_usage('/')
        system_disk_usage.set(disk.percent)
        
    except Exception as e:
        logger.error("Failed to update system metrics", error=str(e))


async def metrics_endpoint() -> Response:
    """Endpoint to expose Prometheus metrics."""
    if not METRICS_AVAILABLE:
        return Response(
            content="Metrics not available. Install prometheus-client and psutil.",
            status_code=503
        )
    
    update_system_metrics()
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


class DatabaseMetrics:
    """Helper class to track database metrics."""
    
    @staticmethod
    def record_query(operation: str, table: str, duration: float, success: bool = True):
        """Record database query metrics."""
        status = "success" if success else "error"
        database_queries_total.labels(
            operation=operation,
            table=table,
            status=status
        ).inc()
        
        if success:
            database_query_duration_seconds.labels(
                operation=operation,
                table=table
            ).observe(duration)
    
    @staticmethod
    def update_connection_count(database: str, count: int):
        """Update active connection count for a database."""
        active_connections.labels(database=database).set(count)


class AIMetrics:
    """Helper class to track AI service metrics."""
    
    @staticmethod
    def record_request(service: str, model: str, duration: float, success: bool = True):
        """Record AI service request metrics."""
        status = "success" if success else "error"
        ai_requests_total.labels(
            service=service,
            model=model,
            status=status
        ).inc()
        
        if success:
            ai_request_duration_seconds.labels(
                service=service,
                model=model
            ).observe(duration)


class CacheMetrics:
    """Helper class to track cache metrics."""
    
    @staticmethod
    def record_hit(cache_type: str):
        """Record cache hit."""
        cache_hits.labels(cache_type=cache_type).inc()
    
    @staticmethod
    def record_miss(cache_type: str):
        """Record cache miss."""
        cache_misses.labels(cache_type=cache_type).inc()


class AuthMetrics:
    """Helper class to track authentication metrics."""
    
    @staticmethod
    def record_attempt(auth_type: str, success: bool):
        """Record authentication attempt."""
        status = "success" if success else "failure"
        authentication_attempts.labels(
            type=auth_type,
            status=status
        ).inc()