"""
Tenant/Organization Schema Definitions
"""

from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class TenantCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Organization name")
    description: Optional[str] = Field(None, max_length=1000, description="Organization description")


class TenantUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Organization name")
    description: Optional[str] = Field(None, max_length=1000, description="Organization description")
    is_active: Optional[bool] = Field(None, description="Organization active status")


class TenantResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    created_by: UUID
    
    class Config:
        from_attributes = True


class TenantListResponse(BaseModel):
    tenants: list[TenantResponse]
    total: int
    
    
class CreateOrganizationRequest(BaseModel):
    """Simplified request for creating organization during registration"""
    name: str = Field(..., min_length=1, max_length=255, description="Organization name")
    description: Optional[str] = Field(None, max_length=500, description="Organization description")


class OrganizationOption(BaseModel):
    """For dropdown/selection UI"""
    id: UUID
    name: str
    description: Optional[str]