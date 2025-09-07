"""
Cross-Database Query Federation
Enables querying across multiple databases with intelligent join optimization
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import asyncio
import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger()


@dataclass
class DatabaseConfig:
    """Configuration for a federated database"""
    database_id: str
    database_type: str  # postgresql, mysql, etc.
    connection_string: str
    schema_cache: Optional[Dict] = None
    last_accessed: Optional[datetime] = None
    priority: int = 0  # Higher priority databases are queried first


@dataclass 
class FederatedQuery:
    """Represents a query that spans multiple databases"""
    query_id: str
    source_queries: Dict[str, str]  # database_id -> SQL query
    join_conditions: List[Dict]  # How to join results
    aggregation_logic: Optional[str] = None
    execution_plan: Optional[Dict] = None


class CrossDatabaseFederation:
    """
    Manages queries across multiple databases
    Provides intelligent query routing and result merging
    """
    
    def __init__(self):
        self.databases: Dict[str, DatabaseConfig] = {}
        self.query_cache: Dict[str, Any] = {}
        self.federation_rules = self._initialize_rules()
        
    def _initialize_rules(self) -> Dict:
        """Initialize federation rules"""
        return {
            'join_strategies': {
                'hash_join': self._hash_join,
                'nested_loop': self._nested_loop_join,
                'merge_join': self._merge_join
            },
            'optimization_rules': [
                self._optimize_push_down_filters,
                self._optimize_column_pruning,
                self._optimize_parallel_execution
            ]
        }
    
    async def register_database(
        self,
        database_id: str,
        database_type: str,
        connection_string: str,
        schema: Optional[Dict] = None
    ):
        """Register a database for federation"""
        config = DatabaseConfig(
            database_id=database_id,
            database_type=database_type,
            connection_string=connection_string,
            schema_cache=schema,
            last_accessed=datetime.now()
        )
        self.databases[database_id] = config
        logger.info(f"Registered database: {database_id} ({database_type})")
    
    async def analyze_cross_database_query(
        self,
        query_text: str,
        involved_databases: List[str],
        schema_mappings: Dict[str, Dict]
    ) -> FederatedQuery:
        """
        Analyze a query that needs data from multiple databases
        Returns an optimized execution plan
        """
        query_id = self._generate_query_id(query_text)
        
        # Step 1: Parse query intent
        intent = self._parse_query_intent(query_text)
        
        # Step 2: Identify data sources
        data_sources = self._identify_data_sources(
            intent,
            involved_databases,
            schema_mappings
        )
        
        # Step 3: Generate sub-queries for each database
        source_queries = {}
        for db_id, required_data in data_sources.items():
            sub_query = self._generate_database_query(
                db_id,
                required_data,
                intent
            )
            source_queries[db_id] = sub_query
        
        # Step 4: Determine join strategy
        join_conditions = self._determine_join_conditions(
            intent,
            data_sources,
            schema_mappings
        )
        
        # Step 5: Create execution plan
        execution_plan = self._create_execution_plan(
            source_queries,
            join_conditions,
            intent
        )
        
        return FederatedQuery(
            query_id=query_id,
            source_queries=source_queries,
            join_conditions=join_conditions,
            aggregation_logic=intent.get('aggregation'),
            execution_plan=execution_plan
        )
    
    async def execute_federated_query(
        self,
        federated_query: FederatedQuery,
        sessions: Dict[str, AsyncSession]
    ) -> Dict[str, Any]:
        """
        Execute a federated query across multiple databases
        """
        start_time = datetime.now()
        results = {}
        
        try:
            # Step 1: Execute queries in parallel
            tasks = []
            for db_id, query in federated_query.source_queries.items():
                if db_id in sessions:
                    task = self._execute_single_query(
                        sessions[db_id],
                        query,
                        db_id
                    )
                    tasks.append(task)
            
            # Wait for all queries to complete
            query_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Step 2: Process results
            for i, db_id in enumerate(federated_query.source_queries.keys()):
                if isinstance(query_results[i], Exception):
                    logger.error(f"Query failed for {db_id}: {query_results[i]}")
                    results[db_id] = {'error': str(query_results[i])}
                else:
                    results[db_id] = query_results[i]
            
            # Step 3: Join results if needed
            if len(results) > 1 and federated_query.join_conditions:
                joined_data = await self._join_results(
                    results,
                    federated_query.join_conditions
                )
            else:
                # Single database or no joins needed
                joined_data = list(results.values())[0] if results else []
            
            # Step 4: Apply aggregations if needed
            if federated_query.aggregation_logic:
                final_data = self._apply_aggregation(
                    joined_data,
                    federated_query.aggregation_logic
                )
            else:
                final_data = joined_data
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'success': True,
                'data': final_data,
                'execution_time': execution_time,
                'databases_queried': list(results.keys()),
                'row_count': len(final_data) if isinstance(final_data, list) else 1
            }
            
        except Exception as e:
            logger.error(f"Federated query execution failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'execution_time': (datetime.now() - start_time).total_seconds()
            }
    
    async def _execute_single_query(
        self,
        session: AsyncSession,
        query: str,
        database_id: str
    ) -> List[Dict]:
        """Execute a query on a single database"""
        try:
            result = await session.execute(text(query))
            rows = result.fetchall()
            
            # Convert rows to dictionaries
            if rows:
                columns = result.keys()
                return [dict(zip(columns, row)) for row in rows]
            return []
            
        except Exception as e:
            logger.error(f"Query execution failed on {database_id}: {e}")
            raise
    
    async def _join_results(
        self,
        results: Dict[str, List[Dict]],
        join_conditions: List[Dict]
    ) -> List[Dict]:
        """Join results from multiple databases"""
        if not join_conditions:
            # Simple concatenation if no join conditions
            all_results = []
            for db_results in results.values():
                if isinstance(db_results, list):
                    all_results.extend(db_results)
            return all_results
        
        # Use the appropriate join strategy
        join_condition = join_conditions[0]  # Simplified - use first condition
        strategy = join_condition.get('strategy', 'hash_join')
        
        if strategy in self.federation_rules['join_strategies']:
            join_func = self.federation_rules['join_strategies'][strategy]
            return join_func(results, join_condition)
        
        # Default to hash join
        return self._hash_join(results, join_condition)
    
    def _hash_join(self, results: Dict[str, List[Dict]], join_condition: Dict) -> List[Dict]:
        """Perform hash join on results"""
        # Extract join keys
        left_db = join_condition.get('left_database')
        right_db = join_condition.get('right_database')
        left_key = join_condition.get('left_key')
        right_key = join_condition.get('right_key')
        
        if not all([left_db, right_db, left_key, right_key]):
            return []
        
        left_data = results.get(left_db, [])
        right_data = results.get(right_db, [])
        
        # Build hash table from right data
        hash_table = {}
        for row in right_data:
            if isinstance(row, dict) and right_key in row:
                key = row[right_key]
                if key not in hash_table:
                    hash_table[key] = []
                hash_table[key].append(row)
        
        # Join with left data
        joined = []
        for left_row in left_data:
            if isinstance(left_row, dict) and left_key in left_row:
                key = left_row[left_key]
                if key in hash_table:
                    for right_row in hash_table[key]:
                        # Merge rows
                        merged = {**left_row}
                        for k, v in right_row.items():
                            if k not in merged:
                                merged[k] = v
                            else:
                                merged[f"{right_db}_{k}"] = v
                        joined.append(merged)
        
        return joined
    
    def _nested_loop_join(self, results: Dict[str, List[Dict]], join_condition: Dict) -> List[Dict]:
        """Perform nested loop join (for small datasets)"""
        # Implementation for nested loop join
        return self._hash_join(results, join_condition)  # Simplified
    
    def _merge_join(self, results: Dict[str, List[Dict]], join_condition: Dict) -> List[Dict]:
        """Perform merge join (for sorted data)"""
        # Implementation for merge join
        return self._hash_join(results, join_condition)  # Simplified
    
    def _apply_aggregation(self, data: List[Dict], aggregation_logic: str) -> Any:
        """Apply aggregation logic to joined data"""
        if not data:
            return []
        
        # Parse aggregation type
        if 'SUM' in aggregation_logic.upper():
            # Find numeric columns and sum them
            result = {}
            for row in data:
                for key, value in row.items():
                    if isinstance(value, (int, float)):
                        if key not in result:
                            result[key] = 0
                        result[key] += value
            return [result]
        
        elif 'COUNT' in aggregation_logic.upper():
            return [{'count': len(data)}]
        
        elif 'AVG' in aggregation_logic.upper():
            # Calculate averages
            sums = {}
            counts = {}
            for row in data:
                for key, value in row.items():
                    if isinstance(value, (int, float)):
                        if key not in sums:
                            sums[key] = 0
                            counts[key] = 0
                        sums[key] += value
                        counts[key] += 1
            
            result = {}
            for key in sums:
                result[f"avg_{key}"] = sums[key] / counts[key] if counts[key] > 0 else 0
            return [result]
        
        # No aggregation
        return data
    
    def _parse_query_intent(self, query_text: str) -> Dict:
        """Parse the intent of a cross-database query"""
        query_lower = query_text.lower()
        
        intent = {
            'type': 'select',
            'aggregation': None,
            'join_required': False,
            'databases_mentioned': []
        }
        
        # Detect aggregation
        if 'sum' in query_lower:
            intent['aggregation'] = 'SUM'
        elif 'count' in query_lower:
            intent['aggregation'] = 'COUNT'
        elif 'avg' in query_lower or 'average' in query_lower:
            intent['aggregation'] = 'AVG'
        
        # Detect join requirements
        if 'combine' in query_lower or 'across' in query_lower or 'join' in query_lower:
            intent['join_required'] = True
        
        return intent
    
    def _identify_data_sources(
        self,
        intent: Dict,
        involved_databases: List[str],
        schema_mappings: Dict[str, Dict]
    ) -> Dict[str, Dict]:
        """Identify which data is needed from each database"""
        data_sources = {}
        
        for db_id in involved_databases:
            if db_id in self.databases:
                schema = schema_mappings.get(db_id, {})
                
                # Determine what data this database can provide
                data_sources[db_id] = {
                    'tables': self._find_relevant_tables(intent, schema),
                    'columns': self._find_relevant_columns(intent, schema)
                }
        
        return data_sources
    
    def _find_relevant_tables(self, intent: Dict, schema: Dict) -> List[str]:
        """Find relevant tables based on intent"""
        # Simplified - would use more sophisticated matching
        tables = schema.get('tables', [])
        relevant = []
        
        for table in tables:
            if isinstance(table, dict):
                table_name = table.get('name', '').lower()
                # Add logic to match tables based on intent
                relevant.append(table.get('full_name', table.get('name')))
        
        return relevant[:3]  # Limit to 3 tables
    
    def _find_relevant_columns(self, intent: Dict, schema: Dict) -> List[str]:
        """Find relevant columns based on intent"""
        # Simplified implementation
        return ['*']  # Select all for now
    
    def _generate_database_query(
        self,
        database_id: str,
        required_data: Dict,
        intent: Dict
    ) -> str:
        """Generate a query for a specific database"""
        tables = required_data.get('tables', [])
        columns = required_data.get('columns', ['*'])
        
        if not tables:
            return "SELECT 1"  # Dummy query
        
        # Build basic query
        query_parts = []
        query_parts.append(f"SELECT {', '.join(columns)}")
        query_parts.append(f"FROM {tables[0]}")
        
        # Add joins if multiple tables
        for i in range(1, len(tables)):
            query_parts.append(f"LEFT JOIN {tables[i]} ON 1=1")  # Simplified join
        
        query_parts.append("LIMIT 1000")  # Safety limit
        
        return ' '.join(query_parts)
    
    def _determine_join_conditions(
        self,
        intent: Dict,
        data_sources: Dict,
        schema_mappings: Dict
    ) -> List[Dict]:
        """Determine how to join results from different databases"""
        join_conditions = []
        
        if not intent.get('join_required'):
            return join_conditions
        
        # Find common keys across databases
        db_ids = list(data_sources.keys())
        if len(db_ids) >= 2:
            # Simplified - look for common column names
            for i in range(len(db_ids) - 1):
                join_conditions.append({
                    'left_database': db_ids[i],
                    'right_database': db_ids[i + 1],
                    'left_key': 'id',  # Simplified
                    'right_key': 'id',
                    'strategy': 'hash_join'
                })
        
        return join_conditions
    
    def _create_execution_plan(
        self,
        source_queries: Dict[str, str],
        join_conditions: List[Dict],
        intent: Dict
    ) -> Dict:
        """Create an optimized execution plan"""
        plan = {
            'steps': [],
            'estimated_cost': 0,
            'parallelizable': True
        }
        
        # Step 1: Execute source queries
        plan['steps'].append({
            'type': 'parallel_execute',
            'queries': source_queries,
            'estimated_time': 1.0  # seconds
        })
        
        # Step 2: Join if needed
        if join_conditions:
            plan['steps'].append({
                'type': 'join',
                'conditions': join_conditions,
                'estimated_time': 0.5
            })
        
        # Step 3: Aggregate if needed
        if intent.get('aggregation'):
            plan['steps'].append({
                'type': 'aggregate',
                'function': intent['aggregation'],
                'estimated_time': 0.2
            })
        
        plan['estimated_cost'] = sum(s.get('estimated_time', 0) for s in plan['steps'])
        
        return plan
    
    def _optimize_push_down_filters(self, query: FederatedQuery) -> FederatedQuery:
        """Push down filters to individual database queries"""
        # Implementation for filter push-down optimization
        return query
    
    def _optimize_column_pruning(self, query: FederatedQuery) -> FederatedQuery:
        """Remove unnecessary columns from queries"""
        # Implementation for column pruning
        return query
    
    def _optimize_parallel_execution(self, query: FederatedQuery) -> FederatedQuery:
        """Optimize for parallel execution"""
        # Implementation for parallel optimization
        return query
    
    def _generate_query_id(self, query_text: str) -> str:
        """Generate unique query ID"""
        import hashlib
        return hashlib.md5(query_text.encode()).hexdigest()[:16]
    
    async def get_federation_statistics(self) -> Dict:
        """Get statistics about federated queries"""
        return {
            'registered_databases': len(self.databases),
            'databases': {
                db_id: {
                    'type': config.database_type,
                    'last_accessed': config.last_accessed.isoformat() if config.last_accessed else None,
                    'has_schema_cache': config.schema_cache is not None
                }
                for db_id, config in self.databases.items()
            },
            'cache_size': len(self.query_cache),
            'supported_join_strategies': list(self.federation_rules['join_strategies'].keys())
        }