"""
Multi-Database Coordinator Service

This service manages and coordinates queries across multiple database connections
of different types (PostgreSQL, MySQL, MongoDB, Supabase, Excel).
It provides a unified context for AI to understand and query all connected databases.
"""

from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from datetime import datetime
import asyncio
import structlog
from dataclasses import dataclass, asdict

from infrastructure.repositories.connection_repository import ConnectionRepository
from services.schema_cache_service import SchemaCacheService
from services.connection_service import ConnectionService
from shared.constants import DatabaseType
from domain.value_objects.database_connection import DatabaseConnection

logger = structlog.get_logger()

# Import enhanced federation
try:
    from services.ai_intelligence.enhanced_cross_database_federation import (
        EnhancedCrossDatabaseFederation,
        DatabaseConfig as FederationDatabaseConfig,
        FederatedQuery
    )
    FEDERATION_AVAILABLE = True
except ImportError:
    FEDERATION_AVAILABLE = False
    logger.warning("Enhanced federation not available")


@dataclass
class DatabaseContext:
    """Unified context for a single database connection"""
    connection_id: UUID
    connection_name: str
    database_type: DatabaseType
    database_name: str
    schema_info: Dict
    table_count: int
    total_rows: int
    is_active: bool
    last_updated: datetime
    sample_queries: List[str] = None
    

@dataclass
class MultiDatabaseContext:
    """Aggregated context for all database connections"""
    tenant_id: UUID
    total_connections: int
    active_connections: int
    database_contexts: List[DatabaseContext]
    combined_table_count: int
    combined_row_count: int
    database_types: List[str]
    cross_database_relationships: List[Dict] = None
    generated_at: datetime = None
    

