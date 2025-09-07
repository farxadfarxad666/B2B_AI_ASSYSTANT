"""
Enterprise Monitoring & Observability System
Comprehensive monitoring for query performance, AI metrics, and system health
"""

import time
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import hashlib
from collections import defaultdict, deque
import traceback
import psutil
import structlog

# Prometheus metrics
try:
    from prometheus_client import (
        Counter, Histogram, Gauge, Summary, Info,
        generate_latest, CONTENT_TYPE_LATEST, CollectorRegistry
    )
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False
    # Dummy implementations if prometheus not available
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def inc(self, amount=1): pass
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def observe(self, amount): pass
        def time(self): return DummyTimer()
    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def set(self, value): pass
        def inc(self): pass
        def dec(self): pass
    class Summary:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def observe(self, amount): pass
    class Info:
        def __init__(self, *args, **kwargs): pass
        def info(self, value): pass
    class DummyTimer:
        def __enter__(self): return self
        def __exit__(self, *args): pass

logger = structlog.get_logger()


class MetricType(Enum):
    """Types of metrics to track"""
    QUERY_PERFORMANCE = "query_performance"
    AI_PERFORMANCE = "ai_performance"
    SYSTEM_HEALTH = "system_health"
    BUSINESS_METRIC = "business_metric"
    SECURITY_EVENT = "security_event"
    USER_ACTIVITY = "user_activity"


@dataclass
class QueryPerformanceMetric:
    """Query performance tracking"""
    query_id: str
    query_text: str
    database_type: str
    execution_time_ms: float
    rows_returned: int
    rows_scanned: int
    cache_hit: bool
    optimization_used: List[str]
    query_plan: Optional[Dict] = None
    resource_usage: Dict[str, float] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def calculate_efficiency(self) -> float:
        """Calculate query efficiency score (0-100)"""
        if self.rows_scanned == 0:
            return 100.0
        
        # Efficiency based on selectivity and time
        selectivity = (self.rows_returned / self.rows_scanned) * 100
        time_penalty = min(self.execution_time_ms / 1000, 10)  # Cap at 10 seconds
        
        efficiency = selectivity * (1 - time_penalty/10)
        return max(0, min(100, efficiency))


@dataclass
class AIPerformanceMetric:
    """AI/LLM performance tracking"""
    request_id: str
    service_name: str
    model_name: str
    operation_type: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    response_time_ms: float
    cost_usd: float
    accuracy_score: Optional[float] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def calculate_cost_efficiency(self) -> float:
        """Calculate cost efficiency (tokens per dollar)"""
        if self.cost_usd == 0:
            return float('inf')
        return self.total_tokens / self.cost_usd


@dataclass
class SystemHealthMetric:
    """System health monitoring"""
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io_mbps: float
    db_connections_active: int
    db_connections_idle: int
    db_connections_total: int
    api_latency_p50_ms: float
    api_latency_p95_ms: float
    api_latency_p99_ms: float
    error_rate_percent: float
    active_users: int
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def get_health_score(self) -> float:
        """Calculate overall health score (0-100)"""
        scores = []
        
        # CPU score (lower is better)
        scores.append(100 - min(self.cpu_percent, 100))
        
        # Memory score (lower is better)
        scores.append(100 - min(self.memory_percent, 100))
        
        # Disk score (lower is better)
        scores.append(100 - min(self.disk_percent, 100))
        
        # Connection pool score
        if self.db_connections_total > 0:
            conn_usage = (self.db_connections_active / self.db_connections_total) * 100
            scores.append(100 - min(conn_usage, 100))
        
        # Latency score (lower is better, threshold at 1000ms)
        latency_score = max(0, 100 - (self.api_latency_p95_ms / 10))
        scores.append(latency_score)
        
        # Error rate score (lower is better)
        scores.append(100 - min(self.error_rate_percent * 10, 100))
        
        return sum(scores) / len(scores) if scores else 0


