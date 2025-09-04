from pydantic import BaseModel, field_validator, model_validator
from shared.constants import DatabaseType
from typing import Optional


class DatabaseConnection(BaseModel):
    """Value object representing database connection parameters."""
    
    database_type: DatabaseType
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    schema: Optional[str] = None
    # MongoDB specific
    mongodb_connection_string: Optional[str] = None
    mongodb_auth_database: Optional[str] = None
    # Supabase specific
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None
    
    @field_validator('port')
    @classmethod
    def validate_port(cls, v):
        if v is not None and not 1 <= v <= 65535:
            raise ValueError('Port must be between 1 and 65535')
        return v
    
    @model_validator(mode='before')
    @classmethod
    def validate_connection_fields(cls, values):
        database_type = values.get('database_type')
        
        # MongoDB validation
        if database_type == DatabaseType.MONGODB:
            if not values.get('mongodb_connection_string'):
                raise ValueError('MongoDB connection string is required')
        # Supabase validation
        elif database_type == DatabaseType.SUPABASE:
            if not values.get('supabase_url') and not values.get('supabase_key'):
                raise ValueError('Either Supabase URL or API key is required')
        # Traditional database validation
        elif database_type not in [DatabaseType.EXCEL]:
            required_fields = ['host', 'port', 'database', 'username']
            missing_fields = [f for f in required_fields if not values.get(f)]
            if missing_fields:
                raise ValueError(f"Required fields for {database_type}: {', '.join(missing_fields)}")
        
        return values
    
    class Config:
        frozen = True  # Make it immutable