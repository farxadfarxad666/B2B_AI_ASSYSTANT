"""OpenTelemetry tracing configuration for distributed tracing."""

from contextlib import contextmanager
from typing import Optional, Dict, Any
import structlog
import os

logger = structlog.get_logger()

# Try to import OpenTelemetry, but make it optional
try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.instrumentation.redis import RedisInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
    from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor
    from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
    from opentelemetry.trace import Status, StatusCode
    TRACING_AVAILABLE = True
except ImportError:
    TRACING_AVAILABLE = False
    # Create dummy classes to prevent errors
    class DummyTracer:
        def start_as_current_span(self, name, **kwargs):
            return self
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def set_attribute(self, key, value):
            pass
        def set_status(self, status):
            pass
        def add_event(self, name, attributes=None):
            pass

# Tracer instance
tracer: Optional[Any] = None


def setup_tracing(
    service_name: str = "b2b-ai-assistant",
    service_version: str = "1.0.0",
    environment: str = "production",
    jaeger_endpoint: Optional[str] = None,
    otlp_endpoint: Optional[str] = None,
    console_export: bool = False
) -> None:
    """
    Initialize OpenTelemetry tracing with multiple exporters.
    
    Args:
        service_name: Name of the service
        service_version: Version of the service
        environment: Environment (development, staging, production)
        jaeger_endpoint: Jaeger collector endpoint
        otlp_endpoint: OTLP collector endpoint
        console_export: Whether to export spans to console
    """
    if not TRACING_AVAILABLE:
        logger.warning("OpenTelemetry not available, tracing disabled")
        return
        
    global tracer
    
    try:
        # Create resource with service information
        resource = Resource.create({
            SERVICE_NAME: service_name,
            SERVICE_VERSION: service_version,
            "environment": environment,
            "deployment": os.getenv("DEPLOYMENT_ID", "local"),
        })
        
        # Create tracer provider
        provider = TracerProvider(resource=resource)
        
        # Add console exporter if enabled
        if console_export:
            provider.add_span_processor(
                BatchSpanProcessor(ConsoleSpanExporter())
            )
            logger.info("Console span exporter enabled")
        
        # Add Jaeger exporter if endpoint provided
        if jaeger_endpoint:
            jaeger_exporter = JaegerExporter(
                agent_host_name=jaeger_endpoint.split(":")[0],
                agent_port=int(jaeger_endpoint.split(":")[1]) if ":" in jaeger_endpoint else 6831,
            )
            provider.add_span_processor(
                BatchSpanProcessor(jaeger_exporter)
            )
            logger.info(f"Jaeger exporter enabled: {jaeger_endpoint}")
        
        # Add OTLP exporter if endpoint provided
        if otlp_endpoint:
            otlp_exporter = OTLPSpanExporter(
                endpoint=otlp_endpoint,
                insecure=True,  # Use secure=False for development
            )
            provider.add_span_processor(
                BatchSpanProcessor(otlp_exporter)
            )
            logger.info(f"OTLP exporter enabled: {otlp_endpoint}")
        
        # Set tracer provider
        trace.set_tracer_provider(provider)
        
        # Get tracer
        tracer = trace.get_tracer(service_name, service_version)
        
        logger.info("Tracing initialized successfully",
                   service=service_name,
                   version=service_version,
                   environment=environment)
        
    except Exception as e:
        logger.error("Failed to initialize tracing", error=str(e))
        tracer = DummyTracer() if not TRACING_AVAILABLE else None


def instrument_app(app) -> None:
    """
    Instrument FastAPI application and dependencies for tracing.
    
    Args:
        app: FastAPI application instance
    """
    if not TRACING_AVAILABLE:
        logger.warning("OpenTelemetry not available, instrumentation skipped")
        return
        
    try:
        # Instrument FastAPI
        FastAPIInstrumentor.instrument_app(app)
        logger.info("FastAPI instrumentation enabled")
        
        # Instrument SQLAlchemy
        # Note: Engine should be passed here if available
        SQLAlchemyInstrumentor().instrument()
        logger.info("SQLAlchemy instrumentation enabled")
        
        # Instrument Redis
        RedisInstrumentor().instrument()
        logger.info("Redis instrumentation enabled")
        
        # Instrument Requests (for external HTTP calls)
        RequestsInstrumentor().instrument()
        logger.info("Requests instrumentation enabled")
        
        # Instrument AsyncPG
        AsyncPGInstrumentor().instrument()
        logger.info("AsyncPG instrumentation enabled")
        
    except Exception as e:
        logger.error("Failed to instrument application", error=str(e))


@contextmanager
def trace_span(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    kind: Optional[Any] = None
):
    """
    Context manager for creating a traced span.
    
    Args:
        name: Name of the span
        attributes: Optional attributes to add to the span
        kind: Optional span kind
    
    Yields:
        Span object
    """
    if not TRACING_AVAILABLE or tracer is None:
        # Return dummy context if tracing not available
        dummy = DummyTracer()
        yield dummy
        return
        
    span_kind = kind or trace.SpanKind.INTERNAL
    
    with tracer.start_as_current_span(
        name,
        kind=span_kind,
        attributes=attributes or {}
    ) as span:
        try:
            yield span
        except Exception as e:
            # Record exception in span
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise
        else:
            # Set success status
            span.set_status(Status(StatusCode.OK))


def add_span_attributes(attributes: Dict[str, Any]) -> None:
    """
    Add attributes to the current span.
    
    Args:
        attributes: Dictionary of attributes to add
    """
    if not TRACING_AVAILABLE:
        return
        
    current_span = trace.get_current_span()
    if current_span:
        for key, value in attributes.items():
            current_span.set_attribute(key, value)


def add_span_event(name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
    """
    Add an event to the current span.
    
    Args:
        name: Event name
        attributes: Optional event attributes
    """
    if not TRACING_AVAILABLE:
        return
        
    current_span = trace.get_current_span()
    if current_span:
        current_span.add_event(name, attributes or {})


def get_trace_context() -> Dict[str, str]:
    """
    Get the current trace context for propagation.
    
    Returns:
        Dictionary with trace context headers
    """
    if not TRACING_AVAILABLE:
        return {}
        
    # This would include trace ID, span ID, and flags
    # Implementation depends on propagation format
    return {}


# Create dummy tracer if tracing not available
if not TRACING_AVAILABLE:
    tracer = DummyTracer()