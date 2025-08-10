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
from presentation.api import auth_router, connection_router, query_router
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

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Backend API for AI-powered data analysis and insights",
    version=settings.app_version,
    debug=settings.debug
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(connection_router, prefix="/api/v1")
app.include_router(query_router, prefix="/api/v1")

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

@app.on_event("startup")
async def startup_event():
    """Application startup event."""
    logger.info("AI Data Analyst Assistant starting up", version=settings.app_version)

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event."""
    from infrastructure.database.customer_db import customer_db_manager
    await customer_db_manager.close_all()
    logger.info("AI Data Analyst Assistant shutting down")