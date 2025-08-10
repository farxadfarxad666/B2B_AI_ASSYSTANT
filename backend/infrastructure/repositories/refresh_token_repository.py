from datetime import datetime
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from domain.entities.refresh_token import RefreshToken
from infrastructure.database.models.refresh_token_model import RefreshTokenModel
import structlog

logger = structlog.get_logger()


class RefreshTokenRepository:
    """Repository for refresh token persistence."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, refresh_token: RefreshToken) -> RefreshToken:
        """Create a new refresh token."""
        try:
            db_token = RefreshTokenModel(
                id=refresh_token.id,
                user_id=refresh_token.user_id,
                jti=refresh_token.jti,
                expires_at=refresh_token.expires_at,
                is_revoked=refresh_token.is_revoked,
                revoked_at=refresh_token.revoked_at,
                created_at=refresh_token.created_at,
                updated_at=refresh_token.updated_at
            )
            
            self.session.add(db_token)
            await self.session.commit()
            await self.session.refresh(db_token)
            
            logger.info("Refresh token created in database", token_id=refresh_token.id, jti=refresh_token.jti)
            return refresh_token
            
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to create refresh token", token_id=refresh_token.id, error=str(e))
            raise
    
    async def get_by_id(self, token_id: UUID) -> Optional[RefreshToken]:
        """Get refresh token by ID."""
        try:
            query = select(RefreshTokenModel).where(RefreshTokenModel.id == token_id)
            result = await self.session.execute(query)
            db_token = result.scalar_one_or_none()
            
            if db_token:
                return self._to_domain_entity(db_token)
            return None
            
        except Exception as e:
            logger.error("Failed to get refresh token by ID", token_id=token_id, error=str(e))
            raise
    
    async def get_by_jti(self, jti: str) -> Optional[RefreshToken]:
        """Get refresh token by JTI."""
        try:
            query = select(RefreshTokenModel).where(RefreshTokenModel.jti == jti)
            result = await self.session.execute(query)
            db_token = result.scalar_one_or_none()
            
            if db_token:
                return self._to_domain_entity(db_token)
            return None
            
        except Exception as e:
            logger.error("Failed to get refresh token by JTI", jti=jti, error=str(e))
            raise
    
    async def get_active_tokens_for_user(self, user_id: UUID) -> List[RefreshToken]:
        """Get all active (non-revoked, non-expired) refresh tokens for a user."""
        try:
            current_time = datetime.utcnow()
            query = select(RefreshTokenModel).where(
                RefreshTokenModel.user_id == user_id,
                RefreshTokenModel.is_revoked == False,
                RefreshTokenModel.expires_at > current_time
            )
            result = await self.session.execute(query)
            db_tokens = result.scalars().all()
            
            return [self._to_domain_entity(db_token) for db_token in db_tokens]
            
        except Exception as e:
            logger.error("Failed to get active tokens for user", user_id=user_id, error=str(e))
            raise
    
    async def update(self, refresh_token: RefreshToken) -> RefreshToken:
        """Update an existing refresh token."""
        try:
            query = update(RefreshTokenModel).where(
                RefreshTokenModel.id == refresh_token.id
            ).values(
                is_revoked=refresh_token.is_revoked,
                revoked_at=refresh_token.revoked_at,
                updated_at=refresh_token.updated_at
            )
            
            await self.session.execute(query)
            await self.session.commit()
            
            logger.info("Refresh token updated", token_id=refresh_token.id, jti=refresh_token.jti)
            return refresh_token
            
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to update refresh token", token_id=refresh_token.id, error=str(e))
            raise
    
    async def delete_expired_tokens(self) -> int:
        """Delete all expired refresh tokens."""
        try:
            current_time = datetime.utcnow()
            query = delete(RefreshTokenModel).where(
                RefreshTokenModel.expires_at <= current_time
            )
            
            result = await self.session.execute(query)
            await self.session.commit()
            
            deleted_count = result.rowcount
            logger.info("Expired refresh tokens deleted", count=deleted_count)
            return deleted_count
            
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to delete expired tokens", error=str(e))
            raise
    
    async def delete_by_user_id(self, user_id: UUID) -> int:
        """Delete all refresh tokens for a user."""
        try:
            query = delete(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
            result = await self.session.execute(query)
            await self.session.commit()
            
            deleted_count = result.rowcount
            logger.info("User refresh tokens deleted", user_id=user_id, count=deleted_count)
            return deleted_count
            
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to delete user tokens", user_id=user_id, error=str(e))
            raise
    
    def _to_domain_entity(self, db_token: RefreshTokenModel) -> RefreshToken:
        """Convert database model to domain entity."""
        return RefreshToken(
            id=db_token.id,
            user_id=db_token.user_id,
            jti=db_token.jti,
            expires_at=db_token.expires_at,
            is_revoked=db_token.is_revoked,
            revoked_at=db_token.revoked_at,
            created_at=db_token.created_at,
            updated_at=db_token.updated_at
        )