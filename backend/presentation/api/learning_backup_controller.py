"""
AI Learning Backup Management API
Endpoints for managing learning data backups and versions
"""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from typing import Dict, List, Optional
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel

from services.ai_intelligence import (
    LearningPersistenceService,
    LearningBackupScheduler
)
from utils.auth import get_current_user, get_current_admin_user
from shared.constants.user_roles import UserRole
import structlog

logger = structlog.get_logger()
router = APIRouter(prefix="/api/v1/learning/backup", tags=["Learning Backup"])

# Initialize services
persistence_service = LearningPersistenceService()
backup_scheduler = LearningBackupScheduler(persistence_service)


# Request/Response Models
class CreateBackupRequest(BaseModel):
    tenant_id: UUID
    description: Optional[str] = "Manual backup"
    retention_days: Optional[int] = 30


class RestoreBackupRequest(BaseModel):
    tenant_id: UUID
    backup_id: str
    create_new_version: Optional[bool] = True


class CreateVersionRequest(BaseModel):
    tenant_id: UUID
    description: Optional[str] = "Manual version"
    parent_version: Optional[str] = None


class RollbackRequest(BaseModel):
    tenant_id: UUID
    version_id: str


class BackupResponse(BaseModel):
    success: bool
    backup_id: Optional[str] = None
    version_id: Optional[str] = None
    size_bytes: Optional[int] = None
    created_at: Optional[datetime] = None
    message: Optional[str] = None


class VersionResponse(BaseModel):
    version_id: str
    version_number: int
    created_at: datetime
    description: str
    is_active: bool
    data_hash: str


@router.on_event("startup")
async def startup():
    """Initialize services on startup"""
    await persistence_service.initialize()
    await backup_scheduler.initialize()
    logger.info("Learning backup services initialized")


