from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.connection_repository import ConnectionRepository
from services.connection_service import ConnectionService
from domain.value_objects.database_connection import DatabaseConnection
from presentation.schemas.connection_schemas import (
    ConnectionRequest, 
    ConnectionResponse, 
    TestConnectionRequest, 
    TestConnectionResponse
)
from presentation.api.auth_controller import get_current_user
from shared.constants import UserRole
from domain.value_objects.jwt_payload import JWTPayload
from typing import List
from uuid import UUID
import structlog

logger = structlog.get_logger()
connection_router = APIRouter(prefix="/connections", tags=["connections"])


async def get_connection_service(db: AsyncSession = Depends(get_internal_db)) -> ConnectionService:
    """Dependency to get connection service."""
    connection_repo = ConnectionRepository(db)
    return ConnectionService(connection_repo)


def require_role(required_role: UserRole):
    """Decorator to require specific user role."""
    def role_checker(current_user: JWTPayload = Depends(get_current_user)):
        user_role = UserRole(current_user.role if current_user.role else "viewer")
        role_hierarchy = {UserRole.VIEWER: 1, UserRole.ANALYST: 2, UserRole.ADMIN: 3}
        
        if role_hierarchy.get(user_role, 0) < role_hierarchy.get(required_role, 0):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return current_user
    return role_checker


@connection_router.post("/test", response_model=TestConnectionResponse)
async def test_connection(
    request: TestConnectionRequest,
    current_user: JWTPayload = Depends(require_role(UserRole.ANALYST)),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Test database connection without saving it."""
    try:
        db_connection = DatabaseConnection(
            database_type=request.database_type,
            host=request.host,
            port=request.port,
            database=request.database,
            username=request.username,
            password=request.password,
            schema=request.schema
        )
        
        is_valid = await connection_service.test_connection(db_connection)
        
        return TestConnectionResponse(
            success=is_valid,
            message="Connection successful" if is_valid else "Connection failed"
        )
        
    except Exception as e:
        logger.error("Connection test failed", error=str(e))
        return TestConnectionResponse(
            success=False,
            message=f"Connection test failed: {str(e)}"
        )


@connection_router.post("/", response_model=ConnectionResponse)
async def create_connection(
    request: ConnectionRequest,
    current_user: JWTPayload = Depends(require_role(UserRole.ANALYST)),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Create a new database connection."""
    try:
        tenant_id = current_user.tenant_id
        
        db_connection = DatabaseConnection(
            database_type=request.database_type,
            host=request.host,
            port=request.port,
            database=request.database,
            username=request.username,
            password=request.password,
            schema=request.schema
        )
        
        customer_connection = await connection_service.create_connection(
            tenant_id=tenant_id,
            name=request.name,
            connection=db_connection
        )
        
        return ConnectionResponse(
            id=customer_connection.id,
            tenant_id=customer_connection.tenant_id,
            name=customer_connection.name,
            database_type=customer_connection.database_type.value,
            is_active=customer_connection.is_active,
            status=customer_connection.status,
            last_scan_at=customer_connection.last_scan_at,
            created_at=customer_connection.created_at,
            updated_at=customer_connection.updated_at
        )
        
    except Exception as e:
        logger.error("Create connection failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create connection: {str(e)}"
        )


@connection_router.get("/", response_model=List[ConnectionResponse])
async def list_connections(
    current_user: JWTPayload = Depends(get_current_user),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """List all connections for current tenant."""
    try:
        tenant_id = current_user.tenant_id
        connections = await connection_service.get_tenant_connections(tenant_id)
        
        return [
            ConnectionResponse(
                id=conn.id,
                tenant_id=conn.tenant_id,
                name=conn.name,
                database_type=conn.database_type.value if hasattr(conn.database_type, 'value') else conn.database_type,
                is_active=conn.is_active,
                status=conn.status,
                last_scan_at=conn.last_scan_at,
                created_at=conn.created_at,
                updated_at=conn.updated_at
            )
            for conn in connections
        ]
        
    except Exception as e:
        logger.error("List connections failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve connections"
        )


@connection_router.delete("/{connection_id}")
async def delete_connection(
    connection_id: UUID,
    current_user: JWTPayload = Depends(require_role(UserRole.ANALYST)),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Delete a database connection."""
    try:
        success = await connection_service.delete_connection(connection_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        return {"message": "Connection deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Delete connection failed", connection_id=connection_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete connection"
        )


@connection_router.post("/{connection_id}/scan")
async def scan_connection_schema(
    connection_id: UUID,
    current_user: JWTPayload = Depends(require_role(UserRole.ANALYST)),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Trigger schema scan for a connection."""
    try:
        # This would typically trigger a background job
        await connection_service.scan_schema(connection_id)
        
        return {"message": "Schema scan initiated", "connection_id": connection_id}
        
    except Exception as e:
        logger.error("Schema scan failed", connection_id=connection_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initiate schema scan"
        )