from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime


class QueryRequest(BaseModel):
    connection_id: Optional[UUID] = None
    question: str
    auto_visualize: bool = True  # Auto-generate intelligent visualizations
    maintain_context: bool = True  # Maintain conversation context
    session_id: Optional[str] = None  # For conversation context


class QueryResponse(BaseModel):
    id: UUID
    question: str
    status: str
    created_at: datetime
    message: str = "Query submitted for processing"


class QueryResultResponse(BaseModel):
    id: UUID
    question: str
    generated_sql: Optional[str]
    status: str
    data: List[Dict[str, Any]]
    columns: List[str]
    row_count: int
    execution_time_ms: float
    cached: bool
    created_at: datetime
    completed_at: Optional[datetime]
    # AI Intelligence metadata (optional)
    ai_intelligence: Optional[Dict[str, Any]] = None
    # Conversational response (for non-SQL queries)
    conversational_response: Optional[Dict[str, Any]] = None
    # Advanced visualization data (from AdvancedVisualizationEngine)
    visualizations: Optional[List[Dict[str, Any]]] = None
    # Query intent analysis
    query_intent: Optional[Dict[str, Any]] = None
    # Session context for follow-up queries
    context: Optional[Dict[str, Any]] = None


class QueryHistoryResponse(BaseModel):
    queries: List[QueryResponse]
    total: int
    page: int
    per_page: int