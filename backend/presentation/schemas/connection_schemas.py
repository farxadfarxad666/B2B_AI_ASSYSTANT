from pydantic import BaseModel, field_validator, model_validator
from typing import Optional
from uuid import UUID
from datetime import datetime
from shared.constants import DatabaseType


class TestConnectionRequest(BaseModel):
    database_type: DatabaseType
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    schema: Optional[str] = None
    ssl_enabled: Optional[bool] = False
    # MongoDB specific
    mongodb_connection_string: Optional[str] = None
    mongodb_auth_database: Optional[str] = None
    # Supabase specific
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None
    
    @model_validator(mode='before')
    def validate_database_field(cls, values):
        database_type = values.get('database_type')
        
        # MongoDB validation
        if database_type == 'mongodb':
            if not values.get('mongodb_connection_string'):
                raise ValueError('MongoDB connection string is required')
            return values
        
        # Supabase validation
        if database_type == 'supabase':
            if not values.get('supabase_url') and not values.get('supabase_key'):
                raise ValueError('Either Supabase URL or API key is required')
            return values
        
        # Traditional database validation
        database = values.get('database')
        database_name = values.get('database_name')
        
        if not database and database_name:
            values['database'] = database_name
        elif not database and not database_name and database_type not in ['mongodb', 'supabase', 'excel']:
            raise ValueError('Either database or database_name must be provided')
            
        return values


class ConnectionRequest(BaseModel):
    name: str
    database_type: DatabaseType
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    schema: Optional[str] = None
    ssl_enabled: Optional[bool] = False
    # MongoDB specific
    mongodb_connection_string: Optional[str] = None
    mongodb_auth_database: Optional[str] = None
    # Supabase specific
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None
    # Excel specific (handled via file upload typically)
    excel_file: Optional[bytes] = None
    
    @field_validator('port')
    def validate_port(cls, v):
        if v is not None and not 1 <= v <= 65535:
            raise ValueError('Port must be between 1 and 65535')
        return v
    
    @model_validator(mode='before')
    def validate_database_field(cls, values):
        database_type = values.get('database_type')
        
        # MongoDB validation
        if database_type == 'mongodb':
            if not values.get('mongodb_connection_string'):
                raise ValueError('MongoDB connection string is required')
            return values
        
        # Supabase validation
        if database_type == 'supabase':
            if not values.get('supabase_url') and not values.get('supabase_key'):
                raise ValueError('Either Supabase URL or API key is required')
            return values
        
        # Traditional database validation
        database = values.get('database')
        database_name = values.get('database_name')
        
        if not database and database_name:
            values['database'] = database_name
        elif not database and not database_name and database_type not in ['mongodb', 'supabase', 'excel']:
            raise ValueError('Either database or database_name must be provided')
            
        return values


class ConnectionResponse(BaseModel):
    id: UUID
    tenant_id: Optional[UUID]
    name: str
    database_type: str
    host: Optional[str]
    port: Optional[int]
    database_name: Optional[str]
    username: Optional[str]
    is_active: bool
    status: str
    last_scan_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    # MongoDB specific
    mongodb_connection_string: Optional[str] = None
    mongodb_auth_database: Optional[str] = None
    # Supabase specific
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None
    # Excel specific
    excel_file_name: Optional[str] = None
    excel_file_size: Optional[int] = None


class TestConnectionResponse(BaseModel):
    success: bool
    message: str
    connection_time_ms: Optional[int] = None
    database_info: Optional[dict] = None