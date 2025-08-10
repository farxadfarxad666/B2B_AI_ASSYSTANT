from datetime import datetime, timedelta
from uuid import UUID, uuid4
from typing import Optional


class RefreshToken:
    """RefreshToken domain entity - represents a JWT refresh token with revocation capabilities."""
    
    def __init__(
        self,
        user_id: UUID,
        jti: str,
        expires_at: datetime,
        id: Optional[UUID] = None,
        is_revoked: bool = False,
        revoked_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.user_id = user_id
        self.jti = jti  # JWT ID for token identification
        self.expires_at = expires_at
        self.is_revoked = is_revoked
        self.revoked_at = revoked_at
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    def revoke(self):
        """Revoke the refresh token."""
        self.is_revoked = True
        self.revoked_at = datetime.now()
        self.updated_at = datetime.now()
    
    def is_expired(self) -> bool:
        """Check if the refresh token has expired."""
        return datetime.now() > self.expires_at
    
    def is_valid(self) -> bool:
        """Check if the refresh token is valid (not revoked and not expired)."""
        return not self.is_revoked and not self.is_expired()
    
    @classmethod
    def create_for_user(cls, user_id: UUID, jti: str, expires_in_days: int = 30) -> 'RefreshToken':
        """Create a new refresh token for a user."""
        expires_at = datetime.now() + timedelta(days=expires_in_days)
        return cls(
            user_id=user_id,
            jti=jti,
            expires_at=expires_at
        )