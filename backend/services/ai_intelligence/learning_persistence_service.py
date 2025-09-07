"""
Enhanced Learning Persistence Service with Versioning and Backup/Restore
Manages persistent storage of AI learning data with full version control
"""

import os
import json
import asyncio
import hashlib
import asyncpg
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
import gzip
import structlog
from dataclasses import dataclass, asdict
import numpy as np

logger = structlog.get_logger()


@dataclass
class LearningVersion:
    """Represents a version of learning data"""
    version_id: str
    tenant_id: UUID
    version_number: int
    created_at: datetime
    description: str
    data_hash: str
    is_active: bool = True
    parent_version: Optional[str] = None
    metadata: Optional[Dict] = None


@dataclass
class LearningBackup:
    """Represents a backup of learning data"""
    backup_id: str
    tenant_id: UUID
    created_at: datetime
    size_bytes: int
    compressed: bool
    storage_path: str
    retention_days: int
    metadata: Dict


class LearningPersistenceService:
    """
    Enhanced persistence service for AI learning data
    Features: versioning, backup/restore, migration, compression
    """
    
    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url or os.getenv('AI_LEARNING_DB_URL')
        self.pool = None
        self.backup_dir = os.getenv('AI_BACKUP_DIR', '/app/ai_learning/backups')
        self.max_versions = 10  # Keep last 10 versions per tenant
        self.compression_enabled = True
        
    async def initialize(self):
        """Initialize database connection and ensure tables exist"""
        if not self.db_url:
            logger.warning("No AI learning database URL configured")
            return False
            
        try:
            self.pool = await asyncpg.create_pool(
                self.db_url,
                min_size=2,
                max_size=10,
                command_timeout=60
            )
            
            # Ensure versioning tables exist
            await self._ensure_versioning_tables()
            
            # Ensure backup directory exists
            os.makedirs(self.backup_dir, exist_ok=True)
            
            logger.info("✅ Learning Persistence Service initialized")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize persistence service: {e}")
            return False
    
    async def _ensure_versioning_tables(self):
        """Create versioning and backup tracking tables"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            # Learning data versions table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS learning_versions (
                    version_id VARCHAR(64) PRIMARY KEY,
                    tenant_id UUID NOT NULL,
                    version_number INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    description TEXT,
                    data_hash VARCHAR(64) NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    parent_version VARCHAR(64),
                    metadata JSONB,
                    
                    -- Data snapshots
                    patterns_snapshot JSONB,
                    rules_snapshot JSONB,
                    feedback_snapshot JSONB,
                    metrics_snapshot JSONB,
                    
                    UNIQUE(tenant_id, version_number),
                    FOREIGN KEY (parent_version) REFERENCES learning_versions(version_id)
                )
            """)
            
            # Backup registry table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS learning_backups (
                    backup_id VARCHAR(64) PRIMARY KEY,
                    tenant_id UUID NOT NULL,
                    version_id VARCHAR(64),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    size_bytes BIGINT,
                    compressed BOOLEAN DEFAULT TRUE,
                    storage_path TEXT NOT NULL,
                    retention_days INTEGER DEFAULT 30,
                    expires_at TIMESTAMP,
                    metadata JSONB,
                    status VARCHAR(20) DEFAULT 'completed',
                    
                    FOREIGN KEY (version_id) REFERENCES learning_versions(version_id)
                )
            """)
            
            # Version migration history
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS learning_migrations (
                    migration_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    tenant_id UUID NOT NULL,
                    from_version VARCHAR(64),
                    to_version VARCHAR(64) NOT NULL,
                    migration_type VARCHAR(50),
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    status VARCHAR(20) DEFAULT 'pending',
                    error_message TEXT,
                    changes_applied JSONB,
                    
                    FOREIGN KEY (from_version) REFERENCES learning_versions(version_id),
                    FOREIGN KEY (to_version) REFERENCES learning_versions(version_id)
                )
            """)
            
            # Create indexes
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_versions_tenant 
                ON learning_versions(tenant_id, version_number DESC);
                
                CREATE INDEX IF NOT EXISTS idx_versions_active 
                ON learning_versions(tenant_id, is_active) 
                WHERE is_active = TRUE;
                
                CREATE INDEX IF NOT EXISTS idx_backups_tenant 
                ON learning_backups(tenant_id, created_at DESC);
                
                CREATE INDEX IF NOT EXISTS idx_backups_expires 
                ON learning_backups(expires_at) 
                WHERE expires_at IS NOT NULL;
            """)
    
    async def create_version(
        self,
        tenant_id: UUID,
        description: str = "Auto-saved version",
        parent_version: Optional[str] = None
    ) -> LearningVersion:
        """Create a new version of learning data for a tenant"""
        if not self.pool:
            raise Exception("Persistence service not initialized")
        
        async with self.pool.acquire() as conn:
            # Get current learning data
            patterns = await self._get_current_patterns(conn, tenant_id)
            rules = await self._get_current_rules(conn, tenant_id)
            feedback = await self._get_recent_feedback(conn, tenant_id)
            metrics = await self._get_performance_metrics(conn, tenant_id)
            
            # Calculate data hash
            data_hash = self._calculate_data_hash({
                'patterns': patterns,
                'rules': rules,
                'feedback': feedback,
                'metrics': metrics
            })
            
            # Get next version number
            next_version = await conn.fetchval("""
                SELECT COALESCE(MAX(version_number), 0) + 1
                FROM learning_versions
                WHERE tenant_id = $1
            """, tenant_id)
            
            # Generate version ID
            version_id = self._generate_version_id(tenant_id, next_version)
            
            # Deactivate previous versions
            await conn.execute("""
                UPDATE learning_versions
                SET is_active = FALSE
                WHERE tenant_id = $1 AND is_active = TRUE
            """, tenant_id)
            
            # Create new version
            await conn.execute("""
                INSERT INTO learning_versions
                (version_id, tenant_id, version_number, description, 
                 data_hash, parent_version, patterns_snapshot, 
                 rules_snapshot, feedback_snapshot, metrics_snapshot)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            """, version_id, tenant_id, next_version, description,
                data_hash, parent_version,
                json.dumps(patterns), json.dumps(rules),
                json.dumps(feedback), json.dumps(metrics))
            
            # Clean up old versions
            await self._cleanup_old_versions(conn, tenant_id)
            
            logger.info(f"✅ Created version {next_version} for tenant {tenant_id}")
            
            return LearningVersion(
                version_id=version_id,
                tenant_id=tenant_id,
                version_number=next_version,
                created_at=datetime.now(),
                description=description,
                data_hash=data_hash,
                is_active=True,
                parent_version=parent_version
            )
    
    async def create_backup(
        self,
        tenant_id: UUID,
        version_id: Optional[str] = None,
        retention_days: int = 30
    ) -> LearningBackup:
        """Create a backup of learning data"""
        if not self.pool:
            raise Exception("Persistence service not initialized")
        
        async with self.pool.acquire() as conn:
            # Get version to backup (latest if not specified)
            if not version_id:
                version_id = await conn.fetchval("""
                    SELECT version_id FROM learning_versions
                    WHERE tenant_id = $1 AND is_active = TRUE
                    LIMIT 1
                """, tenant_id)
            
            if not version_id:
                raise Exception(f"No active version found for tenant {tenant_id}")
            
            # Get version data
            version_data = await conn.fetchrow("""
                SELECT * FROM learning_versions
                WHERE version_id = $1
            """, version_id)
            
            # Get all related data
            backup_data = {
                'version': dict(version_data),
                'patterns': await self._get_all_patterns(conn, tenant_id),
                'rules': await self._get_all_rules(conn, tenant_id),
                'executions': await self._get_recent_executions(conn, tenant_id),
                'feedback': await self._get_all_feedback(conn, tenant_id),
                'cache': await self._get_cache_entries(conn, tenant_id),
                'relationships': await self._get_relationships(conn, tenant_id),
                'timestamp': datetime.now().isoformat()
            }
            
            # Serialize and compress
            backup_json = json.dumps(backup_data, default=str)
            
            if self.compression_enabled:
                backup_bytes = gzip.compress(backup_json.encode())
                compressed = True
            else:
                backup_bytes = backup_json.encode()
                compressed = False
            
            # Generate backup ID and path
            backup_id = self._generate_backup_id(tenant_id)
            backup_path = os.path.join(
                self.backup_dir,
                str(tenant_id),
                f"{backup_id}.{'gz' if compressed else 'json'}"
            )
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(backup_path), exist_ok=True)
            
            # Write backup file
            with open(backup_path, 'wb') as f:
                f.write(backup_bytes)
            
            # Record backup in database
            expires_at = datetime.now() + timedelta(days=retention_days)
            
            await conn.execute("""
                INSERT INTO learning_backups
                (backup_id, tenant_id, version_id, size_bytes, 
                 compressed, storage_path, retention_days, expires_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """, backup_id, tenant_id, version_id, len(backup_bytes),
                compressed, backup_path, retention_days, expires_at)
            
            logger.info(f"✅ Created backup {backup_id} for tenant {tenant_id}")
            
            return LearningBackup(
                backup_id=backup_id,
                tenant_id=tenant_id,
                created_at=datetime.now(),
                size_bytes=len(backup_bytes),
                compressed=compressed,
                storage_path=backup_path,
                retention_days=retention_days,
                metadata={'version_id': version_id}
            )
    
    async def restore_from_backup(
        self,
        tenant_id: UUID,
        backup_id: str,
        create_new_version: bool = True
    ) -> bool:
        """Restore learning data from a backup"""
        if not self.pool:
            raise Exception("Persistence service not initialized")
        
        async with self.pool.acquire() as conn:
            # Get backup info
            backup = await conn.fetchrow("""
                SELECT * FROM learning_backups
                WHERE backup_id = $1 AND tenant_id = $2
            """, backup_id, tenant_id)
            
            if not backup:
                raise Exception(f"Backup {backup_id} not found")
            
            # Read backup file
            if not os.path.exists(backup['storage_path']):
                raise Exception(f"Backup file not found: {backup['storage_path']}")
            
            with open(backup['storage_path'], 'rb') as f:
                backup_bytes = f.read()
            
            # Decompress if needed
            if backup['compressed']:
                backup_json = gzip.decompress(backup_bytes).decode()
            else:
                backup_json = backup_bytes.decode()
            
            backup_data = json.loads(backup_json)
            
            # Start transaction
            async with conn.transaction():
                # Create migration record
                await conn.execute("""
                    INSERT INTO learning_migrations
                    (tenant_id, to_version, migration_type, status)
                    VALUES ($1, $2, 'restore', 'in_progress')
                """, tenant_id, backup['version_id'])
                
                # Clear current data (optional - based on requirements)
                if create_new_version:
                    # Create a new version from restored data
                    await self.create_version(
                        tenant_id,
                        f"Restored from backup {backup_id}",
                        parent_version=backup['version_id']
                    )
                
                # Restore patterns
                for pattern in backup_data.get('patterns', []):
                    await conn.execute("""
                        INSERT INTO query_patterns
                        (tenant_id, pattern_id, pattern_type, pattern_text,
                         success_rate, usage_count, last_used, metadata)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        ON CONFLICT (tenant_id, pattern_id) 
                        DO UPDATE SET
                            success_rate = EXCLUDED.success_rate,
                            usage_count = EXCLUDED.usage_count,
                            last_used = EXCLUDED.last_used
                    """, tenant_id, pattern['pattern_id'], pattern['pattern_type'],
                        pattern['pattern_text'], pattern['success_rate'],
                        pattern['usage_count'], pattern.get('last_used'),
                        json.dumps(pattern.get('metadata')))
                
                # Restore rules
                for rule in backup_data.get('rules', []):
                    await conn.execute("""
                        INSERT INTO optimization_rules
                        (tenant_id, rule_id, condition, action, 
                         confidence, success_count, failure_count)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                        ON CONFLICT (tenant_id, rule_id)
                        DO UPDATE SET
                            confidence = EXCLUDED.confidence,
                            success_count = EXCLUDED.success_count,
                            failure_count = EXCLUDED.failure_count
                    """, tenant_id, rule['rule_id'], rule['condition'],
                        rule['action'], rule['confidence'],
                        rule.get('success_count', 0), rule.get('failure_count', 0))
                
                # Update migration status
                await conn.execute("""
                    UPDATE learning_migrations
                    SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                    WHERE tenant_id = $1 AND migration_type = 'restore'
                    AND status = 'in_progress'
                """, tenant_id)
            
            logger.info(f"✅ Restored learning data from backup {backup_id}")
            return True
    
    async def get_version_history(
        self,
        tenant_id: UUID,
        limit: int = 10
    ) -> List[Dict]:
        """Get version history for a tenant"""
        if not self.pool:
            return []
        
        async with self.pool.acquire() as conn:
            versions = await conn.fetch("""
                SELECT version_id, version_number, created_at, 
                       description, data_hash, is_active, parent_version
                FROM learning_versions
                WHERE tenant_id = $1
                ORDER BY version_number DESC
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(v) for v in versions]
    
    async def rollback_to_version(
        self,
        tenant_id: UUID,
        version_id: str
    ) -> bool:
        """Rollback to a specific version"""
        if not self.pool:
            raise Exception("Persistence service not initialized")
        
        async with self.pool.acquire() as conn:
            # Get target version
            target_version = await conn.fetchrow("""
                SELECT * FROM learning_versions
                WHERE version_id = $1 AND tenant_id = $2
            """, version_id, tenant_id)
            
            if not target_version:
                raise Exception(f"Version {version_id} not found")
            
            async with conn.transaction():
                # Create migration record
                current_version = await conn.fetchval("""
                    SELECT version_id FROM learning_versions
                    WHERE tenant_id = $1 AND is_active = TRUE
                """, tenant_id)
                
                await conn.execute("""
                    INSERT INTO learning_migrations
                    (tenant_id, from_version, to_version, 
                     migration_type, status)
                    VALUES ($1, $2, $3, 'rollback', 'in_progress')
                """, tenant_id, current_version, version_id)
                
                # Restore data from version snapshots
                patterns = json.loads(target_version['patterns_snapshot'])
                rules = json.loads(target_version['rules_snapshot'])
                
                # Clear current data and restore
                await conn.execute(
                    "DELETE FROM query_patterns WHERE tenant_id = $1",
                    tenant_id
                )
                await conn.execute(
                    "DELETE FROM optimization_rules WHERE tenant_id = $1",
                    tenant_id
                )
                
                # Restore patterns
                for pattern in patterns:
                    await conn.execute("""
                        INSERT INTO query_patterns
                        (tenant_id, pattern_id, pattern_type, pattern_text,
                         success_rate, usage_count, last_used)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """, tenant_id, pattern['pattern_id'], pattern['pattern_type'],
                        pattern['pattern_text'], pattern['success_rate'],
                        pattern['usage_count'], pattern.get('last_used'))
                
                # Restore rules
                for rule in rules:
                    await conn.execute("""
                        INSERT INTO optimization_rules
                        (tenant_id, rule_id, condition, action, confidence)
                        VALUES ($1, $2, $3, $4, $5)
                    """, tenant_id, rule['rule_id'], rule['condition'],
                        rule['action'], rule['confidence'])
                
                # Update active version
                await conn.execute("""
                    UPDATE learning_versions
                    SET is_active = FALSE
                    WHERE tenant_id = $1
                """, tenant_id)
                
                await conn.execute("""
                    UPDATE learning_versions
                    SET is_active = TRUE
                    WHERE version_id = $1
                """, version_id)
                
                # Complete migration
                await conn.execute("""
                    UPDATE learning_migrations
                    SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                    WHERE tenant_id = $1 AND migration_type = 'rollback'
                    AND status = 'in_progress'
                """, tenant_id)
            
            logger.info(f"✅ Rolled back to version {version_id}")
            return True
    
    async def cleanup_expired_backups(self) -> int:
        """Clean up expired backups"""
        if not self.pool:
            return 0
        
        cleaned = 0
        async with self.pool.acquire() as conn:
            expired = await conn.fetch("""
                SELECT backup_id, storage_path
                FROM learning_backups
                WHERE expires_at < CURRENT_TIMESTAMP
            """)
            
            for backup in expired:
                try:
                    # Delete file
                    if os.path.exists(backup['storage_path']):
                        os.remove(backup['storage_path'])
                    
                    # Delete record
                    await conn.execute("""
                        DELETE FROM learning_backups
                        WHERE backup_id = $1
                    """, backup['backup_id'])
                    
                    cleaned += 1
                except Exception as e:
                    logger.error(f"Failed to clean backup {backup['backup_id']}: {e}")
        
        if cleaned > 0:
            logger.info(f"🧹 Cleaned up {cleaned} expired backups")
        
        return cleaned
    
    async def export_learning_data(
        self,
        tenant_id: UUID,
        format: str = 'json'
    ) -> bytes:
        """Export all learning data for a tenant"""
        if not self.pool:
            raise Exception("Persistence service not initialized")
        
        async with self.pool.acquire() as conn:
            export_data = {
                'tenant_id': str(tenant_id),
                'exported_at': datetime.now().isoformat(),
                'patterns': await self._get_all_patterns(conn, tenant_id),
                'rules': await self._get_all_rules(conn, tenant_id),
                'executions': await self._get_recent_executions(conn, tenant_id, limit=1000),
                'feedback': await self._get_all_feedback(conn, tenant_id),
                'versions': await self.get_version_history(tenant_id),
                'statistics': await self._get_learning_statistics(conn, tenant_id)
            }
            
            if format == 'json':
                return json.dumps(export_data, indent=2, default=str).encode()
            else:
                # Could add other formats like CSV, Parquet, etc.
                raise ValueError(f"Unsupported export format: {format}")
    
    async def import_learning_data(
        self,
        tenant_id: UUID,
        data: bytes,
        merge: bool = False
    ) -> bool:
        """Import learning data for a tenant"""
        if not self.pool:
            raise Exception("Persistence service not initialized")
        
        try:
            import_data = json.loads(data.decode())
            
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    if not merge:
                        # Clear existing data
                        await conn.execute(
                            "DELETE FROM query_patterns WHERE tenant_id = $1",
                            tenant_id
                        )
                        await conn.execute(
                            "DELETE FROM optimization_rules WHERE tenant_id = $1",
                            tenant_id
                        )
                    
                    # Import patterns
                    for pattern in import_data.get('patterns', []):
                        await conn.execute("""
                            INSERT INTO query_patterns
                            (tenant_id, pattern_id, pattern_type, pattern_text,
                             success_rate, usage_count)
                            VALUES ($1, $2, $3, $4, $5, $6)
                            ON CONFLICT (tenant_id, pattern_id)
                            DO UPDATE SET
                                success_rate = EXCLUDED.success_rate,
                                usage_count = EXCLUDED.usage_count
                        """, tenant_id, pattern['pattern_id'], pattern['pattern_type'],
                            pattern['pattern_text'], pattern['success_rate'],
                            pattern['usage_count'])
                    
                    # Import rules
                    for rule in import_data.get('rules', []):
                        await conn.execute("""
                            INSERT INTO optimization_rules
                            (tenant_id, rule_id, condition, action, confidence)
                            VALUES ($1, $2, $3, $4, $5)
                            ON CONFLICT (tenant_id, rule_id)
                            DO UPDATE SET
                                confidence = EXCLUDED.confidence
                        """, tenant_id, rule['rule_id'], rule['condition'],
                            rule['action'], rule['confidence'])
                    
                    # Create a version for imported data
                    await self.create_version(
                        tenant_id,
                        "Imported learning data"
                    )
            
            logger.info(f"✅ Imported learning data for tenant {tenant_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to import learning data: {e}")
            return False
    
    # Helper methods
    
    async def _get_current_patterns(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get current patterns for a tenant"""
        patterns = await conn.fetch("""
            SELECT pattern_id, pattern_type, pattern_text, 
                   success_rate, usage_count, last_used
            FROM query_patterns
            WHERE tenant_id = $1
            ORDER BY usage_count DESC
            LIMIT 100
        """, tenant_id)
        return [dict(p) for p in patterns]
    
    async def _get_current_rules(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get current optimization rules"""
        rules = await conn.fetch("""
            SELECT rule_id, condition, action, confidence,
                   success_count, failure_count
            FROM optimization_rules
            WHERE tenant_id = $1
            ORDER BY confidence DESC
            LIMIT 100
        """, tenant_id)
        return [dict(r) for r in rules]
    
    async def _get_recent_feedback(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get recent feedback"""
        feedback = await conn.fetch("""
            SELECT query_id, rating, corrected_sql, comment
            FROM user_feedback
            WHERE tenant_id = $1
            ORDER BY timestamp DESC
            LIMIT 50
        """, tenant_id)
        return [dict(f) for f in feedback]
    
    async def _get_performance_metrics(self, conn, tenant_id: UUID) -> Dict:
        """Get performance metrics"""
        metrics = await conn.fetchrow("""
            SELECT 
                AVG(execution_time) as avg_execution_time,
                COUNT(*) as total_queries,
                SUM(CASE WHEN success THEN 1 ELSE 0 END)::float / COUNT(*) as success_rate
            FROM query_executions
            WHERE tenant_id = $1
                AND timestamp > CURRENT_TIMESTAMP - INTERVAL '7 days'
        """, tenant_id)
        return dict(metrics) if metrics else {}
    
    async def _get_all_patterns(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get all patterns for backup"""
        patterns = await conn.fetch("""
            SELECT * FROM query_patterns
            WHERE tenant_id = $1
        """, tenant_id)
        return [dict(p) for p in patterns]
    
    async def _get_all_rules(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get all rules for backup"""
        rules = await conn.fetch("""
            SELECT * FROM optimization_rules
            WHERE tenant_id = $1
        """, tenant_id)
        return [dict(r) for r in rules]
    
    async def _get_recent_executions(self, conn, tenant_id: UUID, limit: int = 100) -> List[Dict]:
        """Get recent query executions"""
        executions = await conn.fetch("""
            SELECT * FROM query_executions
            WHERE tenant_id = $1
            ORDER BY timestamp DESC
            LIMIT $2
        """, tenant_id, limit)
        return [dict(e) for e in executions]
    
    async def _get_all_feedback(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get all feedback for backup"""
        feedback = await conn.fetch("""
            SELECT * FROM user_feedback
            WHERE tenant_id = $1
        """, tenant_id)
        return [dict(f) for f in feedback]
    
    async def _get_cache_entries(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get cache entries for backup"""
        cache = await conn.fetch("""
            SELECT * FROM query_cache
            WHERE tenant_id = $1
                AND expires_at > CURRENT_TIMESTAMP
        """, tenant_id)
        return [dict(c) for c in cache]
    
    async def _get_relationships(self, conn, tenant_id: UUID) -> List[Dict]:
        """Get discovered relationships"""
        relationships = await conn.fetch("""
            SELECT * FROM cross_db_relationships
            WHERE tenant_id = $1
        """, tenant_id)
        return [dict(r) for r in relationships]
    
    async def _get_learning_statistics(self, conn, tenant_id: UUID) -> Dict:
        """Get learning statistics"""
        stats = await conn.fetchrow("""
            SELECT 
                COUNT(DISTINCT query_id) as total_unique_queries,
                COUNT(*) as total_executions,
                AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END) * 100 as success_rate,
                AVG(execution_time) as avg_execution_time,
                MAX(timestamp) as last_activity
            FROM query_executions
            WHERE tenant_id = $1
        """, tenant_id)
        
        pattern_count = await conn.fetchval("""
            SELECT COUNT(*) FROM query_patterns
            WHERE tenant_id = $1
        """, tenant_id)
        
        rule_count = await conn.fetchval("""
            SELECT COUNT(*) FROM optimization_rules
            WHERE tenant_id = $1
        """, tenant_id)
        
        return {
            **dict(stats),
            'pattern_count': pattern_count,
            'rule_count': rule_count
        }
    
    def _calculate_data_hash(self, data: Dict) -> str:
        """Calculate hash of learning data"""
        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def _generate_version_id(self, tenant_id: UUID, version_number: int) -> str:
        """Generate unique version ID"""
        id_str = f"{tenant_id}:{version_number}:{datetime.now().isoformat()}"
        return hashlib.sha256(id_str.encode()).hexdigest()
    
    def _generate_backup_id(self, tenant_id: UUID) -> str:
        """Generate unique backup ID"""
        id_str = f"{tenant_id}:backup:{datetime.now().isoformat()}"
        return hashlib.sha256(id_str.encode()).hexdigest()
    
    async def _cleanup_old_versions(self, conn, tenant_id: UUID):
        """Clean up old versions beyond retention limit"""
        # Keep only the last N versions
        await conn.execute("""
            DELETE FROM learning_versions
            WHERE tenant_id = $1
                AND version_number < (
                    SELECT MAX(version_number) - $2
                    FROM learning_versions
                    WHERE tenant_id = $1
                )
        """, tenant_id, self.max_versions)
    
    async def close(self):
        """Close database connections"""
        if self.pool:
            await self.pool.close()
            logger.info("Learning Persistence Service closed")