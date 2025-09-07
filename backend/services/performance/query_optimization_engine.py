"""
Advanced Query Optimization Engine
Query plan analysis, automatic index creation, and materialized view management
"""

import re
import json
import hashlib
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict, Counter
import sqlparse
from sqlalchemy import text, create_engine, inspect
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
import structlog
import numpy as np

logger = structlog.get_logger()


class OptimizationType(Enum):
    """Types of optimizations"""
    INDEX_CREATION = "index_creation"
    INDEX_REMOVAL = "index_removal"
    MATERIALIZED_VIEW = "materialized_view"
    QUERY_REWRITE = "query_rewrite"
    PARTITION = "partition"
    STATISTICS_UPDATE = "statistics_update"
    JOIN_ORDER = "join_order"
    SUBQUERY_OPTIMIZATION = "subquery_optimization"


class IndexType(Enum):
    """Database index types"""
    BTREE = "btree"
    HASH = "hash"
    GIN = "gin"       # PostgreSQL - for full-text search
    GIST = "gist"     # PostgreSQL - for geometric data
    BRIN = "brin"     # PostgreSQL - for large tables
    PARTIAL = "partial"
    COVERING = "covering"


@dataclass
class QueryPlan:
    """Query execution plan analysis"""
    query: str
    plan_text: str
    total_cost: float
    execution_time_ms: float
    rows_scanned: int
    rows_returned: int
    index_scans: List[str]
    sequential_scans: List[str]
    join_types: List[str]
    sort_operations: List[str]
    bottlenecks: List[str]
    
    @property
    def efficiency_score(self) -> float:
        """Calculate query efficiency (0-100)"""
        if self.rows_scanned == 0:
            return 100.0
        
        selectivity = (self.rows_returned / self.rows_scanned) * 100
        time_factor = min(100, 1000 / max(self.execution_time_ms, 1))
        
        # Penalize sequential scans
        scan_penalty = len(self.sequential_scans) * 10
        
        score = (selectivity * 0.4 + time_factor * 0.6) - scan_penalty
        return max(0, min(100, score))


@dataclass
class IndexRecommendation:
    """Index recommendation"""
    table_name: str
    column_names: List[str]
    index_type: IndexType
    estimated_improvement: float
    reason: str
    ddl: str
    size_estimate_mb: float
    
    def to_dict(self) -> Dict:
        return {
            'table': self.table_name,
            'columns': self.column_names,
            'type': self.index_type.value,
            'improvement': f"{self.estimated_improvement:.1f}%",
            'reason': self.reason,
            'ddl': self.ddl,
            'size_mb': self.size_estimate_mb
        }


@dataclass
class MaterializedViewRecommendation:
    """Materialized view recommendation"""
    view_name: str
    base_query: str
    refresh_strategy: str  # IMMEDIATE, DEFERRED, MANUAL
    estimated_size_mb: float
    estimated_speedup: float
    usage_frequency: int
    ddl: str
    
    def to_dict(self) -> Dict:
        return {
            'name': self.view_name,
            'refresh': self.refresh_strategy,
            'size_mb': self.estimated_size_mb,
            'speedup': f"{self.estimated_speedup}x",
            'frequency': self.usage_frequency,
            'ddl': self.ddl
        }


@dataclass
class OptimizationReport:
    """Comprehensive optimization report"""
    timestamp: datetime
    query: str
    current_plan: QueryPlan
    optimized_query: Optional[str]
    index_recommendations: List[IndexRecommendation]
    view_recommendations: List[MaterializedViewRecommendation]
    estimated_improvement: float
    applied_optimizations: List[str]
    warnings: List[str]