class EnterpriseMonitoring:
    """
    Comprehensive enterprise monitoring system
    Tracks query performance, AI metrics, and system health
    """
    
    def __init__(self, registry=None):
        self.registry = registry or CollectorRegistry()
        self._initialize_metrics()
        self._initialize_storage()
        
    def _initialize_metrics(self):
        """Initialize Prometheus metrics"""
        
        # Query Performance Metrics
        self.query_execution_time = Histogram(
            'query_execution_time_seconds',
            'Query execution time in seconds',
            ['database_type', 'operation', 'status'],
            buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
            registry=self.registry
        )
        
        self.query_rows_scanned = Summary(
            'query_rows_scanned',
            'Number of rows scanned by queries',
            ['database_type', 'table'],
            registry=self.registry
        )
        
        self.query_efficiency = Gauge(
            'query_efficiency_score',
            'Query efficiency score (0-100)',
            ['database_type'],
            registry=self.registry
        )
        
        self.slow_queries_total = Counter(
            'slow_queries_total',
            'Total number of slow queries',
            ['database_type', 'threshold_ms'],
            registry=self.registry
        )
        
        # AI Performance Metrics
        self.llm_tokens_used = Counter(
            'llm_tokens_used_total',
            'Total LLM tokens used',
            ['model', 'type'],  # type: prompt/completion
            registry=self.registry
        )
        
        self.llm_cost_usd = Counter(
            'llm_cost_usd_total',
            'Total LLM cost in USD',
            ['model', 'service'],
            registry=self.registry
        )
        
        self.llm_response_time = Histogram(
            'llm_response_time_seconds',
            'LLM response time in seconds',
            ['model', 'operation'],
            buckets=(0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60),
            registry=self.registry
        )
        
        self.llm_accuracy = Gauge(
            'llm_accuracy_score',
            'LLM accuracy score (0-1)',
            ['model', 'task'],
            registry=self.registry
        )
        
        self.ai_requests_per_minute = Gauge(
            'ai_requests_per_minute',
            'AI requests per minute',
            ['service'],
            registry=self.registry
        )
        
        # System Health Metrics
        self.system_health_score = Gauge(
            'system_health_score',
            'Overall system health score (0-100)',
            registry=self.registry
        )
        
        self.db_connection_pool_size = Gauge(
            'db_connection_pool_size',
            'Database connection pool size',
            ['database', 'state'],  # state: active/idle/total
            registry=self.registry
        )
        
        self.api_response_time_percentile = Gauge(
            'api_response_time_percentile_ms',
            'API response time percentiles in milliseconds',
            ['percentile'],  # p50, p95, p99
            registry=self.registry
        )
        
        self.memory_usage_bytes = Gauge(
            'memory_usage_bytes',
            'Memory usage in bytes',
            ['type'],  # rss, vms, shared
            registry=self.registry
        )
        
        self.active_users_count = Gauge(
            'active_users_count',
            'Number of active users',
            ['time_window'],  # 1m, 5m, 15m
            registry=self.registry
        )
        
        # Business Metrics
        self.queries_per_tenant = Counter(
            'queries_per_tenant_total',
            'Total queries per tenant',
            ['tenant_id', 'query_type'],
            registry=self.registry
        )
        
        self.feature_usage = Counter(
            'feature_usage_total',
            'Feature usage statistics',
            ['feature', 'tenant_id'],
            registry=self.registry
        )
        
        # Error Tracking
        self.error_rate = Gauge(
            'error_rate_percent',
            'Error rate percentage',
            ['error_type', 'severity'],
            registry=self.registry
        )
        
    def _initialize_storage(self):
        """Initialize in-memory storage for metrics"""
        self.query_history = deque(maxlen=10000)  # Last 10k queries
        self.ai_history = deque(maxlen=10000)     # Last 10k AI requests
        self.health_history = deque(maxlen=1440)  # Last 24 hours (1 per min)
        self.slow_query_log = deque(maxlen=1000)  # Last 1k slow queries
        self.error_log = deque(maxlen=1000)       # Last 1k errors
        
        # Aggregated metrics
        self.hourly_stats = defaultdict(lambda: {
            'queries': 0,
            'ai_requests': 0,
            'total_tokens': 0,
            'total_cost': 0,
            'errors': 0
        })
        
        # Real-time counters
        self.realtime_counters = {
            'queries_1m': deque(maxlen=60),
            'queries_5m': deque(maxlen=300),
            'ai_requests_1m': deque(maxlen=60),
            'errors_1m': deque(maxlen=60)
        }
    
    async def record_query_performance(
        self,
        query_id: str,
        query_text: str,
        database_type: str,
        execution_time_ms: float,
        rows_returned: int = 0,
        rows_scanned: int = 0,
        cache_hit: bool = False,
        optimization_used: List[str] = None,
        query_plan: Dict = None,
        success: bool = True
    ) -> QueryPerformanceMetric:
        """Record query performance metrics"""
        
        metric = QueryPerformanceMetric(
            query_id=query_id,
            query_text=query_text[:500],  # Truncate for storage
            database_type=database_type,
            execution_time_ms=execution_time_ms,
            rows_returned=rows_returned,
            rows_scanned=rows_scanned,
            cache_hit=cache_hit,
            optimization_used=optimization_used or [],
            query_plan=query_plan,
            resource_usage={
                'cpu_ms': execution_time_ms * 0.7,  # Estimate
                'memory_mb': rows_scanned * 0.001   # Estimate
            }
        )
        
        # Update Prometheus metrics
        status = 'success' if success else 'error'
        self.query_execution_time.labels(
            database_type=database_type,
            operation='select',  # Could be determined from query
            status=status
        ).observe(execution_time_ms / 1000)
        
        if rows_scanned > 0:
            self.query_rows_scanned.labels(
                database_type=database_type,
                table='unknown'  # Could be extracted from query
            ).observe(rows_scanned)
        
        efficiency = metric.calculate_efficiency()
        self.query_efficiency.labels(database_type=database_type).set(efficiency)
        
        # Check for slow query
        if execution_time_ms > 1000:  # 1 second threshold
            self.slow_queries_total.labels(
                database_type=database_type,
                threshold_ms='1000'
            ).inc()
            self.slow_query_log.append(metric)
            logger.warning(
                "Slow query detected",
                query_id=query_id,
                execution_time_ms=execution_time_ms,
                efficiency=efficiency
            )
        
        # Store in history
        self.query_history.append(metric)
        
        # Update hourly stats
        hour_key = datetime.utcnow().strftime('%Y-%m-%d-%H')
        self.hourly_stats[hour_key]['queries'] += 1
        
        # Update real-time counters
        self.realtime_counters['queries_1m'].append(time.time())
        self.realtime_counters['queries_5m'].append(time.time())
        
        return metric
    
    async def record_ai_performance(
        self,
        request_id: str,
        service_name: str,
        model_name: str,
        operation_type: str,
        prompt_tokens: int,
        completion_tokens: int,
        response_time_ms: float,
        cost_usd: float = 0,
        accuracy_score: float = None,
        error: str = None
    ) -> AIPerformanceMetric:
        """Record AI/LLM performance metrics"""
        
        total_tokens = prompt_tokens + completion_tokens
        
        metric = AIPerformanceMetric(
            request_id=request_id,
            service_name=service_name,
            model_name=model_name,
            operation_type=operation_type,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            response_time_ms=response_time_ms,
            cost_usd=cost_usd,
            accuracy_score=accuracy_score,
            error=error
        )
        
        # Update Prometheus metrics
        self.llm_tokens_used.labels(model=model_name, type='prompt').inc(prompt_tokens)
        self.llm_tokens_used.labels(model=model_name, type='completion').inc(completion_tokens)
        
        if cost_usd > 0:
            self.llm_cost_usd.labels(model=model_name, service=service_name).inc(cost_usd)
        
        self.llm_response_time.labels(
            model=model_name,
            operation=operation_type
        ).observe(response_time_ms / 1000)
        
        if accuracy_score is not None:
            self.llm_accuracy.labels(
                model=model_name,
                task=operation_type
            ).set(accuracy_score)
        
        # Store in history
        self.ai_history.append(metric)
        
        # Update hourly stats
        hour_key = datetime.utcnow().strftime('%Y-%m-%d-%H')
        self.hourly_stats[hour_key]['ai_requests'] += 1
        self.hourly_stats[hour_key]['total_tokens'] += total_tokens
        self.hourly_stats[hour_key]['total_cost'] += cost_usd
        
        # Update real-time counters
        self.realtime_counters['ai_requests_1m'].append(time.time())
        
        # Calculate and update requests per minute
        current_time = time.time()
        recent_requests = [t for t in self.realtime_counters['ai_requests_1m'] 
                          if current_time - t < 60]
        self.ai_requests_per_minute.labels(service=service_name).set(len(recent_requests))
        
        return metric
    
    async def record_system_health(
        self,
        db_connections: Dict[str, Dict[str, int]] = None,
        api_latencies: Dict[str, float] = None,
        active_users: int = 0
    ) -> SystemHealthMetric:
        """Record system health metrics"""
        
        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        network = psutil.net_io_counters()
        
        # Calculate network IO in Mbps
        network_mbps = (network.bytes_sent + network.bytes_recv) / (1024 * 1024)
        
        # Database connections
        db_active = sum(conn.get('active', 0) for conn in (db_connections or {}).values())
        db_idle = sum(conn.get('idle', 0) for conn in (db_connections or {}).values())
        db_total = db_active + db_idle
        
        # API latencies
        api_latencies = api_latencies or {}
        p50 = api_latencies.get('p50', 0)
        p95 = api_latencies.get('p95', 0)
        p99 = api_latencies.get('p99', 0)
        
        # Error rate
        current_time = time.time()
        recent_errors = len([t for t in self.realtime_counters.get('errors_1m', [])
                           if current_time - t < 60])
        recent_requests = len([t for t in self.realtime_counters.get('queries_1m', [])
                             if current_time - t < 60])
        error_rate = (recent_errors / max(recent_requests, 1)) * 100
        
        metric = SystemHealthMetric(
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            disk_percent=disk.percent,
            network_io_mbps=network_mbps,
            db_connections_active=db_active,
            db_connections_idle=db_idle,
            db_connections_total=db_total,
            api_latency_p50_ms=p50,
            api_latency_p95_ms=p95,
            api_latency_p99_ms=p99,
            error_rate_percent=error_rate,
            active_users=active_users
        )
        
        # Update Prometheus metrics
        health_score = metric.get_health_score()
        self.system_health_score.set(health_score)
        
        # Database connections
        for db_name, conn_info in (db_connections or {}).items():
            self.db_connection_pool_size.labels(
                database=db_name, state='active'
            ).set(conn_info.get('active', 0))
            self.db_connection_pool_size.labels(
                database=db_name, state='idle'
            ).set(conn_info.get('idle', 0))
            self.db_connection_pool_size.labels(
                database=db_name, state='total'
            ).set(conn_info.get('active', 0) + conn_info.get('idle', 0))
        
        # API latencies
        self.api_response_time_percentile.labels(percentile='p50').set(p50)
        self.api_response_time_percentile.labels(percentile='p95').set(p95)
        self.api_response_time_percentile.labels(percentile='p99').set(p99)
        
        # Memory usage
        process = psutil.Process()
        memory_info = process.memory_info()
        self.memory_usage_bytes.labels(type='rss').set(memory_info.rss)
        self.memory_usage_bytes.labels(type='vms').set(memory_info.vms)
        
        # Active users
        self.active_users_count.labels(time_window='current').set(active_users)
        
        # Error rate
        self.error_rate.labels(
            error_type='all',
            severity='all'
        ).set(error_rate)
        
        # Store in history
        self.health_history.append(metric)
        
        return metric
    
    def record_error(
        self,
        error_type: str,
        error_message: str,
        severity: str = 'error',
        context: Dict = None
    ):
        """Record error event"""
        
        error_event = {
            'timestamp': datetime.utcnow().isoformat(),
            'error_type': error_type,
            'error_message': error_message,
            'severity': severity,
            'context': context or {},
            'traceback': traceback.format_exc() if severity == 'critical' else None
        }
        
        # Store in error log
        self.error_log.append(error_event)
        
        # Update counters
        self.realtime_counters['errors_1m'].append(time.time())
        
        # Update hourly stats
        hour_key = datetime.utcnow().strftime('%Y-%m-%d-%H')
        self.hourly_stats[hour_key]['errors'] += 1
        
        # Log
        logger.error(
            "Error recorded",
            error_type=error_type,
            severity=severity,
            message=error_message
        )
    
    def record_business_metric(
        self,
        tenant_id: str,
        metric_name: str,
        metric_value: float,
        metadata: Dict = None
    ):
        """Record custom business metrics"""
        
        # Feature usage
        if metric_name.startswith('feature_'):
            feature = metric_name.replace('feature_', '')
            self.feature_usage.labels(
                feature=feature,
                tenant_id=tenant_id
            ).inc(metric_value)
        
        # Query counts per tenant
        elif metric_name.startswith('query_'):
            query_type = metric_name.replace('query_', '')
            self.queries_per_tenant.labels(
                tenant_id=tenant_id,
                query_type=query_type
            ).inc(metric_value)
    
    def get_query_analytics(
        self,
        time_window_minutes: int = 60
    ) -> Dict[str, Any]:
        """Get query performance analytics"""
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=time_window_minutes)
        recent_queries = [q for q in self.query_history 
                         if q.timestamp > cutoff_time]
        
        if not recent_queries:
            return {
                'total_queries': 0,
                'avg_execution_time_ms': 0,
                'avg_efficiency': 0,
                'cache_hit_rate': 0,
                'slow_query_count': 0
            }
        
        total_queries = len(recent_queries)
        avg_execution_time = sum(q.execution_time_ms for q in recent_queries) / total_queries
        avg_efficiency = sum(q.calculate_efficiency() for q in recent_queries) / total_queries
        cache_hits = sum(1 for q in recent_queries if q.cache_hit)
        cache_hit_rate = (cache_hits / total_queries) * 100
        slow_queries = sum(1 for q in recent_queries if q.execution_time_ms > 1000)
        
        # Top slow queries
        slow_query_list = sorted(
            [q for q in recent_queries if q.execution_time_ms > 1000],
            key=lambda x: x.execution_time_ms,
            reverse=True
        )[:5]
        
        return {
            'total_queries': total_queries,
            'avg_execution_time_ms': round(avg_execution_time, 2),
            'avg_efficiency': round(avg_efficiency, 2),
            'cache_hit_rate': round(cache_hit_rate, 2),
            'slow_query_count': slow_queries,
            'top_slow_queries': [
                {
                    'query_id': q.query_id,
                    'execution_time_ms': q.execution_time_ms,
                    'efficiency': q.calculate_efficiency(),
                    'query_text': q.query_text[:100]
                }
                for q in slow_query_list
            ]
        }
    
    def get_ai_analytics(
        self,
        time_window_minutes: int = 60
    ) -> Dict[str, Any]:
        """Get AI/LLM performance analytics"""
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=time_window_minutes)
        recent_requests = [r for r in self.ai_history 
                          if r.timestamp > cutoff_time]
        
        if not recent_requests:
            return {
                'total_requests': 0,
                'total_tokens': 0,
                'total_cost_usd': 0,
                'avg_response_time_ms': 0,
                'tokens_per_dollar': 0
            }
        
        total_requests = len(recent_requests)
        total_tokens = sum(r.total_tokens for r in recent_requests)
        total_cost = sum(r.cost_usd for r in recent_requests)
        avg_response_time = sum(r.response_time_ms for r in recent_requests) / total_requests
        
        # Model breakdown
        model_stats = defaultdict(lambda: {
            'requests': 0,
            'tokens': 0,
            'cost': 0,
            'avg_response_time': 0
        })
        
        for req in recent_requests:
            model_stats[req.model_name]['requests'] += 1
            model_stats[req.model_name]['tokens'] += req.total_tokens
            model_stats[req.model_name]['cost'] += req.cost_usd
            model_stats[req.model_name]['avg_response_time'] += req.response_time_ms
        
        # Calculate averages
        for model in model_stats:
            count = model_stats[model]['requests']
            if count > 0:
                model_stats[model]['avg_response_time'] /= count
        
        return {
            'total_requests': total_requests,
            'total_tokens': total_tokens,
            'total_cost_usd': round(total_cost, 4),
            'avg_response_time_ms': round(avg_response_time, 2),
            'tokens_per_dollar': round(total_tokens / max(total_cost, 0.0001), 2),
            'model_breakdown': dict(model_stats)
        }
    
    def get_system_health_summary(self) -> Dict[str, Any]:
        """Get current system health summary"""
        
        if not self.health_history:
            return {
                'health_score': 0,
                'status': 'unknown',
                'alerts': []
            }
        
        latest = self.health_history[-1]
        health_score = latest.get_health_score()
        
        # Determine status
        if health_score >= 80:
            status = 'healthy'
        elif health_score >= 60:
            status = 'degraded'
        else:
            status = 'critical'
        
        # Generate alerts
        alerts = []
        if latest.cpu_percent > 80:
            alerts.append({
                'type': 'cpu',
                'severity': 'warning',
                'message': f'High CPU usage: {latest.cpu_percent:.1f}%'
            })
        
        if latest.memory_percent > 85:
            alerts.append({
                'type': 'memory',
                'severity': 'warning',
                'message': f'High memory usage: {latest.memory_percent:.1f}%'
            })
        
        if latest.error_rate_percent > 5:
            alerts.append({
                'type': 'errors',
                'severity': 'critical',
                'message': f'High error rate: {latest.error_rate_percent:.1f}%'
            })
        
        if latest.api_latency_p95_ms > 1000:
            alerts.append({
                'type': 'latency',
                'severity': 'warning',
                'message': f'High API latency: {latest.api_latency_p95_ms:.0f}ms (p95)'
            })
        
        return {
            'health_score': round(health_score, 2),
            'status': status,
            'alerts': alerts,
            'metrics': {
                'cpu_percent': latest.cpu_percent,
                'memory_percent': latest.memory_percent,
                'disk_percent': latest.disk_percent,
                'active_connections': latest.db_connections_active,
                'error_rate': latest.error_rate_percent,
                'api_latency_p95': latest.api_latency_p95_ms
            }
        }
    
    def export_metrics(self) -> bytes:
        """Export metrics in Prometheus format"""
        if METRICS_AVAILABLE:
            return generate_latest(self.registry)
        return b"# Metrics not available"
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data"""
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'query_analytics': self.get_query_analytics(60),
            'ai_analytics': self.get_ai_analytics(60),
            'system_health': self.get_system_health_summary(),
            'hourly_trends': dict(list(self.hourly_stats.items())[-24:]),
            'recent_errors': [
                {
                    'timestamp': e['timestamp'],
                    'type': e['error_type'],
                    'severity': e['severity'],
                    'message': e['error_message'][:200]
                }
                for e in list(self.error_log)[-10:]
            ]
        }


# Global monitoring instance
enterprise_monitor = EnterpriseMonitoring()