from fastapi import APIRouter, Depends, HTTPException, status, Query as FastAPIQuery
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService
from services.query_service import QueryService
from services.visualization_service import ChartType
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
from datetime import datetime
import structlog
import time
from monitoring.metrics import AIMetrics, DatabaseMetrics, CacheMetrics

logger = structlog.get_logger()
query_router = APIRouter(prefix="/queries", tags=["queries"])


async def get_query_service(db: AsyncSession = Depends(get_internal_db)) -> QueryService:
    """Dependency to get query service."""
    logger.debug("Creating query service dependencies")
    query_repo = QueryRepository(db)
    connection_repo = ConnectionRepository(db)
    logger.debug("Creating LLMService instance")
    llm_service = LLMService()
    logger.debug("LLMService instance created", 
                has_openai=bool(llm_service.openai_client),
                has_anthropic=bool(llm_service.anthropic_client))
    service = QueryService(query_repo, llm_service, connection_repo)
    logger.debug("QueryService created")
    return service


@query_router.post("/ask", response_model=QueryResponse)
async def ask_question(
    request: QueryRequest,
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    db: AsyncSession = Depends(get_internal_db)
):
    """Submit a natural language question for analysis."""
    start_time = time.time()
    success = False
    
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        
        # Connection ID is now optional - intelligent routing will determine it if not provided
        connection_id = request.connection_id
        
        # Let the query service handle database selection intelligently
        query_id = await query_service.process_question(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=connection_id,  # Can be None - intelligent router will select
            question=request.question,
            auto_visualize=request.auto_visualize,  # Pass visualization flag
            session_id=request.session_id  # Pass session for context
        )
        
        success = True
        
        return QueryResponse(
            id=query_id,
            question=request.question,
            status=QueryStatus.PENDING.value,
            created_at=datetime.now(),
            message="Query submitted for processing. Check back for results."
        )
        
    except Exception as e:
        logger.error("Query submission failed", 
                    user_id=current_user.user_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process question: {str(e)}"
        )
    finally:
        # Record AI metrics
        duration = time.time() - start_time
        AIMetrics.record_request(
            service="query_assistant",
            model="gpt-4",  # You might want to get this from config
            duration=duration,
            success=success
        )


@query_router.get("/{query_id}", response_model=QueryResultResponse)
async def get_query_result(
    query_id: UUID,
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    db: AsyncSession = Depends(get_internal_db)
):
    """Get query result by ID."""
    try:
        user_id = current_user.user_id
        
        # Get query from database first to check ownership
        query_repo = QueryRepository(db)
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
        
        if query_data.status == QueryStatus.PENDING.value or query_data.status == "discovering_schema":
            # Include processing details if available
            response_data = {
                "id": query_id,
                "question": query_data.question,
                "generated_sql": query_data.generated_sql,
                "status": query_data.status,
                "data": [],
                "columns": [],
                "row_count": 0,
                "execution_time_ms": 0,
                "cached": False,
                "created_at": query_data.created_at,
                "completed_at": query_data.completed_at
            }
            
            # Add processing details if schema discovery is happening
            if query_data.status == "discovering_schema" and query_data.result and "processing_details" in query_data.result:
                response_data["processing_details"] = query_data.result["processing_details"]
            
            return QueryResultResponse(**response_data)
        
        elif query_data.status == QueryStatus.FAILED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query failed: {query_data.error_message}"
            )
        
        # Check if this is a conversational response
        import json
        if query_data.result_preview:
            try:
                result_data = json.loads(query_data.result_preview)
                if isinstance(result_data, dict) and result_data.get('conversational'):
                    # Return conversational response
                    return QueryResultResponse(
                        id=query_id,
                        question=query_data.question,
                        generated_sql=None,
                        status=query_data.status,
                        data=[],  # No data for conversational responses
                        columns=[],
                        row_count=0,
                        execution_time_ms=0,
                        cached=False,
                        created_at=query_data.created_at,
                        completed_at=query_data.completed_at,
                        conversational_response=result_data  # Include the conversational response
                    )
            except json.JSONDecodeError:
                pass  # Not a conversational response, continue with normal processing
        
        # Get full result for SQL queries
        # For now, always enable auto_visualize for completed queries
        # This ensures visualization data is included when available
        result = await query_service.get_query_result(query_id, auto_visualize=True)
        
        # Check for AI Intelligence metadata
        ai_metadata = None
        if hasattr(query_data, 'ai_metadata') and query_data.ai_metadata:
            ai_metadata = query_data.ai_metadata
        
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
            completed_at=query_data.completed_at,
            ai_intelligence=ai_metadata,  # Include AI metadata if available
            visualizations=result.visualizations if hasattr(result, 'visualizations') else None  # Include visualization data
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Get query result failed", query_id=query_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve query result"
        )


@query_router.delete("/{query_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_query(
    query_id: UUID,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """Delete a query by ID."""
    try:
        user_id = current_user.user_id
        
        # Get query from database first to check ownership
        query_repo = QueryRepository(db)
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
        
        # Delete the query
        await query_repo.delete(query_id)
        await db.commit()
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Delete query failed", query_id=query_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete query"
        )


@query_router.get("/", response_model=QueryHistoryResponse)
async def get_query_history(
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    page: int = FastAPIQuery(1, ge=1),
    per_page: int = FastAPIQuery(50, ge=1, le=100)
):
    """Get user's query history with pagination."""
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        
        queries = await query_service.get_user_queries(user_id, tenant_id, limit=per_page)
        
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
                    user_id=current_user.user_id, 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve query history"
        )


@query_router.post("/{query_id}/export")
async def export_query_result(
    query_id: UUID,
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    format: str = FastAPIQuery("csv", regex="^(csv|xlsx)$")
):
    """Export query result to file."""
    try:
        user_id = current_user.user_id
        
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


@query_router.post("/{query_id}/visualize")
async def create_visualization(
    query_id: UUID,
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service),
    chart_type: str = None,
    x_column: str = None,
    y_column: str = None,
    title: str = None
):
    """Create a visualization from query results."""
    try:
        user_id = current_user.user_id
        
        # Validate chart type
        chart_type_enum = None
        if chart_type:
            try:
                chart_type_enum = ChartType(chart_type.lower())
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid chart type: {chart_type}"
                )
        
        # Create visualization
        visualization = await query_service.create_visualization(
            query_id=query_id,
            chart_type=chart_type_enum,
            x_column=x_column,
            y_column=y_column,
            title=title
        )
        
        return visualization
        
    except Exception as e:
        logger.error("Create visualization failed", query_id=query_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create visualization"
        )


@query_router.post("/dashboard")
async def create_dashboard(
    query_ids: List[UUID],
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service)
):
    """Create a multi-chart dashboard from multiple queries."""
    try:
        if not query_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one query ID is required"
            )
        
        dashboard = await query_service.create_dashboard(query_ids)
        
        return dashboard
        
    except Exception as e:
        logger.error("Create dashboard failed", query_ids=query_ids, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create dashboard"
        )