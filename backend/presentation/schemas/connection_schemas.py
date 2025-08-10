from pydantic import BaseModel, validator
from typing import Optional
from uuid import UUID
from datetime import datetime
from shared.constants import DatabaseType


class TestConnectionRequest(BaseModel):
    database_type: DatabaseType
    host: str
    port: int
    database: str
    username: str
    password: str
    schema: Optional[str] = None


class ConnectionRequest(BaseModel):
    name: str
    database_type: DatabaseType
    host: str
    port: int
    database: str
    username: str
    password: str
    schema: Optional[str] = None
    
    @validator('port')
    def validate_port(cls, v):
        if not 1 <= v <= 65535:
            raise ValueError('Port must be between 1 and 65535')
        return v


class ConnectionResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    name: str
    database_type: str
    is_active: bool
    status: str
    last_scan_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class TestConnectionResponse(BaseModel):
    success: bool
    message: str