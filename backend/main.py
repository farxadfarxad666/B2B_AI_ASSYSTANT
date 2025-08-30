"""
AI Data Analyst Assistant - FastAPI Backend

DDD-based architecture with:
- Domain: Entities and Value Objects
- Infrastructure: Repositories, External Services, Database
- Services: Business Logic
- Presentation: API Controllers and Schemas
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from presentation.api import auth_router, connection_router, query_router, tenant_router
from presentation.api.admin_controller import router as admin_router
from presentation.api.dashboard_controller import dashboard_router
from presentation.routers.dashboard_router import router as real_dashboard_router
from routes.webhook_router import router as webhook_router
from routes.chat import router as chat_router
from presentation.api.universal_insights_controller import router as universal_insights_router
from config import settings
import structlog

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan with async context manager."""
    # Startup
    logger.info("AI Data Analyst Assistant starting up", version=settings.app_version)
    
    # Initialize database connection pool
    from infrastructure.database.internal_db import internal_db
    await internal_db.connect()
    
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