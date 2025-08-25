from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class WebhookPayload(BaseModel):
    """Schema for data sent to n8n webhook"""
    tenant_id: str = Field(..., description="Tenant identifier")
    query_id: str = Field(..., description="Query identifier")
    status: str = Field(..., description="Query status (success, failed, processing)")
    row_count: Optional[int] = Field(None, description="Number of rows returned")
    preview_url: Optional[str] = Field(None, description="URL to preview the results")
    event: str = Field(default="query_completed", description="Event type")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.now, description="Event timestamp")


class WebhookResponse(BaseModel):
    """Schema for response from n8n webhook"""
    ok: bool = Field(..., description="Whether the webhook call was successful")
    stored: Optional[str] = Field(None, description="Identifier of stored data")
    message: Optional[str] = Field(None, description="Response message")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")


class WebhookConfig(BaseModel):
    """Configuration for n8n webhook"""
    webhook_url: str = Field(..., description="n8n webhook URL")
    enabled: bool = Field(default=True, description="Whether webhook is enabled")
    retry_count: int = Field(default=3, description="Number of retry attempts")
    timeout: int = Field(default=30, description="Timeout in seconds")
    headers: Optional[Dict[str, str]] = Field(None, description="Additional headers") 