class MultiDatabaseCoordinator:
    """
    Coordinates queries and context across multiple database connections.
    Provides unified view for AI to understand all connected data sources.
    """
    
    def __init__(
        self,
        connection_repository: ConnectionRepository,
        connection_service: ConnectionService,
        schema_cache_service: SchemaCacheService
    ):
        self.connection_repository = connection_repository
        self.connection_service = connection_service
        self.schema_cache_service = schema_cache_service
        
        # Initialize enhanced federation if available
        self.federation = None
        if FEDERATION_AVAILABLE:
            try:
                self.federation = EnhancedCrossDatabaseFederation()
                logger.info("Enhanced cross-database federation initialized")
            except Exception as e:
                logger.error(f"Failed to initialize federation: {e}")
                self.federation = None
        
    async def get_unified_context(self, tenant_id: UUID) -> MultiDatabaseContext:
        """
        Get unified context for all database connections of a tenant.
        This provides AI with complete understanding of all available data sources.
        """
        try:
            # Get all connections for the tenant
            connections = await self.connection_service.get_tenant_connections(tenant_id)
            
            if not connections:
                logger.warning("No connections found for tenant", tenant_id=tenant_id)
                return MultiDatabaseContext(
                    tenant_id=tenant_id,
                    total_connections=0,
                    active_connections=0,
                    database_contexts=[],
                    combined_table_count=0,
                    combined_row_count=0,
                    database_types=[],
                    generated_at=datetime.now()
                )
            
            # Process each connection in parallel
            context_tasks = []
            for conn in connections:
                if conn.is_active:
                    context_tasks.append(self._get_database_context(conn))
            
            # Wait for all contexts to be gathered
            database_contexts = await asyncio.gather(*context_tasks, return_exceptions=True)
            
            # Filter out failed contexts
            valid_contexts = []
            for ctx in database_contexts:
                if isinstance(ctx, DatabaseContext):
                    valid_contexts.append(ctx)
                else:
                    logger.error("Failed to get context for database", error=str(ctx))
            
            # Calculate aggregated metrics
            combined_table_count = sum(ctx.table_count for ctx in valid_contexts)
            combined_row_count = sum(ctx.total_rows for ctx in valid_contexts)
            database_types = list(set(ctx.database_type.value for ctx in valid_contexts))
            
            # Detect cross-database relationships (future enhancement)
            cross_relationships = await self._detect_cross_database_relationships(valid_contexts)
            
            return MultiDatabaseContext(
                tenant_id=tenant_id,
                total_connections=len(connections),
                active_connections=len(valid_contexts),
                database_contexts=valid_contexts,
                combined_table_count=combined_table_count,
                combined_row_count=combined_row_count,
                database_types=database_types,
                cross_database_relationships=cross_relationships,
                generated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error("Failed to get unified context", tenant_id=tenant_id, error=str(e))
            raise
            
    async def _get_database_context(self, connection) -> DatabaseContext:
        """Get context for a single database connection."""
        try:
            # Get cached schema
            schema = await self.schema_cache_service.get_or_discover_schema(connection.id)
            
            if not schema:
                logger.warning("No schema found for connection", connection_id=connection.id)
                return DatabaseContext(
                    connection_id=connection.id,
                    connection_name=connection.name,
                    database_type=connection.database_type,
                    database_name=connection.database_name,
                    schema_info={},
                    table_count=0,
                    total_rows=0,
                    is_active=connection.is_active,
                    last_updated=datetime.now()
                )
            
            # Convert schema to dict format
            schema_dict = self._serialize_schema(schema)
            
            # Calculate metrics
            table_count = sum(len(tables) for tables in schema.schemas.values())
            total_rows = sum(
                table.row_count 
                for tables in schema.schemas.values() 
                for table in tables
                if hasattr(table, 'row_count')
            )
            
            # Generate sample queries for this database
            sample_queries = self._generate_sample_queries(schema, connection.database_type)
            
            return DatabaseContext(
                connection_id=connection.id,
                connection_name=connection.name,
                database_type=connection.database_type,
                database_name=connection.database_name,
                schema_info=schema_dict,
                table_count=table_count,
                total_rows=total_rows,
                is_active=connection.is_active,
                last_updated=schema.discovered_at if hasattr(schema, 'discovered_at') else datetime.now(),
                sample_queries=sample_queries
            )
            
        except Exception as e:
            logger.error("Failed to get database context", 
                        connection_id=connection.id, 
                        error=str(e))
            raise
            
    def _serialize_schema(self, schema) -> Dict:
        """Convert schema object to dictionary."""
        try:
            if hasattr(schema, '__dict__'):
                return asdict(schema)
            elif isinstance(schema, dict):
                return schema
            else:
                # Handle custom schema format
                return {
                    'schemas': getattr(schema, 'schemas', {}),
                    'relationships': getattr(schema, 'relationships', []),
                    'discovered_at': str(getattr(schema, 'discovered_at', datetime.now()))
                }
        except Exception as e:
            logger.error("Failed to serialize schema", error=str(e))
            return {}
            
    def _generate_sample_queries(self, schema, database_type: DatabaseType) -> List[str]:
        """Generate sample queries based on database type and schema."""
        samples = []
        
        try:
            if database_type in [DatabaseType.POSTGRESQL, DatabaseType.MYSQL, DatabaseType.SUPABASE]:
                # SQL databases
                for schema_name, tables in schema.schemas.items():
                    if tables:
                        first_table = tables[0]
                        samples.append(f"SELECT * FROM {schema_name}.{first_table.name} LIMIT 10")
                        samples.append(f"SELECT COUNT(*) FROM {schema_name}.{first_table.name}")
                        
            elif database_type == DatabaseType.MONGODB:
                # MongoDB queries
                for schema_name, collections in schema.schemas.items():
                    if collections:
                        first_collection = collections[0]
                        samples.append(f"db.{first_collection.name}.find().limit(10)")
                        samples.append(f"db.{first_collection.name}.count()")
                        
            elif database_type == DatabaseType.EXCEL:
                # Excel operations
                samples.append("Read all sheets")
                samples.append("Get row count for each sheet")
                
        except Exception as e:
            logger.error("Failed to generate sample queries", error=str(e))
            
        return samples[:5]  # Return max 5 samples
        
    async def _detect_cross_database_relationships(
        self, 
        contexts: List[DatabaseContext]
    ) -> List[Dict]:
        """
        Detect potential relationships between tables across different databases.
        This helps AI understand how data might be related across systems.
        """
        relationships = []
        
        try:
            # Look for common table/column names that might indicate relationships
            for i, ctx1 in enumerate(contexts):
                for j, ctx2 in enumerate(contexts[i+1:], i+1):
                    # Check for potential relationships based on naming patterns
                    common_patterns = self._find_common_patterns(
                        ctx1.schema_info, 
                        ctx2.schema_info
                    )
                    
                    if common_patterns:
                        relationships.append({
                            'source_db': ctx1.connection_name,
                            'target_db': ctx2.connection_name,
                            'patterns': common_patterns,
                            'confidence': self._calculate_relationship_confidence(common_patterns)
                        })
                        
        except Exception as e:
            logger.error("Failed to detect cross-database relationships", error=str(e))
            
        return relationships
        
    def _find_common_patterns(self, schema1: Dict, schema2: Dict) -> List[str]:
        """Find common naming patterns between schemas."""
        patterns = []
        
        try:
            # Extract table names from both schemas
            tables1 = set()
            tables2 = set()
            
            if 'schemas' in schema1:
                for schema_tables in schema1['schemas'].values():
                    if isinstance(schema_tables, list):
                        tables1.update([t['name'] for t in schema_tables if 'name' in t])
                        
            if 'schemas' in schema2:
                for schema_tables in schema2['schemas'].values():
                    if isinstance(schema_tables, list):
                        tables2.update([t['name'] for t in schema_tables if 'name' in t])
                        
            # Find common table names or patterns
            common_tables = tables1.intersection(tables2)
            if common_tables:
                patterns.extend([f"Common table: {t}" for t in common_tables])
                
            # Look for ID pattern matches (e.g., customer_id, user_id)
            id_patterns1 = {t for t in tables1 if t.endswith('_id') or t.endswith('Id')}
            id_patterns2 = {t for t in tables2 if t.endswith('_id') or t.endswith('Id')}
            common_ids = id_patterns1.intersection(id_patterns2)
            if common_ids:
                patterns.extend([f"Common ID pattern: {id}" for id in common_ids])
                
        except Exception as e:
            logger.debug("Error finding patterns", error=str(e))
            
        return patterns
        
    def _calculate_relationship_confidence(self, patterns: List[str]) -> float:
        """Calculate confidence score for detected relationships."""
        if not patterns:
            return 0.0
            
        # Simple scoring based on pattern count and type
        score = min(len(patterns) * 0.2, 1.0)
        
        # Boost score for exact table matches
        if any('Common table:' in p for p in patterns):
            score = min(score + 0.3, 1.0)
            
        return score
        
    async def route_query_to_database(
        self,
        question: str,
        context: MultiDatabaseContext
    ) -> Tuple[UUID, str]:
        """
        Intelligently route a query to the most appropriate database.
        Returns (connection_id, reasoning)
        """
        if not context.database_contexts:
            raise ValueError("No databases available")
            
        # For now, use simple keyword matching
        # In production, this would use AI to understand intent
        question_lower = question.lower()
        
        for db_ctx in context.database_contexts:
            schema_str = str(db_ctx.schema_info).lower()
            
            # Check if question mentions specific tables from this database
            if any(table in question_lower for table in schema_str.split()):
                return db_ctx.connection_id, f"Query mentions tables from {db_ctx.connection_name}"
                
        # Default to first active database
        return context.database_contexts[0].connection_id, "Using default database"
        
    def generate_cross_database_query_plan(
        self,
        question: str,
        context: MultiDatabaseContext
    ) -> Dict[str, Any]:
        """
        Generate a query plan that might span multiple databases.
        This is for future enhancement where we can join data across systems.
        """
        plan = {
            'question': question,
            'databases_involved': [],
            'execution_steps': [],
            'aggregation_needed': False,
            'estimated_complexity': 'simple'
        }
        
        # Analyze which databases might be needed
        for db_ctx in context.database_contexts:
            if self._is_database_relevant(question, db_ctx):
                plan['databases_involved'].append({
                    'connection_id': str(db_ctx.connection_id),
                    'name': db_ctx.connection_name,
                    'type': db_ctx.database_type.value
                })
                
        # Determine if cross-database aggregation is needed
        if len(plan['databases_involved']) > 1:
            plan['aggregation_needed'] = True
            plan['estimated_complexity'] = 'complex'
            plan['execution_steps'] = [
                "Query each relevant database",
                "Normalize results to common format",
                "Aggregate results in memory",
                "Apply final transformations"
            ]
        else:
            plan['execution_steps'] = [
                "Execute query on single database",
                "Format results"
            ]
            
        return plan
        
    def _is_database_relevant(self, question: str, db_context: DatabaseContext) -> bool:
        """Determine if a database is relevant to the question."""
        # Simple keyword matching for now
        question_lower = question.lower()
        
        # Check database name
        if db_context.connection_name.lower() in question_lower:
            return True
            
        # Check for table names in schema
        try:
            schema_str = str(db_context.schema_info).lower()
            common_words = set(question_lower.split()) & set(schema_str.split())
            return len(common_words) > 2  # Arbitrary threshold
        except:
            return False
    
    async def register_databases_for_federation(self, context: MultiDatabaseContext):
        """Register all databases with the federation engine."""
        if not self.federation:
            logger.warning("Federation not available")
            return False
            
        try:
            for db_ctx in context.database_contexts:
                if db_ctx.is_active:
                    # Get connection details
                    connection = await self.connection_repository.get_by_id(db_ctx.connection_id)
                    if connection:
                        await self.federation.register_database(
                            database_id=str(db_ctx.connection_id),
                            database_type=db_ctx.database_type.value,
                            connection_string=connection.connection_string,
                            schema=db_ctx.schema_info
                        )
                        logger.info(f"Registered database {db_ctx.connection_name} for federation")
            return True
        except Exception as e:
            logger.error(f"Failed to register databases for federation: {e}")
            return False
    
    async def execute_federated_query(
        self,
        query_text: str,
        context: MultiDatabaseContext,
        sessions: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Execute a query across multiple databases using enhanced federation."""
        if not self.federation:
            return {
                'success': False,
                'error': 'Federation not available',
                'data': []
            }
        
        try:
            # Register databases if not already done
            await self.register_databases_for_federation(context)
            
            # Determine which databases are involved
            involved_databases = []
            schema_mappings = {}
            
            for db_ctx in context.database_contexts:
                if self._is_database_relevant(query_text, db_ctx):
                    db_id = str(db_ctx.connection_id)
                    involved_databases.append(db_id)
                    schema_mappings[db_id] = db_ctx.schema_info
            
            if not involved_databases:
                # Use all active databases if none specifically identified
                involved_databases = [
                    str(db_ctx.connection_id) 
                    for db_ctx in context.database_contexts 
                    if db_ctx.is_active
                ]
                schema_mappings = {
                    str(db_ctx.connection_id): db_ctx.schema_info
                    for db_ctx in context.database_contexts
                    if db_ctx.is_active
                }
            
            # Analyze and create federated query plan
            federated_query = await self.federation.analyze_cross_database_query(
                query_text=query_text,
                involved_databases=involved_databases,
                schema_mappings=schema_mappings
            )
            
            # Execute the federated query
            if sessions:
                result = await self.federation.execute_federated_query(
                    federated_query=federated_query,
                    sessions=sessions
                )
            else:
                # Create sessions if not provided
                result = await self._execute_with_new_sessions(federated_query, context)
            
            return result
            
        except Exception as e:
            logger.error(f"Federated query execution failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'data': []
            }
    
    async def _execute_with_new_sessions(
        self,
        federated_query: Any,
        context: MultiDatabaseContext
    ) -> Dict[str, Any]:
        """Execute federated query with newly created sessions."""
        sessions = {}
        try:
            # Create sessions for each involved database
            for db_id in federated_query.source_queries.keys():
                # Find the database context
                db_ctx = next(
                    (ctx for ctx in context.database_contexts 
                     if str(ctx.connection_id) == db_id),
                    None
                )
                if db_ctx:
                    # Get connection and create session
                    connection = await self.connection_repository.get_by_id(db_ctx.connection_id)
                    if connection:
                        session = await self.connection_service.create_session(connection)
                        sessions[db_id] = session
            
            # Execute the query
            result = await self.federation.execute_federated_query(
                federated_query=federated_query,
                sessions=sessions
            )
            
            return result
            
        finally:
            # Clean up sessions
            for session in sessions.values():
                try:
                    await session.close()
                except:
                    pass
    
    async def get_federation_statistics(self) -> Dict:
        """Get statistics about federation capabilities and usage."""
        if not self.federation:
            return {'federation_enabled': False}
        
        stats = await self.federation.get_federation_statistics()
        stats['federation_enabled'] = True
        return stats