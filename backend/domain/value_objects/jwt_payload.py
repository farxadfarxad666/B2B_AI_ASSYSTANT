from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from uuid import UUID
import uuid


class JWTPayload:
    """JWT Payload value object for consistent token data structure."""
    
    def __init__(
        self,
        user_id: UUID,
        tenant_id: Optional[UUID],  # Optional for super_admin
        email: str,
        role: str,
        jti: Optional[str] = None,
        expires_at: Optional[datetime] = None,
        issued_at: Optional[datetime] = None,
        token_type: str = "access"
    ):
        self.user_id = user_id
        self.tenant_id = tenant_id  # Can be None for super_admin
        self.email = email
        self.role = role
        self.jti = jti or str(uuid.uuid4())
        self.issued_at = issued_at or datetime.now()
        self.expires_at = expires_at
        self.token_type = token_type
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JWT encoding."""
        return {
            "user_id": str(self.user_id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "email": self.email,
            "role": self.role,
            "jti": self.jti,
            "iat": int(self.issued_at.timestamp()),
            "exp": int(self.expires_at.timestamp()) if self.expires_at else None,
            "type": self.token_type
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'JWTPayload':
        """Create from dictionary (JWT decode result)."""
        return cls(
            user_id=UUID(data["user_id"]),
            tenant_id=UUID(data["tenant_id"]) if data.get("tenant_id") else None,
            email=data["email"],
            role=data["role"],
            jti=data.get("jti"),
            expires_at=datetime.fromtimestamp(data["exp"]) if data.get("exp") else None,
            issued_at=datetime.fromtimestamp(data["iat"]) if data.get("iat") else None,
            token_type=data.get("type", "access")
        )
    
    def create_access_token_payload(self, expires_in_minutes: int = 30) -> 'JWTPayload':
        """Create access token payload with expiration."""
        return JWTPayload(
            user_id=self.user_id,
            tenant_id=self.tenant_id,
            email=self.email,
            role=self.role,
            expires_at=datetime.now() + timedelta(minutes=expires_in_minutes),
            token_type="access"
        )
    
    def create_refresh_token_payload(self, expires_in_days: int = 30) -> 'JWTPayload':
        """Create refresh token payload with expiration."""
        return JWTPayload(
            user_id=self.user_id,
            tenant_id=self.tenant_id,
            email=self.email,
            role=self.role,
            expires_at=datetime.now() + timedelta(days=expires_in_days),
            token_type="refresh"
        )