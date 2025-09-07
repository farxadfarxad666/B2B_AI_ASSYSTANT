"""
User Feedback API Controller
Handles user feedback for query improvement and learning
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from infrastructure.database.internal_db import get_internal_db
from presentation.auth.dependencies import get_current_user
from services.ai_intelligence.tenant_learning_system import (
    TenantLearningSystem, QueryFeedback
)
import structlog

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/feedback",
    tags=["feedback"],
    responses={404: {"description": "Not found"}},
)


class FeedbackRequest(BaseModel):
    """Request model for query feedback"""
    query_id: str = Field(..., description="ID of the query being rated")
    rating: int = Field(..., ge=1, le=5, description="Rating from 1-5")
    corrected_sql: Optional[str] = Field(None, description="User-corrected SQL if provided")
    comment: Optional[str] = Field(None, description="Additional feedback comments")


class FeedbackResponse(BaseModel):
    """Response model for feedback submission"""
    success: bool
    message: str
    feedback_id: Optional[UUID] = None


class SuggestionResponse(BaseModel):
    """Response model for query suggestions"""
    suggestion: str
    confidence: float
    estimated_time_ms: float


# Initialize learning system
learning_system = TenantLearningSystem()


@router.post("/submit", response_model=FeedbackResponse)
async def submit_feedback(
    request: FeedbackRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_internal_db)
):
    """
    Submit feedback for a completed query.
    
    This helps the AI learn and improve future query generation.
    """
    try:
        # Create feedback object
        feedback = QueryFeedback(
            query_id=request.query_id,
            tenant_id=current_user["tenant_id"],
            user_id=current_user["user_id"],
            rating=request.rating,
            corrected_sql=request.corrected_sql,
            comment=request.comment
        )
        
        # Process feedback
        await learning_system.process_user_feedback(feedback)
        
        logger.info(
            "User feedback submitted",
            user_id=current_user["user_id"],
            query_id=request.query_id,
            rating=request.rating
        )
        
        return FeedbackResponse(
            success=True,
            message="Thank you for your feedback! It helps us improve.",
            feedback_id=UUID(request.query_id)  # Return query ID as feedback reference
        )
        
    except Exception as e:
        logger.error(f"Failed to submit feedback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process feedback"
        )


@router.get("/suggestions", response_model=List[SuggestionResponse])
async def get_query_suggestions(
    partial_query: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_internal_db)
):
    """
    Get AI-powered query suggestions based on partial input.
    
    Returns suggestions based on the tenant's query history and patterns.
    """
    try:
        # Ensure learning system is initialized
        if not learning_system.pool:
            await learning_system.initialize()
        
        # Get suggestions
        suggestions = await learning_system.get_query_suggestions(
            tenant_id=current_user["tenant_id"],
            partial_query=partial_query
        )
        
        return [
            SuggestionResponse(
                suggestion=s.suggestion_text,
                confidence=s.confidence,
                estimated_time_ms=s.estimated_time_ms
            )
            for s in suggestions
        ]
        
    except Exception as e:
        logger.error(f"Failed to get suggestions: {str(e)}")
        return []  # Return empty list on error


@router.post("/mark-helpful/{query_id}")
async def mark_query_helpful(
    query_id: str,
    helpful: bool = True,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_internal_db)
):
    """
    Quick feedback to mark a query result as helpful or not.
    """
    try:
        # Create simple feedback
        feedback = QueryFeedback(
            query_id=query_id,
            tenant_id=current_user["tenant_id"],
            user_id=current_user["user_id"],
            rating=5 if helpful else 2,  # 5 for helpful, 2 for not helpful
            corrected_sql=None,
            comment="Quick feedback: " + ("Helpful" if helpful else "Not helpful")
        )
        
        await learning_system.process_user_feedback(feedback)
        
        return {"success": True, "message": "Feedback recorded"}
        
    except Exception as e:
        logger.error(f"Failed to mark query helpful: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to record feedback"
        )


@router.get("/stats")
async def get_learning_stats(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_internal_db)
):
    """
    Get learning statistics for the current tenant.
    
    Shows how the AI has improved over time.
    """
    try:
        # Ensure learning system is initialized
        if not learning_system.pool:
            await learning_system.initialize()
        
        # Get tenant context
        context = await learning_system.get_tenant_context(
            tenant_id=current_user["tenant_id"]
        )
        
        return {
            "tenant_id": str(context.tenant_id),
            "total_queries": context.total_queries,
            "success_rate": round(context.success_rate, 2),
            "learned_patterns": context.learned_patterns,
            "optimization_rules": context.optimization_rules,
            "last_activity": context.last_activity.isoformat() if context.last_activity else None,
            "improvement_trend": "positive" if context.success_rate > 85 else "learning"
        }
        
    except Exception as e:
        logger.error(f"Failed to get learning stats: {str(e)}")
        return {
            "error": "Unable to fetch statistics",
            "tenant_id": str(current_user["tenant_id"])
        }