"""
Configuration settings for the AI Data Analyst Assistant
"""

from decouple import config
from typing import Optional

class Settings:
    """Application settings"""
    
    # API Configuration
    API_HOST: str = config("API_HOST", default="0.0.0.0")
    API_PORT: int = config("API_PORT", default=8000, cast=int)
    DEBUG: bool = config("DEBUG", default=True, cast=bool)
    
    # Database Configuration (to be implemented)
    DATABASE_URL: Optional[str] = config("DATABASE_URL", default=None)
    POSTGRES_HOST: Optional[str] = config("POSTGRES_HOST", default=None)
    POSTGRES_PORT: Optional[int] = config("POSTGRES_PORT", default=5432, cast=int)
    POSTGRES_USER: Optional[str] = config("POSTGRES_USER", default=None)
    POSTGRES_PASSWORD: Optional[str] = config("POSTGRES_PASSWORD", default=None)
    POSTGRES_DB: Optional[str] = config("POSTGRES_DB", default=None)
    
    # AI/LLM Configuration (to be implemented)
    OPENAI_API_KEY: Optional[str] = config("OPENAI_API_KEY", default=None)
    ANTHROPIC_API_KEY: Optional[str] = config("ANTHROPIC_API_KEY", default=None)
    
    # Security
    SECRET_KEY: str = config("SECRET_KEY", default="your-secret-key-here")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

settings = Settings()