"""
API endpoints for AI Learning status and management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Dict, Optional
import structlog

from infrastructure.database.internal_db import get_internal_db
from presentation.api.auth_controller import get_current_user
from services.ai_intelligence.auto_learner import DatabaseAutoLearner
from services.ai_intelligence.ai_coordinator import AIIntelligenceCoordinator as AICoordinator
from services.ai_intelligence.query_learning import QueryLearningSystem
from infrastructure.external_services.llm_service import LLMService
from infrastructure.repositories.connection_repository import ConnectionRepository

logger = structlog.get_logger()

learning_router = APIRouter(prefix="/learning", tags=["ai-learning"])

# Global instance for tracking learning sessions
_auto_learner_instance: Optional[DatabaseAutoLearner] = None

def get_auto_learner() -> DatabaseAutoLearner:
    """Get or create the auto learner instance"""
    global _auto_learner_instance
    if _auto_learner_instance is None:
        llm_service = LLMService()
        learning_system = QueryLearningSystem()
        ai_coordinator = AICoordinator(llm_service, learning_system)
        _auto_learner_instance = DatabaseAutoLearner(ai_coordinator, learning_system)
    return _auto_learner_instance

@learning_router.get("/status/{connection_id}")
async def get_learning_status(
    connection_id: UUID,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict:
    """
    Get the learning status for a database connection
    """
    try:
        # Verify user has access to this connection
        conn_repo = ConnectionRepository(db)
        connection = await conn_repo.get_by_id(connection_id)
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        if connection.tenant_id != current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Get auto learner and check for active learning sessions
        auto_learner = get_auto_learner()
        
        # Find session for this connection
        for session_id, session in auto_learner.learning_sessions.items():
            if session['connection_id'] == connection_id:
                status = await auto_learner.get_learning_status(session_id)
                return {
                    "connection_id": str(connection_id),
                    "learning_active": True,
                    "session": status
                }
        
        # No active learning session
        return {
            "connection_id": str(connection_id),
            "learning_active": False,
            "connection_status": connection.status,
            "is_active": connection.is_active
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get learning status", 
                    connection_id=connection_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve learning status"
        )

@learning_router.post("/start/{connection_id}")
async def start_learning(
    connection_id: UUID,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict:
    """
    Manually start or restart learning for a connection
    """
    try:
        # Verify user has access to this connection
        conn_repo = ConnectionRepository(db)
        connection = await conn_repo.get_by_id(connection_id)
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        if connection.tenant_id != current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Get cached schema
        from services.schema_cache_service import SchemaCacheService
        schema_service = SchemaCacheService(conn_repo, db)
        schema = await schema_service.get_cached_schema(connection_id)
        
        if not schema:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Schema not available for this connection. Please refresh schema first."
            )
        
        # Start learning
        auto_learner = get_auto_learner()
        result = await auto_learner.start_learning_phase(connection_id, schema)
        
        # Update connection status
        await conn_repo.update_status(connection_id, status='learning', is_active=False)
        
        return {
            "success": True,
            "message": "Learning phase started",
            "session_id": result.get('session_id'),
            "estimated_completion": str(result.get('estimated_completion'))
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to start learning", 
                    connection_id=connection_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start learning phase"
        )

@learning_router.post("/force-ready/{connection_id}")
async def force_connection_ready(
    connection_id: UUID,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict:
    """
    Force a connection to be ready (admin override)
    """
    try:
        # Verify admin access
        if current_user.role != 'admin':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        # Verify connection exists and belongs to tenant
        conn_repo = ConnectionRepository(db)
        connection = await conn_repo.get_by_id(connection_id)
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        if connection.tenant_id != current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Force ready in auto learner if session exists
        auto_learner = get_auto_learner()
        for session_id, session in auto_learner.learning_sessions.items():
            if session['connection_id'] == connection_id:
                await auto_learner.force_ready(session_id)
                break
        
        # Update connection status
        await conn_repo.update_status(connection_id, status='active', is_active=True)
        
        return {
            "success": True,
            "message": "Connection forced to ready state",
            "connection_id": str(connection_id)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to force connection ready", 
                    connection_id=connection_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to force connection ready"
        )

@learning_router.get("/statistics/{connection_id}")
async def get_learning_statistics(
    connection_id: UUID,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict:
    """
    Get detailed learning statistics for a connection
    """
    try:
        # Verify user has access
        conn_repo = ConnectionRepository(db)
        connection = await conn_repo.get_by_id(connection_id)
        
        if not connection or connection.tenant_id != current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Get learning system stats
        learning_system = QueryLearningSystem()
        
        # Get patterns learned for this connection
        patterns = await learning_system.get_learned_patterns()
        connection_patterns = [p for p in patterns if str(connection_id) in str(p.get('metadata', ''))]
        
        # Get success metrics
        success_patterns = [p for p in connection_patterns if p.get('success_rate', 0) > 0.7]
        
        return {
            "connection_id": str(connection_id),
            "statistics": {
                "total_patterns_learned": len(connection_patterns),
                "successful_patterns": len(success_patterns),
                "average_success_rate": sum(p.get('success_rate', 0) for p in connection_patterns) / max(1, len(connection_patterns)),
                "unique_query_types": len(set(p.get('pattern_type', 'unknown') for p in connection_patterns)),
                "top_patterns": connection_patterns[:5]  # Top 5 patterns
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get learning statistics", 
                    connection_id=connection_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve learning statistics"
        )