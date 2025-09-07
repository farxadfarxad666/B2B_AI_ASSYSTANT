"""
Query Reinforcement Learning System
Implements continuous learning from query successes and failures
"""

import asyncio
import json
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import structlog
from asyncpg import Pool
from uuid import UUID

logger = structlog.get_logger()


@dataclass
class QueryState:
    """Represents the state of a query for RL"""
    query_text: str
    intent: str
    complexity: float
    entities: List[str]
    metrics: List[str]
    context_features: Dict[str, float]
    timestamp: datetime


@dataclass
class QueryAction:
    """Represents an action taken on a query"""
    action_type: str  # optimize, refine, decompose, cache, direct
    model_selected: str
    optimization_applied: List[str]
    parameters: Dict[str, Any]


@dataclass 
class QueryReward:
    """Represents the reward for a query action"""
    execution_time: float
    result_accuracy: float
    user_satisfaction: float
    resource_usage: float
    total_reward: float


@dataclass
class LearningEpisode:
    """Represents a complete learning episode"""
    episode_id: str
    state: QueryState
    action: QueryAction
    reward: QueryReward
    next_state: Optional[QueryState]
    metadata: Dict[str, Any]


class QueryReinforcementLearning:
    """
    Reinforcement Learning system for query optimization
    Learns from successes and failures to improve query handling
    """
    
    def __init__(self, pool: Optional[Pool] = None):
        self.pool = pool
        
        # Q-table for state-action values
        self.q_table = defaultdict(lambda: defaultdict(float))
        
        # Experience replay buffer
        self.experience_buffer = []
        self.buffer_size = 10000
        
        # Learning parameters
        self.learning_rate = 0.1
        self.discount_factor = 0.95
        self.exploration_rate = 0.1
        self.min_exploration_rate = 0.01
        self.exploration_decay = 0.995
        
        # Policy network (simplified)
        self.policy_weights = self._initialize_policy_weights()
        
        # Performance tracking
        self.episode_rewards = []
        self.success_rate_history = []
        self.optimization_history = defaultdict(list)
        
        # Automatic prompt engineering
        self.prompt_templates = self._initialize_prompt_templates()
        self.prompt_performance = defaultdict(lambda: {'success': 0, 'total': 0})
        
        # Configuration
        self.config = {
            'enable_learning': True,
            'batch_size': 32,
            'update_frequency': 10,
            'reward_threshold': 0.7,
            'penalty_factor': 0.5,
            'success_bonus': 1.0
        }
        
    def _initialize_policy_weights(self) -> Dict[str, np.ndarray]:
        """Initialize policy network weights"""
        return {
            'intent_weights': np.random.randn(10, 5) * 0.1,
            'complexity_weights': np.random.randn(5, 5) * 0.1,
            'context_weights': np.random.randn(8, 5) * 0.1,
            'action_weights': np.random.randn(5, 6) * 0.1
        }
        
    def _initialize_prompt_templates(self) -> Dict[str, List[str]]:
        """Initialize prompt templates for automatic engineering"""
        return {
            'sql_generation': [
                "Generate SQL for: {query}",
                "Convert to SQL: {query}\nSchema: {schema}",
                "SQL query needed: {query}\nOptimize for: {metrics}",
                "Create efficient SQL: {query}\nConstraints: {constraints}"
            ],
            'data_analysis': [
                "Analyze: {query}",
                "Provide insights for: {query}\nFocus on: {metrics}",
                "Deep analysis required: {query}\nContext: {context}",
                "Business analysis: {query}\nKey metrics: {metrics}"
            ],
            'optimization': [
                "Optimize query: {query}",
                "Improve performance: {query}\nCurrent time: {time}ms",
                "Refactor for efficiency: {query}\nBottleneck: {bottleneck}",
                "Enhance query: {query}\nTarget improvement: {target}%"
            ]
        }
        
    async def initialize(self):
        """Initialize the RL system"""
        if self.pool:
            await self._create_rl_tables()
            await self._load_q_table()
            await self._load_experience_buffer()
            
        logger.info("Query Reinforcement Learning system initialized")
        
    async def _create_rl_tables(self):
        """Create database tables for RL persistence"""
        async with self.pool.acquire() as conn:
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS rl_q_table (
                    state_hash TEXT PRIMARY KEY,
                    action_values JSONB NOT NULL,
                    visit_count INTEGER DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS rl_episodes (
                    episode_id TEXT PRIMARY KEY,
                    state JSONB NOT NULL,
                    action JSONB NOT NULL,
                    reward JSONB NOT NULL,
                    next_state JSONB,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS rl_prompt_performance (
                    template_id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    success_count INTEGER DEFAULT 0,
                    total_count INTEGER DEFAULT 0,
                    avg_reward FLOAT DEFAULT 0,
                    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
    async def _load_q_table(self):
        """Load Q-table from database"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            rows = await conn.fetch('''
                SELECT state_hash, action_values 
                FROM rl_q_table
                WHERE last_updated > CURRENT_TIMESTAMP - INTERVAL '30 days'
            ''')
            
            for row in rows:
                self.q_table[row['state_hash']] = row['action_values']
                
    async def _load_experience_buffer(self):
        """Load recent experience from database"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            rows = await conn.fetch('''
                SELECT * FROM rl_episodes
                WHERE created_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
                ORDER BY created_at DESC
                LIMIT 1000
            ''')
            
            for row in rows:
                episode = LearningEpisode(
                    episode_id=row['episode_id'],
                    state=QueryState(**row['state']),
                    action=QueryAction(**row['action']),
                    reward=QueryReward(**row['reward']),
                    next_state=QueryState(**row['next_state']) if row['next_state'] else None,
                    metadata=row['metadata']
                )
                self.experience_buffer.append(episode)
                
    def get_state_representation(self, query: str, context: Dict) -> QueryState:
        """Convert query and context to state representation"""
        # Extract features
        intent = context.get('intent', 'unknown')
        complexity = context.get('complexity', 0.5)
        
        # Extract entities and metrics
        entities = context.get('entities', [])
        metrics = context.get('metrics', [])
        
        # Build context features
        context_features = {
            'query_length': len(query) / 500,  # Normalize
            'has_joins': float('JOIN' in query.upper()),
            'has_aggregation': float(any(agg in query.upper() for agg in ['SUM', 'COUNT', 'AVG'])),
            'has_time_filter': float(any(time in query.lower() for time in ['date', 'time', 'year', 'month'])),
            'previous_success_rate': context.get('success_rate', 0.5),
            'user_expertise': context.get('user_expertise', 0.5),
            'data_volume': context.get('data_volume', 0.5),
            'response_time_requirement': context.get('response_time_requirement', 1.0)
        }
        
        return QueryState(
            query_text=query,
            intent=intent,
            complexity=complexity,
            entities=entities,
            metrics=metrics,
            context_features=context_features,
            timestamp=datetime.now()
        )
        
    def select_action(self, state: QueryState, exploit: bool = False) -> QueryAction:
        """Select action using epsilon-greedy policy"""
        state_hash = self._hash_state(state)
        
        # Exploration vs exploitation
        if not exploit and np.random.random() < self.exploration_rate:
            # Explore: random action
            action = self._get_random_action(state)
        else:
            # Exploit: best known action
            action = self._get_best_action(state, state_hash)
            
        return action
        
    def _hash_state(self, state: QueryState) -> str:
        """Create hash representation of state"""
        state_dict = {
            'intent': state.intent,
            'complexity_bucket': round(state.complexity, 1),
            'has_entities': len(state.entities) > 0,
            'has_metrics': len(state.metrics) > 0,
            'context_features': {
                k: round(v, 2) for k, v in state.context_features.items()
            }
        }
        return json.dumps(state_dict, sort_keys=True)
        
    def _get_random_action(self, state: QueryState) -> QueryAction:
        """Get random action for exploration"""
        action_types = ['optimize', 'refine', 'decompose', 'cache', 'direct']
        models = ['gpt-3.5-turbo', 'gpt-4o', 'claude-3-sonnet']
        optimizations = ['index_hints', 'query_rewrite', 'parallel_execution', 'caching']
        
        return QueryAction(
            action_type=np.random.choice(action_types),
            model_selected=np.random.choice(models),
            optimization_applied=np.random.choice(optimizations, size=2, replace=False).tolist(),
            parameters={'temperature': np.random.uniform(0, 0.5)}
        )
        
    def _get_best_action(self, state: QueryState, state_hash: str) -> QueryAction:
        """Get best action based on Q-values"""
        q_values = self.q_table[state_hash]
        
        if not q_values:
            return self._get_random_action(state)
            
        # Find action with highest Q-value
        best_action_str = max(q_values.items(), key=lambda x: x[1])[0]
        
        # Parse action string back to QueryAction
        action_dict = json.loads(best_action_str)
        return QueryAction(**action_dict)
        
    def calculate_reward(
        self,
        state: QueryState,
        action: QueryAction,
        result: Dict[str, Any]
    ) -> QueryReward:
        """Calculate reward for an action"""
        # Execution time component (lower is better)
        execution_time = result.get('execution_time', 1000)
        time_reward = max(0, 1 - (execution_time / 5000))  # Normalize to 0-1
        
        # Result accuracy component
        accuracy = result.get('accuracy', 0.5)
        accuracy_reward = accuracy
        
        # User satisfaction component
        user_feedback = result.get('user_feedback', 0)
        satisfaction_reward = (user_feedback + 1) / 2  # Convert from -1,1 to 0,1
        
        # Resource usage component (lower is better)
        resource_usage = result.get('resource_usage', 0.5)
        resource_reward = 1 - resource_usage
        
        # Calculate total reward with weights
        total_reward = (
            0.3 * time_reward +
            0.4 * accuracy_reward +
            0.2 * satisfaction_reward +
            0.1 * resource_reward
        )
        
        # Apply bonuses and penalties
        if result.get('success', False):
            total_reward += self.config['success_bonus']
        else:
            total_reward *= self.config['penalty_factor']
            
        return QueryReward(
            execution_time=time_reward,
            result_accuracy=accuracy_reward,
            user_satisfaction=satisfaction_reward,
            resource_usage=resource_reward,
            total_reward=min(max(total_reward, -1), 1)  # Clip to [-1, 1]
        )
        
    async def learn_from_episode(
        self,
        state: QueryState,
        action: QueryAction,
        reward: QueryReward,
        next_state: Optional[QueryState] = None
    ):
        """Update Q-values based on experience"""
        if not self.config['enable_learning']:
            return
            
        # Create episode
        episode = LearningEpisode(
            episode_id=f"{datetime.now().timestamp()}",
            state=state,
            action=action,
            reward=reward,
            next_state=next_state,
            metadata={'timestamp': datetime.now().isoformat()}
        )
        
        # Add to experience buffer
        self.experience_buffer.append(episode)
        if len(self.experience_buffer) > self.buffer_size:
            self.experience_buffer.pop(0)
            
        # Update Q-table
        state_hash = self._hash_state(state)
        action_str = json.dumps({
            'action_type': action.action_type,
            'model_selected': action.model_selected,
            'optimization_applied': action.optimization_applied,
            'parameters': action.parameters
        }, sort_keys=True)
        
        # Q-learning update
        current_q = self.q_table[state_hash].get(action_str, 0)
        
        if next_state:
            next_state_hash = self._hash_state(next_state)
            max_next_q = max(self.q_table[next_state_hash].values()) if self.q_table[next_state_hash] else 0
        else:
            max_next_q = 0
            
        new_q = current_q + self.learning_rate * (
            reward.total_reward + self.discount_factor * max_next_q - current_q
        )
        
        self.q_table[state_hash][action_str] = new_q
        
        # Update exploration rate
        self.exploration_rate = max(
            self.min_exploration_rate,
            self.exploration_rate * self.exploration_decay
        )
        
        # Track episode reward
        self.episode_rewards.append(reward.total_reward)
        
        # Persist if needed
        if len(self.experience_buffer) % self.config['update_frequency'] == 0:
            await self._persist_learning()
            
        logger.info(
            "Learning from episode",
            reward=reward.total_reward,
            exploration_rate=self.exploration_rate,
            q_value=new_q
        )
        
    async def _persist_learning(self):
        """Persist learning to database"""
        if not self.pool:
            return
            
        async with self.pool.acquire() as conn:
            # Persist Q-table updates
            for state_hash, action_values in self.q_table.items():
                await conn.execute('''
                    INSERT INTO rl_q_table (state_hash, action_values, visit_count, last_updated)
                    VALUES ($1, $2, 1, CURRENT_TIMESTAMP)
                    ON CONFLICT (state_hash)
                    DO UPDATE SET 
                        action_values = $2,
                        visit_count = rl_q_table.visit_count + 1,
                        last_updated = CURRENT_TIMESTAMP
                ''', state_hash, json.dumps(action_values))
                
            # Persist recent episodes
            for episode in self.experience_buffer[-10:]:
                await conn.execute('''
                    INSERT INTO rl_episodes (episode_id, state, action, reward, next_state, metadata)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    ON CONFLICT (episode_id) DO NOTHING
                ''', 
                    episode.episode_id,
                    json.dumps(episode.state.__dict__, default=str),
                    json.dumps(episode.action.__dict__),
                    json.dumps(episode.reward.__dict__),
                    json.dumps(episode.next_state.__dict__, default=str) if episode.next_state else None,
                    json.dumps(episode.metadata)
                )
                
    def get_optimal_prompt_template(self, category: str, context: Dict) -> str:
        """Get optimal prompt template based on performance"""
        templates = self.prompt_templates.get(category, [])
        if not templates:
            return ""
            
        # Score each template
        template_scores = []
        for template in templates:
            template_id = f"{category}_{templates.index(template)}"
            perf = self.prompt_performance[template_id]
            
            if perf['total'] > 0:
                success_rate = perf['success'] / perf['total']
            else:
                success_rate = 0.5  # Default score for unused templates
                
            template_scores.append((template, success_rate))
            
        # Use epsilon-greedy for template selection
        if np.random.random() < 0.1:  # 10% exploration
            selected_template = np.random.choice(templates)
        else:
            selected_template = max(template_scores, key=lambda x: x[1])[0]
            
        return selected_template
        
    async def update_prompt_performance(
        self,
        category: str,
        template_index: int,
        success: bool,
        reward: float
    ):
        """Update prompt template performance"""
        template_id = f"{category}_{template_index}"
        
        self.prompt_performance[template_id]['total'] += 1
        if success:
            self.prompt_performance[template_id]['success'] += 1
            
        # Update average reward
        current_avg = self.prompt_performance[template_id].get('avg_reward', 0)
        new_avg = (current_avg * (self.prompt_performance[template_id]['total'] - 1) + reward) / self.prompt_performance[template_id]['total']
        self.prompt_performance[template_id]['avg_reward'] = new_avg
        
        # Persist to database
        if self.pool:
            async with self.pool.acquire() as conn:
                await conn.execute('''
                    INSERT INTO rl_prompt_performance (template_id, category, success_count, total_count, avg_reward, last_used)
                    VALUES ($1, $2, $3, $4, $5, CURRENT_TIMESTAMP)
                    ON CONFLICT (template_id)
                    DO UPDATE SET
                        success_count = $3,
                        total_count = $4,
                        avg_reward = $5,
                        last_used = CURRENT_TIMESTAMP
                ''', template_id, category, 
                    self.prompt_performance[template_id]['success'],
                    self.prompt_performance[template_id]['total'],
                    new_avg)
                    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get RL system performance metrics"""
        if not self.episode_rewards:
            return {}
            
        recent_rewards = self.episode_rewards[-100:]
        
        return {
            'total_episodes': len(self.episode_rewards),
            'avg_reward': np.mean(recent_rewards),
            'max_reward': np.max(recent_rewards),
            'min_reward': np.min(recent_rewards),
            'reward_trend': np.polyfit(range(len(recent_rewards)), recent_rewards, 1)[0] if len(recent_rewards) > 1 else 0,
            'exploration_rate': self.exploration_rate,
            'q_table_size': sum(len(actions) for actions in self.q_table.values()),
            'buffer_size': len(self.experience_buffer),
            'learning_rate': self.learning_rate
        }
        
    def get_optimization_recommendations(self, state: QueryState) -> List[Dict]:
        """Get optimization recommendations based on learned policy"""
        recommendations = []
        state_hash = self._hash_state(state)
        
        if state_hash in self.q_table:
            q_values = self.q_table[state_hash]
            
            # Sort actions by Q-value
            sorted_actions = sorted(q_values.items(), key=lambda x: x[1], reverse=True)[:3]
            
            for action_str, q_value in sorted_actions:
                action_dict = json.loads(action_str)
                recommendations.append({
                    'action': action_dict,
                    'confidence': q_value,
                    'expected_improvement': f"{(q_value * 100):.1f}%"
                })
                
        return recommendations