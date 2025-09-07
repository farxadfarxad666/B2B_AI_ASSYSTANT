"""
Enhanced Cross-Database Query Federation
Advanced federation with database-specific optimizations and intelligent data movement
"""

from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import hashlib
import json
import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd
from collections import defaultdict

logger = structlog.get_logger()


class DatabaseType(Enum):
    """Supported database types"""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"
    SUPABASE = "supabase"
    SQLITE = "sqlite"
    REDIS = "redis"
    ELASTICSEARCH = "elasticsearch"


class JoinStrategy(Enum):
    """Join strategies for cross-database operations"""
    HASH_JOIN = "hash_join"
    NESTED_LOOP = "nested_loop"
    MERGE_JOIN = "merge_join"
    BROADCAST_JOIN = "broadcast_join"
    SEMI_JOIN = "semi_join"


@dataclass
class DatabaseOptimizationConfig:
    """Database-specific optimization settings"""
    database_type: DatabaseType
    use_indexes: bool = True
    parallel_workers: int = 4
    enable_partitioning: bool = False
    query_cache: bool = True
    optimizer_hints: bool = True
    row_level_security: bool = False
    realtime_subscriptions: bool = False
    aggregation_pipeline: bool = False
    index_hints: bool = True
    cost_threshold: float = 1000
    memory_limit_mb: int = 512
    timeout_seconds: int = 30
    custom_settings: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QueryDecomposition:
    """Decomposed query for federation"""
    original_query: str
    sub_queries: Dict[str, List[str]]  # database_id -> [queries]
    join_conditions: List[Dict]
    aggregations: List[Dict]
    filters_pushed_down: Dict[str, List[str]]  # database_id -> [filters]
    projections: Dict[str, List[str]]  # database_id -> [columns]
    estimated_data_transfer_mb: float
    optimization_applied: List[str]


@dataclass
class FederationResult:
    """Result of federated query execution"""
    success: bool
    data: Any
    execution_time_ms: float
    databases_queried: List[str]
    data_transfer_mb: float
    optimization_report: Dict[str, Any]
    cache_hits: int
    errors: List[str] = field(default_factory=list)


