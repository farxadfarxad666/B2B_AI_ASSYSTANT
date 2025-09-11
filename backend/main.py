"""
AI Data Analyst Assistant - FastAPI Backend

DDD-based architecture with:
- Domain: Entities and Value Objects
- Infrastructure: Repositories, External Services, Database
- Services: Business Logic
- Presentation: API Controllers and Schemas
"""

# MUST BE FIRST - Configure logging before any other imports
import logging_config

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from presentation.api import auth_router, connection_router, query_router, tenant_router
from presentation.api.admin_controller import router as admin_router
from presentation.api.dashboard_controller import dashboard_router
from presentation.routers.dashboard_router import router as real_dashboard_router
from routes.webhook_router import router as webhook_router
from routes.chat import router as chat_router
from presentation.api.universal_insights_controller import router as universal_insights_router
from routers.ai_learning_router import router as ai_learning_router
from presentation.api.learning_controller import learning_router
from presentation.api.activity_routes import router as activity_router
from presentation.api.learning_backup_controller import router as learning_backup_router
from presentation.api.health_controller import router as health_router
# from presentation.api.enhanced_query_controller import router as enhanced_query_router  # Deprecated - features merged into v1
from presentation.api.alerts_controller import router as alerts_router
from presentation.api.settings_controller import router as settings_router
from infrastructure.database.internal_db import get_internal_db
from monitoring.metrics import PrometheusMiddleware, metrics_endpoint
from monitoring.tracing import setup_tracing, instrument_app
from config import settings
import structlog
import time

logger = structlog.get_logger()

# Global variable for startup time (used in health checks)
app_startup_time = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan with async context manager."""
    # Startup
    logger.info("AI Data Analyst Assistant starting up", version=settings.app_version)
    
    # Store startup time for health checks (use global variable instead of settings)
    global app_startup_time
    app_startup_time = time.time()
    
    # Initialize database connection pool
    from infrastructure.database.internal_db import internal_db
    await internal_db.connect()
    # Setup distributed tracing
    setup_tracing(
        service_name="b2b-ai-assistant",
        service_version=settings.app_version,
        environment=getattr(settings, 'environment', 'production'),
        jaeger_endpoint=getattr(settings, 'jaeger_endpoint', None),
        otlp_endpoint=getattr(settings, 'otlp_endpoint', None)
    )
    
    yield
    
    # Shutdown
    from infrastructure.database.customer_db import customer_db_manager
    from infrastructure.database.internal_db import internal_db
    
    await customer_db_manager.close_all()
    await internal_db.disconnect()
    logger.info("AI Data Analyst Assistant shutting down")

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Backend API for AI-powered data analysis and insights",
    version=settings.app_version,
    debug=settings.debug,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add Prometheus metrics middleware
app.add_middleware(PrometheusMiddleware)

# Instrument app with OpenTelemetry
instrument_app(app)

# Include routers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(connection_router, prefix="/api/v1")
app.include_router(query_router, prefix="/api/v1")
app.include_router(tenant_router, prefix="/api/v1/tenants")
app.include_router(admin_router)
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(real_dashboard_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(webhook_router, prefix="/api/v1")
app.include_router(universal_insights_router, prefix="/api/v1")
app.include_router(ai_learning_router)
app.include_router(learning_router, prefix="/api/v1")
app.include_router(activity_router, prefix="/api/v1")
app.include_router(learning_backup_router)
app.include_router(health_router, prefix="/api/v1")
# app.include_router(enhanced_query_router)  # Deprecated - Enhanced features now in v1 query API
app.include_router(alerts_router)  # Prometheus AlertManager webhook endpoint
app.include_router(settings_router, prefix="/api/v1")  # Settings management API

# Prometheus metrics endpoint
@app.get("/metrics")
async def get_metrics():
    """Expose Prometheus metrics."""
    return await metrics_endpoint()

@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "message": f"{settings.app_name} API", 
        "version": settings.app_version,
        "status": "ready"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": settings.app_version}

@app.get("/api/v1/system/health")
async def system_health(db = Depends(get_internal_db)):
    """Detailed system health endpoint with service status"""
    from services.health_service import HealthService
    from infrastructure.database.internal_db import get_internal_db
    
    health_service = HealthService()
    try:
        health_data = await health_service.get_system_health(db)
        return health_data
    finally:
        await health_service.cleanup()