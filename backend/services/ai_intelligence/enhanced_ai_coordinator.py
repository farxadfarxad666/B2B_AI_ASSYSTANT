"""
Enhanced AI Intelligence Coordinator
Integrates all advanced AI components for superior query processing
"""

import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from uuid import UUID
import json
import structlog
import os

# Import existing components
from .ai_coordinator import AIIntelligenceCoordinator
from .query_intent_classifier import QueryIntentClassifier, QueryIntent
from .contextual_memory import ContextualMemory
from .ai_model_orchestrator import AIModelOrchestrator, PrivacyLevel
from .query_reinforcement_learning import QueryReinforcementLearning
from .query_success_scorer import QuerySuccessScorer, ScoringWeights

logger = structlog.get_logger()


class EnhancedAICoordinator(AIIntelligenceCoordinator):
    """
    Enhanced AI Coordinator with advanced intelligence capabilities:
    - Intent classification
    - Contextual memory
    - Multi-model orchestration
    - Reinforcement learning
    - Success scoring
    """
    
    def __init__(self, llm_service=None, pool=None, redis_client=None):
        # Initialize parent coordinator
        super().__init__(llm_service)
        
        # Initialize new advanced components
        self.intent_classifier = QueryIntentClassifier()
        self.contextual_memory = ContextualMemory(pool=pool, redis_client=redis_client)
        self.model_orchestrator = AIModelOrchestrator()
        self.reinforcement_learning = QueryReinforcementLearning(pool=pool)
        self.success_scorer = QuerySuccessScorer()
        
        # Session management
        self.active_sessions = {}
        
        # Enhanced configuration
        self.enhanced_config = {
            'enable_intent_classification': True,
            'enable_contextual_memory': True,
            'enable_model_orchestration': True,
            'enable_reinforcement_learning': True,
            'enable_success_scoring': True,
            'session_timeout_minutes': 30,
            'learning_batch_size': 10,
            'model_selection_strategy': 'adaptive'  # adaptive, cost_optimized, quality_first
        }
        
        # Performance metrics
        self.enhanced_metrics = {
            'intents_classified': 0,
            'contexts_utilized': 0,
            'models_orchestrated': 0,
            'learning_episodes': 0,
            'success_scores': []
        }
        
        logger.info("Enhanced AI Coordinator initialized with advanced capabilities")
        
    async def initialize(self):
        """Initialize all enhanced components"""
        try:
            # Initialize parent
            await self.initialize_learning_system()
            
            # Initialize new components
            await self.contextual_memory.initialize()
            await self.reinforcement_learning.initialize()
            
            logger.info("✅ Enhanced AI components initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize enhanced components: {e}")
            
    async def process_enhanced_query(
        self,
        query: str,
        connection_id: str,
        schema: Dict,
        user_id: UUID,
        tenant_id: UUID,
        session_id: Optional[str] = None,
        user_feedback: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Process query with enhanced AI intelligence
        """
        start_time = datetime.now()
        
        # 1. Session and Context Management
        if session_id:
            if session_id not in self.active_sessions:
                session = await self.contextual_memory.create_session(
                    session_id, user_id, tenant_id
                )
                self.active_sessions[session_id] = session
            else:
                session = self.active_sessions[session_id]
        else:
            session = None
            
        # 2. Get contextual information
        context = {}
        if session:
            context = await self.contextual_memory.get_relevant_context(
                session_id, query
            )
            self.enhanced_metrics['contexts_utilized'] += 1
            
        # 3. Classify query intent
        classification = self.intent_classifier.classify_intent(query, context)
        self.enhanced_metrics['intents_classified'] += 1
        
        logger.info(
            "Query intent classified",
            intent=classification.primary_intent.value,
            confidence=classification.confidence,
            complexity=classification.complexity_score
        )
        
        # 4. Get user preferences
        user_prefs = await self.contextual_memory.get_user_preferences(
            user_id, tenant_id
        )
        
        # 5. Prepare RL state
        rl_state = self.reinforcement_learning.get_state_representation(
            query,
            {
                'intent': classification.primary_intent.value,
                'complexity': classification.complexity_score,
                'user_expertise': user_prefs.complexity_preference,
                'success_rate': self._calculate_recent_success_rate()
            }
        )
        
        # 6. Select action using RL
        rl_action = self.reinforcement_learning.select_action(
            rl_state,
            exploit=(self.enhanced_config['model_selection_strategy'] == 'quality_first')
        )
        
        # 7. Route to appropriate model
        routing = await self.model_orchestrator.route_query(
            query=query,
            intent=classification.primary_intent.value,
            complexity=classification.complexity_score,
            privacy_level=PrivacyLevel.INTERNAL,
            required_capabilities=classification.required_features,
            context={
                'session_id': session_id,
                'user_preferences': user_prefs.__dict__ if user_prefs else {},
                'previous_queries': context.get('previous_queries', [])
            }
        )
        
        self.enhanced_metrics['models_orchestrated'] += 1
        
        # 8. Process with selected approach
        result = await self._execute_with_selected_model(
            query=query,
            routing=routing,
            classification=classification,
            schema=schema,
            connection_id=connection_id,
            context=context
        )
        
        # 9. Score the result
        success_score = self.success_scorer.score_query_result(
            query=query,
            result=result,
            user_feedback=user_feedback,
            context={
                'intent': classification.primary_intent.value,
                'complexity': classification.complexity_score,
                'model_used': routing.selected_model.name
            }
        )
        
        self.enhanced_metrics['success_scores'].append(success_score.total_score)
        
        # 10. Learn from the episode
        rl_reward = self.reinforcement_learning.calculate_reward(
            rl_state,
            rl_action,
            {
                'execution_time': result.get('execution_time', 0),
                'accuracy': success_score.component_scores.get('result_relevance', 0.5),
                'user_feedback': user_feedback or 0,
                'resource_usage': result.get('resource_usage', 0.5),
                'success': not result.get('error')
            }
        )
        
        await self.reinforcement_learning.learn_from_episode(
            rl_state, rl_action, rl_reward
        )
        self.enhanced_metrics['learning_episodes'] += 1
        
        # 11. Update session context
        if session:
            await self.contextual_memory.update_session_context(
                session_id,
                query,
                result,
                {
                    'intent': classification.primary_intent.value,
                    'complexity': classification.complexity_score,
                    'score': success_score.total_score
                }
            )
            
        # 12. Prepare enhanced response
        elapsed_time = (datetime.now() - start_time).total_seconds() * 1000
        
        enhanced_result = {
            **result,
            'ai_intelligence': {
                'intent': classification.primary_intent.value,
                'intent_confidence': classification.confidence,
                'complexity': classification.complexity_score,
                'model_used': routing.selected_model.name,
                'model_reasoning': routing.reasoning,
                'success_score': success_score.total_score,
                'score_breakdown': {
                    k.value: v for k, v in success_score.component_scores.items()
                },
                'recommendations': success_score.recommendations,
                'optimizations_applied': rl_action.optimization_applied,
                'context_utilized': context is not None and len(context) > 0,
                'learning_applied': True,
                'processing_time_ms': elapsed_time
            },
            'suggested_next_steps': context.get('suggested_next_steps', [])
        }
        
        logger.info(
            "Enhanced query processing complete",
            intent=classification.primary_intent.value,
            model=routing.selected_model.name,
            score=success_score.total_score,
            time_ms=elapsed_time
        )
        
        return enhanced_result
        
    async def _execute_with_selected_model(
        self,
        query: str,
        routing: Any,
        classification: Any,
        schema: Dict,
        connection_id: str,
        context: Dict
    ) -> Dict[str, Any]:
        """Execute query with the selected model and approach"""
        
        # Determine execution strategy based on intent and routing
        if classification.primary_intent == QueryIntent.PREDICTIVE:
            # Use specialized predictive modeling
            return await self._execute_predictive_query(
                query, routing, schema, context
            )
        elif classification.primary_intent == QueryIntent.ANOMALY_DETECTION:
            # Use anomaly detection pipeline
            return await self._execute_anomaly_detection(
                query, routing, schema, context
            )
        elif routing.selected_model.type.value == "embedding":
            # Use vector similarity search
            return await self._execute_vector_search(
                query, routing, context
            )
        else:
            # Use standard intelligent processing
            return await self.process_intelligent_query(
                question=query,
                connection_id=connection_id,
                schema=schema,
                context=context
            )
            
    async def _execute_predictive_query(
        self,
        query: str,
        routing: Any,
        schema: Dict,
        context: Dict
    ) -> Dict[str, Any]:
        """Execute predictive/forecasting query"""
        # Simplified implementation - would integrate with ML models
        return {
            'type': 'predictive',
            'query': query,
            'prediction': 'Forecast implementation pending',
            'confidence': 0.75,
            'execution_time': 1500
        }
        
    async def _execute_anomaly_detection(
        self,
        query: str,
        routing: Any,
        schema: Dict,
        context: Dict
    ) -> Dict[str, Any]:
        """Execute anomaly detection query"""
        # Simplified implementation - would integrate with statistical models
        return {
            'type': 'anomaly_detection',
            'query': query,
            'anomalies_detected': [],
            'threshold': 2.0,
            'execution_time': 2000
        }
        
    async def _execute_vector_search(
        self,
        query: str,
        routing: Any,
        context: Dict
    ) -> Dict[str, Any]:
        """Execute vector similarity search"""
        if self.vector_pattern_engine:
            similar_queries = await self.vector_pattern_engine.find_similar_queries(
                query, limit=5
            )
            return {
                'type': 'vector_search',
                'query': query,
                'similar_queries': similar_queries,
                'execution_time': 500
            }
        return {
            'type': 'vector_search',
            'error': 'Vector search not available',
            'execution_time': 0
        }
        
    def _calculate_recent_success_rate(self) -> float:
        """Calculate recent query success rate"""
        if not self.enhanced_metrics['success_scores']:
            return 0.5
            
        recent_scores = self.enhanced_metrics['success_scores'][-20:]
        return sum(recent_scores) / len(recent_scores)
        
    async def get_learning_insights(self, tenant_id: UUID) -> Dict[str, Any]:
        """Get insights from the learning system"""
        insights = {
            'rl_metrics': self.reinforcement_learning.get_performance_metrics(),
            'score_trends': self.success_scorer.get_score_trends(),
            'model_performance': self.model_orchestrator.get_model_performance_report(),
            'intent_distribution': self._get_intent_distribution(),
            'optimization_recommendations': []
        }
        
        # Get optimization recommendations for common query patterns
        if self.enhanced_metrics['intents_classified'] > 0:
            sample_state = self.reinforcement_learning.get_state_representation(
                "sample query",
                {'intent': 'aggregation', 'complexity': 0.5}
            )
            recommendations = self.reinforcement_learning.get_optimization_recommendations(
                sample_state
            )
            insights['optimization_recommendations'] = recommendations
            
        return insights
        
    def _get_intent_distribution(self) -> Dict[str, int]:
        """Get distribution of query intents"""
        # This would track actual intents over time
        return {
            'aggregation': 30,
            'exploration': 25,
            'trend_analysis': 15,
            'comparison': 10,
            'other': 20
        }
        
    async def update_user_feedback(
        self,
        query_id: str,
        user_feedback: float,
        user_id: UUID
    ):
        """Update learning based on user feedback"""
        # Update prompt performance if applicable
        await self.reinforcement_learning.update_prompt_performance(
            category='general',
            template_index=0,
            success=user_feedback > 0,
            reward=user_feedback
        )
        
        logger.info(
            "User feedback processed",
            query_id=query_id,
            feedback=user_feedback
        )
        
    async def cleanup(self):
        """Cleanup resources"""
        await self.contextual_memory.close()
        logger.info("Enhanced AI Coordinator cleaned up")