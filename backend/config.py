from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Application
    app_name: str = "AI Data Analyst Assistant"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Internal Database (Neon) - for application metadata
    internal_database_url: str
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # Security
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    
    # Encryption key for customer database credentials
    encryption_key: str
    
    # LLM Configuration
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    
    # File Storage
    minio_endpoint: Optional[str] = None
    minio_access_key: Optional[str] = None
    minio_secret_key: Optional[str] = None
    minio_bucket_name: str = "ai-analyst-exports"
    
    # Query Limits
    max_query_timeout: int = 300  # 5 minutes
    max_result_rows: int = 10000
    max_query_complexity_score: int = 100
    
    # n8n Webhook Configuration
    n8n_webhook_url: str = "https://riadsultanov.app.n8n.cloud/webhook/296540a4-aca7-4c6a-a5a8-384decc4b624"
    n8n_webhook_token: Optional[str] = None
    webhook_enabled: bool = False  # Disabled temporarily - n8n workspace offline
    webhook_retry_count: int = 3
    webhook_timeout: int = 30
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore extra fields from environment


settings = Settings()