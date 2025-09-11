"""Custom application metrics for B2B AI Assistant."""

from prometheus_client import Counter, Gauge, Histogram
import time

# Query metrics
queries_total = Counter(
    'queries_total',
    'Total number of queries processed',
    ['status', 'connection_id']
)

queries_today = Gauge(
    'queries_today',
    'Number of queries processed today'
)

query_duration_seconds = Histogram(
    'query_duration_seconds',
    'Query execution time in seconds',
    ['connection_id', 'query_type']
)

# Database metrics
db_connections_active = Gauge(
    'db_connections',
    'Number of active database connections'
)

db_query_errors = Counter(
    'db_query_errors_total',
    'Total database query errors',
    ['connection_id', 'error_type']
)

# Cache metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits'
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses'
)

cache_hit_rate = Gauge(
    'cache_hit_rate',
    'Cache hit rate percentage'
)

# API metrics
api_errors_total = Counter(
    'api_errors_total',
    'Total API errors',
    ['endpoint', 'error_code']
)

api_response_time = Histogram(
    'api_response_time_seconds',
    'API response time in seconds',
    ['endpoint', 'method']
)

# AI/LLM metrics
ai_requests_total = Counter(
    'ai_requests_total',
    'Total AI model requests',
    ['model', 'status']
)

ai_request_duration = Histogram(
    'ai_request_duration_seconds',
    'AI request processing time',
    ['model']
)

ai_tokens_used = Counter(
    'ai_tokens_used_total',
    'Total AI tokens consumed',
    ['model']
)

# Initialize some default values
queries_today.set(0)
db_connections_active.set(0)
cache_hit_rate.set(0)

def update_cache_hit_rate():
    """Update cache hit rate based on hits and misses."""
    # For now, we'll track this separately
    pass

def track_query(connection_id: str, query_type: str = "select", success: bool = True):
    """Track a database query."""
    status = "success" if success else "error"
    queries_total.labels(status=status, connection_id=connection_id).inc()
    queries_today.inc()
    
def track_api_call(endpoint: str, method: str, duration: float, error_code: str = None):
    """Track an API call."""
    api_response_time.labels(endpoint=endpoint, method=method).observe(duration)
    if error_code:
        api_errors_total.labels(endpoint=endpoint, error_code=error_code).inc()

def track_cache_access(hit: bool):
    """Track cache access."""
    if hit:
        cache_hits_total.inc()
    else:
        cache_misses_total.inc()
    update_cache_hit_rate()

def track_ai_request(model: str, duration: float, tokens: int, success: bool = True):
    """Track AI model request."""
    status = "success" if success else "error"
    ai_requests_total.labels(model=model, status=status).inc()
    ai_request_duration.labels(model=model).observe(duration)
    ai_tokens_used.labels(model=model).inc(tokens)