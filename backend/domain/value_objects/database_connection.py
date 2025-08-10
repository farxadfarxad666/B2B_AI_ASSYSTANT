from pydantic import BaseModel, validator
from shared.constants import DatabaseType
from typing import Optional


class DatabaseConnection(BaseModel):
    """Value object representing database connection parameters."""
    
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
    
    @validator('host')
    def validate_host(cls, v):
        if not v or not v.strip():
            raise ValueError('Host cannot be empty')
        return v.strip()
    
    @validator('database', 'username')
    def validate_required_fields(cls, v):
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()
    
    class Config:
        frozen = True  # Make it immutable