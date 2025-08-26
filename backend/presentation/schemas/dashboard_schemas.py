from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID


class CollectionResponse(BaseModel):
    id: int
    name: str
    owner_user_id: UUID
    is_personal: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CreateDashboardRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    collection_id: int


class DashboardResponse(BaseModel):
    id: int
    name: str
    collection_id: int
    owner_user_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class CreateCardRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    collection_id: int
    datasource_id: str
    sql: str
    params: Optional[Dict[str, Any]] = None
    viz_spec: Dict[str, Any]
    nl_prompt: Optional[str] = None


class CardResponse(BaseModel):
    id: int
    name: str
    collection_id: int
    owner_user_id: UUID
    datasource_id: str
    sql: str
    params: Optional[Dict[str, Any]] = None
    viz_spec: Dict[str, Any]
    nl_prompt: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class LayoutRequest(BaseModel):
    w: int = Field(default=6, ge=1, le=12)
    h: int = Field(default=8, ge=1)
    x: Optional[int] = Field(default=None, description="Auto-positioned if not provided")
    y: Optional[int] = Field(default=None, description="Auto-positioned if not provided")


class AddTileRequest(BaseModel):
    card_id: int
    layout: Optional[LayoutRequest] = None


class TileResponse(BaseModel):
    id: int
    dashboard_id: int
    card_id: int
    layout_x: int
    layout_y: int
    layout_w: int
    layout_h: int
    created_at: datetime

    class Config:
        from_attributes = True


class RunCardRequest(BaseModel):
    params: Optional[Dict[str, Any]] = None


class RunCardResponse(BaseModel):
    columns: List[str]
    rows: List[List[Any]]
    viz_spec: Dict[str, Any]


class VizSpecResponse(BaseModel):
    kind: str = "chart_result"
    viz_spec: Dict[str, Any]
    preview_data: Dict[str, Any]
    actions: List[str] = ["save_as_card", "add_to_dashboard"]