@router.post("/create", response_model=BackupResponse)
async def create_backup(
    request: CreateBackupRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Create a backup of learning data for a tenant"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(request.tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        # Create version first
        version = await persistence_service.create_version(
            tenant_id=request.tenant_id,
            description=request.description
        )
        
        # Create backup
        backup = await persistence_service.create_backup(
            tenant_id=request.tenant_id,
            version_id=version.version_id,
            retention_days=request.retention_days
        )
        
        return BackupResponse(
            success=True,
            backup_id=backup.backup_id,
            version_id=version.version_id,
            size_bytes=backup.size_bytes,
            created_at=backup.created_at,
            message=f"Backup created successfully"
        )
        
    except Exception as e:
        logger.error(f"Failed to create backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/restore", response_model=BackupResponse)
async def restore_backup(
    request: RestoreBackupRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Restore learning data from a backup"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(request.tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        success = await persistence_service.restore_from_backup(
            tenant_id=request.tenant_id,
            backup_id=request.backup_id,
            create_new_version=request.create_new_version
        )
        
        if success:
            return BackupResponse(
                success=True,
                message=f"Successfully restored from backup {request.backup_id}"
            )
        else:
            raise HTTPException(status_code=500, detail="Restore failed")
        
    except Exception as e:
        logger.error(f"Failed to restore backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/version/create", response_model=VersionResponse)
async def create_version(
    request: CreateVersionRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Create a new version of learning data"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(request.tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        version = await persistence_service.create_version(
            tenant_id=request.tenant_id,
            description=request.description,
            parent_version=request.parent_version
        )
        
        return VersionResponse(
            version_id=version.version_id,
            version_number=version.version_number,
            created_at=version.created_at,
            description=version.description,
            is_active=version.is_active,
            data_hash=version.data_hash
        )
        
    except Exception as e:
        logger.error(f"Failed to create version: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/versions/{tenant_id}", response_model=List[Dict])
async def get_version_history(
    tenant_id: UUID,
    limit: int = Query(10, ge=1, le=100),
    current_user: Dict = Depends(get_current_user)
):
    """Get version history for a tenant"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        versions = await persistence_service.get_version_history(
            tenant_id=tenant_id,
            limit=limit
        )
        
        return versions
        
    except Exception as e:
        logger.error(f"Failed to get version history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/version/rollback", response_model=BackupResponse)
async def rollback_version(
    request: RollbackRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Rollback to a specific version"""
    try:
        # Check permissions - only admins can rollback
        if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        success = await persistence_service.rollback_to_version(
            tenant_id=request.tenant_id,
            version_id=request.version_id
        )
        
        if success:
            return BackupResponse(
                success=True,
                version_id=request.version_id,
                message=f"Successfully rolled back to version {request.version_id}"
            )
        else:
            raise HTTPException(status_code=500, detail="Rollback failed")
        
    except Exception as e:
        logger.error(f"Failed to rollback version: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list/{tenant_id}", response_model=List[Dict])
async def list_backups(
    tenant_id: UUID,
    current_user: Dict = Depends(get_current_user)
):
    """List all backups for a tenant"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        if not persistence_service.pool:
            raise HTTPException(status_code=503, detail="Service not available")
        
        async with persistence_service.pool.acquire() as conn:
            backups = await conn.fetch("""
                SELECT backup_id, version_id, created_at, size_bytes,
                       compressed, retention_days, expires_at, status
                FROM learning_backups
                WHERE tenant_id = $1
                ORDER BY created_at DESC
                LIMIT 50
            """, tenant_id)
            
            return [dict(b) for b in backups]
        
    except Exception as e:
        logger.error(f"Failed to list backups: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export/{tenant_id}")
async def export_learning_data(
    tenant_id: UUID,
    format: str = Query('json', regex='^(json|csv)$'),
    current_user: Dict = Depends(get_current_user)
):
    """Export all learning data for a tenant"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        data = await persistence_service.export_learning_data(
            tenant_id=tenant_id,
            format=format
        )
        
        from fastapi.responses import Response
        
        return Response(
            content=data,
            media_type='application/json' if format == 'json' else 'text/csv',
            headers={
                'Content-Disposition': f'attachment; filename="learning_export_{tenant_id}_{datetime.now().isoformat()}.{format}"'
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to export data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import/{tenant_id}")
async def import_learning_data(
    tenant_id: UUID,
    file: UploadFile = File(...),
    merge: bool = Query(False, description="Merge with existing data or replace"),
    current_user: Dict = Depends(get_current_user)
):
    """Import learning data for a tenant"""
    try:
        # Check permissions - only admins can import
        if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Read file content
        content = await file.read()
        
        success = await persistence_service.import_learning_data(
            tenant_id=tenant_id,
            data=content,
            merge=merge
        )
        
        if success:
            return {
                'success': True,
                'message': f"Successfully imported learning data for tenant {tenant_id}"
            }
        else:
            raise HTTPException(status_code=500, detail="Import failed")
        
    except Exception as e:
        logger.error(f"Failed to import data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/trigger-backup/{tenant_id}")
async def trigger_manual_backup(
    tenant_id: UUID,
    description: str = Query("Manual backup", max_length=200),
    current_user: Dict = Depends(get_current_user)
):
    """Trigger a manual backup for a tenant"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        result = await backup_scheduler.trigger_manual_backup(
            tenant_id=tenant_id,
            description=description
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to trigger backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{tenant_id}")
async def get_backup_statistics(
    tenant_id: UUID,
    current_user: Dict = Depends(get_current_user)
):
    """Get backup statistics for a tenant"""
    try:
        # Check permissions
        if str(current_user.tenant_id) != str(tenant_id):
            if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
                raise HTTPException(status_code=403, detail="Admin access required")
        
        if not persistence_service.pool:
            raise HTTPException(status_code=503, detail="Service not available")
        
        async with persistence_service.pool.acquire() as conn:
            stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_backups,
                    COUNT(DISTINCT version_id) as total_versions,
                    SUM(size_bytes) as total_size_bytes,
                    MAX(created_at) as last_backup,
                    MIN(created_at) as first_backup
                FROM learning_backups
                WHERE tenant_id = $1
            """, tenant_id)
            
            version_count = await conn.fetchval("""
                SELECT COUNT(*) FROM learning_versions
                WHERE tenant_id = $1
            """, tenant_id)
            
            return {
                'tenant_id': str(tenant_id),
                'total_backups': stats['total_backups'],
                'total_versions': version_count,
                'total_size_mb': (stats['total_size_bytes'] or 0) / 1024 / 1024,
                'last_backup': stats['last_backup'],
                'first_backup': stats['first_backup']
            }
        
    except Exception as e:
        logger.error(f"Failed to get backup statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/cleanup")
async def cleanup_old_backups(
    current_user: Dict = Depends(get_current_user)
):
    """Manually trigger cleanup of expired backups"""
    try:
        # Only admins can trigger cleanup
        if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        cleaned = await persistence_service.cleanup_expired_backups()
        
        return {
            'success': True,
            'cleaned_count': cleaned,
            'message': f"Cleaned up {cleaned} expired backups"
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup backups: {e}")
        raise HTTPException(status_code=500, detail=str(e))