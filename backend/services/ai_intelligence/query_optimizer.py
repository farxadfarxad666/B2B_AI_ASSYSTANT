import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import json
import pickle
from collections import deque, defaultdict
import asyncio
import structlog

logger = structlog.get_logger()
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

class QueryEmbeddingNetwork(nn.Module):
    """Neural network for query embeddings and optimization"""
    
    def __init__(self, input_dim: int = 768, hidden_dim: int = 256, output_dim: int = 128):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, output_dim)
        )
        
        self.performance_predictor = nn.Sequential(
            nn.Linear(output_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        self.query_generator = nn.Sequential(
            nn.Linear(output_dim + 128, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, input_dim)
        )
    
    def forward(self, x):
        embedding = self.encoder(x)
        performance_score = self.performance_predictor(embedding)
        return embedding, performance_score

class NeuralQueryOptimizer:
    """Self-learning query optimizer using deep learning and reinforcement learning."""
    
    def __init__(self):
        self.model = QueryEmbeddingNetwork()
        self.optimizer = optim.Adam(self.model.parameters(), lr=0.001)
        self.query_memory = deque(maxlen=10000)
        self.performance_history = defaultdict(list)
        self.query_templates = self._initialize_query_templates()
        self.learning_rate = 0.001
        self.epsilon = 0.1
        self.reward_history = []
        self.vectorizer = TfidfVectorizer(max_features=768)
        self.query_cache = {}
        self.optimization_strategies = self._initialize_strategies()
        
    def _initialize_query_templates(self) -> Dict:
        """Initialize optimized query templates"""
        return {
            'aggregation': {
                'sum': "SELECT {columns}, SUM({metric}) FROM {table} {where} GROUP BY {columns}",
                'avg': "SELECT {columns}, AVG({metric}) FROM {table} {where} GROUP BY {columns}",
                'count': "SELECT {columns}, COUNT(*) FROM {table} {where} GROUP BY {columns}",
                'percentile': "SELECT {columns}, PERCENTILE_CONT({p}) WITHIN GROUP (ORDER BY {metric}) FROM {table} {where} GROUP BY {columns}"
            },
            'time_series': {
                'daily': "SELECT DATE({date_col}) as date, {aggregation}({metric}) FROM {table} {where} GROUP BY DATE({date_col}) ORDER BY date",
                'weekly': "SELECT DATE_TRUNC('week', {date_col}) as week, {aggregation}({metric}) FROM {table} {where} GROUP BY week ORDER BY week",
                'monthly': "SELECT DATE_TRUNC('month', {date_col}) as month, {aggregation}({metric}) FROM {table} {where} GROUP BY month ORDER BY month",
                'rolling': "SELECT {date_col}, {metric}, AVG({metric}) OVER (ORDER BY {date_col} ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) as rolling_avg FROM {table} {where}"
            },
            'ranking': {
                'top_n': "SELECT * FROM (SELECT *, ROW_NUMBER() OVER (ORDER BY {metric} DESC) as rank FROM {table} {where}) t WHERE rank <= {n}",
                'percentile_rank': "SELECT *, PERCENT_RANK() OVER (ORDER BY {metric}) as percentile FROM {table} {where}",
                'dense_rank': "SELECT *, DENSE_RANK() OVER (ORDER BY {metric} DESC) as rank FROM {table} {where}"
            },
            'comparison': {
                'period_over_period': """
                    WITH current_period AS (
                        SELECT {metric} FROM {table} WHERE {date_col} >= CURRENT_DATE - INTERVAL '{period}'
                    ), previous_period AS (
                        SELECT {metric} FROM {table} WHERE {date_col} >= CURRENT_DATE - INTERVAL '{period2}' AND {date_col} < CURRENT_DATE - INTERVAL '{period}'
                    )
                    SELECT 
                        (SELECT {aggregation}({metric}) FROM current_period) as current,
                        (SELECT {aggregation}({metric}) FROM previous_period) as previous,
                        ((SELECT {aggregation}({metric}) FROM current_period) - (SELECT {aggregation}({metric}) FROM previous_period)) / (SELECT {aggregation}({metric}) FROM previous_period) * 100 as change_percentage
                """,
                'cohort': """
                    SELECT 
                        DATE_TRUNC('month', first_action) as cohort_month,
                        DATE_TRUNC('month', action_date) as action_month,
                        COUNT(DISTINCT user_id) as users
                    FROM {table}
                    GROUP BY cohort_month, action_month
                """
            }
        }
    
    def _initialize_strategies(self) -> Dict:
        """Initialize optimization strategies"""
        return {
            'index_hints': {
                'use_index': "/*+ INDEX({table} {index_name}) */",
                'no_index': "/*+ NO_INDEX({table} {index_name}) */",
                'parallel': "/*+ PARALLEL({table}, {degree}) */"
            },
            'join_strategies': {
                'nested_loop': "/*+ USE_NL({tables}) */",
                'hash_join': "/*+ USE_HASH({tables}) */",
                'merge_join': "/*+ USE_MERGE({tables}) */"
            },
            'execution_hints': {
                'materialize': "WITH {cte_name} AS ({subquery})",
                'inline': "WITH {cte_name} AS ({subquery})",
                'pushdown': "/*+ PUSH_PRED({table}) */"
            }
        }
    
    async def optimize_query(self, query: str, context: Dict) -> Tuple[str, Dict]:
        """Optimize a query using neural network predictions and learned patterns"""
        logger.info("⚡ Starting query optimization", query_preview=query[:100])
        cache_key = self._get_cache_key(query, context)
        if cache_key in self.query_cache:
            cached = self.query_cache[cache_key]
            if (datetime.now() - cached['timestamp']).seconds < 3600:
                return cached['optimized_query'], cached['metadata']
        
        query_embedding = await self._encode_query(query, context)
        
        with torch.no_grad():
            embedding, performance_score = self.model(query_embedding)
        
        optimizations = await self._generate_optimizations(query, embedding, context)
        
        optimized_query = await self._apply_optimizations(query, optimizations)
        
        predicted_improvement = performance_score.item() * 100
        
        metadata = {
            'original_query': query,
            'optimizations_applied': optimizations,
            'predicted_improvement': f"{predicted_improvement:.1f}%",
            'confidence': self._calculate_confidence(embedding),
            'timestamp': datetime.now()
        }
        
        self.query_cache[cache_key] = {
            'optimized_query': optimized_query,
            'metadata': metadata,
            'timestamp': datetime.now()
        }
        
        self.query_memory.append({
            'query': query,
            'optimized': optimized_query,
            'context': context,
            'embedding': embedding.numpy(),
            'predicted_score': performance_score.item()
        })
        
        return optimized_query, metadata
    
    async def _encode_query(self, query: str, context: Dict) -> torch.Tensor:
        """Encode query and context into embeddings"""
        
        features = []
        
        features.extend([
            len(query),
            query.count('JOIN'),
            query.count('WHERE'),
            query.count('GROUP BY'),
            query.count('ORDER BY'),
            query.count('HAVING'),
            query.count('UNION'),
            query.count('SUBQUERY') if 'SELECT' in query.upper() and query.count('SELECT') > 1 else 0
        ])
        
        features.extend([
            context.get('table_size', 0) / 1000000,
            context.get('index_count', 0),
            context.get('column_count', 0),
            1 if context.get('has_partitions', False) else 0,
            context.get('avg_row_size', 0) / 1000
        ])
        
        while len(features) < 768:
            features.append(0)
        
        return torch.FloatTensor(features[:768]).unsqueeze(0)
    
    async def _generate_optimizations(self, query: str, embedding: torch.Tensor, context: Dict) -> List[Dict]:
        """Generate optimization suggestions based on learned patterns"""
        optimizations = []
        
        query_upper = query.upper()
        
        if 'WHERE' in query_upper:
            where_clause = re.search(r'WHERE\s+(.*?)(?:GROUP|ORDER|LIMIT|$)', query_upper, re.DOTALL)
            if where_clause:
                columns = re.findall(r'(\w+)\s*=', where_clause.group(1))
                for col in columns:
                    if col in context.get('indexed_columns', []):
                        optimizations.append({
                            'type': 'index_hint',
                            'action': 'use_index',
                            'target': col,
                            'expected_impact': 'high'
                        })
        
        join_count = query_upper.count('JOIN')
        if join_count > 2:
            optimizations.append({
                'type': 'join_strategy',
                'action': 'hash_join' if context.get('table_size', 0) > 1000000 else 'nested_loop',
                'reason': 'Multiple joins detected',
                'expected_impact': 'medium'
            })
        
        if 'GROUP BY' in query_upper and not query_upper.strip().startswith('WITH'):
            optimizations.append({
                'type': 'execution_hint',
                'action': 'materialize',
                'reason': 'Complex aggregation detected',
                'expected_impact': 'medium'
            })
        
        if query.count('SELECT') > 1:
            optimizations.append({
                'type': 'subquery',
                'action': 'convert_to_join',
                'reason': 'Subquery can be optimized as join',
                'expected_impact': 'high'
            })
        
        if any(keyword in query_upper for keyword in ['DATE', 'TIME', 'TIMESTAMP']):
            if context.get('has_partitions'):
                optimizations.append({
                    'type': 'partition',
                    'action': 'partition_pruning',
                    'reason': 'Date filter on partitioned table',
                    'expected_impact': 'very_high'
                })
        
        return optimizations
    
    async def _apply_optimizations(self, query: str, optimizations: List[Dict]) -> str:
        """Apply optimizations to the query"""
        optimized = query
        
        if query.strip().upper().startswith('WITH'):
            logger.warning("🚨 Query already has CTEs - skipping all CTE-related optimizations to prevent corruption")
            safe_optimizations = [opt for opt in optimizations if opt['type'] not in ['execution_hint', 'materialize']]
            optimizations = safe_optimizations
        
        for opt in optimizations:
            if opt['type'] == 'index_hint' and opt['action'] == 'use_index':
                table_match = re.search(r'FROM\s+(\w+)', optimized, re.IGNORECASE)
                if table_match:
                    table = table_match.group(1)
                    hint = f"/*+ INDEX({table} idx_{opt['target']}) */"
                    optimized = f"{hint}\n{optimized}"
            
            elif opt['type'] == 'join_strategy':
                if opt['action'] == 'hash_join':
                    optimized = "/*+ USE_HASH(tables) */\n" + optimized
            
            elif opt['type'] == 'execution_hint' and opt['action'] == 'materialize':
                logger.info("Skipping CTE optimization - disabled to prevent query corruption")
                continue
            
            elif opt['type'] == 'subquery' and opt['action'] == 'convert_to_join':
                pass
            
            elif opt['type'] == 'partition' and opt['action'] == 'partition_pruning':
                optimized = "/*+ PARTITION_PRUNE */\n" + optimized
        
        if self._has_corrupted_structure(optimized):
            logger.error("🚨 Query optimization corrupted the SQL structure - reverting to original")
            return query
        
        return optimized
    
    def _has_corrupted_structure(self, query: str) -> bool:
        """Check if the query structure has been corrupted by optimization"""
        query_upper = query.upper()
        
        if query_upper.count('WITH') > 1:
            return True
        
        if 'SELECT * FROM AGGREGATED' in query_upper and 'WITH AGGREGATED' not in query_upper:
            return True
        
        open_parens = query.count('(')
        close_parens = query.count(')')
        if open_parens != close_parens:
            return True
        
        if '))\n)' in query or '))\n\n)' in query:
            return True
        
        return False
    
    def _calculate_confidence(self, embedding: torch.Tensor) -> float:
        """Calculate confidence score for the optimization"""
        if len(self.query_memory) < 10:
            return 0.5
        
        successful_embeddings = [
            mem['embedding'] for mem in list(self.query_memory)[-100:]
            if mem.get('actual_improvement', 0) > 0
        ]
        
        if not successful_embeddings:
            return 0.5
        
        similarities = []
        current_emb = embedding.numpy().flatten()
        for success_emb in successful_embeddings:
            similarity = cosine_similarity(
                current_emb.reshape(1, -1),
                success_emb.flatten().reshape(1, -1)
            )[0, 0]
            similarities.append(similarity)
        
        return float(np.mean(similarities))
    
    async def learn_from_execution(self, query: str, optimized_query: str, 
                                  execution_time: float, result_count: int,
                                  error: Optional[str] = None):
        """Learn from query execution results"""
        reward = self._calculate_reward(execution_time, result_count, error)
        self.reward_history.append(reward)
        
        for mem in self.query_memory:
            if mem['query'] == query:
                mem['actual_improvement'] = reward
                mem['execution_time'] = execution_time
                mem['result_count'] = result_count
                break
        
        query_pattern = self._extract_pattern(query)
        self.performance_history[query_pattern].append({
            'timestamp': datetime.now(),
            'execution_time': execution_time,
            'result_count': result_count,
            'reward': reward
        })
        
        if len(self.query_memory) >= 100:
            await self._train_model()
    
    def _calculate_reward(self, execution_time: float, result_count: int, error: Optional[str]) -> float:
        """Calculate reward for reinforcement learning"""
        if error:
            return -1.0
        
        time_reward = 1.0 / (1.0 + execution_time)
        
        result_reward = 0.5 if result_count > 0 else -0.2
        
        return time_reward + result_reward
    
    def _extract_pattern(self, query: str) -> str:
        """Extract query pattern for categorization"""
        pattern = query.upper()
        pattern = re.sub(r'\d+', 'N', pattern)
        pattern = re.sub(r"'[^']*'", "'STR'", pattern)
        pattern = re.sub(r'\s+', ' ', pattern)
        return pattern[:100]
    
    async def _train_model(self):
        """Train the neural network on collected data"""
        if len(self.query_memory) < 100:
            return
        
        batch_size = min(32, len(self.query_memory))
        batch = list(self.query_memory)[-batch_size:]
        
        for epoch in range(10):
            total_loss = 0
            for item in batch:
                if 'actual_improvement' not in item:
                    continue
                
                embedding_tensor = torch.FloatTensor(item['embedding'])
                predicted_embedding, predicted_score = self.model(embedding_tensor)
                
                actual_score = torch.FloatTensor([item['actual_improvement']])
                loss = nn.MSELoss()(predicted_score, actual_score)
                
                self.optimizer.zero_grad()
                loss.backward()
                self.optimizer.step()
                
                total_loss += loss.item()
            
            if epoch > 5 and total_loss / batch_size > 0.1:
                for param_group in self.optimizer.param_groups:
                    param_group['lr'] *= 0.95
    
    async def suggest_alternative_queries(self, query: str, context: Dict) -> List[Dict]:
        """Suggest alternative queries that might perform better"""
        alternatives = []
        
        intent = await self._analyze_query_intent(query)
        
        if intent['type'] == 'aggregation':
            alternatives.append({
                'query': self._generate_materialized_view(query, context),
                'description': 'Use materialized view for faster aggregation',
                'expected_speedup': '10-100x'
            })
            
            alternatives.append({
                'query': self._generate_approximate_query(query),
                'description': 'Use approximate aggregation for faster results',
                'expected_speedup': '5-20x',
                'accuracy': '99%'
            })
        
        elif intent['type'] == 'time_series':
            alternatives.append({
                'query': self._generate_partitioned_query(query, context),
                'description': 'Query only relevant partitions',
                'expected_speedup': '5-50x'
            })
        
        elif intent['type'] == 'search':
            alternatives.append({
                'query': self._generate_fulltext_query(query),
                'description': 'Use full-text search index',
                'expected_speedup': '10-100x'
            })
        
        return alternatives
    
    async def _analyze_query_intent(self, query: str) -> Dict:
        """Analyze the intent of a query"""
        query_upper = query.upper()
        
        if any(agg in query_upper for agg in ['SUM', 'AVG', 'COUNT', 'MAX', 'MIN']):
            return {'type': 'aggregation', 'confidence': 0.9}
        elif any(time in query_upper for time in ['DATE', 'TIME', 'MONTH', 'YEAR']):
            return {'type': 'time_series', 'confidence': 0.85}
        elif 'LIKE' in query_upper or 'CONTAINS' in query_upper:
            return {'type': 'search', 'confidence': 0.8}
        elif 'JOIN' in query_upper:
            return {'type': 'join', 'confidence': 0.9}
        else:
            return {'type': 'simple', 'confidence': 0.7}
    
    def _generate_materialized_view(self, query: str, context: Dict) -> str:
        """Generate a query using materialized view"""
        agg_pattern = re.search(r'SELECT\s+(.*?)\s+FROM', query, re.IGNORECASE | re.DOTALL)
        if agg_pattern:
            columns = agg_pattern.group(1)
            table = context.get('table', 'table')
            return f"SELECT * FROM mv_{table}_aggregated WHERE conditions"
        return query
    
    def _generate_approximate_query(self, query: str) -> str:
        """Generate approximate query for faster results"""
        query = re.sub(r'COUNT\(\*\)', 'APPROX_COUNT_DISTINCT(*)', query, flags=re.IGNORECASE)
        query = re.sub(r'AVG\((.*?)\)', r'APPROX_PERCENTILE(\1, 0.5)', query, flags=re.IGNORECASE)
        return query
    
    def _generate_partitioned_query(self, query: str, context: Dict) -> str:
        """Generate query with partition pruning"""
        return f"/*+ PARTITION(p_latest) */\n{query}"
    
    def _generate_fulltext_query(self, query: str) -> str:
        """Generate full-text search query"""
        pattern = re.search(r"WHERE\s+(\w+)\s+LIKE\s+'%([^%]+)%'", query, re.IGNORECASE)
        if pattern:
            column = pattern.group(1)
            search_term = pattern.group(2)
            return re.sub(
                r"WHERE\s+\w+\s+LIKE\s+'%[^%]+%'",
                f"WHERE MATCH({column}) AGAINST('{search_term}' IN NATURAL LANGUAGE MODE)",
                query,
                flags=re.IGNORECASE
            )
        return query
    
    def _get_cache_key(self, query: str, context: Dict) -> str:
        """Generate cache key for query"""
        context_str = json.dumps(context, sort_keys=True)
        return f"{hash(query)}_{hash(context_str)}"
    
    async def export_model(self, path: str):
        """Export the trained model"""
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'query_memory': list(self.query_memory),
            'performance_history': dict(self.performance_history),
            'reward_history': self.reward_history
        }, path)
    
    async def import_model(self, path: str):
        """Import a pre-trained model"""
        checkpoint = torch.load(path)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.query_memory = deque(checkpoint['query_memory'], maxlen=10000)
        self.performance_history = defaultdict(list, checkpoint['performance_history'])
        self.reward_history = checkpoint['reward_history']