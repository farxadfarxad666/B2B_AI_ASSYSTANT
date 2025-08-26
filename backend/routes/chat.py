"""
Chat/messaging endpoints for AI Data Analyst with Dashboard Integration
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Dict, Any, Optional
from uuid import UUID
import structlog

from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService
from services.query_service import QueryService
from presentation.api.auth_controller import get_current_user

logger = structlog.get_logger()
router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessageRequest(BaseModel):
    message: str
    connection_id: UUID


class ChatMessageResponse(BaseModel):
    kind: str = "chart_result"
    viz_spec: Dict[str, Any]
    preview_data: Dict[str, Any]
    actions: list = ["save_as_card", "add_to_dashboard"]
    explanation: Optional[str] = None


async def get_query_service(db: AsyncSession = Depends(get_internal_db)) -> QueryService:
    """Dependency to get query service."""
    query_repo = QueryRepository(db)
    connection_repo = ConnectionRepository(db)
    llm_service = LLMService()
    return QueryService(query_repo, llm_service, connection_repo)


@router.post("/message", response_model=ChatMessageResponse)
async def send_message(
    request: ChatMessageRequest,
    current_user = Depends(get_current_user),
    query_service: QueryService = Depends(get_query_service)
):
    """Send a message to the AI assistant and get visualization results."""
    try:
        user_id = current_user.user_id
        tenant_id = current_user.tenant_id
        
        # Process the question with enhanced LLM service
        result = await query_service.process_question_with_viz(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=request.connection_id,
            question=request.message
        )
        
        return ChatMessageResponse(
            kind="chart_result",
            viz_spec=result["viz_spec"],
            preview_data=result["preview_data"],
            actions=["save_as_card", "add_to_dashboard"],
            explanation=result.get("explanation")
        )
        
    except Exception as e:
        logger.error("Chat message processing failed", 
                    user_id=current_user.get("user_id"), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process message: {str(e)}"
        )


@router.get("/history")
async def get_chat_history():
    """Get chat message history"""
    # TODO: Implement history retrieval
    # - Fetch user's previous messages
    # - Include query results and insights
    # - Support pagination and filtering
    return {"history": [], "message": "Chat history not yet implemented"}