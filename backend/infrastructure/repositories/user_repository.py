from datetime import datetime
from typing import Optional, List
from uuid import UUID
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from domain.entities.user import User
from domain.value_objects.password import Password
from infrastructure.database.models.user_model import UserModel
from shared.constants import UserRole
import structlog

logger = structlog.get_logger()


class UserRepository:
    """Repository for user persistence operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(
        self,
        tenant_id: UUID,
        email: str,
        password: Password,
        full_name: str,
        role: UserRole = UserRole.VIEWER,
        is_active: bool = True
    ) -> User:
        """Create a new user."""
        try:
            user = User(
                tenant_id=tenant_id,
                email=email,
                password=password,
                full_name=full_name,
                role=role,
                is_active=is_active
            )
            
            db_user = UserModel(
                id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                hashed_password=user.password.hashed_password,
                full_name=user.full_name,
                role=user.role.value,
                is_active=user.is_active,
                last_login=user.last_login.replace(tzinfo=None) if user.last_login else None,
                created_at=user.created_at.replace(tzinfo=None) if user.created_at else None,
                updated_at=user.updated_at.replace(tzinfo=None) if user.updated_at else None
            )
            
            self.session.add(db_user)
            await self.session.commit()
            await self.session.refresh(db_user)
            
            logger.info("User created", user_id=user.id, email=email)
            return user
            
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to create user", email=email, error=str(e))
            raise
    
    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        try:
            query = select(UserModel).where(UserModel.id == user_id)
            result = await self.session.execute(query)
            db_user = result.scalar_one_or_none()
            
            if db_user:
                return self._to_domain_entity(db_user)
            return None
            
        except Exception as e:
            logger.error("Failed to get user by ID", user_id=user_id, error=str(e))
            raise
    
    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email."""
        try:
            query = select(UserModel).where(UserModel.email == email)
            result = await self.session.execute(query)
            db_user = result.scalar_one_or_none()
            
            if db_user:
                return self._to_domain_entity(db_user)
            return None
            
        except Exception as e:
            logger.error("Failed to find user by email", email=email, error=str(e))
            raise
    
    async def get_by_tenant(self, tenant_id: UUID) -> List[User]:
        """Get all users for a tenant."""
        try:
            query = select(UserModel).where(UserModel.tenant_id == tenant_id)
            result = await self.session.execute(query)
            db_users = result.scalars().all()
            
            return [self._to_domain_entity(db_user) for db_user in db_users]
            
        except Exception as e:
            logger.error("Failed to get users by tenant", tenant_id=tenant_id, error=str(e))
            raise
    
    async def update(self, user: User) -> User:
        """Update an existing user."""
        try:
            # Convert timezone-aware datetimes to naive for PostgreSQL TIMESTAMP WITHOUT TIME ZONE
            last_login = user.last_login.replace(tzinfo=None) if user.last_login and user.last_login.tzinfo else user.last_login
            updated_at = user.updated_at.replace(tzinfo=None) if user.updated_at and user.updated_at.tzinfo else user.updated_at
            
            query = update(UserModel).where(UserModel.id == user.id).values(
                email=user.email,
                hashed_password=user.password.hashed_password,
                full_name=user.full_name,
                role=user.role.value,
                is_active=user.is_active,
                last_login=last_login,
                updated_at=updated_at
            )
            
            await self.session.execute(query)
            await self.session.commit()
            
            logger.info("User updated", user_id=user.id)
            return user
            
        except Exception as e:
            await self.session.rollback()
            logger.error("Failed to update user", user_id=user.id, error=str(e))
            raise
    
    async def delete(self, user_id: UUID) -> bool:
        """Delete a user (soft delete by deactivating)."""
        try:
            user = await self.get_by_id(user_id)
            if not user:
                return False
            
            user.deactivate()
            await self.update(user)
            
            logger.info("User deactivated", user_id=user_id)
            return True
            
        except Exception as e:
            logger.error("Failed to delete user", user_id=user_id, error=str(e))
            raise
    
    def _to_domain_entity(self, db_user: UserModel) -> User:
        """Convert database model to domain entity."""
        password = Password.create_from_hash(db_user.hashed_password, "")
        
        return User(
            id=db_user.id,
            tenant_id=db_user.tenant_id,
            email=db_user.email,
            password=password,
            full_name=db_user.full_name,
            role=UserRole(db_user.role),
            is_active=db_user.is_active,
            last_login=db_user.last_login,
            created_at=db_user.created_at,
            updated_at=db_user.updated_at
        )