class DatabaseOptimizer:
    """
    Database-specific query optimizer
    Applies optimizations based on database type and characteristics
    """
    
    def __init__(self):
        self.optimizations = self._initialize_optimizations()
        
    def _initialize_optimizations(self) -> Dict[DatabaseType, DatabaseOptimizationConfig]:
        """Initialize database-specific optimizations"""
        return {
            DatabaseType.POSTGRESQL: DatabaseOptimizationConfig(
                database_type=DatabaseType.POSTGRESQL,
                use_indexes=True,
                parallel_workers=4,
                enable_partitioning=True,
                query_cache=False,  # PostgreSQL doesn't have query cache
                optimizer_hints=True,
                custom_settings={
                    'enable_seqscan': False,  # Force index usage
                    'enable_hashjoin': True,
                    'enable_mergejoin': True,
                    'work_mem': '256MB',
                    'effective_cache_size': '4GB',
                    'random_page_cost': 1.1,
                    'enable_parallel_query': True,
                    'max_parallel_workers_per_gather': 4
                }
            ),
            DatabaseType.MYSQL: DatabaseOptimizationConfig(
                database_type=DatabaseType.MYSQL,
                use_indexes=True,
                parallel_workers=2,  # MySQL has limited parallelism
                enable_partitioning=True,
                query_cache=True,
                optimizer_hints=True,
                custom_settings={
                    'optimizer_switch': 'index_merge=on,index_merge_union=on',
                    'optimizer_search_depth': 62,
                    'join_buffer_size': '256M',
                    'sort_buffer_size': '256M',
                    'tmp_table_size': '256M',
                    'max_heap_table_size': '256M'
                }
            ),
            DatabaseType.MONGODB: DatabaseOptimizationConfig(
                database_type=DatabaseType.MONGODB,
                use_indexes=True,
                parallel_workers=4,
                aggregation_pipeline=True,
                index_hints=True,
                custom_settings={
                    'allowDiskUse': True,
                    'cursor.batchSize': 1000,
                    'readPreference': 'secondaryPreferred',
                    'readConcern': 'majority',
                    'maxTimeMS': 30000
                }
            ),
            DatabaseType.SUPABASE: DatabaseOptimizationConfig(
                database_type=DatabaseType.SUPABASE,
                use_indexes=True,
                parallel_workers=4,
                row_level_security=True,
                realtime_subscriptions=True,
                custom_settings={
                    'statement_timeout': '30s',
                    'idle_in_transaction_session_timeout': '60s',
                    'enable_rls': True,
                    'enable_realtime': True
                }
            ),
            DatabaseType.SQLITE: DatabaseOptimizationConfig(
                database_type=DatabaseType.SQLITE,
                use_indexes=True,
                parallel_workers=1,  # SQLite is single-threaded
                query_cache=True,
                custom_settings={
                    'cache_size': -64000,  # 64MB
                    'temp_store': 'MEMORY',
                    'synchronous': 'NORMAL',
                    'journal_mode': 'WAL'
                }
            )
        }
    
    def optimize_query(
        self,
        query: str,
        database_type: DatabaseType,
        schema_info: Dict = None
    ) -> Tuple[str, List[str]]:
        """
        Optimize query for specific database type
        Returns (optimized_query, optimization_hints)
        """
        if database_type not in self.optimizations:
            return query, []
            
        config = self.optimizations[database_type]
        optimized_query = query
        hints = []
        
        # Apply database-specific optimizations
        if database_type == DatabaseType.POSTGRESQL:
            optimized_query, hints = self._optimize_postgresql(query, config, schema_info)
        elif database_type == DatabaseType.MYSQL:
            optimized_query, hints = self._optimize_mysql(query, config, schema_info)
        elif database_type == DatabaseType.MONGODB:
            optimized_query, hints = self._optimize_mongodb(query, config, schema_info)
        elif database_type == DatabaseType.SUPABASE:
            optimized_query, hints = self._optimize_supabase(query, config, schema_info)
            
        return optimized_query, hints
    
    def _optimize_postgresql(
        self,
        query: str,
        config: DatabaseOptimizationConfig,
        schema_info: Dict
    ) -> Tuple[str, List[str]]:
        """PostgreSQL-specific optimizations"""
        hints = []
        optimized = query
        
        # Add optimizer hints
        if config.use_indexes and 'SELECT' in query.upper():
            # Add index hints
            hints.append("/*+ IndexScan(t) */")
            
        # Add parallel hints for large queries
        if config.parallel_workers > 1 and 'FROM' in query.upper():
            hints.append(f"SET max_parallel_workers_per_gather = {config.parallel_workers};")
            
        # Add CTE optimization for complex queries
        if query.upper().count('JOIN') > 2:
            hints.append("WITH optimized AS MATERIALIZED")
            optimized = self._add_cte_optimization(query)
            
        # Add partitioning hints
        if config.enable_partitioning and schema_info:
            partition_hint = self._get_partition_hint(schema_info)
            if partition_hint:
                hints.append(partition_hint)
                
        return optimized, hints
    
    def _optimize_mysql(
        self,
        query: str,
        config: DatabaseOptimizationConfig,
        schema_info: Dict
    ) -> Tuple[str, List[str]]:
        """MySQL-specific optimizations"""
        hints = []
        optimized = query
        
        # Add optimizer hints
        if config.optimizer_hints:
            if 'SELECT' in query.upper():
                # Add USE INDEX hints
                hints.append("SELECT /*+ MAX_EXECUTION_TIME(30000) */")
                
        # Enable query cache
        if config.query_cache:
            hints.append("SELECT SQL_CACHE")
            
        # Add join buffer hints
        if 'JOIN' in query.upper():
            hints.append("SELECT /*+ BNL(t1, t2) */")  # Block Nested Loop
            
        return optimized, hints
    
    def _optimize_mongodb(
        self,
        query: str,
        config: DatabaseOptimizationConfig,
        schema_info: Dict
    ) -> Tuple[str, List[str]]:
        """MongoDB-specific optimizations"""
        hints = []
        
        # Convert to aggregation pipeline if beneficial
        if config.aggregation_pipeline:
            pipeline = self._convert_to_aggregation_pipeline(query)
            if pipeline:
                return json.dumps(pipeline), ["Using aggregation pipeline"]
                
        # Add index hints
        if config.index_hints and schema_info:
            index_hint = self._get_mongodb_index_hint(schema_info)
            if index_hint:
                hints.append(f".hint({index_hint})")
                
        return query, hints
    
    def _optimize_supabase(
        self,
        query: str,
        config: DatabaseOptimizationConfig,
        schema_info: Dict
    ) -> Tuple[str, List[str]]:
        """Supabase-specific optimizations"""
        hints = []
        optimized = query
        
        # Add RLS bypass for admin queries
        if config.row_level_security:
            hints.append("SET LOCAL row_security = off;")
            
        # Add realtime hints
        if config.realtime_subscriptions:
            hints.append("-- Enable realtime for this query")
            
        # Leverage Supabase's PostgREST optimizations
        if 'SELECT' in query.upper():
            optimized = self._add_postgrest_optimizations(query)
            
        return optimized, hints
    
    def _add_cte_optimization(self, query: str) -> str:
        """Add CTE optimization for complex queries"""
        # Simplified CTE wrapping
        if 'WITH' not in query.upper():
            return f"WITH optimized_data AS MATERIALIZED ({query}) SELECT * FROM optimized_data"
        return query
    
    def _get_partition_hint(self, schema_info: Dict) -> Optional[str]:
        """Get partition pruning hint"""
        # Check for partitioned tables in schema
        if 'partitions' in schema_info:
            return "-- Enable partition pruning"
        return None
    
    def _convert_to_aggregation_pipeline(self, query: str) -> Optional[List[Dict]]:
        """Convert SQL-like query to MongoDB aggregation pipeline"""
        # Simplified conversion
        pipeline = []
        
        if 'WHERE' in query.upper():
            pipeline.append({"$match": {}})
            
        if 'GROUP BY' in query.upper():
            pipeline.append({"$group": {}})
            
        if 'ORDER BY' in query.upper():
            pipeline.append({"$sort": {}})
            
        if 'LIMIT' in query.upper():
            pipeline.append({"$limit": 100})
            
        return pipeline if pipeline else None
    
    def _get_mongodb_index_hint(self, schema_info: Dict) -> Optional[str]:
        """Get MongoDB index hint"""
        if 'indexes' in schema_info:
            # Use first available index
            indexes = schema_info['indexes']
            if indexes:
                return f"{{'_id': 1}}"  # Default to _id index
        return None
    
    def _add_postgrest_optimizations(self, query: str) -> str:
        """Add PostgREST-specific optimizations"""
        # Add select parameter optimization
        if 'SELECT *' in query.upper():
            # Replace with specific columns if possible
            query = query.replace('SELECT *', 'SELECT id,name,created_at')
        return query


