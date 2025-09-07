"""
Embedding Service for Vector-Based Query Intelligence
Generates and manages embeddings for semantic search and similarity matching
"""

import numpy as np
from typing import List, Dict, Optional, Tuple, Any
import openai
import json
import hashlib
from datetime import datetime
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = structlog.get_logger()


class EmbeddingService:
    """Service for generating and managing query embeddings"""
    
    def __init__(self, openai_api_key: str):
        """Initialize the embedding service"""
        self.openai_client = openai.AsyncOpenAI(api_key=openai_api_key)
        self.model = "text-embedding-3-small"  # 1536 dimensions, cost-effective
        self.cache = {}  # Simple in-memory cache
        self.executor = ThreadPoolExecutor(max_workers=3)
        
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a text string"""
        try:
            # Check cache first
            cache_key = hashlib.md5(text.encode()).hexdigest()
            if cache_key in self.cache:
                return self.cache[cache_key]
            
            # Generate embedding using OpenAI
            response = await self.openai_client.embeddings.create(
                model=self.model,
                input=text,
                encoding_format="float"
            )
            
            embedding = response.data[0].embedding
            
            # Cache the result
            self.cache[cache_key] = embedding
            
            return embedding
            
        except Exception as e:
            logger.error("Failed to generate embedding", error=str(e), text=text[:100])
            # Return zero vector as fallback
            return [0.0] * 1536
    
    async def generate_batch_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts efficiently"""
        try:
            # OpenAI supports batch embedding
            response = await self.openai_client.embeddings.create(
                model=self.model,
                input=texts,
                encoding_format="float"
            )
            
            return [item.embedding for item in response.data]
            
        except Exception as e:
            logger.error("Failed to generate batch embeddings", error=str(e))
            # Generate individually as fallback
            embeddings = []
            for text in texts:
                embedding = await self.generate_embedding(text)
                embeddings.append(embedding)
            return embeddings
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            # Convert to numpy arrays for efficient computation
            a = np.array(vec1)
            b = np.array(vec2)
            
            # Calculate cosine similarity
            dot_product = np.dot(a, b)
            norm_a = np.linalg.norm(a)
            norm_b = np.linalg.norm(b)
            
            if norm_a == 0 or norm_b == 0:
                return 0.0
                
            similarity = dot_product / (norm_a * norm_b)
            return float(similarity)
            
        except Exception as e:
            logger.error("Failed to calculate similarity", error=str(e))
            return 0.0
    
    async def find_similar_queries(
        self, 
        query_embedding: List[float],
        stored_embeddings: List[Dict[str, Any]],
        threshold: float = 0.85,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Find similar queries based on embedding similarity"""
        try:
            similarities = []
            
            for item in stored_embeddings:
                if 'embedding' in item and item['embedding']:
                    similarity = self.cosine_similarity(
                        query_embedding, 
                        item['embedding']
                    )
                    
                    if similarity >= threshold:
                        similarities.append({
                            'id': item.get('id'),
                            'query': item.get('query'),
                            'sql': item.get('sql'),
                            'similarity': similarity,
                            'metadata': item.get('metadata', {})
                        })
            
            # Sort by similarity descending
            similarities.sort(key=lambda x: x['similarity'], reverse=True)
            
            return similarities[:top_k]
            
        except Exception as e:
            logger.error("Failed to find similar queries", error=str(e))
            return []
    
    async def store_query_embedding(
        self,
        db: AsyncSession,
        tenant_id: str,
        query_text: str,
        generated_sql: str,
        metadata: Optional[Dict] = None
    ) -> str:
        """Store query and its embedding in the database"""
        try:
            # Generate embeddings for both query and SQL
            query_embedding = await self.generate_embedding(query_text)
            sql_embedding = await self.generate_embedding(generated_sql) if generated_sql else None
            
            # Store in vector_query_intelligence table (simulated with JSONB)
            query = text("""
                INSERT INTO vector_query_intelligence (
                    tenant_id,
                    query_text,
                    generated_sql,
                    query_embedding_json,
                    sql_embedding_json,
                    metadata,
                    created_at
                ) VALUES (
                    :tenant_id,
                    :query_text,
                    :generated_sql,
                    CAST(:query_embedding AS jsonb),
                    CAST(:sql_embedding AS jsonb),
                    CAST(:metadata AS jsonb),
                    :created_at
                )
                ON CONFLICT (tenant_id, query_text) 
                DO UPDATE SET
                    access_count = vector_query_intelligence.access_count + 1,
                    last_accessed = :created_at
                RETURNING id
            """)
            
            result = await db.execute(query, {
                'tenant_id': tenant_id,
                'query_text': query_text,
                'generated_sql': generated_sql,
                'query_embedding': json.dumps(query_embedding),
                'sql_embedding': json.dumps(sql_embedding) if sql_embedding else None,
                'metadata': json.dumps(metadata or {}),
                'created_at': datetime.utcnow()
            })
            
            row = result.fetchone()
            # Don't commit here - let the calling service manage transactions
            
            return str(row[0]) if row else None
            
        except Exception as e:
            logger.error("Failed to store query embedding", error=str(e))
            # Don't rollback here - let the calling service manage transactions
            raise
    
    async def retrieve_similar_queries(
        self,
        db: AsyncSession,
        tenant_id: str,
        query_text: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Retrieve similar queries from the database using embeddings"""
        try:
            # Generate embedding for the query
            query_embedding = await self.generate_embedding(query_text)
            
            # Retrieve recent queries with embeddings from the database
            fetch_query = text("""
                SELECT 
                    id,
                    query_text,
                    generated_sql,
                    query_embedding_json,
                    metadata,
                    execution_time_ms,
                    success,
                    user_feedback_score
                FROM vector_query_intelligence
                WHERE tenant_id = :tenant_id
                    AND query_embedding_json IS NOT NULL
                    AND success = true
                ORDER BY last_accessed DESC
                LIMIT 100
            """)
            
            result = await db.execute(fetch_query, {'tenant_id': tenant_id})
            rows = result.fetchall()
            
            # Prepare embeddings for similarity search
            stored_embeddings = []
            for row in rows:
                if row[3]:  # query_embedding_json
                    stored_embeddings.append({
                        'id': str(row[0]),
                        'query': row[1],
                        'sql': row[2],
                        'embedding': json.loads(row[3]),
                        'metadata': json.loads(row[4]) if row[4] else {},
                        'execution_time_ms': row[5],
                        'success': row[6],
                        'feedback_score': row[7]
                    })
            
            # Find similar queries
            similar = await self.find_similar_queries(
                query_embedding,
                stored_embeddings,
                threshold=0.8,
                top_k=limit
            )
            
            return similar
            
        except Exception as e:
            logger.error("Failed to retrieve similar queries", error=str(e))
            return []
    
    async def enhance_schema_with_embeddings(
        self,
        db: AsyncSession,
        connection_id: str,
        schema_info: Dict[str, Any]
    ) -> None:
        """Generate and store embeddings for database schema elements"""
        try:
            for table_name, table_info in schema_info.items():
                # Generate embedding for table description
                table_description = f"Table {table_name}: {', '.join(table_info.get('columns', []))}"
                table_embedding = await self.generate_embedding(table_description)
                
                # Store table embedding
                query = text("""
                    INSERT INTO schema_embeddings_json (
                        connection_id,
                        table_name,
                        description_embedding_json,
                        context,
                        created_at
                    ) VALUES (
                        :connection_id,
                        :table_name,
                        :embedding::jsonb,
                        :context::jsonb,
                        :created_at
                    )
                    ON CONFLICT (connection_id, table_name, column_name) 
                    DO UPDATE SET
                        description_embedding_json = :embedding::jsonb,
                        context = :context::jsonb
                """)
                
                await db.execute(query, {
                    'connection_id': connection_id,
                    'table_name': table_name,
                    'embedding': json.dumps(table_embedding),
                    'context': json.dumps(table_info),
                    'created_at': datetime.utcnow()
                })
                
                # Generate embeddings for each column
                for column in table_info.get('columns', []):
                    column_description = f"Column {column} in table {table_name}"
                    column_embedding = await self.generate_embedding(column_description)
                    
                    await db.execute(query, {
                        'connection_id': connection_id,
                        'table_name': table_name,
                        'column_name': column,
                        'embedding': json.dumps(column_embedding),
                        'context': json.dumps({'type': table_info.get('column_types', {}).get(column)}),
                        'created_at': datetime.utcnow()
                    })
            
            await db.commit()
            logger.info("Schema embeddings generated", connection_id=connection_id)
            
        except Exception as e:
            logger.error("Failed to enhance schema with embeddings", error=str(e))
            await db.rollback()
    
    async def find_relevant_tables(
        self,
        db: AsyncSession,
        connection_id: str,
        query_text: str,
        top_k: int = 5
    ) -> List[str]:
        """Find relevant tables for a query using semantic search"""
        try:
            # Generate embedding for the query
            query_embedding = await self.generate_embedding(query_text)
            
            # Retrieve schema embeddings
            fetch_query = text("""
                SELECT DISTINCT
                    table_name,
                    description_embedding_json
                FROM schema_embeddings_json
                WHERE connection_id = :connection_id
                    AND column_name IS NULL
                    AND description_embedding_json IS NOT NULL
            """)
            
            result = await db.execute(fetch_query, {'connection_id': connection_id})
            rows = result.fetchall()
            
            # Calculate similarities
            table_scores = []
            for row in rows:
                if row[1]:  # description_embedding_json
                    table_embedding = json.loads(row[1])
                    similarity = self.cosine_similarity(query_embedding, table_embedding)
                    table_scores.append((row[0], similarity))
            
            # Sort by similarity and return top tables
            table_scores.sort(key=lambda x: x[1], reverse=True)
            relevant_tables = [table for table, _ in table_scores[:top_k]]
            
            logger.info("Found relevant tables", 
                       query=query_text[:50], 
                       tables=relevant_tables)
            
            return relevant_tables
            
        except Exception as e:
            logger.error("Failed to find relevant tables", error=str(e))
            return []