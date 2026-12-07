"""Enhanced Schema Cache Service with better multi-database support"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
import json
import hashlib
from uuid import UUID
import structlog

logger = structlog.get_logger()

class EnhancedSchemaCacheService:
    """Enhanced caching strategy for multiple databases with:"""
    
    CACHE_DIR = Path("/app/cache/schemas") if Path("/app").exists() else Path("cache/schemas")
    
    CACHE_EXPIRY = {
        'development': timedelta(hours=1),
        'staging': timedelta(days=1),
        'production': timedelta(days=7)
    }
    
    VALIDATION_THRESHOLDS = {
        'postgresql': 0.85,
        'mysql': 0.85,
        'mssql': 0.85,
        'supabase': 0.90,
        'excel': 0.95,
        'csv': 0.95
    }
    
    def __init__(self, environment: str = 'development'):
        self.environment = environment
        self.ensure_cache_directory()
        
    def ensure_cache_directory(self):
        """Create cache directory structure"""
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        
        (self.CACHE_DIR / 'databases').mkdir(exist_ok=True)
        (self.CACHE_DIR / 'files').mkdir(exist_ok=True)
        (self.CACHE_DIR / 'metadata').mkdir(exist_ok=True)
    
    def get_cache_path(self, connection_id: UUID, database_name: str, db_type: str) -> Path:
        """Get cache file path based on connection type"""
        safe_name = database_name.replace('/', '_').replace('\\', '_')
        
        if db_type in ['postgresql', 'mysql', 'mssql', 'supabase']:
            subdir = 'databases'
        elif db_type in ['excel', 'csv', 'json']:
            subdir = 'files'
        else:
            subdir = 'databases'
            
        filename = f"{db_type}_{safe_name}_{connection_id}_schema.json"
        return self.CACHE_DIR / subdir / filename
    
    def get_metadata_path(self, connection_id: UUID) -> Path:
        """Get metadata file path for tracking schema changes"""
        return self.CACHE_DIR / 'metadata' / f"{connection_id}_meta.json"
    
    def compute_schema_fingerprint(self, schema_info: Dict) -> str:
        """Compute a fingerprint of the schema structure"""
        fingerprint_data = {
            'tables': sorted([
                f"{t.get('schema', 'public')}.{t['name']}" 
                for t in schema_info.get('tables', [])
            ]),
            'table_count': len(schema_info.get('tables', [])),
            'total_columns': sum(
                len(t.get('columns', [])) 
                for t in schema_info.get('tables', [])
            ),
            'relationships': len(schema_info.get('relationships', []))
        }
        
        fingerprint_str = json.dumps(fingerprint_data, sort_keys=True)
        return hashlib.sha256(fingerprint_str.encode()).hexdigest()[:16]
    
    def should_refresh_cache(
        self, 
        connection_id: UUID,
        current_schema: Dict,
        cached_schema: Dict,
        db_type: str
    ) -> bool:
        """Determine if cache should be refreshed based on:"""
        
        cache_time = datetime.fromisoformat(cached_schema.get('cached_at', '2000-01-01'))
        expiry_time = self.CACHE_EXPIRY.get(self.environment, timedelta(days=1))
        
        if datetime.now() - cache_time > expiry_time:
            logger.info("Cache expired by time", 
                       connection_id=connection_id,
                       age=(datetime.now() - cache_time).total_seconds() / 3600)
            return True
        
        cached_fingerprint = cached_schema.get('fingerprint')
        current_fingerprint = self.compute_schema_fingerprint(current_schema)
        
        if cached_fingerprint != current_fingerprint:
            logger.info("Schema structure changed",
                       connection_id=connection_id,
                       old_fingerprint=cached_fingerprint,
                       new_fingerprint=current_fingerprint)
            return True
        
        cached_table_count = cached_schema.get('statistics', {}).get('total_tables', 0)
        current_table_count = len(current_schema.get('tables', []))
        
        threshold = self.VALIDATION_THRESHOLDS.get(db_type, 0.85)
        
        if cached_table_count > 0:
            similarity = min(cached_table_count, current_table_count) / max(cached_table_count, current_table_count)
            if similarity < threshold:
                logger.info("Significant table count change",
                           connection_id=connection_id,
                           cached=cached_table_count,
                           current=current_table_count,
                           similarity=similarity,
                           threshold=threshold)
                return True
        
        return False
    
    def save_cache_with_metadata(
        self,
        connection_id: UUID,
        database_name: str,
        db_type: str,
        schema: Dict
    ):
        """Save schema cache with metadata for better tracking"""
        
        enhanced_schema = {
            **schema,
            'cached_at': datetime.now().isoformat(),
            'fingerprint': self.compute_schema_fingerprint(schema),
            'cache_version': '2.0',
            'environment': self.environment,
            'database_type': db_type,
            'statistics': {
                'total_tables': len(schema.get('tables', [])),
                'total_columns': sum(len(t.get('columns', [])) for t in schema.get('tables', [])),
                'total_relationships': len(schema.get('relationships', [])),
                'schemas': list(set(t.get('schema', 'public') for t in schema.get('tables', [])))
            }
        }
        
        cache_path = self.get_cache_path(connection_id, database_name, db_type)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(cache_path, 'w') as f:
            json.dump(enhanced_schema, f, indent=2, default=str)
        
        metadata = {
            'connection_id': str(connection_id),
            'database_name': database_name,
            'database_type': db_type,
            'fingerprint': enhanced_schema['fingerprint'],
            'cached_at': enhanced_schema['cached_at'],
            'statistics': enhanced_schema['statistics'],
            'cache_file': str(cache_path)
        }
        
        metadata_path = self.get_metadata_path(connection_id)
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info("Schema cached with metadata",
                   connection_id=connection_id,
                   database=database_name,
                   type=db_type,
                   tables=enhanced_schema['statistics']['total_tables'],
                   fingerprint=enhanced_schema['fingerprint'])
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get information about all cached schemas"""
        cache_info = {
            'total_cached': 0,
            'by_type': {},
            'connections': []
        }
        
        metadata_dir = self.CACHE_DIR / 'metadata'
        if metadata_dir.exists():
            for meta_file in metadata_dir.glob('*_meta.json'):
                try:
                    with open(meta_file, 'r') as f:
                        metadata = json.load(f)
                        cache_info['connections'].append(metadata)
                        cache_info['total_cached'] += 1
                        
                        db_type = metadata.get('database_type', 'unknown')
                        if db_type not in cache_info['by_type']:
                            cache_info['by_type'][db_type] = 0
                        cache_info['by_type'][db_type] += 1
                except Exception as e:
                    logger.error(f"Error reading metadata {meta_file}: {e}")
        
        return cache_info
    
    def clear_connection_cache(self, connection_id: UUID):
        """Clear cache for a specific connection"""
        for subdir in ['databases', 'files']:
            cache_dir = self.CACHE_DIR / subdir
            if cache_dir.exists():
                for cache_file in cache_dir.glob(f"*_{connection_id}_schema.json"):
                    cache_file.unlink()
                    logger.info(f"Removed cache file: {cache_file}")
        
        metadata_path = self.get_metadata_path(connection_id)
        if metadata_path.exists():
            metadata_path.unlink()
            logger.info(f"Removed metadata: {metadata_path}")
    
    def validate_cache_health(self) -> Dict[str, Any]:
        """Validate health of all cached schemas"""
        health_report = {
            'healthy': 0,
            'expired': 0,
            'corrupted': 0,
            'total': 0,
            'issues': []
        }
        
        expiry_time = self.CACHE_EXPIRY.get(self.environment, timedelta(days=1))
        
        for subdir in ['databases', 'files']:
            cache_dir = self.CACHE_DIR / subdir
            if cache_dir.exists():
                for cache_file in cache_dir.glob('*_schema.json'):
                    health_report['total'] += 1
                    
                    try:
                        with open(cache_file, 'r') as f:
                            schema = json.load(f)
                        
                        cached_at = datetime.fromisoformat(schema.get('cached_at', '2000-01-01'))
                        if datetime.now() - cached_at > expiry_time:
                            health_report['expired'] += 1
                            health_report['issues'].append({
                                'file': str(cache_file.name),
                                'issue': 'expired',
                                'age_hours': (datetime.now() - cached_at).total_seconds() / 3600
                            })
                        else:
                            health_report['healthy'] += 1
                            
                    except Exception as e:
                        health_report['corrupted'] += 1
                        health_report['issues'].append({
                            'file': str(cache_file.name),
                            'issue': 'corrupted',
                            'error': str(e)
                        })
        
        return health_report