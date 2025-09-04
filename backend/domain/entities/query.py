from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional, Dict, Any
from shared.constants import QueryStatus


class Query:
    """Query domain entity - represents a user's analytical query."""
    
    def __init__(
        self,
        tenant_id: UUID,
        user_id: UUID,
        connection_id: UUID,
        question: str,
        generated_sql: Optional[str] = None,
        status: QueryStatus = QueryStatus.PENDING,
        result_preview: Optional[str] = None,
        result_storage_url: Optional[str] = None,
        row_count: Optional[int] = None,
        execution_time_ms: Optional[float] = None,
        llm_tokens_used: Optional[int] = None,
        llm_cost: Optional[float] = None,
        cached: bool = False,
        error_message: Optional[str] = None,
        ai_metadata: Optional[Dict[str, Any]] = None,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.connection_id = connection_id
        self.question = question
        self.generated_sql = generated_sql
        self.status = status
        self.result_preview = result_preview
        self.result_storage_url = result_storage_url
        self.row_count = row_count
        self.execution_time_ms = execution_time_ms
        self.llm_tokens_used = llm_tokens_used
        self.llm_cost = llm_cost
        self.cached = cached
        self.error_message = error_message
        self.ai_metadata = ai_metadata  # Store AI Intelligence metadata
        self.created_at = created_at or datetime.now()
        self.completed_at = completed_at
    
    def start_processing(self):
        """Mark query as running."""
        self.status = QueryStatus.RUNNING
    
    def complete_successfully(self, result_preview: str, result_storage_url: str, 
                            row_count: int, execution_time_ms: float):
        """Mark query as completed successfully."""
        self.status = QueryStatus.COMPLETED
        self.result_preview = result_preview
        self.result_storage_url = result_storage_url
        self.row_count = row_count
        self.execution_time_ms = execution_time_ms
        self.completed_at = datetime.now()
    
    def fail(self, error_message: str):
        """Mark query as failed."""
        self.status = QueryStatus.FAILED
        self.error_message = error_message
        self.completed_at = datetime.now()
    
    def cancel(self):
        """Cancel query execution."""
        self.status = QueryStatus.CANCELLED
        self.completed_at = datetime.now()
    
    def set_llm_usage(self, tokens_used: int, cost: float):
        """Set LLM usage metrics."""
        self.llm_tokens_used = tokens_used
        self.llm_cost = cost