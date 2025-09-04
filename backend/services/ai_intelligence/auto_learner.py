"""
Automated Learning System for New Database Connections
Warms up AI Intelligence by running sample queries before exposing to users
"""
import asyncio
import random
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from uuid import UUID, uuid4
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from services.ai_intelligence.ai_coordinator import AIIntelligenceCoordinator as AICoordinator
from services.ai_intelligence.query_learning import QueryLearningSystem
from infrastructure.database.customer_db import CustomerDatabaseService
from domain.value_objects.database_connection import DatabaseConnection

logger = structlog.get_logger()

class DatabaseAutoLearner:
    """
    Automatically learns database structure and patterns before user access
    """
    
    def __init__(self, ai_coordinator: AICoordinator, learning_system: QueryLearningSystem):
        self.ai_coordinator = ai_coordinator
        self.learning_system = learning_system
        self.learning_duration = timedelta(minutes=4)  # 4-minute learning phase
        self.min_successful_queries = 50  # Minimum successful queries before ready
        self.learning_sessions = {}
        
    async def start_learning_phase(self, connection_id: UUID, schema: Dict) -> Dict:
        """
        Start automated learning phase for new database connection
        Returns session ID and estimated completion time
        """
        session_id = str(uuid4())
        
        logger.info("🎓 Starting automated learning phase",
                   connection_id=connection_id,
                   session_id=session_id,
                   tables_count=len(schema.get('tables', [])))
        
        # Create learning session
        self.learning_sessions[session_id] = {
            'connection_id': connection_id,
            'schema': schema,
            'start_time': datetime.now(),
            'end_time': datetime.now() + self.learning_duration,
            'status': 'learning',
            'queries_executed': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'patterns_learned': [],
            'readiness_score': 0.0
        }
        
        # Start background learning task
        asyncio.create_task(self._run_learning_cycle(session_id))
        
        return {
            'session_id': session_id,
            'estimated_completion': self.learning_sessions[session_id]['end_time'],
            'status': 'learning_in_progress'
        }
    
    async def _run_learning_cycle(self, session_id: str):
        """
        Run the automated learning cycle
        """
        session = self.learning_sessions[session_id]
        schema = session['schema']
        
        try:
            # Phase 1: Basic Schema Exploration (1 minute)
            logger.info("📚 Phase 1: Schema Exploration", session_id=session_id)
            await self._explore_schema(session_id, schema)
            
            # Phase 2: Common Query Patterns (1.5 minutes)
            logger.info("📊 Phase 2: Common Query Patterns", session_id=session_id)
            await self._test_common_patterns(session_id, schema)
            
            # Phase 3: Complex Queries (1 minute)
            logger.info("🔬 Phase 3: Complex Query Testing", session_id=session_id)
            await self._test_complex_queries(session_id, schema)
            
            # Phase 4: Error Recovery Learning (30 seconds)
            logger.info("🛠️ Phase 4: Error Recovery Learning", session_id=session_id)
            await self._test_error_recovery(session_id, schema)
            
            # Calculate readiness
            readiness = self._calculate_readiness(session)
            session['readiness_score'] = readiness
            session['status'] = 'ready' if readiness >= 0.8 else 'needs_review'
            
            logger.info("✅ Learning phase completed",
                       session_id=session_id,
                       readiness_score=readiness,
                       successful_queries=session['successful_queries'],
                       patterns_learned=len(session['patterns_learned']))
            
        except Exception as e:
            logger.error("Learning phase failed", session_id=session_id, error=str(e))
            session['status'] = 'failed'
    
    async def _explore_schema(self, session_id: str, schema: Dict):
        """
        Phase 1: Explore basic schema structure
        """
        session = self.learning_sessions[session_id]
        tables = schema.get('tables', [])
        
        queries = []
        
        # Generate queries for each table
        for table in tables[:20]:  # Limit to first 20 tables
            table_name = table.get('name', '')
            
            # Count queries
            queries.append(f"How many records are in {table_name}?")
            queries.append(f"Show me sample data from {table_name}")
            
            # Column exploration
            if table.get('columns'):
                col = random.choice(table['columns'])
                col_name = col.get('name', '')
                queries.append(f"What are the unique values in {table_name}.{col_name}?")
        
        # Execute queries
        for query in queries[:30]:  # Max 30 queries in this phase
            await self._execute_learning_query(session_id, query, schema)
            await asyncio.sleep(0.5)  # Pace the queries
    
    async def _test_common_patterns(self, session_id: str, schema: Dict):
        """
        Phase 2: Test common business query patterns
        """
        session = self.learning_sessions[session_id]
        
        # Common patterns based on table names
        pattern_templates = self._generate_pattern_templates(schema)
        
        for template in pattern_templates[:40]:  # Max 40 pattern queries
            query = self._instantiate_template(template, schema)
            await self._execute_learning_query(session_id, query, schema)
            await asyncio.sleep(0.8)  # Slightly slower pace
    
    def _generate_pattern_templates(self, schema: Dict) -> List[str]:
        """
        Generate query templates based on schema analysis
        """
        templates = []
        tables = schema.get('tables', [])
        
        # Detect table types and generate appropriate queries
        for table in tables:
            table_name = table.get('name', '').lower()
            
            # Sales/Orders patterns
            if any(keyword in table_name for keyword in ['sales', 'order', 'transaction']):
                templates.extend([
                    f"Show me total sales by month",
                    f"What are the top selling products?",
                    f"Show me revenue trends over time",
                    f"Which customers generate the most revenue?",
                    f"What is the average order value?",
                    f"Show me sales by region"
                ])
            
            # Customer patterns
            elif any(keyword in table_name for keyword in ['customer', 'client', 'user']):
                templates.extend([
                    f"How many customers do we have?",
                    f"Show me customer distribution by region",
                    f"What is the customer retention rate?",
                    f"Show me top customers by purchase frequency",
                    f"What is the average customer lifetime value?"
                ])
            
            # Product/Inventory patterns
            elif any(keyword in table_name for keyword in ['product', 'item', 'inventory']):
                templates.extend([
                    f"Show me products with low inventory",
                    f"What are the most profitable products?",
                    f"Show me product categories by revenue",
                    f"Which products have the highest return rate?",
                    f"Show inventory turnover by product"
                ])
            
            # Employee/HR patterns
            elif any(keyword in table_name for keyword in ['employee', 'staff', 'person']):
                templates.extend([
                    f"Show me employee distribution by department",
                    f"What is the average tenure by department?",
                    f"Show me headcount trends over time",
                    f"What is the employee turnover rate?"
                ])
            
            # Financial patterns
            elif any(keyword in table_name for keyword in ['payment', 'invoice', 'transaction']):
                templates.extend([
                    f"Show me payment trends by method",
                    f"What is the average payment processing time?",
                    f"Show me overdue invoices",
                    f"What is the payment success rate?"
                ])
        
        # Generic analytical patterns
        templates.extend([
            "Show me year-over-year growth",
            "What are the key performance metrics?",
            "Show me data quality issues",
            "Identify outliers in the data",
            "Show me correlation between metrics"
        ])
        
        return templates
    
    def _instantiate_template(self, template: str, schema: Dict) -> str:
        """
        Replace template placeholders with actual schema elements
        """
        # This is simplified - in production, would use NLP to match
        # template concepts to actual table/column names
        return template
    
    async def _test_complex_queries(self, session_id: str, schema: Dict):
        """
        Phase 3: Test complex multi-table queries
        """
        session = self.learning_sessions[session_id]
        
        complex_queries = [
            "Show me the top 10 customers by revenue with their order history and product preferences",
            "Analyze sales trends by product category and region for the last 12 months",
            "Compare this quarter's performance to the same quarter last year",
            "Show me customer churn analysis with reasons and patterns",
            "Identify cross-selling opportunities based on purchase patterns",
            "Show me inventory optimization recommendations based on sales velocity",
            "Analyze customer lifetime value by acquisition channel",
            "Show me profit margins by product line with trend analysis"
        ]
        
        for query in complex_queries[:20]:  # Max 20 complex queries
            await self._execute_learning_query(session_id, query, schema)
            await asyncio.sleep(1.5)  # Slower pace for complex queries
    
    async def _test_error_recovery(self, session_id: str, schema: Dict):
        """
        Phase 4: Intentionally test error cases to learn recovery
        """
        session = self.learning_sessions[session_id]
        
        # Intentionally problematic queries to test self-healing
        error_queries = [
            "Show me sales for product_xyz",  # Non-existent product
            "Calculate average of text_column",  # Type mismatch
            "Show data from yesterday",  # Ambiguous time reference
            "Compare apples to oranges",  # Ambiguous comparison
            "Show me the thing",  # Vague query
            "SELECT * FROM non_existent_table",  # Direct SQL error
            "Show me data where 1/0",  # Division by zero
            "Get customer names and aggregate sales",  # GROUP BY issue
        ]
        
        for query in error_queries[:10]:  # Max 10 error queries
            await self._execute_learning_query(session_id, query, schema, expect_error=True)
            await asyncio.sleep(0.5)
    
    async def _execute_learning_query(self, session_id: str, query: str, 
                                     schema: Dict, expect_error: bool = False):
        """
        Execute a single learning query and record results
        """
        session = self.learning_sessions[session_id]
        connection_id = session['connection_id']
        
        try:
            # Generate query ID for tracking
            query_id = str(uuid4())
            
            logger.debug(f"🔄 Learning query: {query[:50]}...", session_id=session_id)
            
            # Process through AI Intelligence
            result = await self.ai_coordinator.process_query(
                query_id=query_id,
                question=query,
                cached_schema=schema,
                tenant_id=UUID('00000000-0000-0000-0000-000000000000'),  # System tenant
                user_id=UUID('00000000-0000-0000-0000-000000000000'),  # System user
                connection_id=connection_id
            )
            
            session['queries_executed'] += 1
            
            if result.get('success'):
                session['successful_queries'] += 1
                
                # Record learned pattern
                pattern = {
                    'query': query,
                    'sql': result.get('sql', ''),
                    'execution_time': result.get('execution_time', 0),
                    'optimizations': result.get('optimizations_applied', [])
                }
                session['patterns_learned'].append(pattern)
                
                logger.debug("✅ Learning query successful", 
                           session_id=session_id,
                           pattern_count=len(session['patterns_learned']))
            else:
                session['failed_queries'] += 1
                
                if not expect_error:
                    logger.debug("❌ Learning query failed (unexpected)", 
                               session_id=session_id,
                               error=result.get('error'))
                else:
                    logger.debug("⚠️ Learning query failed (expected)", 
                               session_id=session_id)
                    # Still valuable - we learn what doesn't work
                    session['patterns_learned'].append({
                        'query': query,
                        'error': result.get('error'),
                        'type': 'error_pattern'
                    })
            
        except Exception as e:
            logger.error("Learning query execution failed", 
                        session_id=session_id,
                        query=query[:50],
                        error=str(e))
            session['failed_queries'] += 1
    
    def _calculate_readiness(self, session: Dict) -> float:
        """
        Calculate database readiness score (0.0 to 1.0)
        """
        total_queries = session['queries_executed']
        if total_queries == 0:
            return 0.0
        
        # Success rate (40% weight)
        success_rate = session['successful_queries'] / total_queries
        
        # Pattern coverage (30% weight)
        pattern_coverage = min(len(session['patterns_learned']) / 50, 1.0)
        
        # Query volume (20% weight)
        volume_score = min(session['successful_queries'] / self.min_successful_queries, 1.0)
        
        # Error learning (10% weight)
        error_patterns = len([p for p in session['patterns_learned'] if p.get('type') == 'error_pattern'])
        error_score = min(error_patterns / 5, 1.0)  # At least 5 error patterns learned
        
        readiness = (
            success_rate * 0.4 +
            pattern_coverage * 0.3 +
            volume_score * 0.2 +
            error_score * 0.1
        )
        
        return round(readiness, 2)
    
    async def get_learning_status(self, session_id: str) -> Dict:
        """
        Get current status of learning session
        """
        if session_id not in self.learning_sessions:
            return {'status': 'not_found'}
        
        session = self.learning_sessions[session_id]
        
        time_remaining = max(0, (session['end_time'] - datetime.now()).total_seconds())
        
        return {
            'session_id': session_id,
            'connection_id': session['connection_id'],
            'status': session['status'],
            'readiness_score': session['readiness_score'],
            'progress': {
                'queries_executed': session['queries_executed'],
                'successful_queries': session['successful_queries'],
                'failed_queries': session['failed_queries'],
                'patterns_learned': len(session['patterns_learned'])
            },
            'time_remaining_seconds': time_remaining,
            'estimated_completion': session['end_time'].isoformat()
        }
    
    async def is_connection_ready(self, connection_id: UUID) -> bool:
        """
        Check if a connection has completed learning and is ready
        """
        for session in self.learning_sessions.values():
            if session['connection_id'] == connection_id:
                return session['status'] == 'ready' and session['readiness_score'] >= 0.8
        return False
    
    async def force_ready(self, session_id: str):
        """
        Force a connection to be ready (admin override)
        """
        if session_id in self.learning_sessions:
            self.learning_sessions[session_id]['status'] = 'ready'
            self.learning_sessions[session_id]['readiness_score'] = 1.0
            logger.info("⚡ Connection forced ready by admin", session_id=session_id)