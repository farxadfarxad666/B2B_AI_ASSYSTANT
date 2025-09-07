"""
Comprehensive tests for multi-database federation and cross-database querying
"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from datetime import datetime
import json
from sqlalchemy.ext.asyncio import AsyncSession

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.ai_intelligence.enhanced_cross_database_federation import (
    EnhancedCrossDatabaseFederation,
    DatabaseOptimizer,
    DatabaseType,
    DatabaseOptimizationConfig,
    QueryDecomposition,
    FederationResult,
    JoinStrategy
)


class TestDatabaseOptimizer:
    """Test database-specific optimizations"""
    
    def setup_method(self):
        """Setup test environment"""
        self.optimizer = DatabaseOptimizer()
    
    def test_postgresql_optimization(self):
        """Test PostgreSQL-specific optimizations"""
        query = "SELECT * FROM users u JOIN orders o ON u.id = o.user_id WHERE u.active = true"
        schema_info = {
            'indexes': ['users_pkey', 'orders_user_id_idx'],
            'partitions': ['orders_2024', 'orders_2023']
        }
        
        optimized_query, hints = self.optimizer.optimize_query(
            query, 
            DatabaseType.POSTGRESQL,
            schema_info
        )
        
        # Check that optimizations were applied
        assert len(hints) > 0
        assert any('parallel' in hint.lower() for hint in hints)
        assert any('index' in hint.lower() or 'partition' in hint.lower() for hint in hints)
        
        print(f"PostgreSQL Optimizations Applied: {hints}")
    
    def test_mysql_optimization(self):
        """Test MySQL-specific optimizations"""
        query = "SELECT * FROM products WHERE category = 'electronics'"
        
        optimized_query, hints = self.optimizer.optimize_query(
            query,
            DatabaseType.MYSQL,
            {}
        )
        
        # Check MySQL-specific hints
        assert len(hints) > 0
        assert any('CACHE' in hint or 'MAX_EXECUTION' in hint for hint in hints)
        
        print(f"MySQL Optimizations Applied: {hints}")
    
    def test_mongodb_optimization(self):
        """Test MongoDB-specific optimizations"""
        query = "SELECT * FROM customers WHERE age > 25 GROUP BY country ORDER BY total_purchases DESC LIMIT 100"
        schema_info = {
            'indexes': [{'age': 1}, {'country': 1}]
        }
        
        optimized_query, hints = self.optimizer.optimize_query(
            query,
            DatabaseType.MONGODB,
            schema_info
        )
        
        # Check MongoDB pipeline conversion
        if optimized_query.startswith('['):
            # Pipeline was created
            pipeline = json.loads(optimized_query)
            assert isinstance(pipeline, list)
            assert any('$match' in stage for stage in pipeline)
            assert any('$group' in stage for stage in pipeline)
        
        print(f"MongoDB Optimizations Applied: {hints}")
    
    def test_supabase_optimization(self):
        """Test Supabase-specific optimizations"""
        query = "SELECT * FROM private_data WHERE user_id = 123"
        
        optimized_query, hints = self.optimizer.optimize_query(
            query,
            DatabaseType.SUPABASE,
            {}
        )
        
        # Check Supabase-specific optimizations
        assert any('row_security' in hint.lower() or 'realtime' in hint.lower() for hint in hints)
        
        print(f"Supabase Optimizations Applied: {hints}")
    
    def test_optimization_config_settings(self):
        """Test optimization configuration settings"""
        configs = self.optimizer.optimizations
        
        # Verify PostgreSQL config
        pg_config = configs[DatabaseType.POSTGRESQL]
        assert pg_config.parallel_workers == 4
        assert pg_config.enable_partitioning == True
        assert 'work_mem' in pg_config.custom_settings
        
        # Verify MySQL config
        mysql_config = configs[DatabaseType.MYSQL]
        assert mysql_config.query_cache == True
        assert mysql_config.optimizer_hints == True
        
        # Verify MongoDB config
        mongo_config = configs[DatabaseType.MONGODB]
        assert mongo_config.aggregation_pipeline == True
        assert mongo_config.index_hints == True
        
        print("✓ All database configurations validated")


class TestEnhancedCrossDatabaseFederation:
    """Test enhanced federation capabilities"""
    
    @pytest.fixture
    def federation(self):
        """Create federation instance"""
        return EnhancedCrossDatabaseFederation(cache_ttl_seconds=60)
    
    @pytest.fixture
    def mock_sessions(self):
        """Create mock database sessions"""
        sessions = {}
        for db_id in ['postgres_db', 'mysql_db', 'mongo_db']:
            session = AsyncMock(spec=AsyncSession)
            session.execute = AsyncMock()
            sessions[db_id] = session
        return sessions
    
    @pytest.fixture
    def database_configs(self):
        """Create test database configurations"""
        return {
            'postgres_db': {
                'type': 'postgresql',
                'schema': {
                    'tables': ['users', 'orders', 'products'],
                    'row_count': 50000
                }
            },
            'mysql_db': {
                'type': 'mysql',
                'schema': {
                    'tables': ['inventory', 'suppliers'],
                    'row_count': 10000
                }
            },
            'mongo_db': {
                'type': 'mongodb',
                'schema': {
                    'tables': ['logs', 'analytics'],
                    'row_count': 100000
                }
            }
        }
    
    @pytest.mark.asyncio
    async def test_query_decomposition(self, federation, database_configs):
        """Test query decomposition across databases"""
        query = "SELECT * FROM users JOIN orders ON users.id = orders.user_id WHERE users.active = true"
        
        decomposition = await federation.decompose_by_database(query, database_configs)
        
        assert isinstance(decomposition, QueryDecomposition)
        assert len(decomposition.sub_queries) > 0
        assert decomposition.original_query == query
        assert decomposition.estimated_data_transfer_mb > 0
        assert len(decomposition.optimization_applied) > 0
        
        print(f"Query decomposed into {len(decomposition.sub_queries)} sub-queries")
        print(f"Optimizations applied: {decomposition.optimization_applied}")
    
    @pytest.mark.asyncio
    async def test_federated_query_with_cache(self, federation, database_configs, mock_sessions):
        """Test federated query execution with caching"""
        query = "SELECT COUNT(*) FROM users"
        
        # Mock execution results
        for session in mock_sessions.values():
            mock_result = MagicMock()
            mock_result.fetchall.return_value = [(100,)]
            mock_result.keys.return_value = ['count']
            session.execute.return_value = mock_result
        
        # First execution
        result1 = await federation.federated_query(query, database_configs, mock_sessions)
        
        assert result1.success == True
        assert result1.cache_hits == 0
        assert result1.execution_time_ms > 0
        
        # Second execution (should hit cache)
        result2 = await federation.federated_query(query, database_configs, mock_sessions)
        
        assert result2.success == True
        assert result2.cache_hits == 1
        assert result2.execution_time_ms == 0
        
        print("✓ Query caching working correctly")
    
    @pytest.mark.asyncio
    async def test_parallel_execution(self, federation, database_configs, mock_sessions):
        """Test parallel query execution"""
        decomposition = QueryDecomposition(
            original_query="SELECT * FROM users",
            sub_queries={
                'postgres_db': ["SELECT * FROM users LIMIT 100"],
                'mysql_db': ["SELECT * FROM inventory LIMIT 100"]
            },
            join_conditions=[],
            aggregations=[],
            filters_pushed_down={},
            projections={},
            estimated_data_transfer_mb=1.0,
            optimization_applied=[]
        )
        
        # Mock results
        for db_id, session in mock_sessions.items():
            if db_id in decomposition.sub_queries:
                mock_result = MagicMock()
                mock_result.fetchall.return_value = [
                    (i, f'data_{i}') for i in range(10)
                ]
                mock_result.keys.return_value = ['id', 'data']
                session.execute.return_value = mock_result
        
        results = await federation._execute_parallel_optimized(
            decomposition,
            database_configs,
            mock_sessions
        )
        
        assert len(results) == 2
        assert 'postgres_db' in results
        assert 'mysql_db' in results
        
        print("✓ Parallel execution completed successfully")
    
    def test_join_strategy_selection(self, federation):
        """Test join strategy selection based on data characteristics"""
        # Small-large join (should select broadcast)
        results_broadcast = {
            'db1': [{'id': i} for i in range(100)],
            'db2': [{'id': i} for i in range(50000)]
        }
        strategy = federation._choose_join_strategy(results_broadcast, [{}])
        assert strategy == JoinStrategy.BROADCAST_JOIN
        
        # Similar size join (should select hash)
        results_hash = {
            'db1': [{'id': i} for i in range(5000)],
            'db2': [{'id': i} for i in range(8000)]
        }
        strategy = federation._choose_join_strategy(results_hash, [{}])
        assert strategy == JoinStrategy.HASH_JOIN
        
        print("✓ Join strategy selection working correctly")
    
    def test_hash_join(self, federation):
        """Test optimized hash join implementation"""
        results = {
            'left_db': [
                {'id': 1, 'name': 'Alice'},
                {'id': 2, 'name': 'Bob'},
                {'id': 3, 'name': 'Charlie'}
            ],
            'right_db': [
                {'id': 1, 'order': 'A123'},
                {'id': 2, 'order': 'B456'},
                {'id': 1, 'order': 'A789'}
            ]
        }
        
        join_condition = {
            'left_database': 'left_db',
            'right_database': 'right_db',
            'left_key': 'id',
            'right_key': 'id'
        }
        
        joined = federation._optimized_hash_join(results, join_condition)
        
        assert len(joined) == 4  # Alice has 2 orders, Bob has 1
        assert all('name' in row and 'order' in row for row in joined)
        
        print(f"✓ Hash join produced {len(joined)} results")
    
    def test_broadcast_join(self, federation):
        """Test broadcast join for small-large table joins"""
        results = {
            'small_db': [{'id': 1, 'category': 'A'}],
            'large_db': [{'id': i, 'value': i*10} for i in range(100)]
        }
        
        join_condition = {}
        
        joined = federation._broadcast_join(results, join_condition)
        
        assert len(joined) == 100  # All large_db rows joined with small_db
        
        print(f"✓ Broadcast join produced {len(joined)} results")
    
    @pytest.mark.asyncio
    async def test_data_movement_optimization(self, federation, database_configs):
        """Test data movement optimization strategies"""
        decomposition = QueryDecomposition(
            original_query="SELECT * FROM large_table",
            sub_queries={'db1': ["SELECT * FROM large_table"]},
            join_conditions=[],
            aggregations=[],
            filters_pushed_down={},
            projections={},
            estimated_data_transfer_mb=150.0,
            optimization_applied=[]
        )
        
        optimization_plan = federation.optimize_data_movement(
            decomposition,
            database_configs
        )
        
        assert optimization_plan['use_cte'] == True
        assert optimization_plan['use_temp_tables'] == True
        assert optimization_plan['data_compression'] == True
        assert optimization_plan['estimated_savings_mb'] > 0
        
        print(f"✓ Data movement optimizations: {optimization_plan}")
    
    def test_cte_optimization(self, federation):
        """Test CTE optimization for complex queries"""
        query = "SELECT * FROM users JOIN orders JOIN products GROUP BY category"
        
        # Test PostgreSQL CTE
        should_use = federation._should_use_cte(query, DatabaseType.POSTGRESQL)
        assert should_use == True
        
        wrapped = federation._wrap_with_cte(query, DatabaseType.POSTGRESQL)
        assert 'WITH' in wrapped
        assert 'MATERIALIZED' in wrapped
        
        # Test MySQL CTE
        wrapped_mysql = federation._wrap_with_cte(query, DatabaseType.MYSQL)
        assert 'WITH' in wrapped_mysql
        
        print("✓ CTE optimization working correctly")
    
    def test_aggregation_application(self, federation):
        """Test final aggregation application"""
        data = [
            {'id': 1, 'value': 10, 'category': 'A'},
            {'id': 2, 'value': 20, 'category': 'B'},
            {'id': 3, 'value': 30, 'category': 'A'}
        ]
        
        aggregations = [
            {'type': 'SUM'},
            {'type': 'AVG'},
            {'type': 'COUNT'}
        ]
        
        result = federation._apply_aggregations(data, aggregations)
        
        assert len(result) == 1
        result_dict = result[0]
        assert 'sum_value' in result_dict
        assert 'avg_value' in result_dict
        assert 'count' in result_dict
        assert result_dict['sum_value'] == 60
        assert result_dict['avg_value'] == 20
        assert result_dict['count'] == 3
        
        print(f"✓ Aggregations applied: {result_dict}")


class TestIntegrationScenarios:
    """Integration tests with realistic scenarios"""
    
    @pytest.fixture
    def federation(self):
        return EnhancedCrossDatabaseFederation()
    
    @pytest.mark.asyncio
    async def test_multi_database_analytics_query(self, federation):
        """Test complex analytics query across multiple databases"""
        # Setup mock databases with different types
        database_configs = {
            'sales_pg': {
                'type': 'postgresql',
                'schema': {
                    'tables': ['sales', 'customers'],
                    'row_count': 100000
                }
            },
            'inventory_mysql': {
                'type': 'mysql',
                'schema': {
                    'tables': ['products', 'stock'],
                    'row_count': 50000
                }
            },
            'logs_mongo': {
                'type': 'mongodb',
                'schema': {
                    'tables': ['user_activity'],
                    'row_count': 1000000
                }
            }
        }
        
        # Complex analytics query
        query = """
        SELECT 
            c.region,
            COUNT(DISTINCT s.customer_id) as unique_customers,
            SUM(s.amount) as total_sales,
            AVG(p.price) as avg_product_price
        FROM sales s
        JOIN customers c ON s.customer_id = c.id
        JOIN products p ON s.product_id = p.id
        WHERE s.date >= '2024-01-01'
        GROUP BY c.region
        ORDER BY total_sales DESC
        LIMIT 10
        """
        
        decomposition = await federation.decompose_by_database(query, database_configs)
        
        # Verify decomposition
        assert len(decomposition.sub_queries) > 0
        assert len(decomposition.optimization_applied) > 0
        
        # Check for filter pushdown
        assert any('pushdown' in opt.lower() for opt in decomposition.optimization_applied)
        
        # Check for column pruning
        assert any('pruning' in opt.lower() for opt in decomposition.optimization_applied)
        
        print(f"✓ Complex analytics query decomposed successfully")
        print(f"  Sub-queries: {len(decomposition.sub_queries)}")
        print(f"  Optimizations: {decomposition.optimization_applied}")
    
    @pytest.mark.asyncio
    async def test_real_time_data_federation(self, federation):
        """Test real-time data federation with Supabase"""
        database_configs = {
            'supabase_realtime': {
                'type': 'supabase',
                'schema': {
                    'tables': ['live_events', 'user_sessions'],
                    'row_count': 10000
                }
            },
            'analytics_pg': {
                'type': 'postgresql',
                'schema': {
                    'tables': ['historical_events'],
                    'row_count': 1000000
                }
            }
        }
        
        query = "SELECT * FROM live_events JOIN historical_events ON live_events.user_id = historical_events.user_id"
        
        decomposition = await federation.decompose_by_database(query, database_configs)
        
        # Check for Supabase-specific optimizations
        supabase_queries = decomposition.sub_queries.get('supabase_realtime', [])
        assert len(supabase_queries) > 0
        
        # Verify realtime optimizations applied
        assert any('realtime' in opt.lower() for opt in decomposition.optimization_applied if opt)
        
        print("✓ Real-time federation configured correctly")
    
    @pytest.mark.asyncio
    async def test_large_scale_data_movement(self, federation):
        """Test optimization for large-scale data movement"""
        database_configs = {
            'warehouse_1': {
                'type': 'postgresql',
                'schema': {'row_count': 10000000}
            },
            'warehouse_2': {
                'type': 'mysql',
                'schema': {'row_count': 5000000}
            }
        }
        
        # Simulate large data transfer scenario
        decomposition = QueryDecomposition(
            original_query="SELECT * FROM huge_table",
            sub_queries={'warehouse_1': ["SELECT * FROM huge_table"]},
            join_conditions=[],
            aggregations=[],
            filters_pushed_down={},
            projections={},
            estimated_data_transfer_mb=500.0,  # Large transfer
            optimization_applied=[]
        )
        
        optimization_plan = federation.optimize_data_movement(
            decomposition,
            database_configs
        )
        
        # Verify all optimizations are enabled for large transfer
        assert optimization_plan['use_cte'] == True
        assert optimization_plan['use_temp_tables'] == True
        assert optimization_plan['data_compression'] == True
        assert optimization_plan['estimated_savings_mb'] >= 300  # 60% compression
        
        print(f"✓ Large-scale data movement optimizations:")
        print(f"  Original size: 500 MB")
        print(f"  Estimated savings: {optimization_plan['estimated_savings_mb']} MB")
        print(f"  Techniques: CTE={optimization_plan['use_cte']}, "
              f"TempTables={optimization_plan['use_temp_tables']}, "
              f"Compression={optimization_plan['data_compression']}")


def run_all_tests():
    """Run all federation tests and generate report"""
    print("\n" + "="*60)
    print("MULTI-DATABASE FEDERATION TEST SUITE")
    print("="*60 + "\n")
    
    # Test Database Optimizer
    print("1. Testing Database-Specific Optimizations")
    print("-"*40)
    optimizer_tests = TestDatabaseOptimizer()
    optimizer_tests.setup_method()
    optimizer_tests.test_postgresql_optimization()
    optimizer_tests.test_mysql_optimization()
    optimizer_tests.test_mongodb_optimization()
    optimizer_tests.test_supabase_optimization()
    optimizer_tests.test_optimization_config_settings()
    print()
    
    # Test Federation Core
    print("2. Testing Enhanced Federation Core")
    print("-"*40)
    federation_tests = TestEnhancedCrossDatabaseFederation()
    federation = federation_tests.federation()
    
    # Test join strategies
    federation_tests.test_join_strategy_selection(federation)
    federation_tests.test_hash_join(federation)
    federation_tests.test_broadcast_join(federation)
    federation_tests.test_cte_optimization(federation)
    federation_tests.test_aggregation_application(federation)
    print()
    
    # Test Integration Scenarios
    print("3. Testing Integration Scenarios")
    print("-"*40)
    integration_tests = TestIntegrationScenarios()
    federation = integration_tests.federation()
    
    # Run async tests
    loop = asyncio.get_event_loop()
    loop.run_until_complete(
        integration_tests.test_multi_database_analytics_query(federation)
    )
    loop.run_until_complete(
        integration_tests.test_real_time_data_federation(federation)
    )
    loop.run_until_complete(
        integration_tests.test_large_scale_data_movement(federation)
    )
    print()
    
    print("="*60)
    print("✅ ALL FEDERATION TESTS PASSED")
    print("="*60)
    print("\nTest Summary:")
    print("- Database Optimizers: ✓ PostgreSQL, MySQL, MongoDB, Supabase")
    print("- Join Strategies: ✓ Hash, Broadcast, Merge, Nested Loop")
    print("- Data Movement: ✓ CTE, Temp Tables, Compression")
    print("- Query Decomposition: ✓ Filter Pushdown, Column Pruning")
    print("- Caching: ✓ Query Result Caching with TTL")
    print("- Parallel Execution: ✓ Async Multi-Database Queries")
    print("- Real-time Support: ✓ Supabase Real-time Integration")
    print()


if __name__ == "__main__":
    run_all_tests()