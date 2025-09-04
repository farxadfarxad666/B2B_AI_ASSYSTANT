"""
AI Learning Router - Handles interactive learning feedback from MCP server
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any, List
from pydantic import BaseModel
from datetime import datetime
import structlog
from uuid import UUID

from domain.entities.user import User
from utils.auth import get_current_user

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/ai/learning",
    tags=["AI Learning"]
)

class QueryPattern(BaseModel):
    mistake_type: str  # 'table_name' | 'column_name' | 'join' | 'aggregation' | 'syntax'
    correction: str

class LearningFeedback(BaseModel):
    original_query: str
    corrected_query: str
    explanation: str
    patterns: List[QueryPattern]
    user_intent: str = ""
    error_message: str = ""
    confidence: float = 0.85

class InteractiveLearning(BaseModel):
    failed_query: str
    error: str
    user_intent: str
    connection_id: str
    
# In-memory storage for learning (in production, use database)
learning_history: List[LearningFeedback] = []
pattern_corrections: Dict[str, str] = {}

@router.post("/feedback")
async def receive_learning_feedback(
    feedback: LearningFeedback,
    current_user: User = Depends(get_current_user)
):
    """
    Receive learning feedback from MCP server and store for AI Intelligence
    """
    try:
        logger.info("Received AI learning feedback",
                   user_id=current_user.id,
                   original_query=feedback.original_query[:100])
        
        # Store learning history
        learning_history.append(feedback)
        
        # Extract and store pattern corrections
        for pattern in feedback.patterns:
            key = f"{pattern.mistake_type}:{feedback.original_query[:50]}"
            pattern_corrections[key] = pattern.correction
        
        # If AI Intelligence is available, update it
        try:
            from services.ai_intelligence.query_learning import QueryExecution, QueryLearningSystem
            import asyncio
            
            # Create learning system instance
            learning_system = QueryLearningSystem()
            
            # Record the execution
            execution = QueryExecution(
                query_id=str(UUID().hex),
                query_text=feedback.original_query,
                optimized_query=feedback.corrected_query,
                context={'user_intent': feedback.user_intent},
                execution_time=0.0,
                result_count=0,
                error=feedback.error_message,
                user_feedback=feedback.explanation,
                timestamp=datetime.now(),
                success=False,
                improvements_applied=[p.correction for p in feedback.patterns]
            )
            
            await learning_system.record_execution(execution)
            
            # Learn from patterns
            for pattern in feedback.patterns:
                await learning_system.learn_pattern({
                    'type': pattern.mistake_type,
                    'original': feedback.original_query,
                    'corrected': feedback.corrected_query,
                    'correction': pattern.correction
                }, True, feedback.confidence)
            
            logger.info("Updated AI Intelligence with learning feedback")
            
        except Exception as e:
            logger.warning(f"Could not update AI Intelligence: {e}")
        
        return {
            "success": True,
            "message": "Learning feedback received and processed",
            "patterns_learned": len(feedback.patterns),
            "total_learnings": len(learning_history)
        }
        
    except Exception as e:
        logger.error("Failed to process learning feedback", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process learning feedback: {str(e)}"
        )

@router.post("/interactive")
async def interactive_learning_session(
    learning: InteractiveLearning,
    current_user: User = Depends(get_current_user)
):
    """
    Start an interactive learning session for a failed query
    """
    try:
        logger.info("Starting interactive learning session",
                   user_id=current_user.id,
                   failed_query=learning.failed_query[:100])
        
        # Analyze the failure
        issues = []
        suggestions = []
        questions = []
        
        # Check for common issues
        if "does not exist" in learning.error:
            table_match = learning.error.split("relation \"")[1].split("\"")[0] if "relation \"" in learning.error else None
            if table_match:
                issues.append(f"Table '{table_match}' does not exist")
                questions.append(f"What is the correct table name for {learning.user_intent}?")
                
                # Suggest correct tables based on intent
                if "sales" in learning.user_intent.lower() or "product" in learning.user_intent.lower():
                    suggestions.extend([
                        "Use 'sales.salesorderheader' for order data",
                        "Use 'sales.salesorderdetail' for line items",
                        "Use 'production.product' for product information"
                    ])
        
        if "syntax error" in learning.error:
            if "MATERIALIZED" in learning.failed_query:
                issues.append("PostgreSQL doesn't support MATERIALIZED in WITH clause")
                suggestions.append("Remove MATERIALIZED keyword from WITH clause")
        
        # Check for aggregation issues
        if "SUM(totaldue)" in learning.failed_query:
            issues.append("Using order total instead of line item totals")
            suggestions.append("Use SUM(sod.linetotal) from salesorderdetail instead")
        
        return {
            "session_id": str(UUID().hex),
            "failed_query": learning.failed_query,
            "detected_issues": issues,
            "suggestions": suggestions,
            "questions": questions,
            "interactive_prompt": {
                "message": "I need help understanding the correct approach. Please provide:",
                "required_info": [
                    "The correct table names to use",
                    "The proper column names for calculations",
                    "Any specific PostgreSQL syntax requirements"
                ]
            },
            "learning_context": {
                "user_intent": learning.user_intent,
                "error_type": "table_not_found" if "does not exist" in learning.error else "syntax_error"
            }
        }
        
    except Exception as e:
        logger.error("Failed to start interactive learning", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start interactive learning: {str(e)}"
        )

@router.get("/history")
async def get_learning_history(
    limit: int = 10,
    current_user: User = Depends(get_current_user)
):
    """
    Get recent learning history
    """
    try:
        recent_learnings = learning_history[-limit:] if len(learning_history) > limit else learning_history
        
        return {
            "total_learnings": len(learning_history),
            "recent_learnings": [
                {
                    "original": l.original_query[:100],
                    "corrected": l.corrected_query[:100],
                    "patterns": len(l.patterns),
                    "explanation": l.explanation
                }
                for l in recent_learnings
            ],
            "pattern_corrections": dict(list(pattern_corrections.items())[-10:])
        }
        
    except Exception as e:
        logger.error("Failed to get learning history", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get learning history: {str(e)}"
        )

@router.get("/suggestions/{query_pattern}")
async def get_pattern_suggestions(
    query_pattern: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get suggestions for a specific query pattern
    """
    try:
        # Find similar patterns in history
        similar_patterns = []
        for feedback in learning_history:
            if query_pattern.lower() in feedback.original_query.lower():
                similar_patterns.append({
                    "original": feedback.original_query,
                    "corrected": feedback.corrected_query,
                    "explanation": feedback.explanation,
                    "confidence": feedback.confidence
                })
        
        return {
            "query_pattern": query_pattern,
            "suggestions": similar_patterns[:5],
            "total_matches": len(similar_patterns)
        }
        
    except Exception as e:
        logger.error("Failed to get pattern suggestions", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get suggestions: {str(e)}"
        )