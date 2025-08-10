from fastapi import APIRouter, Depends, HTTPException, status, Query as FastAPIQuery
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.external_services.llm_service import LLMService
from services.query_service import QueryService
from presentation.schemas.query_schemas import (
    QueryRequest, 
    QueryResponse, 
    QueryResultResponse, 
    QueryHistoryResponse
)
from presentation.api.auth_controller import get_current_user
from shared.constants import UserRole, QueryStatus
from typing import List
from uuid import UUID
import structlog

logger = structlog.get_logger()
query_router = APIRouter(prefix="/queries", tags=["queries"])


async def get_query_service(db: AsyncSession = Depends(get_internal_db)) -> QueryService:
    """Dependency to get query service."""
    query_repo = QueryRepository(db)
    llm_service = LLMService()
    return QueryService(query_repo, llm_service)


@query_router.post("/ask", response_model=QueryResponse)
async def ask_question(
    request: QueryRequest,
    current_user: dict = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service)
):
    """Submit a natural language question for analysis."""
    try:
        user_id = UUID(current_user["user_id"])
        tenant_id = UUID(current_user["tenant_id"])
        
        query_id = await query_service.process_question(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=request.connection_id,
            question=request.question
        )
        
        return QueryResponse(
            id=query_id,
            question=request.question,
            status=QueryStatus.PENDING.value,
            created_at=datetime.utcnow(),
            message="Query submitted for processing. Check back for results."
        )
        
    except Exception as e:
        logger.error("Query submission failed", 
                    user_id=current_user.get("user_id"), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process question: {str(e)}"
        )


@query_router.get("/{query_id}", response_model=QueryResultResponse)
async def get_query_result(
    query_id: UUID,
    current_user: dict = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service)
):
    """Get query result by ID."""
    try:
        user_id = UUID(current_user["user_id"])
        
        # Get query from database first to check ownership
        query_repo = QueryRepository(None)  # Would inject session
        query_data = await query_repo.get_by_id(query_id)
        
        if not query_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found"
            )
        
        if query_data.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        if query_data.status == QueryStatus.PENDING.value:
            return QueryResultResponse(
                id=query_id,
                question=query_data.question,
                generated_sql=query_data.generated_sql,
                status=query_data.status,
                data=[],
                columns=[],
                row_count=0,
                execution_time_ms=0,
                cached=False,
                created_at=query_data.created_at,
                completed_at=query_data.completed_at
            )
        
        elif query_data.status == QueryStatus.FAILED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query failed: {query_data.error_message}"
            )
        
        # Get full result
        result = await query_service.get_query_result(query_id)
        
        return QueryResultResponse(
            id=query_id,
            question=query_data.question,
            generated_sql=query_data.generated_sql,
            status=query_data.status,
            data=result.data,
            columns=result.columns,
            row_count=result.row_count,
            execution_time_ms=result.execution_time_ms,
            cached=result.cached,
            created_at=result.created_at,
            completed_at=query_data.completed_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Get query result failed", query_id=query_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve query result"
        )


@query_router.get("/", response_model=QueryHistoryResponse)
async def get_query_history(
    current_user: dict = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    page: int = FastAPIQuery(1, ge=1),
    per_page: int = FastAPIQuery(50, ge=1, le=100)
):
    """Get user's query history with pagination."""
    try:
        user_id = UUID(current_user["user_id"])
        
        queries = await query_service.get_user_queries(user_id, limit=per_page)
        
        query_responses = [
            QueryResponse(
                id=q.id,
                question=q.question,
                status=q.status,
                created_at=q.created_at
            )
            for q in queries
        ]
        
        return QueryHistoryResponse(
            queries=query_responses,
            total=len(query_responses),  # Would get actual count from DB
            page=page,
            per_page=per_page
        )
        
    except Exception as e:
        logger.error("Get query history failed", 
                    user_id=current_user.get("user_id"), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve query history"
        )


@query_router.post("/{query_id}/export")
async def export_query_result(
    query_id: UUID,
    current_user: dict = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    format: str = FastAPIQuery("csv", regex="^(csv|xlsx)$")
):
    """Export query result to file."""
    try:
        user_id = UUID(current_user["user_id"])
        
        # Check query ownership (same as get_query_result)
        query_repo = QueryRepository(None)
        query_data = await query_repo.get_by_id(query_id)
        
        if not query_data or query_data.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found"
            )
        
        if query_data.status != QueryStatus.COMPLETED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query not completed"
            )
        
        export_url = await query_service.export_result(query_id, format)
        
        return {
            "export_url": export_url,
            "format": format,
            "expires_in": "24 hours"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Export query result failed", query_id=query_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export query result"
        )