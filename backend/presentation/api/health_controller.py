"""Health check endpoints for monitoring and orchestration."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Dict, Any, List
import asyncio
import time

# Make psutil optional
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
from datetime import datetime, timezone
from infrastructure.database.internal_db import get_internal_db
from infrastructure.database.customer_db import customer_db_manager
import structlog
import redis.asyncio as redis
from config import settings

logger = structlog.get_logger()

# Module-level variable to store startup time
_startup_time = time.time()

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/")
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "b2b-ai-assistant",
        "version": settings.app_version
    }


@router.get("/live")
async def liveness_probe() -> Dict[str, Any]:
    """
    Kubernetes liveness probe.
    Returns 200 if the service is alive.
    """
    return {
        "status": "alive",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/ready")
async def readiness_probe(db: AsyncSession = Depends(get_internal_db)) -> Dict[str, Any]:
    """
    Kubernetes readiness probe.
    Checks if the service is ready to handle requests.
    """
    checks = []
    is_ready = True
    
    # Check database connection
    try:
        result = await db.execute(text("SELECT 1"))
        checks.append({
            "name": "database",
            "status": "healthy",
            "message": "Database connection successful"
        })
    except Exception as e:
        is_ready = False
        checks.append({
            "name": "database",
            "status": "unhealthy",
            "message": f"Database connection failed: {str(e)}"
        })
    
    # Check Redis if configured
    if hasattr(settings, 'redis_url') and settings.redis_url:
        try:
            redis_client = redis.from_url(settings.redis_url)
            await redis_client.ping()
            await redis_client.close()
            checks.append({
                "name": "redis",
                "status": "healthy",
                "message": "Redis connection successful"
            })
        except Exception as e:
            is_ready = False
            checks.append({
                "name": "redis",
                "status": "unhealthy",
                "message": f"Redis connection failed: {str(e)}"
            })
    
    if not is_ready:
        raise HTTPException(status_code=503, detail={
            "status": "not_ready",
            "checks": checks
        })
    
    return {
        "status": "ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks
    }


@router.get("/startup")
async def startup_probe() -> Dict[str, Any]:
    """
    Kubernetes startup probe.
    Used during application startup.
    """
    return {
        "status": "started",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": time.time() - _startup_time
    }


@router.get("/detailed")
async def detailed_health(db: AsyncSession = Depends(get_internal_db)) -> Dict[str, Any]:
    """
    Detailed health check with comprehensive system information.
    """
    health_data = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": {
            "name": "b2b-ai-assistant",
            "version": settings.app_version,
            "environment": settings.environment if hasattr(settings, 'environment') else "production"
        },
        "checks": [],
        "metrics": {}
    }
    
    # Database health
    try:
        start = time.time()
        result = await db.execute(text("SELECT COUNT(*) FROM users"))
        latency = (time.time() - start) * 1000
        user_count = result.scalar()
        
        health_data["checks"].append({
            "component": "database",
            "status": "healthy",
            "latency_ms": round(latency, 2),
            "details": {
                "user_count": user_count,
                "connection_pool_size": getattr(db.bind.pool, 'size', 'N/A') if hasattr(db, 'bind') else 'N/A'
            }
        })
    except Exception as e:
        health_data["status"] = "degraded"
        health_data["checks"].append({
            "component": "database",
            "status": "unhealthy",
            "error": str(e)
        })
    
    # Customer database connections
    try:
        active_connections = len(customer_db_manager.connections)
        health_data["checks"].append({
            "component": "customer_databases",
            "status": "healthy",
            "details": {
                "active_connections": active_connections,
                "max_connections": getattr(customer_db_manager, 'max_connections', 100)
            }
        })
    except Exception as e:
        health_data["checks"].append({
            "component": "customer_databases",
            "status": "warning",
            "error": str(e)
        })
    
    # Redis health
    if hasattr(settings, 'redis_url') and settings.redis_url:
        try:
            redis_client = redis.from_url(settings.redis_url)
            start = time.time()
            await redis_client.ping()
            latency = (time.time() - start) * 1000
            
            info = await redis_client.info()
            await redis_client.close()
            
            health_data["checks"].append({
                "component": "redis",
                "status": "healthy",
                "latency_ms": round(latency, 2),
                "details": {
                    "connected_clients": info.get('connected_clients', 0),
                    "used_memory_human": info.get('used_memory_human', 'N/A'),
                    "uptime_days": info.get('uptime_in_days', 0)
                }
            })
        except Exception as e:
            health_data["status"] = "degraded"
            health_data["checks"].append({
                "component": "redis",
                "status": "unhealthy",
                "error": str(e)
            })
    
    # System resources
    if PSUTIL_AVAILABLE:
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            health_data["metrics"]["system"] = {
                "cpu": {
                    "usage_percent": cpu_percent,
                    "cores": psutil.cpu_count()
                },
                "memory": {
                    "usage_percent": memory.percent,
                    "available_gb": round(memory.available / (1024**3), 2),
                    "total_gb": round(memory.total / (1024**3), 2)
                },
                "disk": {
                    "usage_percent": disk.percent,
                    "free_gb": round(disk.free / (1024**3), 2),
                    "total_gb": round(disk.total / (1024**3), 2)
                }
            }
            
            # Add warning if resources are high
            if cpu_percent > 80 or memory.percent > 85 or disk.percent > 90:
                health_data["status"] = "degraded"
                health_data["checks"].append({
                    "component": "system_resources",
                    "status": "warning",
                    "message": "High resource usage detected"
                })
            else:
                health_data["checks"].append({
                    "component": "system_resources",
                    "status": "healthy"
                })
                
        except Exception as e:
            logger.error("Failed to get system metrics", error=str(e))
            health_data["checks"].append({
                "component": "system_resources",
                "status": "unknown",
                "error": str(e)
            })
    else:
        # psutil not available
        health_data["metrics"]["system"] = {
            "message": "System metrics unavailable (psutil not installed)"
        }
    
    # Network connectivity (optional external service check)
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            start = time.time()
            response = await client.get("https://api.github.com", timeout=5.0)
            latency = (time.time() - start) * 1000
            
            health_data["checks"].append({
                "component": "external_connectivity",
                "status": "healthy" if response.status_code == 200 else "degraded",
                "latency_ms": round(latency, 2)
            })
    except Exception as e:
        health_data["checks"].append({
            "component": "external_connectivity",
            "status": "warning",
            "error": "External connectivity check failed"
        })
    
    # Determine overall status
    unhealthy_checks = [c for c in health_data["checks"] if c["status"] == "unhealthy"]
    warning_checks = [c for c in health_data["checks"] if c["status"] == "warning"]
    
    if unhealthy_checks:
        health_data["status"] = "unhealthy"
        raise HTTPException(status_code=503, detail=health_data)
    elif warning_checks:
        health_data["status"] = "degraded"
    
    return health_data


@router.get("/dependencies")
async def check_dependencies() -> Dict[str, Any]:
    """
    Check the health of all external dependencies.
    """
    dependencies = []
    all_healthy = True
    
    # Check main database
    try:
        db = await anext(get_internal_db())
        await db.execute(text("SELECT 1"))
        dependencies.append({
            "name": "postgresql_main",
            "type": "database",
            "status": "healthy",
            "required": True
        })
    except Exception as e:
        all_healthy = False
        dependencies.append({
            "name": "postgresql_main",
            "type": "database",
            "status": "unhealthy",
            "required": True,
            "error": str(e)
        })
    
    # Check Redis
    if hasattr(settings, 'redis_url') and settings.redis_url:
        try:
            redis_client = redis.from_url(settings.redis_url)
            await redis_client.ping()
            await redis_client.close()
            dependencies.append({
                "name": "redis",
                "type": "cache",
                "status": "healthy",
                "required": False
            })
        except Exception as e:
            dependencies.append({
                "name": "redis",
                "type": "cache",
                "status": "unhealthy",
                "required": False,
                "error": str(e)
            })
    
    # Check AI service endpoints (if configured)
    if hasattr(settings, 'openai_api_key') and settings.openai_api_key:
        dependencies.append({
            "name": "openai",
            "type": "ai_service",
            "status": "configured",
            "required": True
        })
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dependencies": dependencies
    }