"""
AI Model Orchestrator for Multi-Model Strategy
Intelligently routes queries to appropriate models based on complexity, privacy, and requirements
"""

import os
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import structlog
import httpx
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

logger = structlog.get_logger()


class ModelType(Enum):
    """Types of AI models available"""
    FAST = "fast"
    ACCURATE = "accurate"
    SPECIALIZED = "specialized"
    LOCAL = "local"
    EMBEDDING = "embedding"
    VISION = "vision"
    CODE = "code"


class PrivacyLevel(Enum):
    """Data privacy levels"""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass
class ModelConfig:
    """Configuration for an AI model"""
    name: str
    type: ModelType
    provider: str
    model_id: str
    max_tokens: int
    temperature: float
    cost_per_1k_tokens: float
    latency_ms: float
    capabilities: List[str]
    privacy_level: PrivacyLevel
    rate_limit: int  # requests per minute


@dataclass
class QueryRouting:
    """Result of query routing decision"""
    selected_model: ModelConfig
    reasoning: str
    fallback_models: List[ModelConfig]
    estimated_cost: float
    estimated_latency: float
    confidence: float


class AIModelOrchestrator:
    """
    Orchestrates multiple AI models for optimal query processing
    Routes queries based on complexity, privacy requirements, and capabilities
    """
    
    def __init__(self):
        self.models = self._initialize_models()
        self.providers = self._initialize_providers()
        
        # Performance tracking
        self.model_metrics = {
            model_name: {
                'total_requests': 0,
                'successful_requests': 0,
                'total_latency': 0,
                'total_cost': 0,
                'error_count': 0,
                'avg_quality_score': 0
            }
            for model_name in self.models
        }
        
        # Rate limiting tracking
        self.rate_limits = {
            model_name: {
                'requests_this_minute': 0,
                'minute_start': datetime.now()
            }
            for model_name in self.models
        }
        
        # Model selection history for learning
        self.selection_history = []
        
        # Configuration
        self.config = {
            'enable_fallback': True,
            'max_retries': 3,
            'timeout_seconds': 30,
            'cost_threshold': 0.1,  # Maximum cost per query in USD
            'latency_threshold': 5000,  # Maximum latency in ms
            'quality_weight': 0.4,
            'cost_weight': 0.3,
            'latency_weight': 0.3
        }
        
    def _initialize_models(self) -> Dict[str, ModelConfig]:
        """Initialize available AI models"""
        return {
            'gpt-3.5-turbo': ModelConfig(
                name='gpt-3.5-turbo',
                type=ModelType.FAST,
                provider='openai',
                model_id='gpt-3.5-turbo',
                max_tokens=4096,
                temperature=0.1,
                cost_per_1k_tokens=0.002,
                latency_ms=500,
                capabilities=['text_generation', 'simple_analysis', 'chat'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=3500
            ),
            'gpt-4o': ModelConfig(
                name='gpt-4o',
                type=ModelType.ACCURATE,
                provider='openai',
                model_id='gpt-4o',
                max_tokens=8192,
                temperature=0.1,
                cost_per_1k_tokens=0.01,
                latency_ms=1500,
                capabilities=['complex_analysis', 'reasoning', 'code_generation', 'sql'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=500
            ),
            'claude-3-sonnet': ModelConfig(
                name='claude-3-sonnet',
                type=ModelType.SPECIALIZED,
                provider='anthropic',
                model_id='claude-3-sonnet-20240229',
                max_tokens=8192,
                temperature=0.1,
                cost_per_1k_tokens=0.003,
                latency_ms=1000,
                capabilities=['code_generation', 'technical_analysis', 'long_context'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=1000
            ),
            'claude-3-haiku': ModelConfig(
                name='claude-3-haiku',
                type=ModelType.FAST,
                provider='anthropic',
                model_id='claude-3-haiku-20240307',
                max_tokens=4096,
                temperature=0.1,
                cost_per_1k_tokens=0.00025,
                latency_ms=300,
                capabilities=['quick_analysis', 'chat', 'summarization'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=2000
            ),
            'text-embedding-3-small': ModelConfig(
                name='text-embedding-3-small',
                type=ModelType.EMBEDDING,
                provider='openai',
                model_id='text-embedding-3-small',
                max_tokens=8191,
                temperature=0,
                cost_per_1k_tokens=0.00002,
                latency_ms=100,
                capabilities=['embeddings', 'similarity', 'search'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=5000
            ),
            'text-embedding-3-large': ModelConfig(
                name='text-embedding-3-large',
                type=ModelType.EMBEDDING,
                provider='openai',
                model_id='text-embedding-3-large',
                max_tokens=8191,
                temperature=0,
                cost_per_1k_tokens=0.00013,
                latency_ms=150,
                capabilities=['embeddings', 'similarity', 'search', 'high_precision'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=5000
            ),
            'llama-3-70b': ModelConfig(
                name='llama-3-70b',
                type=ModelType.LOCAL,
                provider='local',
                model_id='llama-3-70b',
                max_tokens=4096,
                temperature=0.1,
                cost_per_1k_tokens=0,  # Local model
                latency_ms=2000,
                capabilities=['privacy_sensitive', 'offline', 'general'],
                privacy_level=PrivacyLevel.RESTRICTED,
                rate_limit=100
            ),
            'gpt-4-vision': ModelConfig(
                name='gpt-4-vision',
                type=ModelType.VISION,
                provider='openai',
                model_id='gpt-4-vision-preview',
                max_tokens=4096,
                temperature=0.1,
                cost_per_1k_tokens=0.03,
                latency_ms=2000,
                capabilities=['image_analysis', 'chart_reading', 'visual_qa'],
                privacy_level=PrivacyLevel.INTERNAL,
                rate_limit=100
            ),
            'codellama-34b': ModelConfig(
                name='codellama-34b',
                type=ModelType.CODE,
                provider='local',
                model_id='codellama-34b',
                max_tokens=4096,
                temperature=0.1,
                cost_per_1k_tokens=0,
                latency_ms=1500,
                capabilities=['code_generation', 'sql', 'debugging'],
                privacy_level=PrivacyLevel.RESTRICTED,
                rate_limit=100
            )
        }
        
    def _initialize_providers(self) -> Dict[str, Any]:
        """Initialize AI provider clients"""
        providers = {}
        
        # OpenAI
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key:
            providers['openai'] = AsyncOpenAI(api_key=openai_key)
            
        # Anthropic
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key:
            providers['anthropic'] = AsyncAnthropic(api_key=anthropic_key)
            
        # Local models endpoint
        local_endpoint = os.getenv('LOCAL_MODEL_ENDPOINT')
        if local_endpoint:
            providers['local'] = local_endpoint
            
        return providers
        
    async def route_query(
        self,
        query: str,
        intent: str,
        complexity: float,
        privacy_level: PrivacyLevel = PrivacyLevel.INTERNAL,
        required_capabilities: List[str] = None,
        context: Optional[Dict] = None
    ) -> QueryRouting:
        """
        Route query to the most appropriate model based on requirements
        """
        required_capabilities = required_capabilities or []
        
        # Calculate scores for each model
        model_scores = {}
        
        for model_name, model_config in self.models.items():
            # Check if model meets requirements
            if not self._meets_requirements(
                model_config, privacy_level, required_capabilities
            ):
                continue
                
            # Calculate score
            score = self._calculate_model_score(
                model_config, complexity, intent, context
            )
            
            # Check rate limits
            if self._is_rate_limited(model_name):
                score *= 0.5  # Penalize rate-limited models
                
            model_scores[model_name] = score
            
        if not model_scores:
            raise ValueError("No suitable models found for query requirements")
            
        # Sort models by score
        sorted_models = sorted(
            model_scores.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        # Select primary model
        selected_model_name = sorted_models[0][0]
        selected_model = self.models[selected_model_name]
        
        # Get fallback models
        fallback_models = [
            self.models[name] 
            for name, _ in sorted_models[1:4]
        ]
        
        # Calculate estimates
        estimated_cost = self._estimate_cost(query, selected_model)
        estimated_latency = self._estimate_latency(selected_model, complexity)
        
        # Build routing decision
        routing = QueryRouting(
            selected_model=selected_model,
            reasoning=self._generate_routing_reasoning(
                selected_model, complexity, intent
            ),
            fallback_models=fallback_models,
            estimated_cost=estimated_cost,
            estimated_latency=estimated_latency,
            confidence=model_scores[selected_model_name]
        )
        
        # Track selection
        self.selection_history.append({
            'timestamp': datetime.now().isoformat(),
            'model': selected_model_name,
            'complexity': complexity,
            'intent': intent,
            'score': model_scores[selected_model_name]
        })
        
        logger.info(
            "Query routed to model",
            model=selected_model_name,
            complexity=complexity,
            intent=intent,
            confidence=routing.confidence
        )
        
        return routing
        
    def _meets_requirements(
        self,
        model: ModelConfig,
        privacy_level: PrivacyLevel,
        required_capabilities: List[str]
    ) -> bool:
        """Check if model meets requirements"""
        # Check privacy level
        privacy_levels = {
            PrivacyLevel.PUBLIC: 0,
            PrivacyLevel.INTERNAL: 1,
            PrivacyLevel.CONFIDENTIAL: 2,
            PrivacyLevel.RESTRICTED: 3
        }
        
        if privacy_levels[privacy_level] > privacy_levels[model.privacy_level]:
            return False
            
        # Check capabilities
        for capability in required_capabilities:
            if capability not in model.capabilities:
                return False
                
        return True
        
    def _calculate_model_score(
        self,
        model: ModelConfig,
        complexity: float,
        intent: str,
        context: Optional[Dict]
    ) -> float:
        """Calculate suitability score for a model"""
        score = 0.0
        
        # Complexity matching
        if model.type == ModelType.FAST and complexity < 0.3:
            score += 0.3
        elif model.type == ModelType.ACCURATE and complexity > 0.6:
            score += 0.3
        elif model.type == ModelType.SPECIALIZED and complexity > 0.5:
            score += 0.25
        else:
            score += 0.1
            
        # Intent matching
        intent_model_map = {
            'sql_generation': ['gpt-4o', 'claude-3-sonnet', 'codellama-34b'],
            'data_analysis': ['gpt-4o', 'claude-3-sonnet'],
            'quick_query': ['gpt-3.5-turbo', 'claude-3-haiku'],
            'embedding': ['text-embedding-3-small', 'text-embedding-3-large'],
            'visual_analysis': ['gpt-4-vision'],
            'privacy_sensitive': ['llama-3-70b', 'codellama-34b']
        }
        
        if intent in intent_model_map:
            if model.name in intent_model_map[intent]:
                score += 0.3
                
        # Cost consideration
        normalized_cost = 1 - (model.cost_per_1k_tokens / 0.03)  # Normalize to 0-1
        score += normalized_cost * self.config['cost_weight']
        
        # Latency consideration
        normalized_latency = 1 - (model.latency_ms / 3000)  # Normalize to 0-1
        score += normalized_latency * self.config['latency_weight']
        
        # Historical performance
        if model.name in self.model_metrics:
            metrics = self.model_metrics[model.name]
            if metrics['total_requests'] > 0:
                success_rate = metrics['successful_requests'] / metrics['total_requests']
                score += success_rate * 0.2
                
        # Context-based adjustments
        if context:
            if context.get('requires_long_context') and 'long_context' in model.capabilities:
                score += 0.2
            if context.get('requires_code') and 'code_generation' in model.capabilities:
                score += 0.2
                
        return min(score, 1.0)
        
    def _is_rate_limited(self, model_name: str) -> bool:
        """Check if model is rate limited"""
        if model_name not in self.rate_limits:
            return False
            
        rate_info = self.rate_limits[model_name]
        current_time = datetime.now()
        
        # Reset counter if minute has passed
        if (current_time - rate_info['minute_start']).total_seconds() > 60:
            rate_info['requests_this_minute'] = 0
            rate_info['minute_start'] = current_time
            
        model_config = self.models[model_name]
        return rate_info['requests_this_minute'] >= model_config.rate_limit
        
    def _estimate_cost(self, query: str, model: ModelConfig) -> float:
        """Estimate cost for processing query"""
        # Rough token estimation (4 chars per token)
        estimated_tokens = len(query) / 4
        
        # Add response tokens estimate
        estimated_tokens *= 2.5  # Assume response is 1.5x query length
        
        cost = (estimated_tokens / 1000) * model.cost_per_1k_tokens
        return cost
        
    def _estimate_latency(self, model: ModelConfig, complexity: float) -> float:
        """Estimate latency for processing query"""
        base_latency = model.latency_ms
        
        # Adjust for complexity
        complexity_multiplier = 1 + (complexity * 0.5)
        
        return base_latency * complexity_multiplier
        
    def _generate_routing_reasoning(
        self,
        model: ModelConfig,
        complexity: float,
        intent: str
    ) -> str:
        """Generate reasoning for model selection"""
        reasons = []
        
        if model.type == ModelType.FAST:
            reasons.append(f"Selected fast model for low complexity ({complexity:.2f}) query")
        elif model.type == ModelType.ACCURATE:
            reasons.append(f"Selected accurate model for complex ({complexity:.2f}) analysis")
        elif model.type == ModelType.SPECIALIZED:
            reasons.append(f"Selected specialized model for {intent}")
            
        if model.privacy_level == PrivacyLevel.RESTRICTED:
            reasons.append("Using local model for privacy-sensitive data")
            
        reasons.append(f"Estimated cost: ${self._estimate_cost('', model):.4f}")
        reasons.append(f"Estimated latency: {model.latency_ms}ms")
        
        return " | ".join(reasons)
        
    async def execute_with_model(
        self,
        routing: QueryRouting,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> Tuple[str, Dict]:
        """Execute query with selected model"""
        model = routing.selected_model
        
        # Update rate limiting
        if model.name in self.rate_limits:
            self.rate_limits[model.name]['requests_this_minute'] += 1
            
        start_time = datetime.now()
        result = None
        error = None
        
        try:
            # Route to appropriate provider
            if model.provider == 'openai':
                result = await self._execute_openai(model, prompt, system_prompt)
            elif model.provider == 'anthropic':
                result = await self._execute_anthropic(model, prompt, system_prompt)
            elif model.provider == 'local':
                result = await self._execute_local(model, prompt, system_prompt)
            else:
                raise ValueError(f"Unknown provider: {model.provider}")
                
        except Exception as e:
            error = str(e)
            logger.error(f"Model execution failed: {e}")
            
            # Try fallback models
            if self.config['enable_fallback'] and routing.fallback_models:
                for fallback_model in routing.fallback_models:
                    try:
                        fallback_routing = QueryRouting(
                            selected_model=fallback_model,
                            reasoning="Fallback model",
                            fallback_models=[],
                            estimated_cost=0,
                            estimated_latency=0,
                            confidence=0.5
                        )
                        result = await self.execute_with_model(
                            fallback_routing, prompt, system_prompt
                        )
                        break
                    except:
                        continue
                        
        # Update metrics
        elapsed_time = (datetime.now() - start_time).total_seconds() * 1000
        self._update_metrics(model.name, result is not None, elapsed_time)
        
        if error and not result:
            raise Exception(f"All models failed: {error}")
            
        return result, {
            'model_used': model.name,
            'latency_ms': elapsed_time,
            'fallback_used': result and model.name != routing.selected_model.name
        }
        
    async def _execute_openai(
        self,
        model: ModelConfig,
        prompt: str,
        system_prompt: Optional[str]
    ) -> str:
        """Execute with OpenAI model"""
        if 'openai' not in self.providers:
            raise ValueError("OpenAI provider not configured")
            
        client = self.providers['openai']
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        if model.type == ModelType.EMBEDDING:
            response = await client.embeddings.create(
                model=model.model_id,
                input=prompt
            )
            return response.data[0].embedding
        else:
            response = await client.chat.completions.create(
                model=model.model_id,
                messages=messages,
                max_tokens=model.max_tokens,
                temperature=model.temperature
            )
            return response.choices[0].message.content
            
    async def _execute_anthropic(
        self,
        model: ModelConfig,
        prompt: str,
        system_prompt: Optional[str]
    ) -> str:
        """Execute with Anthropic model"""
        if 'anthropic' not in self.providers:
            raise ValueError("Anthropic provider not configured")
            
        client = self.providers['anthropic']
        
        response = await client.messages.create(
            model=model.model_id,
            messages=[{"role": "user", "content": prompt}],
            system=system_prompt if system_prompt else "",
            max_tokens=model.max_tokens,
            temperature=model.temperature
        )
        
        return response.content[0].text
        
    async def _execute_local(
        self,
        model: ModelConfig,
        prompt: str,
        system_prompt: Optional[str]
    ) -> str:
        """Execute with local model"""
        if 'local' not in self.providers:
            raise ValueError("Local model endpoint not configured")
            
        endpoint = self.providers['local']
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{endpoint}/generate",
                json={
                    "model": model.model_id,
                    "prompt": prompt,
                    "system": system_prompt,
                    "max_tokens": model.max_tokens,
                    "temperature": model.temperature
                },
                timeout=self.config['timeout_seconds']
            )
            
        return response.json()['text']
        
    def _update_metrics(self, model_name: str, success: bool, latency: float):
        """Update model performance metrics"""
        if model_name not in self.model_metrics:
            return
            
        metrics = self.model_metrics[model_name]
        metrics['total_requests'] += 1
        
        if success:
            metrics['successful_requests'] += 1
            
        metrics['total_latency'] += latency
        
        # Calculate cost
        model = self.models[model_name]
        metrics['total_cost'] += self._estimate_cost('', model)
        
    def get_model_performance_report(self) -> Dict[str, Any]:
        """Get performance report for all models"""
        report = {}
        
        for model_name, metrics in self.model_metrics.items():
            if metrics['total_requests'] == 0:
                continue
                
            report[model_name] = {
                'total_requests': metrics['total_requests'],
                'success_rate': metrics['successful_requests'] / metrics['total_requests'],
                'avg_latency': metrics['total_latency'] / metrics['total_requests'],
                'total_cost': metrics['total_cost'],
                'avg_cost': metrics['total_cost'] / metrics['total_requests']
            }
            
        return report
        
    def get_optimal_model_for_intent(self, intent: str) -> Optional[str]:
        """Get optimal model based on historical performance for an intent"""
        intent_performance = {}
        
        for entry in self.selection_history[-100:]:  # Last 100 selections
            if entry['intent'] == intent:
                model = entry['model']
                if model not in intent_performance:
                    intent_performance[model] = []
                intent_performance[model].append(entry['score'])
                
        if not intent_performance:
            return None
            
        # Calculate average scores
        avg_scores = {
            model: sum(scores) / len(scores)
            for model, scores in intent_performance.items()
        }
        
        return max(avg_scores.items(), key=lambda x: x[1])[0]