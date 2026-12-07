"""Universal Insights Schemas"""

from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime

class UniversalInsightsRequest(BaseModel):
    """Request for universal insights generation."""
    connection_id: UUID = Field(..., description="Database connection ID")
    query_result: Optional[List[Dict[str, Any]]] = Field(None, description="Optional query result to analyze")
    analysis_type: Optional[str] = Field("auto", description="Type of analysis: auto, detailed, summary")
    
class InsightTab(BaseModel):
    """Dynamic tab structure for any entity type."""
    id: str
    name: str
    type: str
    kpis: List[Dict[str, Any]] = []
    charts: List[Dict[str, Any]] = []
    distribution: List[Dict[str, Any]] = []
    insights: List[str] = []
    
class UniversalInsightsResponse(BaseModel):
    """Response with dynamically generated insights."""
    success: bool
    insights: Dict[str, Any]
    message: str
    tabs: Optional[List[InsightTab]] = None
    
class SchemaEntity(BaseModel):
    """Represents a discovered entity in the database."""
    name: str
    type: str
    table_name: str
    schema_name: Optional[str] = None
    columns: List[Dict[str, Any]]
    row_count: int
    relationships: List[Dict[str, Any]] = []
    data_patterns: Dict[str, Any] = {}
    
class VisualizationConfig(BaseModel):
    """Dynamic visualization configuration."""
    type: str
    title: str
    data: List[Dict[str, Any]]
    options: Dict[str, Any] = {}
    column_mappings: Dict[str, str] = {}