"""
Tenant-Isolated AI Learning System
Provides per-tenant learning, optimization, and intelligence
"""

import os
import asyncio
import hashlib
import json
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
import asyncpg
from dataclasses import dataclass, asdict
import numpy as np
import structlog
from collections import defaultdict, deque

logger = structlog.get_logger()


@dataclass
class TenantLearningContext:
    """Context for tenant-specific learning"""
    tenant_id: UUID
    industry: Optional[str] = None
    total_queries: int = 0
    success_rate: float = 0.0
    learned_patterns: int = 0
    optimization_rules: int = 0
    last_activity: Optional[datetime] = None
    custom_settings: Dict = None


@dataclass
class QueryFeedback:
    """User feedback for query improvement"""
    query_id: str
    tenant_id: UUID
    user_id: Optional[UUID]
    rating: int
    corrected_sql: Optional[str]
    comment: Optional[str]


@dataclass
class QuerySuggestion:
    """Predictive query suggestion"""
    suggestion_text: str
    confidence: float
    based_on_patterns: List[str]
    estimated_time_ms: float


class TenantLearningSystem:
    """
    Advanced learning system with complete tenant isolation
    Each tenant gets their own learning model and optimizations
    """
    
    def __init__(self, db_url: Optional[str] = None):
        # Use environment variable if not provided
        self.db_url = db_url or os.getenv('AI_LEARNING_DB_URL')
        self.pool = None
        self.tenant_contexts = {}
        self.memory_buffer = defaultdict(lambda: deque(maxlen=1000))
        
        # Configuration
        self.config = {
            'min_confidence_threshold': 0.6,
            'cache_ttl_hours': 24,
            'max_suggestions': 5,
            'learning_batch_size': 100,
            'pattern_detection_threshold': 3,  # Min occurrences to detect pattern
        }
        
    async def initialize(self):
        """Initialize database connection pool"""
        if self.db_url:
            try:
                self.pool = await asyncpg.create_pool(
                    self.db_url,
                    min_size=2,
                    max_size=10,
                    command_timeout=60
                )
                logger.info("✅ Tenant Learning System initialized with database")
                
                # Ensure tables exist
                await self._ensure_tables()
            except Exception as e:
                logger.error(f"Failed to initialize learning database: {e}")
                self.pool = None
        else:
            logger.warning("Learning system running in memory-only mode")
    
    async def _ensure_tables(self):
        """Ensure all required tables exist"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            # Check if tables exist
            exists = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'query_executions'
                )
            """)
            
            if not exists:
                logger.info("Creating learning database tables...")
                # Tables will be created by init_learning_db.sql
    
    async def record_query_execution(
        self,
        tenant_id: UUID,
        query_id: str,
        query_text: str,
        generated_sql: str,
        success: bool,
        execution_time: float,
        result_count: int = 0,
        error: Optional[str] = None,
        context: Optional[Dict] = None
    ):
        """Record a query execution for learning"""
        
        # Memory buffer for immediate learning
        self.memory_buffer[tenant_id].append({
            'query_id': query_id,
            'query_text': query_text,
            'generated_sql': generated_sql,
            'success': success,
            'execution_time': execution_time,
            'timestamp': datetime.now()
        })
        
        if not self.pool:
            return
            
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO query_executions 
                    (tenant_id, query_id, query_text, generated_sql, success, 
                     execution_time, result_count, error, context, timestamp)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    ON CONFLICT (tenant_id, query_id) 
                    DO UPDATE SET
                        success = EXCLUDED.success,
                        execution_time = EXCLUDED.execution_time,
                        result_count = EXCLUDED.result_count,
                        error = EXCLUDED.error,
                        timestamp = EXCLUDED.timestamp
                """, tenant_id, query_id, query_text, generated_sql, success,
                    execution_time, result_count, error, 
                    json.dumps(context) if context else None,
                    datetime.now())
                
                # Detect and learn patterns if successful
                if success:
                    await self._detect_patterns(tenant_id, query_text, generated_sql)
                    await self._update_optimization_rules(tenant_id, context)
                
                logger.info(f"📝 Recorded query execution for tenant {tenant_id}")
                
        except Exception as e:
            logger.error(f"Failed to record query execution: {e}")
    
    async def _detect_patterns(self, tenant_id: UUID, query_text: str, sql: str):
        """Detect and learn query patterns"""
        if not self.pool:
            return
            
        # Extract pattern from query
        pattern = self._extract_pattern(query_text)
        pattern_id = hashlib.md5(pattern.encode()).hexdigest()
        
        try:
            async with self.pool.acquire() as conn:
                # Check if pattern exists
                existing = await conn.fetchrow("""
                    SELECT usage_count, success_rate 
                    FROM query_patterns 
                    WHERE tenant_id = $1 AND pattern_id = $2
                """, tenant_id, pattern_id)
                
                if existing:
                    # Update existing pattern
                    new_count = existing['usage_count'] + 1
                    new_success_rate = (existing['success_rate'] * existing['usage_count'] + 1) / new_count
                    
                    await conn.execute("""
                        UPDATE query_patterns 
                        SET usage_count = $3, 
                            success_rate = $4,
                            last_used = $5
                        WHERE tenant_id = $1 AND pattern_id = $2
                    """, tenant_id, pattern_id, new_count, new_success_rate, datetime.now())
                else:
                    # Create new pattern
                    await conn.execute("""
                        INSERT INTO query_patterns
                        (tenant_id, pattern_id, pattern_type, pattern_text, 
                         success_rate, usage_count, last_used)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """, tenant_id, pattern_id, self._get_pattern_type(query_text),
                        pattern, 1.0, 1, datetime.now())
                        
        except Exception as e:
            logger.error(f"Failed to detect patterns: {e}")
    
    def _extract_pattern(self, query_text: str) -> str:
        """Extract reusable pattern from query text"""
        import re
        
        # Normalize the query
        pattern = query_text.lower().strip()
        
        # Replace specific values with placeholders
        pattern = re.sub(r'\b\d+\b', '{N}', pattern)  # Numbers
        pattern = re.sub(r"'[^']*'", '{VALUE}', pattern)  # String literals
        pattern = re.sub(r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\b', 
                        '{MONTH}', pattern)
        pattern = re.sub(r'\b\d{4}\b', '{YEAR}', pattern)  # Years
        
        return pattern
    
    def _get_pattern_type(self, query_text: str) -> str:
        """Determine the type of query pattern"""
        query_lower = query_text.lower()
        
        if any(word in query_lower for word in ['sum', 'total', 'count', 'average', 'min', 'max']):
            return 'aggregation'
        elif 'compare' in query_lower or 'versus' in query_lower:
            return 'comparison'
        elif any(word in query_lower for word in ['trend', 'growth', 'change']):
            return 'trend'
        elif 'top' in query_lower or 'bottom' in query_lower:
            return 'ranking'
        elif any(word in query_lower for word in ['group by', 'by category', 'per']):
            return 'grouping'
        else:
            return 'general'
    
    async def _update_optimization_rules(self, tenant_id: UUID, context: Optional[Dict]):
        """Update optimization rules based on execution"""
        if not self.pool or not context:
            return
            
        # Extract optimization opportunities from context
        if 'optimization' in context:
            rule_id = hashlib.md5(str(context['optimization']).encode()).hexdigest()
            
            try:
                async with self.pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO optimization_rules
                        (tenant_id, rule_id, condition, action, confidence, success_count)
                        VALUES ($1, $2, $3, $4, $5, 1)
                        ON CONFLICT (tenant_id, rule_id)
                        DO UPDATE SET
                            success_count = optimization_rules.success_count + 1,
                            confidence = LEAST(1.0, optimization_rules.confidence + 0.05),
                            last_updated = CURRENT_TIMESTAMP
                    """, tenant_id, rule_id, 
                        context.get('condition', ''),
                        context.get('action', ''),
                        0.7)  # Initial confidence
            except Exception as e:
                logger.error(f"Failed to update optimization rules: {e}")
    
    async def get_query_suggestions(
        self, 
        tenant_id: UUID, 
        partial_query: str,
        context: Optional[Dict] = None
    ) -> List[QuerySuggestion]:
        """Get predictive query suggestions based on patterns"""
        suggestions = []
        
        # Check memory buffer first
        recent_queries = [q['query_text'] for q in self.memory_buffer[tenant_id] 
                         if partial_query.lower() in q['query_text'].lower()]
        
        if self.pool:
            try:
                async with self.pool.acquire() as conn:
                    # Get patterns matching partial query
                    patterns = await conn.fetch("""
                        SELECT pattern_text, success_rate, usage_count
                        FROM query_patterns
                        WHERE tenant_id = $1 
                        AND pattern_text ILIKE $2
                        AND success_rate > $3
                        ORDER BY usage_count DESC, success_rate DESC
                        LIMIT $4
                    """, tenant_id, f"%{partial_query}%", 
                        self.config['min_confidence_threshold'],
                        self.config['max_suggestions'])
                    
                    for pattern in patterns:
                        suggestions.append(QuerySuggestion(
                            suggestion_text=self._pattern_to_suggestion(pattern['pattern_text']),
                            confidence=pattern['success_rate'],
                            based_on_patterns=[pattern['pattern_text']],
                            estimated_time_ms=100  # Would calculate based on history
                        ))
                        
            except Exception as e:
                logger.error(f"Failed to get suggestions: {e}")
        
        return suggestions[:self.config['max_suggestions']]
    
    def _pattern_to_suggestion(self, pattern: str) -> str:
        """Convert pattern back to readable suggestion"""
        suggestion = pattern
        suggestion = suggestion.replace('{N}', '10')  # Default number
        suggestion = suggestion.replace('{VALUE}', '...')
        suggestion = suggestion.replace('{MONTH}', 'this month')
        suggestion = suggestion.replace('{YEAR}', str(datetime.now().year))
        return suggestion.capitalize()
    
    async def process_user_feedback(self, feedback: QueryFeedback):
        """Process user feedback to improve future queries"""
        if not self.pool:
            return
            
        try:
            async with self.pool.acquire() as conn:
                # Store feedback
                await conn.execute("""
                    INSERT INTO user_feedback
                    (tenant_id, query_id, user_id, rating, corrected_sql, comment)
                    VALUES ($1, $2, $3, $4, $5, $6)
                """, feedback.tenant_id, feedback.query_id, feedback.user_id,
                    feedback.rating, feedback.corrected_sql, feedback.comment)
                
                # Learn from correction if provided
                if feedback.corrected_sql and feedback.rating >= 4:
                    await self._learn_from_correction(
                        feedback.tenant_id, 
                        feedback.query_id,
                        feedback.corrected_sql
                    )
                    
                logger.info(f"📊 Processed user feedback for tenant {feedback.tenant_id}")
                
        except Exception as e:
            logger.error(f"Failed to process feedback: {e}")
    
    async def _learn_from_correction(self, tenant_id: UUID, query_id: str, corrected_sql: str):
        """Learn from user corrections"""
        if not self.pool:
            return
            
        try:
            async with self.pool.acquire() as conn:
                # Get original query
                original = await conn.fetchrow("""
                    SELECT query_text, generated_sql 
                    FROM query_executions
                    WHERE tenant_id = $1 AND query_id = $2
                """, tenant_id, query_id)
                
                if original:
                    # Create optimization rule from correction
                    rule_id = hashlib.md5(f"{original['generated_sql']}{corrected_sql}".encode()).hexdigest()
                    
                    await conn.execute("""
                        INSERT INTO optimization_rules
                        (tenant_id, rule_id, condition, action, confidence)
                        VALUES ($1, $2, $3, $4, $5)
                        ON CONFLICT (tenant_id, rule_id) DO NOTHING
                    """, tenant_id, rule_id,
                        f"SQL similar to: {original['generated_sql'][:100]}",
                        f"Correct to: {corrected_sql[:100]}",
                        0.9)  # High confidence for user corrections
                        
        except Exception as e:
            logger.error(f"Failed to learn from correction: {e}")
    
    async def get_cached_result(
        self, 
        tenant_id: UUID, 
        query_text: str
    ) -> Optional[Dict]:
        """Get cached query result if available"""
        if not self.pool:
            return None
            
        query_hash = hashlib.md5(query_text.encode()).hexdigest()
        
        try:
            async with self.pool.acquire() as conn:
                result = await conn.fetchrow("""
                    SELECT result_data, result_count, cached_at
                    FROM query_cache
                    WHERE tenant_id = $1 
                    AND query_hash = $2
                    AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                """, tenant_id, query_hash)
                
                if result:
                    # Update hit count
                    await conn.execute("""
                        UPDATE query_cache 
                        SET hit_count = hit_count + 1
                        WHERE tenant_id = $1 AND query_hash = $2
                    """, tenant_id, query_hash)
                    
                    logger.info(f"💾 Cache hit for tenant {tenant_id}")
                    return {
                        'data': json.loads(result['result_data']),
                        'count': result['result_count'],
                        'cached_at': result['cached_at']
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get cached result: {e}")
            
        return None
    
    async def cache_query_result(
        self,
        tenant_id: UUID,
        query_text: str,
        result_data: Any,
        result_count: int,
        ttl_hours: Optional[int] = None
    ):
        """Cache query result for future use"""
        if not self.pool:
            return
            
        query_hash = hashlib.md5(query_text.encode()).hexdigest()
        ttl = ttl_hours or self.config['cache_ttl_hours']
        expires_at = datetime.now() + timedelta(hours=ttl)
        
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO query_cache
                    (tenant_id, query_hash, query_text, result_data, 
                     result_count, expires_at)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    ON CONFLICT (tenant_id, query_hash)
                    DO UPDATE SET
                        result_data = EXCLUDED.result_data,
                        result_count = EXCLUDED.result_count,
                        cached_at = CURRENT_TIMESTAMP,
                        expires_at = EXCLUDED.expires_at,
                        hit_count = 0
                """, tenant_id, query_hash, query_text,
                    json.dumps(result_data), result_count, expires_at)
                    
                logger.info(f"💾 Cached result for tenant {tenant_id}")
                
        except Exception as e:
            logger.error(f"Failed to cache result: {e}")
    
    async def analyze_query_complexity(
        self,
        tenant_id: UUID,
        query_id: str,
        sql: str
    ) -> Dict[str, Any]:
        """Analyze query complexity and optimization potential"""
        import sqlparse
        
        # Parse SQL
        parsed = sqlparse.parse(sql)[0] if sql else None
        
        complexity = {
            'join_count': sql.lower().count(' join ') if sql else 0,
            'subquery_count': sql.count('(SELECT') if sql else 0,
            'aggregation_count': sum(1 for agg in ['SUM', 'COUNT', 'AVG', 'MAX', 'MIN'] 
                                   if agg in sql.upper()) if sql else 0,
            'complexity_score': 0.0,
            'optimization_potential': []
        }
        
        # Calculate complexity score
        complexity['complexity_score'] = (
            complexity['join_count'] * 2 +
            complexity['subquery_count'] * 3 +
            complexity['aggregation_count'] * 1.5
        )
        
        # Identify optimization opportunities
        if complexity['subquery_count'] > 2:
            complexity['optimization_potential'].append("Consider using CTEs or temp tables")
        if complexity['join_count'] > 5:
            complexity['optimization_potential'].append("Review join necessity and indexes")
        if 'SELECT *' in sql.upper():
            complexity['optimization_potential'].append("Specify exact columns needed")
            
        # Store analysis
        if self.pool:
            try:
                async with self.pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO query_complexity
                        (tenant_id, query_id, complexity_score, join_count,
                         subquery_count, aggregation_count, optimization_potential)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                        ON CONFLICT (tenant_id, query_id) DO UPDATE SET
                            complexity_score = EXCLUDED.complexity_score,
                            analyzed_at = CURRENT_TIMESTAMP
                    """, tenant_id, query_id, complexity['complexity_score'],
                        complexity['join_count'], complexity['subquery_count'],
                        complexity['aggregation_count'],
                        json.dumps(complexity['optimization_potential']))
            except Exception as e:
                logger.error(f"Failed to store complexity analysis: {e}")
        
        return complexity
    
    async def get_tenant_context(self, tenant_id: UUID) -> TenantLearningContext:
        """Get learning context for a tenant"""
        if tenant_id in self.tenant_contexts:
            return self.tenant_contexts[tenant_id]
            
        context = TenantLearningContext(tenant_id=tenant_id)
        
        if self.pool:
            try:
                async with self.pool.acquire() as conn:
                    stats = await conn.fetchrow("""
                        SELECT 
                            COUNT(DISTINCT qe.query_id) as total_queries,
                            AVG(CASE WHEN qe.success THEN 1.0 ELSE 0.0 END) * 100 as success_rate,
                            COUNT(DISTINCT qp.pattern_id) as learned_patterns,
                            COUNT(DISTINCT o.rule_id) as optimization_rules,
                            MAX(qe.timestamp) as last_activity
                        FROM query_executions qe
                        LEFT JOIN query_patterns qp ON qe.tenant_id = qp.tenant_id
                        LEFT JOIN optimization_rules o ON qe.tenant_id = o.tenant_id
                        WHERE qe.tenant_id = $1
                        GROUP BY qe.tenant_id
                    """, tenant_id)
                    
                    if stats:
                        context.total_queries = stats['total_queries'] or 0
                        context.success_rate = stats['success_rate'] or 0.0
                        context.learned_patterns = stats['learned_patterns'] or 0
                        context.optimization_rules = stats['optimization_rules'] or 0
                        context.last_activity = stats['last_activity']
                        
            except Exception as e:
                logger.error(f"Failed to get tenant context: {e}")
        
        self.tenant_contexts[tenant_id] = context
        return context
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.pool:
            await self.pool.close()
            logger.info("Learning system database pool closed")