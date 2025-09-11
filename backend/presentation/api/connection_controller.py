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

def require_analyst_or_admin():
    """Decorator to require ANALYST, ADMIN, or SUPER_ADMIN role."""
    def role_checker(current_user: JWTPayload = Depends(get_current_user)):
        user_role = UserRole(current_user.role if current_user.role else "viewer")
        
        if user_role not in [UserRole.ANALYST, UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions - requires ANALYST, ADMIN, or SUPER_ADMIN role"
            )
        return current_user
    return role_checker


@connection_router.post("/test", response_model=TestConnectionResponse)
async def test_connection(
    request: TestConnectionRequest,
    current_user: JWTPayload = Depends(require_analyst_or_admin()),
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


@connection_router.post("/{connection_id}/test", response_model=TestConnectionResponse)
async def test_existing_connection(
    connection_id: UUID,
    current_user: JWTPayload = Depends(require_analyst_or_admin()),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Test an existing database connection using stored credentials."""
    try:
        import time
        start_time = time.time()
        
        # Get connection details for response
        connection = await connection_service.get_connection_by_id(connection_id)
        if not connection:
            return TestConnectionResponse(
                success=False,
                message="Connection not found"
            )
        
        # Test the connection
        is_valid = await connection_service.test_existing_connection(connection_id)
        
        # Calculate response time
        end_time = time.time()
        connection_time_ms = int((end_time - start_time) * 1000)
        
        # Build database info
        database_info = {
            "host": f"{connection.host}:{connection.port}",
            "database": connection.database_name,
            "user": connection.username,
            "type": connection.database_type.value if hasattr(connection.database_type, 'value') else connection.database_type
        }
        
        return TestConnectionResponse(
            success=is_valid,
            message="Connection established successfully! 🎉" if is_valid else "Connection failed ❌",
            connection_time_ms=connection_time_ms,
            database_info=database_info if is_valid else None
        )
        
    except Exception as e:
        logger.error("Existing connection test failed", connection_id=connection_id, error=str(e))
        return TestConnectionResponse(
            success=False,
            message=f"Connection test failed: {str(e)}"
        )


@connection_router.get("/{connection_id}/schema")
async def get_connection_schema(
    connection_id: UUID,
    current_user: JWTPayload = Depends(get_current_user),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Get database schema information for a connection."""
    try:
        schema_info = await connection_service.get_schema_info(connection_id)
        return {"schemas": schema_info}
        
    except Exception as e:
        logger.error("Get connection schema failed", connection_id=connection_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve schema information"
        )


@connection_router.get("/{connection_id}/tables/{schema_name}/{table_name}/sample")
async def get_table_sample_data(
    connection_id: UUID,
    schema_name: str,
    table_name: str,
    current_user: JWTPayload = Depends(get_current_user),
    connection_service: ConnectionService = Depends(get_connection_service),
    limit: int = 5
):
    """Get sample data from a specific table."""
    try:
        sample_data = await connection_service.get_table_sample_data(
            connection_id, schema_name, table_name, limit
        )
        return {"data": sample_data}
        
    except Exception as e:
        logger.error("Get table sample data failed", 
                    connection_id=connection_id, 
                    table=f"{schema_name}.{table_name}",
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve sample data"
        )


@connection_router.post("/", response_model=ConnectionResponse)
async def create_connection(
    request: ConnectionRequest,
    current_user: JWTPayload = Depends(require_analyst_or_admin()),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Create a new database connection."""
    try:
        tenant_id = current_user.tenant_id
        
        # For super_admin users with no tenant_id, use a special system UUID
        if tenant_id is None and current_user.role == "super_admin":
            from uuid import uuid4
            tenant_id = uuid4()  # Generate a unique tenant_id for system connections
        
        # Create appropriate connection based on database type
        connection_data = {
            "database_type": request.database_type,
            "mongodb_connection_string": request.mongodb_connection_string,
            "mongodb_auth_database": request.mongodb_auth_database,
            "supabase_url": request.supabase_url,
            "supabase_key": request.supabase_key,
        }
        
        # For traditional databases
        if request.database_type not in ['mongodb', 'supabase', 'excel']:
            connection_data.update({
                "host": request.host,
                "port": request.port,
                "database": request.database,
                "username": request.username,
                "password": request.password,
                "schema": request.schema
            })
        
        db_connection = DatabaseConnection(**connection_data)
        
        customer_connection = await connection_service.create_connection(
            tenant_id=tenant_id,
            name=request.name,
            connection=db_connection,
            mongodb_connection_string=request.mongodb_connection_string,
            mongodb_auth_database=request.mongodb_auth_database,
            supabase_url=request.supabase_url,
            supabase_key=request.supabase_key
        )
        
        return ConnectionResponse(
            id=customer_connection.id,
            tenant_id=customer_connection.tenant_id,
            name=customer_connection.name,
            database_type=customer_connection.database_type.value if hasattr(customer_connection.database_type, 'value') else customer_connection.database_type,
            host=customer_connection.host,
            port=customer_connection.port,
            database_name=customer_connection.database_name,
            username=customer_connection.username,
            is_active=customer_connection.is_active,
            status=customer_connection.status,
            last_scan_at=customer_connection.last_scan_at,
            created_at=customer_connection.created_at,
            updated_at=customer_connection.updated_at,
            mongodb_connection_string=customer_connection.mongodb_connection_string,
            mongodb_auth_database=customer_connection.mongodb_auth_database,
            supabase_url=customer_connection.supabase_url,
            supabase_key=customer_connection.supabase_key,
            excel_file_name=customer_connection.excel_file_name if hasattr(customer_connection, 'excel_file_name') else None,
            excel_file_size=customer_connection.excel_file_size if hasattr(customer_connection, 'excel_file_size') else None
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
        
        # Super admin users (tenant_id is None) can see all connections
        if tenant_id is None and current_user.role == "super_admin":
            connections = await connection_service.get_all_connections()
        else:
            connections = await connection_service.get_tenant_connections(tenant_id)
        
        return [
            ConnectionResponse(
                id=conn.id,
                tenant_id=conn.tenant_id,
                name=conn.name,
                database_type=conn.database_type.value if hasattr(conn.database_type, 'value') else conn.database_type,
                host=conn.host,
                port=conn.port,
                database_name=conn.database_name,
                username=conn.username,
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
    current_user: JWTPayload = Depends(require_analyst_or_admin()),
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
    current_user: JWTPayload = Depends(require_analyst_or_admin()),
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


@connection_router.patch("/{connection_id}/status", response_model=ConnectionResponse)
async def toggle_connection_status(
    connection_id: UUID,
    current_user: JWTPayload = Depends(require_analyst_or_admin()),
    connection_service: ConnectionService = Depends(get_connection_service)
):
    """Toggle the active status of a database connection."""
    try:
        updated_connection = await connection_service.toggle_connection_status(connection_id)
        
        if not updated_connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        return ConnectionResponse(
            id=updated_connection.id,
            tenant_id=updated_connection.tenant_id,
            name=updated_connection.name,
            database_type=updated_connection.database_type.value if hasattr(updated_connection.database_type, 'value') else updated_connection.database_type,
            host=updated_connection.host,
            port=updated_connection.port,
            database_name=updated_connection.database_name,
            username=updated_connection.username,
            is_active=updated_connection.is_active,
            status=updated_connection.status,
            last_scan_at=updated_connection.last_scan_at,
            created_at=updated_connection.created_at,
            updated_at=updated_connection.updated_at,
            mongodb_connection_string=updated_connection.mongodb_connection_string,
            mongodb_auth_database=updated_connection.mongodb_auth_database,
            supabase_url=updated_connection.supabase_url,
            supabase_key=updated_connection.supabase_key,
            excel_file_name=updated_connection.excel_file_name if hasattr(updated_connection, 'excel_file_name') else None,
            excel_file_size=updated_connection.excel_file_size if hasattr(updated_connection, 'excel_file_size') else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Toggle connection status failed", connection_id=connection_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to toggle connection status"
        )