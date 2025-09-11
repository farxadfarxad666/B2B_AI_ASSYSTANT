from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime


class QueryResult(BaseModel):
    """Value object representing query execution results."""
    
    data: List[Dict[str, Any]]
    columns: List[str]
    row_count: int
    execution_time_ms: float
    query_id: str
    cached: bool = False
    truncated: bool = False
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    visualizations: Optional[List[Dict[str, Any]]] = None  # Advanced visualization data
    
    class Config:
        frozen = True