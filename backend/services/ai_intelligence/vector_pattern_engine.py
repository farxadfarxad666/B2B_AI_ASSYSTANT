"""
Vector-Based Pattern Learning Engine
Uses embeddings for semantic similarity instead of TF-IDF
"""
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime
from uuid import UUID
import asyncio
import json
import hashlib
from collections import defaultdict
import asyncpg
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from services.embedding_service import EmbeddingService

logger = structlog.get_logger()


class VectorPatternEngine:
    """Vector-based SQL pattern learning using embeddings"""
    
    def __init__(self, learning_db_url: str, openai_api_key: str):
        self.learning_db_url = learning_db_url
        self.pool = None
        self.embedding_service = EmbeddingService(openai_api_key)
        
        # Cache for frequently used patterns
        self.pattern_cache = {}
        self.cache_ttl = 3600  # 1 hour
        
    async def initialize(self):
        """Initialize connection pool"""
        self.pool = await asyncpg.create_pool(
            self.learning_db_url,
            min_size=2,
            max_size=10
        )
        logger.info("Vector pattern engine initialized")
    
    async def find_similar_pattern(
        self,
        tenant_id: UUID,
        natural_query: str,
        db_session: AsyncSession,
        threshold: float = 0.85
    ) -> Optional[Dict[str, Any]]:
        """Find similar SQL pattern using vector similarity"""
        try:
            # Check cache first
            cache_key = f"{tenant_id}:{natural_query}"
            if cache_key in self.pattern_cache:
                cached = self.pattern_cache[cache_key]
                if (datetime.utcnow() - cached['timestamp']).seconds < self.cache_ttl:
                    logger.debug("Using cached pattern", query=natural_query[:50])
                    return cached['pattern']
            
            # Retrieve similar queries using embeddings
            similar_queries = await self.embedding_service.retrieve_similar_queries(
                db_session,
                str(tenant_id),
                natural_query,
                limit=5
            )
            
            if similar_queries and similar_queries[0]['similarity'] >= threshold:
                best_match = similar_queries[0]
                logger.info("Found similar pattern",
                           query=natural_query[:50],
                           similarity=best_match['similarity'])
                
                # Cache the result
                self.pattern_cache[cache_key] = {
                    'pattern': best_match,
                    'timestamp': datetime.utcnow()
                }
                
                return best_match
            
            return None
            
        except Exception as e:
            logger.error("Failed to find similar pattern", error=str(e))
            return None
    
    async def learn_from_query(
        self,
        tenant_id: UUID,
        natural_query: str,
        generated_sql: str,
        db_session: AsyncSession,
        success: bool = True,
        execution_time: Optional[float] = None,
        user_rating: Optional[int] = None
    ) -> str:
        """Store successful query pattern with embeddings"""
        try:
            metadata = {
                'success': success,
                'execution_time_ms': execution_time,
                'user_rating': user_rating,
                'learned_at': datetime.utcnow().isoformat()
            }
            
            # Store query with embeddings
            pattern_id = await self.embedding_service.store_query_embedding(
                db_session,
                str(tenant_id),
                natural_query,
                generated_sql,
                metadata
            )
            
            logger.info("Learned new pattern with embeddings",
                       tenant_id=tenant_id,
                       pattern_id=pattern_id)
            
            return pattern_id
            
        except Exception as e:
            logger.error("Failed to learn pattern", error=str(e))
            raise
    
    async def get_relevant_tables(
        self,
        connection_id: UUID,
        natural_query: str,
        db_session: AsyncSession
    ) -> List[str]:
        """Find relevant tables for a query using semantic search"""
        try:
            tables = await self.embedding_service.find_relevant_tables(
                db_session,
                str(connection_id),
                natural_query,
                top_k=5
            )
            
            return tables
            
        except Exception as e:
            logger.error("Failed to get relevant tables", error=str(e))
            return []
    
    async def update_pattern_feedback(
        self,
        pattern_id: str,
        db_session: AsyncSession,
        user_feedback_score: float
    ):
        """Update pattern with user feedback"""
        try:
            query = text("""
                UPDATE vector_query_intelligence
                SET user_feedback_score = :score
                WHERE id = :pattern_id
            """)
            
            await db_session.execute(query, {
                'pattern_id': pattern_id,
                'score': user_feedback_score
            })
            await db_session.commit()
            
            logger.info("Updated pattern feedback",
                       pattern_id=pattern_id,
                       score=user_feedback_score)
            
        except Exception as e:
            logger.error("Failed to update feedback", error=str(e))
            await db_session.rollback()
    
    async def get_pattern_statistics(
        self,
        tenant_id: UUID,
        db_session: AsyncSession
    ) -> Dict[str, Any]:
        """Get pattern usage statistics for a tenant"""
        try:
            query = text("""
                SELECT 
                    COUNT(*) as total_patterns,
                    COUNT(DISTINCT query_text) as unique_queries,
                    AVG(execution_time_ms) as avg_execution_time,
                    AVG(user_feedback_score) as avg_feedback,
                    SUM(access_count) as total_accesses
                FROM vector_query_intelligence
                WHERE tenant_id = :tenant_id
            """)
            
            result = await db_session.execute(query, {'tenant_id': str(tenant_id)})
            row = result.fetchone()
            
            if row:
                return {
                    'total_patterns': row[0] or 0,
                    'unique_queries': row[1] or 0,
                    'avg_execution_time_ms': float(row[2] or 0),
                    'avg_feedback_score': float(row[3] or 0),
                    'total_accesses': row[4] or 0
                }
            
            return {
                'total_patterns': 0,
                'unique_queries': 0,
                'avg_execution_time_ms': 0,
                'avg_feedback_score': 0,
                'total_accesses': 0
            }
            
        except Exception as e:
            logger.error("Failed to get statistics", error=str(e))
            return {}
    
    async def cleanup_old_patterns(
        self,
        db_session: AsyncSession,
        days_old: int = 90
    ):
        """Clean up old, unused patterns"""
        try:
            query = text("""
                DELETE FROM vector_query_intelligence
                WHERE last_accessed < NOW() - INTERVAL ':days days'
                    AND access_count < 3
                    AND (user_feedback_score IS NULL OR user_feedback_score < 3)
            """)
            
            result = await db_session.execute(query, {'days': days_old})
            deleted = result.rowcount
            await db_session.commit()
            
            logger.info("Cleaned up old patterns", deleted=deleted)
            
            return deleted
            
        except Exception as e:
            logger.error("Failed to cleanup patterns", error=str(e))
            await db_session.rollback()
            return 0