class QueryOptimizationEngine:
    """
    Advanced query optimization engine with automatic index creation
    and materialized view management
    """
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = None
        self.async_engine = None
        
        # Query patterns and statistics
        self.query_patterns = defaultdict(list)
        self.slow_queries = []
        self.index_usage = defaultdict(int)
        self.table_statistics = {}
        
        # Materialized view tracking
        self.materialized_views = {}
        self.view_usage_stats = defaultdict(int)
        
        # Optimization history
        self.optimization_history = []
        
    async def init(self):
        """Initialize database connections"""
        self.async_engine = create_async_engine(self.database_url)
        self.engine = create_engine(self.database_url.replace('postgresql+asyncpg', 'postgresql'))
        
        # Load existing indexes and views
        await self._load_database_metadata()
        
        logger.info("Query optimization engine initialized")
    
    async def analyze_query_plan(
        self,
        query: str,
        session: Optional[AsyncSession] = None
    ) -> QueryPlan:
        """
        Analyze query execution plan
        """
        
        if not session:
            async with AsyncSession(self.async_engine) as session:
                return await self._analyze_plan_internal(query, session)
        else:
            return await self._analyze_plan_internal(query, session)
    
    async def _analyze_plan_internal(
        self,
        query: str,
        session: AsyncSession
    ) -> QueryPlan:
        """Internal method to analyze query plan"""
        
        # Get EXPLAIN ANALYZE output (PostgreSQL specific)
        explain_query = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {query}"
        
        try:
            result = await session.execute(text(explain_query))
            plan_json = result.scalar()
            
            if isinstance(plan_json, str):
                plan_json = json.loads(plan_json)
            
            # Extract plan details
            plan = plan_json[0] if isinstance(plan_json, list) else plan_json
            plan_details = plan.get('Plan', {})
            
            # Parse plan components
            total_cost = plan_details.get('Total Cost', 0)
            execution_time = plan.get('Execution Time', 0)
            
            # Extract scan types
            index_scans, seq_scans, joins, sorts = self._extract_plan_operations(plan_details)
            
            # Identify bottlenecks
            bottlenecks = self._identify_bottlenecks(plan_details)
            
            return QueryPlan(
                query=query,
                plan_text=json.dumps(plan_json, indent=2),
                total_cost=total_cost,
                execution_time_ms=execution_time,
                rows_scanned=plan_details.get('Plan Rows', 0),
                rows_returned=plan_details.get('Actual Rows', 0),
                index_scans=index_scans,
                sequential_scans=seq_scans,
                join_types=joins,
                sort_operations=sorts,
                bottlenecks=bottlenecks
            )
            
        except Exception as e:
            logger.error(f"Failed to analyze query plan: {e}")
            # Return basic plan on error
            return QueryPlan(
                query=query,
                plan_text=str(e),
                total_cost=0,
                execution_time_ms=0,
                rows_scanned=0,
                rows_returned=0,
                index_scans=[],
                sequential_scans=[],
                join_types=[],
                sort_operations=[],
                bottlenecks=["Failed to analyze plan"]
            )
    
    def _extract_plan_operations(self, plan: Dict) -> Tuple[List, List, List, List]:
        """Extract operations from query plan"""
        index_scans = []
        seq_scans = []
        joins = []
        sorts = []
        
        def traverse_plan(node):
            node_type = node.get('Node Type', '')
            
            if 'Index Scan' in node_type:
                index_scans.append(node.get('Index Name', 'unknown'))
            elif 'Seq Scan' in node_type:
                seq_scans.append(node.get('Relation Name', 'unknown'))
            elif 'Join' in node_type:
                joins.append(node_type)
            elif 'Sort' in node_type:
                sorts.append(node.get('Sort Key', 'unknown'))
            
            # Recurse into child plans
            if 'Plans' in node:
                for child in node['Plans']:
                    traverse_plan(child)
        
        traverse_plan(plan)
        return index_scans, seq_scans, joins, sorts
    
    def _identify_bottlenecks(self, plan: Dict) -> List[str]:
        """Identify performance bottlenecks in query plan"""
        bottlenecks = []
        
        def check_node(node, parent_cost=0):
            node_type = node.get('Node Type', '')
            actual_time = node.get('Actual Total Time', 0)
            
            # Sequential scan on large table
            if 'Seq Scan' in node_type:
                rows = node.get('Plan Rows', 0)
                if rows > 10000:
                    bottlenecks.append(
                        f"Sequential scan on {node.get('Relation Name', 'table')} "
                        f"({rows} rows)"
                    )
            
            # Nested loop with high iterations
            if 'Nested Loop' in node_type:
                loops = node.get('Actual Loops', 0)
                if loops > 1000:
                    bottlenecks.append(f"Nested loop with {loops} iterations")
            
            # Sort operations on large datasets
            if 'Sort' in node_type:
                rows = node.get('Plan Rows', 0)
                if rows > 10000:
                    bottlenecks.append(f"Sort operation on {rows} rows")
            
            # High cost nodes
            if actual_time > parent_cost * 0.5 and actual_time > 100:
                bottlenecks.append(
                    f"{node_type} taking {actual_time:.1f}ms "
                    f"({(actual_time/parent_cost*100):.1f}% of parent)"
                )
            
            # Recurse
            if 'Plans' in node:
                for child in node['Plans']:
                    check_node(child, actual_time or parent_cost)
        
        check_node(plan)
        return bottlenecks
    
    async def suggest_indexes(
        self,
        slow_queries: List[str],
        session: Optional[AsyncSession] = None
    ) -> List[IndexRecommendation]:
        """
        Analyze slow queries and suggest indexes
        """
        recommendations = []
        
        # Analyze WHERE clauses
        where_columns = defaultdict(lambda: defaultdict(int))
        join_columns = defaultdict(lambda: defaultdict(int))
        order_columns = defaultdict(lambda: defaultdict(int))
        
        for query in slow_queries:
            parsed = sqlparse.parse(query)[0]
            
            # Extract table and column usage
            tables, columns = self._extract_tables_columns(parsed)
            
            # Analyze WHERE conditions
            where_cols = self._extract_where_columns(query)
            for table, cols in where_cols.items():
                for col in cols:
                    where_columns[table][col] += 1
            
            # Analyze JOIN conditions
            join_cols = self._extract_join_columns(query)
            for table, cols in join_cols.items():
                for col in cols:
                    join_columns[table][col] += 1
            
            # Analyze ORDER BY
            order_cols = self._extract_order_columns(query)
            for table, cols in order_cols.items():
                for col in cols:
                    order_columns[table][col] += 1
        
        # Generate recommendations based on usage patterns
        
        # Single column indexes for frequently filtered columns
        for table, columns in where_columns.items():
            for column, count in columns.items():
                if count >= 3:  # Threshold for recommendation
                    rec = await self._create_index_recommendation(
                        table, [column], IndexType.BTREE,
                        f"Column '{column}' frequently used in WHERE clauses ({count} times)"
                    )
                    if rec:
                        recommendations.append(rec)
        
        # Composite indexes for common column combinations
        for table in set(where_columns.keys()) | set(join_columns.keys()):
            where_cols = set(where_columns[table].keys())
            join_cols = set(join_columns[table].keys())
            
            # Combine frequently used columns
            common_cols = where_cols & join_cols
            if len(common_cols) >= 2:
                col_list = list(common_cols)[:3]  # Limit to 3 columns
                rec = await self._create_index_recommendation(
                    table, col_list, IndexType.BTREE,
                    f"Composite index for frequently joined and filtered columns"
                )
                if rec:
                    recommendations.append(rec)
        
        # Covering indexes for queries with specific projections
        for table, columns in order_columns.items():
            if columns:
                # Include ORDER BY columns in index
                order_cols = list(columns.keys())[:2]
                where_cols = list(where_columns[table].keys())[:2]
                
                if where_cols and order_cols:
                    covering_cols = where_cols + [c for c in order_cols if c not in where_cols]
                    rec = await self._create_index_recommendation(
                        table, covering_cols, IndexType.COVERING,
                        f"Covering index to avoid sort operations"
                    )
                    if rec:
                        recommendations.append(rec)
        
        # Remove duplicate recommendations
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            key = f"{rec.table_name}:{','.join(rec.column_names)}"
            if key not in seen:
                seen.add(key)
                unique_recommendations.append(rec)
        
        return unique_recommendations
    
    async def _create_index_recommendation(
        self,
        table: str,
        columns: List[str],
        index_type: IndexType,
        reason: str
    ) -> Optional[IndexRecommendation]:
        """Create index recommendation with estimated improvement"""
        
        # Check if index already exists
        if await self._index_exists(table, columns):
            return None
        
        # Estimate improvement based on table size and selectivity
        table_stats = await self._get_table_statistics(table)
        row_count = table_stats.get('row_count', 0)
        
        # Estimate selectivity (simplified)
        selectivity = 1.0 / max(len(columns), 1)
        
        # Estimate improvement percentage
        if row_count > 100000:
            improvement = 50 + (20 * selectivity)
        elif row_count > 10000:
            improvement = 30 + (15 * selectivity)
        else:
            improvement = 10 + (10 * selectivity)
        
        # Generate DDL
        index_name = f"idx_{table}_{'_'.join(columns)}"
        
        if index_type == IndexType.COVERING:
            # PostgreSQL covering index syntax
            ddl = f"CREATE INDEX {index_name} ON {table} ({', '.join(columns[:-1])}) INCLUDE ({columns[-1]})"
        else:
            ddl = f"CREATE INDEX {index_name} ON {table} ({', '.join(columns)})"
        
        # Estimate index size
        avg_row_size = table_stats.get('avg_row_size', 100)
        index_size_mb = (row_count * len(columns) * 8) / (1024 * 1024)  # Rough estimate
        
        return IndexRecommendation(
            table_name=table,
            column_names=columns,
            index_type=index_type,
            estimated_improvement=improvement,
            reason=reason,
            ddl=ddl,
            size_estimate_mb=round(index_size_mb, 2)
        )
    
    async def manage_materialized_views(
        self,
        frequent_queries: List[str],
        session: Optional[AsyncSession] = None
    ) -> List[MaterializedViewRecommendation]:
        """
        Identify and recommend materialized views for frequent aggregations
        """
        recommendations = []
        
        # Group queries by pattern
        query_patterns = self._group_queries_by_pattern(frequent_queries)
        
        for pattern, queries in query_patterns.items():
            if len(queries) < 5:  # Minimum frequency threshold
                continue
            
            # Check if pattern is suitable for materialized view
            if self._is_aggregation_pattern(pattern):
                # Extract base query
                base_query = self._extract_base_aggregation(queries[0])
                
                if base_query:
                    # Create recommendation
                    view_name = f"mv_{hashlib.md5(pattern.encode()).hexdigest()[:8]}"
                    
                    # Estimate size and speedup
                    estimated_size = await self._estimate_view_size(base_query)
                    estimated_speedup = len(queries) * 2  # Simplified estimate
                    
                    # Determine refresh strategy
                    if 'real_time' in pattern.lower():
                        refresh = 'IMMEDIATE'
                    elif 'daily' in pattern.lower():
                        refresh = 'DEFERRED'
                    else:
                        refresh = 'MANUAL'
                    
                    # Generate DDL
                    ddl = f"""
                    CREATE MATERIALIZED VIEW {view_name} AS
                    {base_query};
                    
                    CREATE INDEX idx_{view_name}_lookup ON {view_name} (id);
                    """
                    
                    rec = MaterializedViewRecommendation(
                        view_name=view_name,
                        base_query=base_query,
                        refresh_strategy=refresh,
                        estimated_size_mb=estimated_size,
                        estimated_speedup=estimated_speedup,
                        usage_frequency=len(queries),
                        ddl=ddl
                    )
                    
                    recommendations.append(rec)
        
        return recommendations
    
    def _group_queries_by_pattern(self, queries: List[str]) -> Dict[str, List[str]]:
        """Group queries by structural pattern"""
        patterns = defaultdict(list)
        
        for query in queries:
            # Normalize query to extract pattern
            pattern = re.sub(r'\d+', 'N', query)  # Replace numbers
            pattern = re.sub(r"'[^']*'", "'STR'", pattern)  # Replace strings
            pattern = re.sub(r'\s+', ' ', pattern)  # Normalize whitespace
            
            # Use first 200 chars as pattern key
            pattern_key = pattern[:200]
            patterns[pattern_key].append(query)
        
        return patterns
    
    def _is_aggregation_pattern(self, pattern: str) -> bool:
        """Check if query pattern is suitable for materialized view"""
        pattern_upper = pattern.upper()
        
        # Check for aggregation functions
        has_aggregation = any(
            agg in pattern_upper
            for agg in ['SUM(', 'COUNT(', 'AVG(', 'MAX(', 'MIN(']
        )
        
        # Check for GROUP BY
        has_groupby = 'GROUP BY' in pattern_upper
        
        # Check for complex joins
        join_count = pattern_upper.count('JOIN')
        
        return has_aggregation and (has_groupby or join_count >= 2)
    
    def _extract_base_aggregation(self, query: str) -> Optional[str]:
        """Extract base aggregation query for materialized view"""
        try:
            # Parse and clean query
            parsed = sqlparse.parse(query)[0]
            
            # Remove LIMIT clause (not needed in materialized view)
            query_clean = re.sub(r'LIMIT\s+\d+', '', query, flags=re.IGNORECASE)
            
            # Remove ORDER BY if it's the outer-most clause
            # (ordering can be applied when querying the view)
            query_clean = re.sub(r'ORDER\s+BY\s+[^)]+$', '', query_clean, flags=re.IGNORECASE)
            
            return query_clean.strip()
        except:
            return None
    
    async def _estimate_view_size(self, query: str) -> float:
        """Estimate materialized view size in MB"""
        try:
            # Get row count estimate
            count_query = f"SELECT COUNT(*) FROM ({query}) AS estimate"
            
            async with AsyncSession(self.async_engine) as session:
                result = await session.execute(text(count_query))
                row_count = result.scalar() or 0
            
            # Estimate row size (simplified)
            estimated_row_size = 100  # bytes
            
            size_mb = (row_count * estimated_row_size) / (1024 * 1024)
            return round(size_mb, 2)
        except:
            return 0.0
    
    async def auto_create_indexes(
        self,
        recommendations: List[IndexRecommendation],
        threshold_improvement: float = 30.0,
        dry_run: bool = True
    ) -> List[Dict]:
        """
        Automatically create recommended indexes
        """
        results = []
        
        for rec in recommendations:
            if rec.estimated_improvement < threshold_improvement:
                continue
            
            if dry_run:
                results.append({
                    'action': 'would_create',
                    'index': rec.to_dict(),
                    'reason': 'Dry run mode'
                })
            else:
                try:
                    async with AsyncSession(self.async_engine) as session:
                        await session.execute(text(rec.ddl))
                        await session.commit()
                    
                    results.append({
                        'action': 'created',
                        'index': rec.to_dict(),
                        'success': True
                    })
                    
                    logger.info(f"Created index: {rec.table_name}.{rec.column_names}")
                    
                except Exception as e:
                    results.append({
                        'action': 'failed',
                        'index': rec.to_dict(),
                        'error': str(e)
                    })
                    
                    logger.error(f"Failed to create index: {e}")
        
        return results
    
    def _extract_tables_columns(self, parsed_query) -> Tuple[Set[str], Set[str]]:
        """Extract tables and columns from parsed query"""
        tables = set()
        columns = set()
        
        for token in parsed_query.flatten():
            if token.ttype is None:
                value = str(token.value)
                if '.' in value:
                    parts = value.split('.')
                    if len(parts) == 2:
                        tables.add(parts[0])
                        columns.add(parts[1])
        
        return tables, columns
    
    def _extract_where_columns(self, query: str) -> Dict[str, List[str]]:
        """Extract columns used in WHERE clause"""
        result = defaultdict(list)
        
        # Simple regex-based extraction
        where_match = re.search(r'WHERE\s+(.*?)(?:GROUP|ORDER|LIMIT|$)', query, re.IGNORECASE | re.DOTALL)
        
        if where_match:
            where_clause = where_match.group(1)
            
            # Find column references
            column_pattern = r'(\w+)\.(\w+)\s*(?:=|<|>|LIKE|IN|BETWEEN)'
            matches = re.findall(column_pattern, where_clause)
            
            for table, column in matches:
                result[table].append(column)
        
        return result
    
    def _extract_join_columns(self, query: str) -> Dict[str, List[str]]:
        """Extract columns used in JOIN conditions"""
        result = defaultdict(list)
        
        # Find JOIN clauses
        join_pattern = r'JOIN\s+(\w+).*?ON\s+(.*?)(?:JOIN|WHERE|GROUP|ORDER|$)'
        matches = re.findall(join_pattern, query, re.IGNORECASE | re.DOTALL)
        
        for table, condition in matches:
            # Extract column references from condition
            column_pattern = r'(\w+)\.(\w+)'
            col_matches = re.findall(column_pattern, condition)
            
            for ref_table, column in col_matches:
                result[ref_table].append(column)
        
        return result
    
    def _extract_order_columns(self, query: str) -> Dict[str, List[str]]:
        """Extract columns used in ORDER BY"""
        result = defaultdict(list)
        
        order_match = re.search(r'ORDER\s+BY\s+(.*?)(?:LIMIT|$)', query, re.IGNORECASE)
        
        if order_match:
            order_clause = order_match.group(1)
            
            # Find column references
            column_pattern = r'(\w+)\.(\w+)'
            matches = re.findall(column_pattern, order_clause)
            
            for table, column in matches:
                result[table].append(column)
        
        return result
    
    async def _index_exists(self, table: str, columns: List[str]) -> bool:
        """Check if index already exists"""
        try:
            async with AsyncSession(self.async_engine) as session:
                # PostgreSQL specific query
                query = """
                SELECT indexname 
                FROM pg_indexes 
                WHERE tablename = :table
                """
                result = await session.execute(text(query), {'table': table})
                existing_indexes = [row[0] for row in result]
                
                # Check if columns match any existing index
                column_str = '_'.join(columns)
                for idx in existing_indexes:
                    if column_str in idx:
                        return True
                
                return False
        except:
            return False
    
    async def _get_table_statistics(self, table: str) -> Dict:
        """Get table statistics"""
        if table in self.table_statistics:
            return self.table_statistics[table]
        
        try:
            async with AsyncSession(self.async_engine) as session:
                # Get row count
                count_query = f"SELECT COUNT(*) FROM {table}"
                result = await session.execute(text(count_query))
                row_count = result.scalar() or 0
                
                # Get average row size (PostgreSQL specific)
                size_query = f"""
                SELECT 
                    pg_relation_size('{table}') / GREATEST(COUNT(*), 1) as avg_row_size
                FROM {table}
                """
                result = await session.execute(text(size_query))
                avg_row_size = result.scalar() or 100
                
                stats = {
                    'row_count': row_count,
                    'avg_row_size': avg_row_size,
                    'table_size_mb': (row_count * avg_row_size) / (1024 * 1024)
                }
                
                self.table_statistics[table] = stats
                return stats
                
        except Exception as e:
            logger.error(f"Failed to get table statistics: {e}")
            return {'row_count': 0, 'avg_row_size': 100, 'table_size_mb': 0}
    
    async def _load_database_metadata(self):
        """Load existing database metadata"""
        try:
            # Use synchronous engine for metadata inspection
            inspector = inspect(self.engine)
            
            # Load table list
            tables = inspector.get_table_names()
            
            # Load indexes for each table
            for table in tables:
                indexes = inspector.get_indexes(table)
                for idx in indexes:
                    idx_name = idx['name']
                    columns = idx['column_names']
                    self.index_usage[f"{table}.{idx_name}"] = 0
            
            # Load materialized views (PostgreSQL specific)
            async with AsyncSession(self.async_engine) as session:
                view_query = """
                SELECT schemaname, matviewname 
                FROM pg_matviews 
                WHERE schemaname = 'public'
                """
                result = await session.execute(text(view_query))
                for row in result:
                    view_name = row[1]
                    self.materialized_views[view_name] = {
                        'created': datetime.utcnow(),
                        'last_refresh': None,
                        'usage_count': 0
                    }
            
            logger.info(f"Loaded metadata: {len(tables)} tables, "
                       f"{len(self.index_usage)} indexes, "
                       f"{len(self.materialized_views)} materialized views")
                       
        except Exception as e:
            logger.error(f"Failed to load database metadata: {e}")
    
    async def optimize_query(
        self,
        query: str,
        session: Optional[AsyncSession] = None
    ) -> OptimizationReport:
        """
        Comprehensive query optimization
        """
        start_time = datetime.utcnow()
        
        # Analyze current query plan
        current_plan = await self.analyze_query_plan(query, session)
        
        # Generate optimization recommendations
        index_recommendations = []
        view_recommendations = []
        warnings = []
        
        # Check if query is slow
        if current_plan.execution_time_ms > 1000:
            # Suggest indexes
            index_recommendations = await self.suggest_indexes([query])
            
            # Check for materialized view opportunities
            if self._is_aggregation_pattern(query):
                view_recommendations = await self.manage_materialized_views([query])
        
        # Try to rewrite query for better performance
        optimized_query = await self._rewrite_query(query, current_plan)
        
        # Calculate estimated improvement
        estimated_improvement = 0
        if index_recommendations:
            estimated_improvement = max(r.estimated_improvement for r in index_recommendations)
        if view_recommendations:
            view_improvement = max(r.estimated_speedup * 10 for r in view_recommendations)
            estimated_improvement = max(estimated_improvement, view_improvement)
        
        # Generate warnings
        if current_plan.sequential_scans:
            warnings.append(f"Sequential scans detected on: {', '.join(current_plan.sequential_scans)}")
        if current_plan.bottlenecks:
            warnings.extend(current_plan.bottlenecks[:3])  # Top 3 bottlenecks
        
        # Store in history
        report = OptimizationReport(
            timestamp=start_time,
            query=query,
            current_plan=current_plan,
            optimized_query=optimized_query,
            index_recommendations=index_recommendations,
            view_recommendations=view_recommendations,
            estimated_improvement=estimated_improvement,
            applied_optimizations=[],
            warnings=warnings
        )
        
        self.optimization_history.append(report)
        
        return report
    
    async def _rewrite_query(
        self,
        query: str,
        plan: QueryPlan
    ) -> Optional[str]:
        """Attempt to rewrite query for better performance"""
        
        rewritten = query
        
        # Replace subqueries with JOINs where possible
        if 'SELECT' in query.upper() and query.upper().count('SELECT') > 1:
            # Complex subquery rewriting would go here
            pass
        
        # Add index hints if beneficial
        if plan.sequential_scans and not plan.index_scans:
            # Add index hints for PostgreSQL
            for table in plan.sequential_scans:
                if f"idx_{table}" in self.index_usage:
                    # Add hint comment
                    rewritten = f"/*+ IndexScan({table}) */\n{rewritten}"
        
        # Optimize JOIN order based on table sizes
        if len(plan.join_types) > 1:
            # Complex join reordering would go here
            pass
        
        return rewritten if rewritten != query else None


# Global instance
optimization_engine = None

async def get_optimization_engine(database_url: str) -> QueryOptimizationEngine:
    """Get or create optimization engine instance"""
    global optimization_engine
    if optimization_engine is None:
        optimization_engine = QueryOptimizationEngine(database_url)
        await optimization_engine.init()
    return optimization_engine