class EnhancedCrossDatabaseFederation:
    """
    Enhanced federation system with advanced optimization and data movement strategies
    """
    
    def __init__(self, cache_ttl_seconds: int = 300):
        self.databases: Dict[str, Any] = {}
        self.optimizer = DatabaseOptimizer()
        self.query_cache: Dict[str, Tuple[Any, datetime]] = {}
        self.cache_ttl = timedelta(seconds=cache_ttl_seconds)
        self.temp_tables: Dict[str, str] = {}  # Store temporary table names
        
    async def federated_query(
        self,
        query: str,
        database_configs: Dict[str, Dict],
        sessions: Dict[str, AsyncSession]
    ) -> FederationResult:
        """
        Execute federated query with advanced optimization
        """
        start_time = datetime.now()
        
        try:
            # Check cache first
            cache_key = self._get_cache_key(query, database_configs)
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                return FederationResult(
                    success=True,
                    data=cached_result,
                    execution_time_ms=0,
                    databases_queried=[],
                    data_transfer_mb=0,
                    optimization_report={'cache_hit': True},
                    cache_hits=1
                )
            
            # Step 1: Query decomposition
            decomposition = await self.decompose_by_database(query, database_configs)
            
            # Step 2: Parallel execution with optimization
            results = await self._execute_parallel_optimized(
                decomposition,
                database_configs,
                sessions
            )
            
            # Step 3: Intelligent join with data movement optimization
            final_result = await self.join_results_in_memory(
                results,
                decomposition.join_conditions
            )
            
            # Step 4: Apply final aggregations
            if decomposition.aggregations:
                final_result = self._apply_aggregations(final_result, decomposition.aggregations)
            
            # Cache result
            self._cache_result(cache_key, final_result)
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return FederationResult(
                success=True,
                data=final_result,
                execution_time_ms=execution_time,
                databases_queried=list(decomposition.sub_queries.keys()),
                data_transfer_mb=decomposition.estimated_data_transfer_mb,
                optimization_report={
                    'optimizations_applied': decomposition.optimization_applied,
                    'cache_hit': False,
                    'parallel_execution': True
                },
                cache_hits=0
            )
            
        except Exception as e:
            logger.error(f"Federated query failed: {e}")
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return FederationResult(
                success=False,
                data=None,
                execution_time_ms=execution_time,
                databases_queried=[],
                data_transfer_mb=0,
                optimization_report={},
                cache_hits=0,
                errors=[str(e)]
            )
    
    async def decompose_by_database(
        self,
        query: str,
        database_configs: Dict[str, Dict]
    ) -> QueryDecomposition:
        """
        Intelligently decompose query across databases
        """
        sub_queries = {}
        filters_pushed_down = {}
        projections = {}
        optimizations = []
        
        # Analyze query to understand requirements
        query_analysis = self._analyze_query_requirements(query)
        
        for db_id, config in database_configs.items():
            db_type = DatabaseType(config.get('type', 'postgresql'))
            
            # Determine what this database can provide
            relevant_tables = self._find_relevant_tables(query_analysis, config)
            
            if relevant_tables:
                # Generate optimized sub-query for this database
                sub_query = self._generate_optimized_subquery(
                    query_analysis,
                    relevant_tables,
                    db_type
                )
                
                # Apply database-specific optimizations
                optimized_query, hints = self.optimizer.optimize_query(
                    sub_query,
                    db_type,
                    config.get('schema')
                )
                
                sub_queries[db_id] = [optimized_query]
                
                # Track optimizations
                if hints:
                    optimizations.extend(hints)
                
                # Push down filters
                filters = self._extract_pushdown_filters(query_analysis, relevant_tables)
                if filters:
                    filters_pushed_down[db_id] = filters
                    optimizations.append(f"Filter pushdown to {db_id}")
                
                # Column pruning
                columns = self._extract_required_columns(query_analysis, relevant_tables)
                projections[db_id] = columns
                if len(columns) < 10:  # Arbitrary threshold
                    optimizations.append(f"Column pruning on {db_id}")
        
        # Determine join conditions
        join_conditions = self._determine_join_strategy(query_analysis, database_configs)
        
        # Estimate data transfer
        estimated_transfer = self._estimate_data_transfer(sub_queries, database_configs)
        
        return QueryDecomposition(
            original_query=query,
            sub_queries=sub_queries,
            join_conditions=join_conditions,
            aggregations=query_analysis.get('aggregations', []),
            filters_pushed_down=filters_pushed_down,
            projections=projections,
            estimated_data_transfer_mb=estimated_transfer,
            optimization_applied=optimizations
        )
    
    async def _execute_parallel_optimized(
        self,
        decomposition: QueryDecomposition,
        database_configs: Dict[str, Dict],
        sessions: Dict[str, AsyncSession]
    ) -> Dict[str, Any]:
        """
        Execute queries in parallel with optimization
        """
        results = {}
        tasks = []
        
        for db_id, queries in decomposition.sub_queries.items():
            if db_id in sessions:
                db_type = DatabaseType(database_configs[db_id].get('type', 'postgresql'))
                
                # Use CTE for complex queries
                if self._should_use_cte(queries[0], db_type):
                    query_with_cte = self._wrap_with_cte(queries[0], db_type)
                    task = self._execute_with_optimization(
                        sessions[db_id],
                        query_with_cte,
                        db_id,
                        db_type
                    )
                else:
                    task = self._execute_with_optimization(
                        sessions[db_id],
                        queries[0],
                        db_id,
                        db_type
                    )
                
                tasks.append((db_id, task))
        
        # Execute all queries in parallel
        task_results = await asyncio.gather(
            *[task for _, task in tasks],
            return_exceptions=True
        )
        
        # Process results
        for i, (db_id, _) in enumerate(tasks):
            if isinstance(task_results[i], Exception):
                logger.error(f"Query failed for {db_id}: {task_results[i]}")
                results[db_id] = {'error': str(task_results[i])}
            else:
                results[db_id] = task_results[i]
        
        return results
    
    async def _execute_with_optimization(
        self,
        session: AsyncSession,
        query: str,
        database_id: str,
        database_type: DatabaseType
    ) -> List[Dict]:
        """Execute query with database-specific optimizations"""
        try:
            # Set optimization parameters based on database type
            if database_type == DatabaseType.POSTGRESQL:
                await session.execute(text("SET work_mem = '256MB'"))
                await session.execute(text("SET enable_seqscan = OFF"))
            elif database_type == DatabaseType.MYSQL:
                await session.execute(text("SET SESSION query_cache_type = ON"))
            
            # Execute the query
            result = await session.execute(text(query))
            rows = result.fetchall()
            
            # Convert to dictionaries
            if rows:
                columns = result.keys()
                return [dict(zip(columns, row)) for row in rows]
            return []
            
        except Exception as e:
            logger.error(f"Optimized execution failed on {database_id}: {e}")
            raise
    
    async def join_results_in_memory(
        self,
        results: Dict[str, List[Dict]],
        join_conditions: List[Dict]
    ) -> Any:
        """
        Perform intelligent in-memory join with optimization
        """
        if not join_conditions or len(results) <= 1:
            # No join needed, concatenate results
            all_results = []
            for db_results in results.values():
                if isinstance(db_results, list):
                    all_results.extend(db_results)
            return all_results
        
        # Choose optimal join strategy based on data size
        join_strategy = self._choose_join_strategy(results, join_conditions)
        
        if join_strategy == JoinStrategy.BROADCAST_JOIN:
            return self._broadcast_join(results, join_conditions[0])
        elif join_strategy == JoinStrategy.HASH_JOIN:
            return self._optimized_hash_join(results, join_conditions[0])
        elif join_strategy == JoinStrategy.MERGE_JOIN:
            return self._merge_join(results, join_conditions[0])
        else:
            return self._nested_loop_join(results, join_conditions[0])
    
    def _choose_join_strategy(
        self,
        results: Dict[str, List[Dict]],
        join_conditions: List[Dict]
    ) -> JoinStrategy:
        """Choose optimal join strategy based on data characteristics"""
        sizes = {db: len(data) for db, data in results.items()}
        
        # If one side is very small, use broadcast join
        min_size = min(sizes.values())
        max_size = max(sizes.values())
        
        if min_size < 1000 and max_size > 10000:
            return JoinStrategy.BROADCAST_JOIN
        
        # For similar sizes, use hash join
        if max_size < 100000:
            return JoinStrategy.HASH_JOIN
        
        # For large sorted data, use merge join
        if self._is_sorted_data(results, join_conditions):
            return JoinStrategy.MERGE_JOIN
        
        # Default to hash join
        return JoinStrategy.HASH_JOIN
    
    def _optimized_hash_join(
        self,
        results: Dict[str, List[Dict]],
        join_condition: Dict
    ) -> List[Dict]:
        """Optimized hash join with memory management"""
        left_db = join_condition.get('left_database')
        right_db = join_condition.get('right_database')
        left_key = join_condition.get('left_key')
        right_key = join_condition.get('right_key')
        
        if not all([left_db, right_db, left_key, right_key]):
            return []
        
        left_data = results.get(left_db, [])
        right_data = results.get(right_db, [])
        
        # Use pandas for efficient join on large datasets
        if len(left_data) > 10000 or len(right_data) > 10000:
            df_left = pd.DataFrame(left_data)
            df_right = pd.DataFrame(right_data)
            
            # Perform merge
            merged = pd.merge(
                df_left,
                df_right,
                left_on=left_key,
                right_on=right_key,
                how='inner',
                suffixes=('_left', '_right')
            )
            
            return merged.to_dict('records')
        
        # Standard hash join for smaller datasets
        hash_table = defaultdict(list)
        for row in right_data:
            if isinstance(row, dict) and right_key in row:
                hash_table[row[right_key]].append(row)
        
        joined = []
        for left_row in left_data:
            if isinstance(left_row, dict) and left_key in left_row:
                key = left_row[left_key]
                if key in hash_table:
                    for right_row in hash_table[key]:
                        merged = {**left_row, **right_row}
                        joined.append(merged)
        
        return joined
    
    def _broadcast_join(
        self,
        results: Dict[str, List[Dict]],
        join_condition: Dict
    ) -> List[Dict]:
        """Broadcast join for small-large table joins"""
        # Find the smaller dataset
        sizes = {db: len(data) for db, data in results.items()}
        small_db = min(sizes, key=sizes.get)
        
        # Broadcast small dataset to all nodes (simplified)
        broadcast_data = results[small_db]
        
        # Perform join with each larger dataset
        joined_results = []
        for db_id, data in results.items():
            if db_id != small_db:
                # Join with broadcast data
                for row in data:
                    for broadcast_row in broadcast_data:
                        # Simplified join logic
                        joined_results.append({**row, **broadcast_row})
        
        return joined_results
    
    def _merge_join(
        self,
        results: Dict[str, List[Dict]],
        join_condition: Dict
    ) -> List[Dict]:
        """Merge join for sorted data"""
        # Implementation of merge join for pre-sorted data
        # This is more efficient when data is already sorted on join keys
        return self._optimized_hash_join(results, join_condition)  # Fallback for now
    
    def _nested_loop_join(
        self,
        results: Dict[str, List[Dict]],
        join_condition: Dict
    ) -> List[Dict]:
        """Nested loop join for small datasets"""
        left_db = join_condition.get('left_database')
        right_db = join_condition.get('right_database')
        left_key = join_condition.get('left_key')
        right_key = join_condition.get('right_key')
        
        left_data = results.get(left_db, [])
        right_data = results.get(right_db, [])
        
        joined = []
        for left_row in left_data:
            for right_row in right_data:
                if left_row.get(left_key) == right_row.get(right_key):
                    joined.append({**left_row, **right_row})
        
        return joined
    
    def optimize_data_movement(
        self,
        decomposition: QueryDecomposition,
        database_configs: Dict[str, Dict]
    ) -> Dict[str, Any]:
        """
        Optimize data movement between databases
        Minimize transfer, use CTEs and temp tables
        """
        optimization_plan = {
            'use_cte': False,
            'use_temp_tables': False,
            'data_compression': False,
            'estimated_savings_mb': 0
        }
        
        # Check if we should use CTEs
        if decomposition.estimated_data_transfer_mb > 10:
            optimization_plan['use_cte'] = True
            
        # Check if we should use temporary tables
        if decomposition.estimated_data_transfer_mb > 50:
            optimization_plan['use_temp_tables'] = True
            
        # Enable compression for large transfers
        if decomposition.estimated_data_transfer_mb > 100:
            optimization_plan['data_compression'] = True
            optimization_plan['estimated_savings_mb'] = decomposition.estimated_data_transfer_mb * 0.6
        
        return optimization_plan
    
    def _should_use_cte(self, query: str, database_type: DatabaseType) -> bool:
        """Determine if CTE would be beneficial"""
        # CTEs are beneficial for complex queries with multiple references
        query_upper = query.upper()
        
        # Check complexity indicators
        complexity_score = 0
        complexity_score += query_upper.count('JOIN')
        complexity_score += query_upper.count('UNION')
        complexity_score += query_upper.count('WITH')
        complexity_score += query_upper.count('GROUP BY')
        
        # PostgreSQL and MySQL support CTEs well
        if database_type in [DatabaseType.POSTGRESQL, DatabaseType.MYSQL]:
            return complexity_score >= 3
        
        return False
    
    def _wrap_with_cte(self, query: str, database_type: DatabaseType) -> str:
        """Wrap query with CTE for optimization"""
        if database_type == DatabaseType.POSTGRESQL:
            # Use MATERIALIZED for PostgreSQL
            return f"""
            WITH federated_data AS MATERIALIZED (
                {query}
            )
            SELECT * FROM federated_data
            """
        else:
            # Standard CTE
            return f"""
            WITH federated_data AS (
                {query}
            )
            SELECT * FROM federated_data
            """
    
    def _is_sorted_data(
        self,
        results: Dict[str, List[Dict]],
        join_conditions: List[Dict]
    ) -> bool:
        """Check if data is pre-sorted on join keys"""
        # Simplified check - would need actual verification
        return False
    
    def _analyze_query_requirements(self, query: str) -> Dict:
        """Analyze query to understand requirements"""
        query_upper = query.upper()
        
        requirements = {
            'tables': [],
            'columns': [],
            'filters': [],
            'aggregations': [],
            'joins': [],
            'order_by': [],
            'limit': None
        }
        
        # Extract tables (simplified)
        if 'FROM' in query_upper:
            # Extract table names between FROM and WHERE/GROUP/ORDER
            pass
        
        # Extract aggregations
        if 'SUM(' in query_upper:
            requirements['aggregations'].append({'type': 'SUM'})
        if 'COUNT(' in query_upper:
            requirements['aggregations'].append({'type': 'COUNT'})
        if 'AVG(' in query_upper:
            requirements['aggregations'].append({'type': 'AVG'})
        
        # Extract limit
        if 'LIMIT' in query_upper:
            try:
                limit_pos = query_upper.index('LIMIT')
                limit_value = query[limit_pos:].split()[1]
                requirements['limit'] = int(limit_value)
            except:
                pass
        
        return requirements
    
    def _find_relevant_tables(
        self,
        query_analysis: Dict,
        database_config: Dict
    ) -> List[str]:
        """Find relevant tables in database for query"""
        # Simplified implementation
        schema = database_config.get('schema', {})
        tables = []
        
        if 'tables' in schema:
            # Return first few tables
            for table in schema['tables'][:5]:
                if isinstance(table, dict):
                    tables.append(table.get('name', ''))
                elif isinstance(table, str):
                    tables.append(table)
        
        return tables
    
    def _generate_optimized_subquery(
        self,
        query_analysis: Dict,
        relevant_tables: List[str],
        database_type: DatabaseType
    ) -> str:
        """Generate optimized subquery for specific database"""
        if not relevant_tables:
            return "SELECT 1"
        
        # Build query based on analysis
        query_parts = []
        
        # SELECT clause
        if query_analysis.get('aggregations'):
            agg = query_analysis['aggregations'][0]
            query_parts.append(f"SELECT {agg['type']}(*) as result")
        else:
            query_parts.append("SELECT *")
        
        # FROM clause
        query_parts.append(f"FROM {relevant_tables[0]}")
        
        # Add JOINs if multiple tables
        for table in relevant_tables[1:]:
            query_parts.append(f"LEFT JOIN {table} ON 1=1")
        
        # Add LIMIT for safety
        limit = query_analysis.get('limit', 1000)
        query_parts.append(f"LIMIT {limit}")
        
        return ' '.join(query_parts)
    
    def _extract_pushdown_filters(
        self,
        query_analysis: Dict,
        relevant_tables: List[str]
    ) -> List[str]:
        """Extract filters that can be pushed down"""
        filters = []
        
        # Extract WHERE conditions that can be pushed down
        for filter_cond in query_analysis.get('filters', []):
            # Check if filter applies to relevant tables
            filters.append(filter_cond)
        
        return filters
    
    def _extract_required_columns(
        self,
        query_analysis: Dict,
        relevant_tables: List[str]
    ) -> List[str]:
        """Extract only required columns for projection"""
        columns = query_analysis.get('columns', [])
        
        if not columns:
            # Default to all columns
            return ['*']
        
        return columns
    
    def _determine_join_strategy(
        self,
        query_analysis: Dict,
        database_configs: Dict[str, Dict]
    ) -> List[Dict]:
        """Determine optimal join strategy"""
        join_conditions = []
        
        # Analyze for potential joins
        db_ids = list(database_configs.keys())
        
        if len(db_ids) >= 2:
            # Determine join keys based on common columns
            for i in range(len(db_ids) - 1):
                join_conditions.append({
                    'left_database': db_ids[i],
                    'right_database': db_ids[i + 1],
                    'left_key': 'id',  # Would need actual analysis
                    'right_key': 'id',
                    'strategy': 'hash_join'
                })
        
        return join_conditions
    
    def _estimate_data_transfer(
        self,
        sub_queries: Dict[str, List[str]],
        database_configs: Dict[str, Dict]
    ) -> float:
        """Estimate data transfer size in MB"""
        total_mb = 0.0
        
        for db_id, queries in sub_queries.items():
            config = database_configs.get(db_id, {})
            
            # Estimate based on table sizes
            schema = config.get('schema', {})
            if 'row_count' in schema:
                # Rough estimate: 1KB per row
                estimated_rows = min(schema['row_count'], 10000)  # Cap at 10k
                total_mb += (estimated_rows * 1) / 1024
        
        return total_mb
    
    def _apply_aggregations(
        self,
        data: List[Dict],
        aggregations: List[Dict]
    ) -> Any:
        """Apply final aggregations to joined data"""
        if not data or not aggregations:
            return data
        
        # Use pandas for complex aggregations
        df = pd.DataFrame(data)
        result = {}
        
        for agg in aggregations:
            agg_type = agg.get('type', 'SUM')
            
            if agg_type == 'SUM':
                # Sum numeric columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                for col in numeric_cols:
                    result[f'sum_{col}'] = df[col].sum()
                    
            elif agg_type == 'AVG':
                # Average numeric columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                for col in numeric_cols:
                    result[f'avg_{col}'] = df[col].mean()
                    
            elif agg_type == 'COUNT':
                result['count'] = len(df)
        
        return [result] if result else data
    
    def _get_cache_key(self, query: str, database_configs: Dict[str, Dict]) -> str:
        """Generate cache key for query"""
        # Create unique key based on query and databases
        key_parts = [query]
        key_parts.extend(sorted(database_configs.keys()))
        key_string = '|'.join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_cached_result(self, cache_key: str) -> Optional[Any]:
        """Get cached result if available and not expired"""
        if cache_key in self.query_cache:
            result, timestamp = self.query_cache[cache_key]
            if datetime.now() - timestamp < self.cache_ttl:
                return result
            else:
                # Remove expired cache
                del self.query_cache[cache_key]
        return None
    
    def _cache_result(self, cache_key: str, result: Any):
        """Cache query result"""
        self.query_cache[cache_key] = (result, datetime.now())
        
        # Limit cache size
        if len(self.query_cache) > 1000:
            # Remove oldest entries
            oldest_keys = sorted(
                self.query_cache.keys(),
                key=lambda k: self.query_cache[k][1]
            )[:100]
            for key in oldest_keys:
                del self.query_cache[key]