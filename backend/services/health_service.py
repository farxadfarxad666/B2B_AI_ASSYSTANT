"""
Health Service - System health monitoring and status checks
"""
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import redis.asyncio as redis
import asyncio
import time
import structlog

# Try to import psutil, but make it optional
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    
logger = structlog.get_logger()


class HealthService:
    """Service for monitoring system health and component status"""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
    
    async def check_database_health(self, session: AsyncSession) -> Dict[str, Any]:
        """Check PostgreSQL database health"""
        try:
            start_time = time.time()
            
            # Test database connectivity with a simple query
            result = await session.execute(text("SELECT 1"))
            result.scalar()
            
            # Get database statistics
            stats_query = text("""
                SELECT 
                    (SELECT count(*) FROM pg_stat_activity) as active_connections,
                    (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') as max_connections,
                    (SELECT pg_database_size(current_database())) as database_size,
                    (SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public') as table_count
            """)
            stats = await session.execute(stats_query)
            stats_row = stats.fetchone()
            
            response_time = (time.time() - start_time) * 1000  # Convert to ms
            
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "details": {
                    "active_connections": stats_row.active_connections if stats_row else 0,
                    "max_connections": stats_row.max_connections if stats_row else 0,
                    "database_size_mb": round(stats_row.database_size / (1024 * 1024), 2) if stats_row else 0,
                    "table_count": stats_row.table_count if stats_row else 0,
                    "connection_usage": f"{round((stats_row.active_connections / stats_row.max_connections) * 100, 1)}%" if stats_row and stats_row.max_connections > 0 else "0%"
                }
            }
        except Exception as e:
            logger.error("Database health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "response_time_ms": 0,
                "details": {}
            }
    
    async def check_redis_health(self) -> Dict[str, Any]:
        """Check Redis health"""
        try:
            if not self.redis_client:
                # Initialize Redis client if not already done
                self.redis_client = redis.Redis(
                    host='localhost',
                    port=6379,
                    decode_responses=True,
                    socket_connect_timeout=5
                )
            
            start_time = time.time()
            
            # Test Redis connectivity
            await self.redis_client.ping()
            
            # Get Redis info
            info = await self.redis_client.info()
            memory_info = await self.redis_client.info('memory')
            
            response_time = (time.time() - start_time) * 1000  # Convert to ms
            
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "details": {
                    "version": info.get('redis_version', 'unknown'),
                    "uptime_days": round(info.get('uptime_in_seconds', 0) / 86400, 2),
                    "connected_clients": info.get('connected_clients', 0),
                    "used_memory_mb": round(memory_info.get('used_memory', 0) / (1024 * 1024), 2),
                    "memory_usage": memory_info.get('used_memory_human', '0B'),
                    "total_connections_received": info.get('total_connections_received', 0),
                    "total_commands_processed": info.get('total_commands_processed', 0)
                }
            }
        except redis.ConnectionError:
            logger.warning("Redis not available or not configured")
            return {
                "status": "unavailable",
                "error": "Redis service not available",
                "response_time_ms": 0,
                "details": {
                    "note": "Redis is optional and may not be configured"
                }
            }
        except Exception as e:
            logger.error("Redis health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "response_time_ms": 0,
                "details": {}
            }
    
    async def check_api_health(self) -> Dict[str, Any]:
        """Check API server health and system resources"""
        try:
            if PSUTIL_AVAILABLE:
                # Get system resource usage
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                # Get process info
                process = psutil.Process()
                process_info = {
                    "memory_mb": round(process.memory_info().rss / (1024 * 1024), 2),
                    "cpu_percent": process.cpu_percent(interval=0.1),
                    "num_threads": process.num_threads(),
                    "create_time": datetime.fromtimestamp(process.create_time(), tz=timezone.utc).isoformat()
                }
                
                return {
                    "status": "healthy",
                    "details": {
                        "system": {
                            "cpu_usage": f"{cpu_percent}%",
                            "memory_usage": f"{memory.percent}%",
                            "memory_available_gb": round(memory.available / (1024**3), 2),
                            "disk_usage": f"{disk.percent}%",
                            "disk_free_gb": round(disk.free / (1024**3), 2)
                        },
                        "process": process_info,
                        "uptime_seconds": round(time.time() - process.create_time())
                    }
                }
            else:
                # Fallback when psutil is not available
                import os
                start_time = time.time()
                
                # Basic health check without system metrics
                return {
                    "status": "healthy",
                    "details": {
                        "system": {
                            "cpu_usage": "N/A",
                            "memory_usage": "N/A",
                            "memory_available_gb": "N/A",
                            "disk_usage": "N/A",
                            "disk_free_gb": "N/A",
                            "note": "System metrics unavailable (psutil not installed)"
                        },
                        "process": {
                            "pid": os.getpid(),
                            "note": "Process metrics unavailable (psutil not installed)"
                        },
                        "uptime_seconds": "N/A"
                    }
                }
        except Exception as e:
            logger.error("API health check failed", error=str(e))
            return {
                "status": "degraded",
                "error": str(e),
                "details": {}
            }
    
    async def get_system_health(self, session: AsyncSession) -> Dict[str, Any]:
        """Get comprehensive system health status"""
        try:
            # Run all health checks concurrently
            database_task = asyncio.create_task(self.check_database_health(session))
            redis_task = asyncio.create_task(self.check_redis_health())
            api_task = asyncio.create_task(self.check_api_health())
            
            # Wait for all checks to complete
            database_health = await database_task
            redis_health = await redis_task
            api_health = await api_task
            
            # Determine overall health status
            statuses = [
                database_health["status"],
                redis_health["status"] if redis_health["status"] != "unavailable" else "healthy",  # Redis is optional
                api_health["status"]
            ]
            
            if all(s == "healthy" for s in statuses):
                overall_status = "healthy"
                overall_message = "All systems operational"
            elif any(s == "unhealthy" for s in statuses):
                overall_status = "unhealthy"
                overall_message = "System issues detected"
            else:
                overall_status = "degraded"
                overall_message = "Some services experiencing issues"
            
            return {
                "status": overall_status,
                "message": overall_message,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "services": {
                    "database": database_health,
                    "redis": redis_health,
                    "api": api_health
                }
            }
        except Exception as e:
            logger.error("Failed to get system health", error=str(e))
            return {
                "status": "error",
                "message": "Failed to retrieve system health",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": str(e),
                "services": {}
            }
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            if self.redis_client:
                await self.redis_client.close()
        except Exception as e:
            logger.error("Failed to cleanup health service", error=str(e))