from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from uuid import UUID


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: UUID
    tenant_id: Optional[UUID]  # Optional for super_admin
    email: str
    full_name: Optional[str]
    role: str


class RegisterRequest(BaseModel):
    tenant_id: UUID
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    full_name: str
    role: Optional[str] = "viewer"


class RegisterWithOrganizationRequest(BaseModel):
    # User details
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    full_name: str
    role: Optional[str] = "viewer"
    
    # Organization details
    organization_name: str = Field(..., min_length=1, max_length=255, description="Organization name")
    organization_description: Optional[str] = Field(None, max_length=500, description="Organization description")


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LogoutRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, description="New password must be at least 8 characters")
    logout_all_devices: bool = True


class UserResponse(BaseModel):
    id: UUID
    tenant_id: Optional[UUID]  # Optional for super_admin
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    
    class Config:
        from_attributes = True