import sqlite3
import json
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict, deque
import pickle
import hashlib
from dataclasses import dataclass, asdict
import aiosqlite
import os
import structlog

logger = structlog.get_logger()

@dataclass
class QueryExecution:
    """Represents a query execution with all metadata"""
    query_id: str
    query_text: str
    optimized_query: str
    context: Dict
    execution_time: float
    result_count: int
    error: Optional[str]
    user_feedback: Optional[str]
    timestamp: datetime
    success: bool
    improvements_applied: List[str]
    
class QueryLearningSystem:
    """
    Advanced query learning system with persistent storage and feedback loops.
    Continuously learns from query executions to improve future performance.
    """
    
    def __init__(self, db_path: str = None):
        # Use /tmp directory which is always writable in Docker
        if db_path is None:
            db_path = os.environ.get('AI_LEARNING_DB_PATH', '/tmp/query_learning.db')
        
        self.db_path = db_path
        self.memory_buffer = deque(maxlen=1000)
        self.pattern_index = defaultdict(list)
        self.success_patterns = defaultdict(float)
        self.failure_patterns = defaultdict(float)
        self.optimization_rules = {}
        self.feedback_weights = {
            'execution_time': 0.3,
            'result_accuracy': 0.3,
            'user_satisfaction': 0.2,
            'resource_usage': 0.2
        }
        
        # Ensure directory exists
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            try:
                os.makedirs(db_dir, exist_ok=True)
            except Exception as e:
                # Fallback to /tmp if can't create directory
                self.db_path = '/tmp/query_learning.db'
        
        self._initialize_database()
        
    async def _get_db(self):
        """Get database connection if available"""
        if self.db_path:
            return aiosqlite.connect(self.db_path)
        return None
    
    def _initialize_database(self):
        """Initialize the learning database"""
        try:
            # Try to create the database file with proper permissions
            os.makedirs(os.path.dirname(self.db_path) or '.', exist_ok=True)
            
            # Use check_same_thread=False for async compatibility
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            # Query executions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS query_executions (
                    query_id TEXT PRIMARY KEY,
                    query_text TEXT,
                    optimized_query TEXT,
                    context TEXT,
                    execution_time REAL,
                    result_count INTEGER,
                    error TEXT,
                    user_feedback TEXT,
                    timestamp DATETIME,
                    success BOOLEAN,
                    improvements TEXT
                )
            ''')
            
            # Query patterns table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS query_patterns (
                    pattern_id TEXT PRIMARY KEY,
                    pattern_type TEXT,
                    pattern_text TEXT,
                    success_rate REAL,
                    avg_execution_time REAL,
                    usage_count INTEGER,
                    last_used DATETIME,
                    metadata TEXT
                )
            ''')
            
            # Learning rules table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS optimization_rules (
                    rule_id TEXT PRIMARY KEY,
                    condition TEXT,
                    action TEXT,
                    confidence REAL,
                    success_count INTEGER,
                    failure_count INTEGER,
                    created_date DATETIME,
                    last_updated DATETIME
                )
            ''')
            
            # User feedback table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_feedback (
                    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query_id TEXT,
                    rating INTEGER,
                    comment TEXT,
                    timestamp DATETIME,
                    FOREIGN KEY (query_id) REFERENCES query_executions(query_id)
                )
            ''')
            
            # Performance metrics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query_id TEXT,
                    metric_name TEXT,
                    metric_value REAL,
                    timestamp DATETIME,
                    FOREIGN KEY (query_id) REFERENCES query_executions(query_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info(f"Successfully initialized learning database at {self.db_path}")
        except Exception as e:
            logger.warning(f"Could not initialize learning database at {self.db_path}: {e}")
            # System will work without persistence
            self.db_path = None
    
    async def record_execution(self, execution: QueryExecution) -> None:
        """Record a query execution for learning"""
        logger.info("📝 Learning System: Recording query execution",
                   query_id=execution.query_id,
                   success=execution.success,
                   execution_time=execution.execution_time)
        
        # VALIDATION: Don't record obviously wrong queries
        if execution.success and execution.optimized_query:
            query_lower = execution.query_text.lower()
            sql_lower = execution.optimized_query.lower()
            
            # Check if SQL matches the intent
            validation_failures = []
            
            # Monthly/yearly queries should have date functions
            if any(term in query_lower for term in ['monthly', 'yearly', 'month', 'year']):
                if not any(func in sql_lower for func in ['date_trunc', 'extract', 'date_part', 'month(', 'year(']):
                    validation_failures.append("Time-based query without date functions")
            
            # Growth/percentage queries should have calculations
            if any(term in query_lower for term in ['growth', 'percentage', 'increase', 'decrease']):
                if not any(op in sql_lower for op in ['lag(', 'lead(', '/', '*', '%']):
                    validation_failures.append("Growth query without calculations")
            
            # Compare queries should have multiple periods or categories
            if 'compare' in query_lower:
                if not any(clause in sql_lower for clause in ['group by', 'partition by', 'union']):
                    validation_failures.append("Comparison query without grouping")
            
            if validation_failures:
                logger.warning("❌ Query validation failed - not recording as successful",
                             failures=validation_failures,
                             query_preview=execution.query_text[:100],
                             sql_preview=execution.optimized_query[:100])
                # Mark as failed to prevent learning bad patterns
                execution.success = False
                execution.error = f"Validation failed: {', '.join(validation_failures)}"
        
        if not self.db_path:
            # Just store in memory if database not available
            logger.debug("Learning System: Using memory buffer (no DB path)")
            self.memory_buffer.append(execution)
            return
            
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT OR REPLACE INTO query_executions 
                    (query_id, query_text, optimized_query, context, execution_time, 
                     result_count, error, user_feedback, timestamp, success, improvements)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    execution.query_id,
                    execution.query_text,
                    execution.optimized_query,
                    json.dumps(execution.context),
                    execution.execution_time,
                    execution.result_count,
                    execution.error,
                    execution.user_feedback,
                    execution.timestamp.isoformat(),
                    execution.success,
                    json.dumps(execution.improvements_applied)
                ))
                await db.commit()
                logger.debug("✅ Learning System: Execution recorded to database")
        except Exception as e:
            # Continue without persistence if database fails
            logger.warning(f"Learning System: Failed to persist: {e}")
            pass
        
        # Update memory buffer
        self.memory_buffer.append(execution)
        logger.debug(f"Learning System: Memory buffer size: {len(self.memory_buffer)}")
        
        # Update patterns
        await self._update_patterns(execution)
        
        # Learn from this execution
        await self._learn_from_execution(execution)
    
    async def _update_patterns(self, execution: QueryExecution):
        """Update pattern recognition based on execution"""
        pattern = self._extract_pattern(execution.query_text)
        pattern_id = self._generate_pattern_id(pattern)
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Check if pattern exists
                cursor = await db.execute(
                    'SELECT * FROM query_patterns WHERE pattern_id = ?',
                    (pattern_id,)
                )
                existing = await cursor.fetchone()
                
                if existing:
                    # Update existing pattern
                    usage_count = existing[5] + 1
                    success_rate = (existing[3] * existing[5] + (1 if execution.success else 0)) / usage_count
                    avg_time = (existing[4] * existing[5] + execution.execution_time) / usage_count
                    
                    await db.execute('''
                        UPDATE query_patterns 
                        SET success_rate = ?, avg_execution_time = ?, 
                            usage_count = ?, last_used = ?
                        WHERE pattern_id = ?
                    ''', (success_rate, avg_time, usage_count, datetime.now().isoformat(), pattern_id))
                else:
                    # Insert new pattern
                    await db.execute('''
                        INSERT INTO query_patterns 
                        (pattern_id, pattern_type, pattern_text, success_rate, 
                         avg_execution_time, usage_count, last_used, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        pattern_id,
                        self._classify_pattern(pattern),
                        pattern,
                        1.0 if execution.success else 0.0,
                        execution.execution_time,
                        1,
                        datetime.now().isoformat(),
                        json.dumps({'context': execution.context})
                    ))
                
                await db.commit()
        except Exception as e:
            # Continue without persistence
            pass
    
    async def _learn_from_execution(self, execution: QueryExecution):
        """Learn optimization rules from execution"""
        if execution.success and execution.improvements_applied:
            for improvement in execution.improvements_applied:
                await self._update_optimization_rule(
                    condition=self._extract_condition(execution.query_text),
                    action=improvement,
                    success=True
                )
        elif not execution.success:
            # Learn from failure
            await self._analyze_failure(execution)
    
    async def _update_optimization_rule(self, condition: str, action: str, success: bool):
        """Update or create optimization rule"""
        rule_id = self._generate_rule_id(condition, action)
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    'SELECT * FROM optimization_rules WHERE rule_id = ?',
                    (rule_id,)
                )
                existing = await cursor.fetchone()
                
                if existing:
                    success_count = existing[4] + (1 if success else 0)
                    failure_count = existing[5] + (0 if success else 1)
                    confidence = success_count / (success_count + failure_count)
                    
                    await db.execute('''
                        UPDATE optimization_rules 
                        SET confidence = ?, success_count = ?, failure_count = ?, last_updated = ?
                        WHERE rule_id = ?
                    ''', (confidence, success_count, failure_count, datetime.now().isoformat(), rule_id))
                else:
                    await db.execute('''
                        INSERT INTO optimization_rules 
                        (rule_id, condition, action, confidence, success_count, 
                         failure_count, created_date, last_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        rule_id,
                        condition,
                        action,
                        1.0 if success else 0.0,
                        1 if success else 0,
                        0 if success else 1,
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ))
                
                await db.commit()
        except Exception as e:
            # Continue without persistence
            pass
    
    async def get_optimization_suggestions(self, query: str, context: Dict) -> List[Dict]:
        """Get optimization suggestions based on learned patterns"""
        suggestions = []
        pattern = self._extract_pattern(query)
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Find similar successful patterns
                cursor = await db.execute('''
                    SELECT * FROM query_patterns 
                    WHERE success_rate > 0.7 
                    ORDER BY success_rate DESC, avg_execution_time ASC
                    LIMIT 10
                ''')
                patterns = await cursor.fetchall()
                
                for p in patterns:
                    if self._is_similar_pattern(pattern, p[2]):
                        suggestions.append({
                            'type': 'pattern',
                            'description': f'Similar successful pattern found',
                            'pattern': p[2],
                            'success_rate': p[3],
                            'avg_execution_time': p[4],
                            'confidence': p[3]
                        })
                
                # Find applicable optimization rules
                condition = self._extract_condition(query)
                cursor = await db.execute('''
                    SELECT * FROM optimization_rules 
                    WHERE confidence > 0.6
                    ORDER BY confidence DESC
                    LIMIT 5
                ''')
                rules = await cursor.fetchall()
                
                for rule in rules:
                    if self._condition_matches(condition, rule[1]):
                        suggestions.append({
                            'type': 'rule',
                            'description': 'Optimization rule',
                            'action': rule[2],
                            'confidence': rule[3],
                            'success_count': rule[4]
                        })
        except Exception as e:
            # Return empty suggestions if database fails
            pass
        
        return suggestions
    
    async def get_query_history(self, similar_to: str = None, limit: int = 100) -> List[Dict]:
        """Get query execution history"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                if similar_to:
                    # Find similar queries
                    pattern = self._extract_pattern(similar_to)
                    cursor = await db.execute('''
                        SELECT * FROM query_executions 
                        WHERE query_text LIKE ?
                        ORDER BY timestamp DESC
                        LIMIT ?
                    ''', (f'%{pattern[:20]}%', limit))
                else:
                    cursor = await db.execute('''
                        SELECT * FROM query_executions 
                        ORDER BY timestamp DESC
                        LIMIT ?
                    ''', (limit,))
                
                rows = await cursor.fetchall()
                
                history = []
                for row in rows:
                    history.append({
                        'query_id': row[0],
                        'query_text': row[1],
                        'optimized_query': row[2],
                        'context': json.loads(row[3]) if row[3] else {},
                        'execution_time': row[4],
                        'result_count': row[5],
                        'error': row[6],
                        'user_feedback': row[7],
                        'timestamp': row[8],
                        'success': row[9],
                        'improvements': json.loads(row[10]) if row[10] else []
                    })
                
                return history
        except Exception as e:
            return []
    
    async def record_feedback(self, query_id: str, rating: int, comment: str = None):
        """Record user feedback for a query"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('''
                    INSERT INTO user_feedback (query_id, rating, comment, timestamp)
                    VALUES (?, ?, ?, ?)
                ''', (query_id, rating, comment, datetime.now().isoformat()))
                
                # Update query execution with feedback
                await db.execute('''
                    UPDATE query_executions 
                    SET user_feedback = ?
                    WHERE query_id = ?
                ''', (json.dumps({'rating': rating, 'comment': comment}), query_id))
                
                await db.commit()
        except Exception as e:
            # Continue without persistence
            pass
        
        # Adjust learning based on feedback
        await self._adjust_learning_from_feedback(query_id, rating)
    
    async def _adjust_learning_from_feedback(self, query_id: str, rating: int):
        """Adjust learning weights based on user feedback"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    'SELECT * FROM query_executions WHERE query_id = ?',
                    (query_id,)
                )
                execution = await cursor.fetchone()
                
                if execution:
                    # Positive feedback (rating >= 4) reinforces the optimization
                    # Negative feedback (rating < 3) reduces confidence
                    if rating >= 4:
                        improvements = json.loads(execution[10]) if execution[10] else []
                        for improvement in improvements:
                            await self._update_optimization_rule(
                                condition=self._extract_condition(execution[1]),
                                action=improvement,
                                success=True
                            )
                    elif rating < 3:
                        improvements = json.loads(execution[10]) if execution[10] else []
                        for improvement in improvements:
                            await self._update_optimization_rule(
                                condition=self._extract_condition(execution[1]),
                                action=improvement,
                                success=False
                            )
        except Exception as e:
            # Continue without persistence
            pass
    
    async def get_performance_trends(self, time_period: str = '7d') -> Dict:
        """Get performance trends over time"""
        # Parse time period
        if time_period.endswith('d'):
            days = int(time_period[:-1])
            start_date = datetime.now() - timedelta(days=days)
        elif time_period.endswith('h'):
            hours = int(time_period[:-1])
            start_date = datetime.now() - timedelta(hours=hours)
        else:
            start_date = datetime.now() - timedelta(days=7)
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute('''
                    SELECT 
                        DATE(timestamp) as date,
                        COUNT(*) as total_queries,
                        AVG(execution_time) as avg_execution_time,
                        SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as success_rate,
                        AVG(result_count) as avg_results
                    FROM query_executions
                    WHERE timestamp >= ?
                    GROUP BY DATE(timestamp)
                    ORDER BY date
                ''', (start_date.isoformat(),))
                
                rows = await cursor.fetchall()
                
                trends = {
                    'dates': [],
                    'total_queries': [],
                    'avg_execution_time': [],
                    'success_rate': [],
                    'avg_results': []
                }
                
                for row in rows:
                    trends['dates'].append(row[0])
                    trends['total_queries'].append(row[1])
                    trends['avg_execution_time'].append(row[2])
                    trends['success_rate'].append(row[3])
                    trends['avg_results'].append(row[4])
                
                # Calculate improvements
                if len(trends['avg_execution_time']) > 1:
                    trends['execution_time_improvement'] = (
                        (trends['avg_execution_time'][0] - trends['avg_execution_time'][-1]) 
                        / trends['avg_execution_time'][0] * 100
                    )
                else:
                    trends['execution_time_improvement'] = 0
                
                if len(trends['success_rate']) > 1:
                    trends['success_rate_improvement'] = (
                        trends['success_rate'][-1] - trends['success_rate'][0]
                    )
                else:
                    trends['success_rate_improvement'] = 0
                
                return trends
        except Exception as e:
            return {
                'dates': [],
                'total_queries': [],
                'avg_execution_time': [],
                'success_rate': [],
                'avg_results': []
            }
    
    async def export_learning_model(self, filepath: str):
        """Export the learning model for backup or transfer"""
        model = {
            'patterns': {},
            'rules': {},
            'feedback_weights': self.feedback_weights,
            'export_date': datetime.now().isoformat()
        }
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Export patterns
                cursor = await db.execute('SELECT * FROM query_patterns')
                patterns = await cursor.fetchall()
                model['patterns'] = [
                    {
                        'pattern_id': p[0],
                        'pattern_type': p[1],
                        'pattern_text': p[2],
                        'success_rate': p[3],
                        'avg_execution_time': p[4],
                        'usage_count': p[5]
                    } for p in patterns
                ]
                
                # Export rules
                cursor = await db.execute('SELECT * FROM optimization_rules')
                rules = await cursor.fetchall()
                model['rules'] = [
                    {
                        'rule_id': r[0],
                        'condition': r[1],
                        'action': r[2],
                        'confidence': r[3],
                        'success_count': r[4],
                        'failure_count': r[5]
                    } for r in rules
                ]
        except Exception as e:
            # Export empty model if database fails
            pass
        
        with open(filepath, 'wb') as f:
            pickle.dump(model, f)
    
    async def import_learning_model(self, filepath: str):
        """Import a learning model"""
        with open(filepath, 'rb') as f:
            model = pickle.load(f)
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Import patterns
                for pattern in model.get('patterns', []):
                    await db.execute('''
                        INSERT OR REPLACE INTO query_patterns 
                        (pattern_id, pattern_type, pattern_text, success_rate, 
                         avg_execution_time, usage_count, last_used, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        pattern['pattern_id'],
                        pattern['pattern_type'],
                        pattern['pattern_text'],
                        pattern['success_rate'],
                        pattern['avg_execution_time'],
                        pattern['usage_count'],
                        datetime.now().isoformat(),
                        '{}'
                    ))
                
                # Import rules
                for rule in model.get('rules', []):
                    await db.execute('''
                        INSERT OR REPLACE INTO optimization_rules 
                        (rule_id, condition, action, confidence, success_count, 
                         failure_count, created_date, last_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        rule['rule_id'],
                        rule['condition'],
                        rule['action'],
                        rule['confidence'],
                        rule['success_count'],
                        rule['failure_count'],
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ))
                
                await db.commit()
        except Exception as e:
            # Continue without import if database fails
            pass
        
        # Update feedback weights
        self.feedback_weights = model.get('feedback_weights', self.feedback_weights)
    
    def _extract_pattern(self, query: str) -> str:
        """Extract pattern from query"""
        # Remove specific values to get pattern
        import re
        pattern = query.upper()
        pattern = re.sub(r'\d+', 'N', pattern)
        pattern = re.sub(r"'[^']*'", "'STR'", pattern)
        pattern = re.sub(r'\s+', ' ', pattern)
        return pattern[:200]  # Limit pattern length
    
    def _generate_pattern_id(self, pattern: str) -> str:
        """Generate unique ID for pattern"""
        return hashlib.md5(pattern.encode()).hexdigest()[:16]
    
    def _classify_pattern(self, pattern: str) -> str:
        """Classify query pattern type"""
        if 'SELECT' in pattern and 'GROUP BY' in pattern:
            return 'aggregation'
        elif 'JOIN' in pattern:
            return 'join'
        elif 'UNION' in pattern:
            return 'union'
        elif 'INSERT' in pattern:
            return 'insert'
        elif 'UPDATE' in pattern:
            return 'update'
        elif 'DELETE' in pattern:
            return 'delete'
        else:
            return 'select'
    
    def _extract_condition(self, query: str) -> str:
        """Extract condition for rule matching"""
        conditions = []
        
        if 'WHERE' in query.upper():
            conditions.append('has_where')
        if 'JOIN' in query.upper():
            conditions.append('has_join')
        if 'GROUP BY' in query.upper():
            conditions.append('has_groupby')
        if 'ORDER BY' in query.upper():
            conditions.append('has_orderby')
        if query.upper().count('SELECT') > 1:
            conditions.append('has_subquery')
        
        return ','.join(conditions)
    
    def _generate_rule_id(self, condition: str, action: str) -> str:
        """Generate unique ID for rule"""
        return hashlib.md5(f"{condition}:{action}".encode()).hexdigest()[:16]
    
    def _is_similar_pattern(self, pattern1: str, pattern2: str) -> bool:
        """Check if two patterns are similar"""
        # Simple similarity check - can be enhanced with better algorithms
        common = set(pattern1.split()) & set(pattern2.split())
        total = set(pattern1.split()) | set(pattern2.split())
        if not total:
            return False
        similarity = len(common) / len(total)
        return similarity > 0.7
    
    def _condition_matches(self, condition1: str, condition2: str) -> bool:
        """Check if conditions match"""
        cond1_set = set(condition1.split(','))
        cond2_set = set(condition2.split(','))
        return cond1_set == cond2_set or cond1_set.issubset(cond2_set)
    
    async def _analyze_failure(self, execution: QueryExecution):
        """Analyze query failure to learn from it"""
        if execution.error:
            # Store failure pattern
            pattern = self._extract_pattern(execution.query_text)
            self.failure_patterns[pattern] += 1
            
            # If pattern fails frequently, mark it as problematic
            if self.failure_patterns[pattern] > 3:
                try:
                    async with aiosqlite.connect(self.db_path) as db:
                        await db.execute('''
                            UPDATE query_patterns 
                            SET success_rate = success_rate * 0.9
                            WHERE pattern_text = ?
                        ''', (pattern,))
                        await db.commit()
                except Exception as e:
                    # Continue without persistence
                    pass
    
    async def get_learning_statistics(self) -> Dict:
        """Get overall learning system statistics"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                stats = {}
                
                # Total executions
                cursor = await db.execute('SELECT COUNT(*) FROM query_executions')
                stats['total_executions'] = (await cursor.fetchone())[0]
                
                # Success rate
                cursor = await db.execute('''
                    SELECT 
                        SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
                    FROM query_executions
                ''')
                stats['overall_success_rate'] = (await cursor.fetchone())[0] or 0
                
                # Pattern count
                cursor = await db.execute('SELECT COUNT(*) FROM query_patterns')
                stats['unique_patterns'] = (await cursor.fetchone())[0]
                
                # Rule count
                cursor = await db.execute('SELECT COUNT(*) FROM optimization_rules')
                stats['optimization_rules'] = (await cursor.fetchone())[0]
                
                # Average execution time
                cursor = await db.execute('SELECT AVG(execution_time) FROM query_executions')
                stats['avg_execution_time'] = (await cursor.fetchone())[0] or 0
                
                # Feedback stats
                cursor = await db.execute('SELECT AVG(rating), COUNT(*) FROM user_feedback')
                feedback = await cursor.fetchone()
                stats['avg_user_rating'] = feedback[0] or 0
                stats['total_feedback'] = feedback[1] or 0
                
                return stats
        except Exception as e:
            return {
                'total_executions': 0,
                'overall_success_rate': 0,
                'unique_patterns': 0,
                'optimization_rules': 0,
                'avg_execution_time': 0,
                'avg_user_rating': 0,
                'total_feedback': 0
            }