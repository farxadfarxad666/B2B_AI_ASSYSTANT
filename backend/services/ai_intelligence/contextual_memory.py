"""
Contextual Memory System for Session-based Learning and User Preference Tracking
Maintains context across queries for improved understanding and personalization
"""

import json
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dataclasses import dataclass, field, asdict
from uuid import UUID
import structlog
import numpy as np
from asyncpg import Pool

logger = structlog.get_logger()


@dataclass
class SessionContext:
    """Represents a user session context"""
    session_id: str
    user_id: UUID
    tenant_id: UUID
    start_time: datetime
    last_activity: datetime
    query_history: List[Dict] = field(default_factory=list)
    entities_mentioned: Dict[str, List] = field(default_factory=dict)
    metrics_used: List[str] = field(default_factory=list)
    preferred_visualizations: List[str] = field(default_factory=list)
    domain_context: Dict[str, Any] = field(default_factory=dict)
    conversation_flow: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization"""
        return {
            'session_id': self.session_id,
            'user_id': str(self.user_id),
            'tenant_id': str(self.tenant_id),
            'start_time': self.start_time.isoformat(),
            'last_activity': self.last_activity.isoformat(),
            'query_history': self.query_history,
            'entities_mentioned': self.entities_mentioned,
            'metrics_used': self.metrics_used,
            'preferred_visualizations': self.preferred_visualizations,
            'domain_context': self.domain_context,
            'conversation_flow': self.conversation_flow
        }


@dataclass
class UserPreferences:
    """Tracks user preferences and patterns"""
    user_id: UUID
    tenant_id: UUID
    preferred_query_style: str = "natural"  # natural, sql, structured
    common_entities: Dict[str, int] = field(default_factory=dict)
    common_metrics: Dict[str, int] = field(default_factory=dict)
    time_preferences: Dict[str, Any] = field(default_factory=dict)
    complexity_preference: float = 0.5
    response_format_preference: str = "detailed"  # detailed, summary, visual
    domain_expertise: Dict[str, float] = field(default_factory=dict)
    query_patterns: List[Dict] = field(default_factory=list)
    last_updated: datetime = field(default_factory=datetime.now)


class ContextualMemory:
    """
    Advanced contextual memory system for maintaining session state,
    user preferences, and query context across interactions
    """
    
    def __init__(self, pool: Optional[Pool] = None, redis_client=None):
        self.pool = pool
        self.redis = redis_client
        
        # In-memory session storage
        self.active_sessions: Dict[str, SessionContext] = {}
        
        # User preferences cache
        self.user_preferences: Dict[UUID, UserPreferences] = {}
        
        # Conversation memory (sliding window)
        self.conversation_memory: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=10)
        )
        
        # Entity resolution cache
        self.entity_cache: Dict[str, Dict] = {}
        
        # Query pattern recognition
        self.pattern_memory: Dict[UUID, List[Dict]] = defaultdict(list)
        
        # Business logic understanding
        self.business_rules: Dict[UUID, Dict] = {}
        
        # Memory configuration
        self.config = {
            'session_timeout_minutes': 30,
            'max_history_size': 50,
            'preference_update_threshold': 5,
            'context_window_size': 10,
            'entity_cache_ttl': 3600,
            'pattern_recognition_threshold': 0.7
        }
        
        # Initialize background tasks
        self._cleanup_task = None
        
    async def initialize(self):
        """Initialize the contextual memory system"""
        try:
            if self.pool:
                await self._create_memory_tables()
                await self._load_user_preferences()
                
            # Start background cleanup task
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_sessions())
            
            logger.info("Contextual Memory System initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Contextual Memory: {e}")
            
    async def _create_memory_tables(self):
        """Create necessary database tables for persistent memory"""
        async with self.pool.acquire() as conn:
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id UUID PRIMARY KEY,
                    tenant_id UUID NOT NULL,
                    preferences JSONB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS session_history (
                    session_id TEXT PRIMARY KEY,
                    user_id UUID NOT NULL,
                    tenant_id UUID NOT NULL,
                    context JSONB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ended_at TIMESTAMP
                )
            ''')
            
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS conversation_memory (
                    id SERIAL PRIMARY KEY,
                    user_id UUID NOT NULL,
                    tenant_id UUID NOT NULL,
                    conversation JSONB NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_user_preferences_tenant 
                ON user_preferences(tenant_id, user_id)
            ''')
            
            await conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_session_history_user 
                ON session_history(user_id, tenant_id)
            ''')
            
    async def _load_user_preferences(self):
        """Load user preferences from database"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            rows = await conn.fetch('''
                SELECT user_id, tenant_id, preferences 
                FROM user_preferences
                WHERE updated_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
            ''')
            
            for row in rows:
                prefs = UserPreferences(
                    user_id=row['user_id'],
                    tenant_id=row['tenant_id'],
                    **row['preferences']
                )
                self.user_preferences[row['user_id']] = prefs
                
    async def create_session(
        self, 
        session_id: str,
        user_id: UUID, 
        tenant_id: UUID
    ) -> SessionContext:
        """Create a new session context"""
        session = SessionContext(
            session_id=session_id,
            user_id=user_id,
            tenant_id=tenant_id,
            start_time=datetime.now(),
            last_activity=datetime.now()
        )
        
        self.active_sessions[session_id] = session
        
        # Load user preferences if available
        if user_id not in self.user_preferences:
            await self._load_user_preference(user_id, tenant_id)
            
        logger.info(
            "Session created",
            session_id=session_id,
            user_id=str(user_id)
        )
        
        return session
        
    async def update_session_context(
        self,
        session_id: str,
        query: str,
        result: Optional[Dict] = None,
        metadata: Optional[Dict] = None
    ) -> SessionContext:
        """Update session context with new query information"""
        if session_id not in self.active_sessions:
            logger.warning(f"Session {session_id} not found")
            return None
            
        session = self.active_sessions[session_id]
        session.last_activity = datetime.now()
        
        # Add to query history
        query_entry = {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'success': result is not None,
            'metadata': metadata or {}
        }
        
        if result:
            query_entry['row_count'] = result.get('row_count', 0)
            query_entry['execution_time'] = result.get('execution_time', 0)
            
        session.query_history.append(query_entry)
        
        # Extract and update entities
        entities = self._extract_entities(query)
        for entity_type, entity_list in entities.items():
            if entity_type not in session.entities_mentioned:
                session.entities_mentioned[entity_type] = []
            session.entities_mentioned[entity_type].extend(entity_list)
            
        # Update metrics used
        metrics = self._extract_metrics(query)
        session.metrics_used.extend(metrics)
        
        # Update conversation flow
        intent = metadata.get('intent') if metadata else 'unknown'
        session.conversation_flow.append(intent)
        
        # Update user preferences based on patterns
        await self._update_user_preferences(session, query, metadata)
        
        # Store in conversation memory
        self.conversation_memory[session_id].append({
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'context': self._build_context_summary(session)
        })
        
        return session
        
    async def get_session_context(self, session_id: str) -> Optional[SessionContext]:
        """Get current session context"""
        return self.active_sessions.get(session_id)
        
    async def get_user_preferences(
        self, 
        user_id: UUID, 
        tenant_id: UUID
    ) -> UserPreferences:
        """Get user preferences"""
        if user_id not in self.user_preferences:
            await self._load_user_preference(user_id, tenant_id)
            
        return self.user_preferences.get(
            user_id,
            UserPreferences(user_id=user_id, tenant_id=tenant_id)
        )
        
    async def _load_user_preference(self, user_id: UUID, tenant_id: UUID):
        """Load user preference from database"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow('''
                SELECT preferences 
                FROM user_preferences 
                WHERE user_id = $1 AND tenant_id = $2
            ''', user_id, tenant_id)
            
            if row:
                prefs = UserPreferences(
                    user_id=user_id,
                    tenant_id=tenant_id,
                    **row['preferences']
                )
                self.user_preferences[user_id] = prefs
                
    async def _update_user_preferences(
        self,
        session: SessionContext,
        query: str,
        metadata: Optional[Dict]
    ):
        """Update user preferences based on query patterns"""
        user_id = session.user_id
        
        if user_id not in self.user_preferences:
            self.user_preferences[user_id] = UserPreferences(
                user_id=user_id,
                tenant_id=session.tenant_id
            )
            
        prefs = self.user_preferences[user_id]
        
        # Update common entities
        for entity_type, entities in session.entities_mentioned.items():
            for entity in entities:
                if entity not in prefs.common_entities:
                    prefs.common_entities[entity] = 0
                prefs.common_entities[entity] += 1
                
        # Update common metrics
        for metric in session.metrics_used:
            if metric not in prefs.common_metrics:
                prefs.common_metrics[metric] = 0
            prefs.common_metrics[metric] += 1
            
        # Update query patterns
        if metadata and 'intent' in metadata:
            prefs.query_patterns.append({
                'intent': metadata['intent'],
                'timestamp': datetime.now().isoformat(),
                'complexity': metadata.get('complexity', 0.5)
            })
            
        # Update complexity preference (moving average)
        if metadata and 'complexity' in metadata:
            prefs.complexity_preference = (
                0.7 * prefs.complexity_preference + 
                0.3 * metadata['complexity']
            )
            
        prefs.last_updated = datetime.now()
        
        # Persist if threshold reached
        if len(session.query_history) % self.config['preference_update_threshold'] == 0:
            await self._persist_user_preferences(prefs)
            
    async def _persist_user_preferences(self, preferences: UserPreferences):
        """Persist user preferences to database"""
        if not self.pool:
            return
            
        prefs_dict = {
            'preferred_query_style': preferences.preferred_query_style,
            'common_entities': preferences.common_entities,
            'common_metrics': preferences.common_metrics,
            'time_preferences': preferences.time_preferences,
            'complexity_preference': preferences.complexity_preference,
            'response_format_preference': preferences.response_format_preference,
            'domain_expertise': preferences.domain_expertise,
            'query_patterns': preferences.query_patterns[-20:]  # Keep last 20 patterns
        }
        
        async with self.pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO user_preferences (user_id, tenant_id, preferences, updated_at)
                VALUES ($1, $2, $3, CURRENT_TIMESTAMP)
                ON CONFLICT (user_id) 
                DO UPDATE SET 
                    preferences = $3,
                    updated_at = CURRENT_TIMESTAMP
            ''', preferences.user_id, preferences.tenant_id, json.dumps(prefs_dict))
            
    def _extract_entities(self, query: str) -> Dict[str, List[str]]:
        """Extract entities from query"""
        entities = {
            'tables': [],
            'columns': [],
            'values': [],
            'dates': []
        }
        
        # Simple extraction logic (can be enhanced with NLP)
        query_lower = query.lower()
        
        # Extract table-like entities
        table_keywords = ['customer', 'product', 'order', 'employee', 'sales']
        for keyword in table_keywords:
            if keyword in query_lower:
                entities['tables'].append(keyword)
                
        # Extract date references
        import re
        date_pattern = r'\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}'
        dates = re.findall(date_pattern, query)
        entities['dates'].extend(dates)
        
        return entities
        
    def _extract_metrics(self, query: str) -> List[str]:
        """Extract metrics from query"""
        metrics = []
        query_lower = query.lower()
        
        metric_keywords = [
            'revenue', 'sales', 'profit', 'margin', 'count', 
            'average', 'sum', 'total', 'growth', 'rate'
        ]
        
        for keyword in metric_keywords:
            if keyword in query_lower:
                metrics.append(keyword)
                
        return metrics
        
    def _build_context_summary(self, session: SessionContext) -> Dict:
        """Build a summary of the current context"""
        return {
            'query_count': len(session.query_history),
            'entities': list(session.entities_mentioned.keys()),
            'metrics': list(set(session.metrics_used)),
            'recent_intents': session.conversation_flow[-3:],
            'session_duration': (
                datetime.now() - session.start_time
            ).total_seconds()
        }
        
    async def get_relevant_context(
        self,
        session_id: str,
        query: str,
        window_size: int = 5
    ) -> Dict[str, Any]:
        """Get relevant context for a query"""
        context = {
            'session_exists': False,
            'previous_queries': [],
            'entities_in_context': {},
            'user_preferences': {},
            'suggested_next_steps': []
        }
        
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            context['session_exists'] = True
            
            # Get recent queries
            context['previous_queries'] = session.query_history[-window_size:]
            
            # Get entities in context
            context['entities_in_context'] = session.entities_mentioned
            
            # Get user preferences
            if session.user_id in self.user_preferences:
                prefs = self.user_preferences[session.user_id]
                context['user_preferences'] = {
                    'style': prefs.preferred_query_style,
                    'complexity': prefs.complexity_preference,
                    'format': prefs.response_format_preference,
                    'common_metrics': list(prefs.common_metrics.keys())[:5]
                }
                
            # Generate suggested next steps
            context['suggested_next_steps'] = await self._generate_suggestions(
                session, query
            )
            
        return context
        
    async def _generate_suggestions(
        self,
        session: SessionContext,
        current_query: str
    ) -> List[str]:
        """Generate contextual suggestions for next steps"""
        suggestions = []
        
        # Based on conversation flow
        if session.conversation_flow:
            last_intent = session.conversation_flow[-1]
            
            intent_suggestions = {
                'exploration': ['Try filtering results', 'Add aggregation'],
                'aggregation': ['Break down by category', 'Compare periods'],
                'trend_analysis': ['Identify patterns', 'Forecast future'],
                'comparison': ['Deep dive into differences', 'Find correlations']
            }
            
            if last_intent in intent_suggestions:
                suggestions.extend(intent_suggestions[last_intent])
                
        # Based on entities mentioned
        if session.entities_mentioned:
            recent_entities = list(session.entities_mentioned.keys())[:3]
            suggestions.append(f"Analyze relationships between {' and '.join(recent_entities)}")
            
        return suggestions[:3]
        
    async def _cleanup_expired_sessions(self):
        """Background task to cleanup expired sessions"""
        while True:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                
                current_time = datetime.now()
                expired_sessions = []
                
                for session_id, session in self.active_sessions.items():
                    time_since_activity = current_time - session.last_activity
                    if time_since_activity.total_seconds() > self.config['session_timeout_minutes'] * 60:
                        expired_sessions.append(session_id)
                        
                # Archive and remove expired sessions
                for session_id in expired_sessions:
                    session = self.active_sessions[session_id]
                    await self._archive_session(session)
                    del self.active_sessions[session_id]
                    
                if expired_sessions:
                    logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
                    
            except Exception as e:
                logger.error(f"Session cleanup error: {e}")
                
    async def _archive_session(self, session: SessionContext):
        """Archive session to database"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO session_history (session_id, user_id, tenant_id, context, ended_at)
                VALUES ($1, $2, $3, $4, CURRENT_TIMESTAMP)
                ON CONFLICT (session_id) DO NOTHING
            ''', session.session_id, session.user_id, session.tenant_id, 
                json.dumps(session.to_dict()))
                
    async def get_pattern_recognition(
        self,
        user_id: UUID,
        tenant_id: UUID
    ) -> Dict[str, Any]:
        """Recognize patterns in user behavior"""
        patterns = {
            'query_patterns': [],
            'time_patterns': {},
            'entity_patterns': {},
            'workflow_patterns': []
        }
        
        if user_id in self.user_preferences:
            prefs = self.user_preferences[user_id]
            
            # Analyze query patterns
            if prefs.query_patterns:
                from collections import Counter
                intent_counts = Counter(p['intent'] for p in prefs.query_patterns)
                patterns['query_patterns'] = intent_counts.most_common(5)
                
            # Analyze entity patterns
            patterns['entity_patterns'] = dict(
                sorted(prefs.common_entities.items(), 
                       key=lambda x: x[1], reverse=True)[:10]
            )
            
        return patterns
        
    async def reset_session(self, session_id: str):
        """Reset a session while preserving user preferences"""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            await self._archive_session(session)
            
            # Create new session with same user
            new_session = SessionContext(
                session_id=session_id,
                user_id=session.user_id,
                tenant_id=session.tenant_id,
                start_time=datetime.now(),
                last_activity=datetime.now()
            )
            
            self.active_sessions[session_id] = new_session
            
    async def close(self):
        """Cleanup resources"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            
        # Archive all active sessions
        for session in self.active_sessions.values():
            await self._archive_session(session)
            
        self.active_sessions.clear()
        self.user_preferences.clear()