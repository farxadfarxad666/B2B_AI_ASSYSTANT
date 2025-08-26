from pydantic import BaseModel, field_validator, model_validator
from typing import Optional
from uuid import UUID
from datetime import datetime
from shared.constants import DatabaseType


class TestConnectionRequest(BaseModel):
    database_type: DatabaseType
    host: str
    port: int
    database: Optional[str] = None
    database_name: Optional[str] = None
    username: str
    password: str
    schema: Optional[str] = None
    ssl_enabled: Optional[bool] = False
    
    @model_validator(mode='before')
    def validate_database_field(cls, values):
        database = values.get('database')
        database_name = values.get('database_name')
        
        if not database and database_name:
            values['database'] = database_name
        elif not database and not database_name:
            raise ValueError('Either database or database_name must be provided')
            
        return values


class ConnectionRequest(BaseModel):
    name: str
    database_type: DatabaseType
    host: str
    port: int
    database: Optional[str] = None
    database_name: Optional[str] = None
    username: str
    password: str
    schema: Optional[str] = None
    ssl_enabled: Optional[bool] = False
    
    @field_validator('port')
    def validate_port(cls, v):
        if not 1 <= v <= 65535:
            raise ValueError('Port must be between 1 and 65535')
        return v
    
    @model_validator(mode='before')
    def validate_database_field(cls, values):
        database = values.get('database')
        database_name = values.get('database_name')
        
        if not database and database_name:
            values['database'] = database_name
        elif not database and not database_name:
            raise ValueError('Either database or database_name must be provided')
            
        return values


class ConnectionResponse(BaseModel):
    id: UUID
    tenant_id: Optional[UUID]
    name: str
    database_type: str
    host: str
    port: int
    database_name: str
    username: str
    is_active: bool
    status: str
    last_scan_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class TestConnectionResponse(BaseModel):
    success: bool
    message: str
    connection_time_ms: Optional[int] = None
    database_info: Optional[dict] = None