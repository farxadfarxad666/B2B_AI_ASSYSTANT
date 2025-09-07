"""
Learning Backup Scheduler Service
Handles automated backups and maintenance of AI learning data
Uses Celery Beat for scheduling (configured separately in celery tasks)
"""

import asyncio
import os
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from uuid import UUID
import structlog

from .learning_persistence_service import LearningPersistenceService

logger = structlog.get_logger()


class LearningBackupScheduler:
    """
    Automated backup scheduler for AI learning data
    Handles periodic backups, cleanup, and health monitoring
    """
    
    def __init__(self, persistence_service: Optional[LearningPersistenceService] = None):
        self.persistence = persistence_service
        self.backup_config = {
            'hourly_backup': os.getenv('LEARNING_HOURLY_BACKUP', 'false').lower() == 'true',
            'daily_backup': os.getenv('LEARNING_DAILY_BACKUP', 'true').lower() == 'true',
            'weekly_backup': os.getenv('LEARNING_WEEKLY_BACKUP', 'true').lower() == 'true',
            'retention_days': int(os.getenv('LEARNING_BACKUP_RETENTION_DAYS', '30')),
            'max_backups_per_tenant': int(os.getenv('MAX_BACKUPS_PER_TENANT', '10'))
        }
        self.active_tenants: Dict[UUID, datetime] = {}
        
    async def initialize(self):
        """Initialize the backup scheduler service"""
        try:
            # Initialize persistence service if not provided
            if not self.persistence:
                self.persistence = LearningPersistenceService()
                await self.persistence.initialize()
            
            logger.info("✅ Learning Backup Scheduler service initialized")
            logger.info("📅 Note: Backup scheduling should be configured in Celery Beat tasks")
            
            # Log current configuration
            logger.info(f"Backup configuration: hourly={self.backup_config['hourly_backup']}, daily={self.backup_config['daily_backup']}, weekly={self.backup_config['weekly_backup']}")
            
        except Exception as e:
            logger.error(f"Failed to initialize backup scheduler: {e}")
    
    async def hourly_backup(self):
        """Perform hourly backup for very active tenants"""
        try:
            logger.info("🔄 Starting hourly backup process")
            
            # Get very active tenants (activity in last hour)
            active_tenants = await self._get_active_tenants(hours=1)
            
            for tenant_id in active_tenants:
                try:
                    # Create incremental backup
                    backup = await self.persistence.create_backup(
                        tenant_id=tenant_id,
                        retention_days=7  # Short retention for hourly backups
                    )
                    logger.info(f"✅ Hourly backup created for tenant {tenant_id}: {backup.backup_id}")
                except Exception as e:
                    logger.error(f"Failed hourly backup for tenant {tenant_id}: {e}")
            
            logger.info(f"Completed hourly backup for {len(active_tenants)} tenants")
            
        except Exception as e:
            logger.error(f"Hourly backup job failed: {e}")
    
    async def daily_backup(self):
        """Perform daily backup for all active tenants"""
        try:
            logger.info("🔄 Starting daily backup process")
            
            # Get tenants active in last 24 hours
            active_tenants = await self._get_active_tenants(hours=24)
            
            success_count = 0
            for tenant_id in active_tenants:
                try:
                    # Create version snapshot
                    version = await self.persistence.create_version(
                        tenant_id=tenant_id,
                        description="Daily automatic snapshot"
                    )
                    
                    # Create backup
                    backup = await self.persistence.create_backup(
                        tenant_id=tenant_id,
                        version_id=version.version_id,
                        retention_days=self.backup_config['retention_days']
                    )
                    
                    success_count += 1
                    logger.info(f"✅ Daily backup created for tenant {tenant_id}")
                    
                except Exception as e:
                    logger.error(f"Failed daily backup for tenant {tenant_id}: {e}")
            
            logger.info(f"✅ Completed daily backup: {success_count}/{len(active_tenants)} successful")
            
            # Send notification if needed
            await self._send_backup_notification('daily', success_count, len(active_tenants))
            
        except Exception as e:
            logger.error(f"Daily backup job failed: {e}")
    
    async def weekly_backup(self):
        """Perform weekly full backup for all tenants"""
        try:
            logger.info("🔄 Starting weekly full backup process")
            
            # Get all tenants with any activity in last week
            all_tenants = await self._get_all_tenants_with_data()
            
            success_count = 0
            total_size = 0
            
            for tenant_id in all_tenants:
                try:
                    # Create comprehensive backup
                    backup = await self.persistence.create_backup(
                        tenant_id=tenant_id,
                        retention_days=self.backup_config['retention_days'] * 2  # Longer retention for weekly
                    )
                    
                    success_count += 1
                    total_size += backup.size_bytes
                    
                    # Clean old backups for this tenant
                    await self._cleanup_tenant_backups(tenant_id)
                    
                    logger.info(f"✅ Weekly backup created for tenant {tenant_id}")
                    
                except Exception as e:
                    logger.error(f"Failed weekly backup for tenant {tenant_id}: {e}")
            
            logger.info(f"✅ Completed weekly backup: {success_count}/{len(all_tenants)} successful, Total size: {total_size / 1024 / 1024:.2f} MB")
            
            # Generate backup report
            await self._generate_backup_report('weekly', success_count, len(all_tenants), total_size)
            
        except Exception as e:
            logger.error(f"Weekly backup job failed: {e}")
    
    async def cleanup_old_backups(self):
        """Clean up expired backups and old versions"""
        try:
            logger.info("🧹 Starting backup cleanup process")
            
            # Clean expired backups
            cleaned = await self.persistence.cleanup_expired_backups()
            
            # Also clean orphaned files
            orphaned = await self._cleanup_orphaned_files()
            
            logger.info(f"✅ Cleanup completed: {cleaned} expired backups, {orphaned} orphaned files removed")
            
        except Exception as e:
            logger.error(f"Backup cleanup failed: {e}")
    
    async def monitor_backup_health(self):
        """Monitor backup health and alert on issues"""
        try:
            logger.info("🔍 Monitoring backup health")
            
            issues = []
            
            # Check for tenants without recent backups
            tenants_without_backups = await self._find_tenants_without_recent_backups()
            if tenants_without_backups:
                issues.append(f"{len(tenants_without_backups)} tenants without recent backups")
            
            # Check backup storage usage
            storage_usage = await self._check_storage_usage()
            if storage_usage > 0.8:  # Alert if > 80% used
                issues.append(f"High storage usage: {storage_usage * 100:.1f}%")
            
            # Check for failed backups
            failed_backups = await self._check_failed_backups()
            if failed_backups:
                issues.append(f"{len(failed_backups)} failed backups detected")
            
            if issues:
                logger.warning(f"⚠️ Backup health issues detected: {', '.join(issues)}")
                await self._send_health_alert(issues)
            else:
                logger.info("✅ Backup health check passed")
            
        except Exception as e:
            logger.error(f"Backup health monitoring failed: {e}")
    
    async def create_versions_for_active_tenants(self):
        """Create versions for tenants with recent activity"""
        try:
            logger.info("📸 Creating versions for active tenants")
            
            # Get tenants active in last 4 hours
            active_tenants = await self._get_active_tenants(hours=4)
            
            for tenant_id in active_tenants:
                try:
                    # Check if version exists for today
                    has_recent_version = await self._has_recent_version(tenant_id, hours=4)
                    
                    if not has_recent_version:
                        version = await self.persistence.create_version(
                            tenant_id=tenant_id,
                            description="Auto-checkpoint"
                        )
                        logger.info(f"✅ Created version for active tenant {tenant_id}")
                    
                except Exception as e:
                    logger.error(f"Failed to create version for tenant {tenant_id}: {e}")
            
        except Exception as e:
            logger.error(f"Version creation job failed: {e}")
    
    async def trigger_manual_backup(
        self,
        tenant_id: UUID,
        description: str = "Manual backup"
    ) -> Dict:
        """Trigger a manual backup for a specific tenant"""
        try:
            # Create version
            version = await self.persistence.create_version(
                tenant_id=tenant_id,
                description=description
            )
            
            # Create backup
            backup = await self.persistence.create_backup(
                tenant_id=tenant_id,
                version_id=version.version_id,
                retention_days=self.backup_config['retention_days'] * 3  # Longer retention for manual
            )
            
            logger.info(f"✅ Manual backup created for tenant {tenant_id}")
            
            return {
                'success': True,
                'backup_id': backup.backup_id,
                'version_id': version.version_id,
                'size_bytes': backup.size_bytes,
                'created_at': backup.created_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Manual backup failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    # Helper methods
    
    async def _get_active_tenants(self, hours: int = 24) -> List[UUID]:
        """Get list of active tenants in the specified time window"""
        if not self.persistence.pool:
            return []
        
        async with self.persistence.pool.acquire() as conn:
            tenants = await conn.fetch("""
                SELECT DISTINCT tenant_id
                FROM query_executions
                WHERE timestamp > CURRENT_TIMESTAMP - INTERVAL '%s hours'
            """, hours)
            
            return [t['tenant_id'] for t in tenants]
    
    async def _get_all_tenants_with_data(self) -> List[UUID]:
        """Get all tenants that have any learning data"""
        if not self.persistence.pool:
            return []
        
        async with self.persistence.pool.acquire() as conn:
            tenants = await conn.fetch("""
                SELECT DISTINCT tenant_id
                FROM (
                    SELECT tenant_id FROM query_executions
                    UNION
                    SELECT tenant_id FROM query_patterns
                    UNION
                    SELECT tenant_id FROM optimization_rules
                ) t
            """)
            
            return [t['tenant_id'] for t in tenants]
    
    async def _has_recent_version(self, tenant_id: UUID, hours: int = 24) -> bool:
        """Check if tenant has a recent version"""
        if not self.persistence.pool:
            return False
        
        async with self.persistence.pool.acquire() as conn:
            count = await conn.fetchval("""
                SELECT COUNT(*)
                FROM learning_versions
                WHERE tenant_id = $1
                    AND created_at > CURRENT_TIMESTAMP - INTERVAL '%s hours'
            """, tenant_id, hours)
            
            return count > 0
    
    async def _cleanup_tenant_backups(self, tenant_id: UUID):
        """Clean up old backups for a tenant, keeping only the configured maximum"""
        if not self.persistence.pool:
            return
        
        max_backups = self.backup_config['max_backups_per_tenant']
        
        async with self.persistence.pool.acquire() as conn:
            # Get old backups beyond the limit
            old_backups = await conn.fetch("""
                SELECT backup_id, storage_path
                FROM learning_backups
                WHERE tenant_id = $1
                ORDER BY created_at DESC
                OFFSET $2
            """, tenant_id, max_backups)
            
            for backup in old_backups:
                try:
                    # Delete file
                    if os.path.exists(backup['storage_path']):
                        os.remove(backup['storage_path'])
                    
                    # Delete record
                    await conn.execute("""
                        DELETE FROM learning_backups
                        WHERE backup_id = $1
                    """, backup['backup_id'])
                    
                except Exception as e:
                    logger.error(f"Failed to clean backup {backup['backup_id']}: {e}")
    
    async def _cleanup_orphaned_files(self) -> int:
        """Clean up backup files that don't have database records"""
        if not os.path.exists(self.persistence.backup_dir):
            return 0
        
        orphaned_count = 0
        
        # Get all backup files
        for root, dirs, files in os.walk(self.persistence.backup_dir):
            for file in files:
                if file.endswith(('.gz', '.json')):
                    file_path = os.path.join(root, file)
                    backup_id = file.split('.')[0]
                    
                    # Check if record exists
                    if self.persistence.pool:
                        async with self.persistence.pool.acquire() as conn:
                            exists = await conn.fetchval("""
                                SELECT EXISTS(
                                    SELECT 1 FROM learning_backups
                                    WHERE backup_id = $1
                                )
                            """, backup_id)
                            
                            if not exists:
                                try:
                                    os.remove(file_path)
                                    orphaned_count += 1
                                except Exception as e:
                                    logger.error(f"Failed to remove orphaned file {file_path}: {e}")
        
        return orphaned_count
    
    async def _find_tenants_without_recent_backups(self, days: int = 7) -> List[UUID]:
        """Find tenants without recent backups"""
        if not self.persistence.pool:
            return []
        
        async with self.persistence.pool.acquire() as conn:
            tenants = await conn.fetch("""
                SELECT DISTINCT qe.tenant_id
                FROM query_executions qe
                WHERE qe.timestamp > CURRENT_TIMESTAMP - INTERVAL '%s days'
                    AND NOT EXISTS (
                        SELECT 1 FROM learning_backups lb
                        WHERE lb.tenant_id = qe.tenant_id
                            AND lb.created_at > CURRENT_TIMESTAMP - INTERVAL '%s days'
                    )
            """, days, days)
            
            return [t['tenant_id'] for t in tenants]
    
    async def _check_storage_usage(self) -> float:
        """Check backup storage usage percentage"""
        try:
            total_size = 0
            for root, dirs, files in os.walk(self.persistence.backup_dir):
                for file in files:
                    total_size += os.path.getsize(os.path.join(root, file))
            
            # Get available space
            stat = os.statvfs(self.persistence.backup_dir)
            total_space = stat.f_blocks * stat.f_frsize
            
            return total_size / total_space if total_space > 0 else 0
            
        except Exception as e:
            logger.error(f"Failed to check storage usage: {e}")
            return 0
    
    async def _check_failed_backups(self) -> List[Dict]:
        """Check for failed backup attempts"""
        if not self.persistence.pool:
            return []
        
        async with self.persistence.pool.acquire() as conn:
            failed = await conn.fetch("""
                SELECT * FROM learning_backups
                WHERE status != 'completed'
                    AND created_at > CURRENT_TIMESTAMP - INTERVAL '24 hours'
            """)
            
            return [dict(f) for f in failed]
    
    async def _send_backup_notification(self, backup_type: str, success: int, total: int):
        """Send backup completion notification"""
        # This would integrate with your notification system
        logger.info(f"📧 Backup notification: {backup_type} - {success}/{total} successful")
    
    async def _send_health_alert(self, issues: List[str]):
        """Send health alert notification"""
        # This would integrate with your alerting system
        logger.warning(f"🚨 Health alert: {', '.join(issues)}")
    
    async def _generate_backup_report(self, report_type: str, success: int, total: int, size: int):
        """Generate backup report"""
        report = {
            'type': report_type,
            'timestamp': datetime.now().isoformat(),
            'success_count': success,
            'total_count': total,
            'total_size_mb': size / 1024 / 1024,
            'success_rate': (success / total * 100) if total > 0 else 0
        }
        
        # Save report or send to monitoring system
        logger.info(f"📊 Backup report: {report}")
    
    async def shutdown(self):
        """Shutdown the scheduler service"""
        if self.persistence:
            await self.persistence.close()
        logger.info("Backup scheduler service shut down")