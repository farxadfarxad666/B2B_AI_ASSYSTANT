"""
Query Success Scorer
Evaluates query results based on multiple factors for continuous improvement
"""

import json
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import structlog

logger = structlog.get_logger()


class ScoreComponent(Enum):
    """Components that contribute to query success score"""
    EXECUTION_TIME = "execution_time"
    RESULT_RELEVANCE = "result_relevance"
    USER_FEEDBACK = "user_feedback"
    DATA_COMPLETENESS = "data_completeness"
    QUERY_COMPLEXITY = "query_complexity"
    RESOURCE_EFFICIENCY = "resource_efficiency"
    ERROR_RATE = "error_rate"
    CACHE_UTILIZATION = "cache_utilization"


@dataclass
class ScoringWeights:
    """Configurable weights for scoring components"""
    execution_time: float = 0.2
    result_relevance: float = 0.3
    user_feedback: float = 0.25
    data_completeness: float = 0.1
    query_complexity: float = 0.05
    resource_efficiency: float = 0.05
    error_rate: float = 0.03
    cache_utilization: float = 0.02
    
    def validate(self):
        """Ensure weights sum to 1.0"""
        total = sum([
            self.execution_time, self.result_relevance, self.user_feedback,
            self.data_completeness, self.query_complexity, self.resource_efficiency,
            self.error_rate, self.cache_utilization
        ])
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total}")


@dataclass
class QuerySuccessScore:
    """Complete success score for a query"""
    total_score: float
    component_scores: Dict[ScoreComponent, float]
    weighted_scores: Dict[ScoreComponent, float]
    confidence: float
    recommendations: List[str]
    metadata: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)


class QuerySuccessScorer:
    """
    Advanced scoring system for evaluating query success
    Provides weighted scoring based on multiple factors
    """
    
    def __init__(self, weights: Optional[ScoringWeights] = None):
        self.weights = weights or ScoringWeights()
        self.weights.validate()
        
        # Baseline metrics for comparison
        self.baselines = {
            'execution_time': 1000,  # ms
            'result_count': 100,
            'error_rate': 0.05,
            'cache_hit_rate': 0.3,
            'resource_usage': 0.5
        }
        
        # Historical scores for trend analysis
        self.score_history = []
        self.max_history = 1000
        
        # Relevance keywords for different domains
        self.relevance_keywords = self._initialize_relevance_keywords()
        
        # Scoring thresholds
        self.thresholds = {
            'excellent': 0.85,
            'good': 0.70,
            'acceptable': 0.50,
            'poor': 0.30
        }
        
    def _initialize_relevance_keywords(self) -> Dict[str, List[str]]:
        """Initialize domain-specific relevance keywords"""
        return {
            'sales': ['revenue', 'sales', 'orders', 'customers', 'products', 'profit'],
            'hr': ['employees', 'departments', 'salaries', 'hiring', 'performance'],
            'finance': ['budget', 'expenses', 'income', 'assets', 'liabilities'],
            'operations': ['inventory', 'supply', 'production', 'efficiency', 'logistics'],
            'marketing': ['campaigns', 'leads', 'conversion', 'engagement', 'roi']
        }
        
    def score_query_result(
        self,
        query: str,
        result: Dict[str, Any],
        user_feedback: Optional[float] = None,
        context: Optional[Dict] = None
    ) -> QuerySuccessScore:
        """
        Score a query result based on multiple factors
        
        Args:
            query: Original query text
            result: Query execution result
            user_feedback: Optional user satisfaction score (-1 to 1)
            context: Additional context for scoring
            
        Returns:
            QuerySuccessScore with detailed scoring breakdown
        """
        component_scores = {}
        weighted_scores = {}
        recommendations = []
        
        # Score execution time
        exec_time_score = self._score_execution_time(
            result.get('execution_time', 0),
            context
        )
        component_scores[ScoreComponent.EXECUTION_TIME] = exec_time_score
        weighted_scores[ScoreComponent.EXECUTION_TIME] = exec_time_score * self.weights.execution_time
        
        if exec_time_score < 0.5:
            recommendations.append("Consider query optimization or indexing")
            
        # Score result relevance
        relevance_score = self._score_relevance(
            query,
            result,
            context
        )
        component_scores[ScoreComponent.RESULT_RELEVANCE] = relevance_score
        weighted_scores[ScoreComponent.RESULT_RELEVANCE] = relevance_score * self.weights.result_relevance
        
        if relevance_score < 0.6:
            recommendations.append("Refine query for better relevance")
            
        # Score user feedback
        feedback_score = self._score_user_feedback(user_feedback)
        component_scores[ScoreComponent.USER_FEEDBACK] = feedback_score
        weighted_scores[ScoreComponent.USER_FEEDBACK] = feedback_score * self.weights.user_feedback
        
        # Score data completeness
        completeness_score = self._score_data_completeness(result)
        component_scores[ScoreComponent.DATA_COMPLETENESS] = completeness_score
        weighted_scores[ScoreComponent.DATA_COMPLETENESS] = completeness_score * self.weights.data_completeness
        
        if completeness_score < 0.7:
            recommendations.append("Check for missing data or filters")
            
        # Score query complexity handling
        complexity_score = self._score_complexity_handling(
            query,
            result,
            context
        )
        component_scores[ScoreComponent.QUERY_COMPLEXITY] = complexity_score
        weighted_scores[ScoreComponent.QUERY_COMPLEXITY] = complexity_score * self.weights.query_complexity
        
        # Score resource efficiency
        efficiency_score = self._score_resource_efficiency(result, context)
        component_scores[ScoreComponent.RESOURCE_EFFICIENCY] = efficiency_score
        weighted_scores[ScoreComponent.RESOURCE_EFFICIENCY] = efficiency_score * self.weights.resource_efficiency
        
        if efficiency_score < 0.5:
            recommendations.append("High resource usage detected")
            
        # Score error rate
        error_score = self._score_error_rate(result, context)
        component_scores[ScoreComponent.ERROR_RATE] = error_score
        weighted_scores[ScoreComponent.ERROR_RATE] = error_score * self.weights.error_rate
        
        # Score cache utilization
        cache_score = self._score_cache_utilization(result, context)
        component_scores[ScoreComponent.CACHE_UTILIZATION] = cache_score
        weighted_scores[ScoreComponent.CACHE_UTILIZATION] = cache_score * self.weights.cache_utilization
        
        if cache_score < 0.3:
            recommendations.append("Enable caching for frequently used queries")
            
        # Calculate total score
        total_score = sum(weighted_scores.values())
        
        # Calculate confidence based on data availability
        confidence = self._calculate_confidence(component_scores, user_feedback)
        
        # Generate additional recommendations based on total score
        if total_score < self.thresholds['poor']:
            recommendations.append("Critical: Query performance needs immediate attention")
        elif total_score < self.thresholds['acceptable']:
            recommendations.append("Consider reviewing query strategy")
            
        # Build metadata
        metadata = {
            'query_length': len(query),
            'result_count': result.get('row_count', 0),
            'has_user_feedback': user_feedback is not None,
            'score_category': self._get_score_category(total_score),
            'improvement_potential': self._calculate_improvement_potential(component_scores)
        }
        
        # Create score object
        score = QuerySuccessScore(
            total_score=total_score,
            component_scores=component_scores,
            weighted_scores=weighted_scores,
            confidence=confidence,
            recommendations=recommendations[:5],  # Top 5 recommendations
            metadata=metadata
        )
        
        # Add to history
        self._add_to_history(score)
        
        logger.info(
            "Query scored",
            total_score=total_score,
            category=metadata['score_category'],
            confidence=confidence
        )
        
        return score
        
    def _score_execution_time(self, execution_time: float, context: Optional[Dict]) -> float:
        """Score based on execution time"""
        if execution_time <= 0:
            return 0.5  # No data
            
        # Get expected time based on context
        expected_time = self.baselines['execution_time']
        if context:
            if context.get('complexity', 0) > 0.7:
                expected_time *= 2
            if context.get('data_volume', 0) > 1000000:
                expected_time *= 1.5
                
        # Calculate score (faster is better)
        if execution_time < expected_time * 0.5:
            return 1.0  # Excellent
        elif execution_time < expected_time:
            return 0.8  # Good
        elif execution_time < expected_time * 2:
            return 0.6  # Acceptable
        elif execution_time < expected_time * 5:
            return 0.3  # Poor
        else:
            return 0.1  # Very poor
            
    def _score_relevance(self, query: str, result: Dict, context: Optional[Dict]) -> float:
        """Score result relevance to query"""
        score = 0.5  # Base score
        
        # Check if result has data
        if result.get('row_count', 0) > 0:
            score += 0.2
            
        # Check for domain keywords
        query_lower = query.lower()
        domain_matches = 0
        total_keywords = 0
        
        for domain, keywords in self.relevance_keywords.items():
            for keyword in keywords:
                total_keywords += 1
                if keyword in query_lower:
                    domain_matches += 1
                    
        if total_keywords > 0:
            keyword_score = domain_matches / min(total_keywords, 5)
            score += 0.2 * keyword_score
            
        # Check if SQL was generated successfully
        if result.get('generated_sql'):
            score += 0.1
            
        # Consider context signals
        if context:
            if context.get('intent_confidence', 0) > 0.7:
                score += 0.1
            if context.get('similar_queries_success', 0) > 0.8:
                score += 0.1
                
        return min(score, 1.0)
        
    def _score_user_feedback(self, user_feedback: Optional[float]) -> float:
        """Score based on user feedback"""
        if user_feedback is None:
            return 0.5  # Neutral when no feedback
            
        # Convert from [-1, 1] to [0, 1]
        return (user_feedback + 1) / 2
        
    def _score_data_completeness(self, result: Dict) -> float:
        """Score data completeness"""
        score = 0.5
        
        # Check for non-null result
        if result.get('data') is not None:
            score += 0.2
            
        # Check row count
        row_count = result.get('row_count', 0)
        if row_count > 0:
            score += 0.2
            # Bonus for substantial results
            if row_count > 10:
                score += 0.1
                
        # Check for column data
        if result.get('columns'):
            score += 0.1
            
        # Check for no errors
        if not result.get('error'):
            score += 0.1
            
        return min(score, 1.0)
        
    def _score_complexity_handling(self, query: str, result: Dict, context: Optional[Dict]) -> float:
        """Score how well complex queries are handled"""
        complexity = context.get('complexity', 0.5) if context else 0.5
        
        # Simple queries should execute successfully
        if complexity < 0.3:
            return 1.0 if not result.get('error') else 0.3
            
        # Complex queries get scored on multiple factors
        score = 0.5
        
        # Successfully executed
        if not result.get('error'):
            score += 0.3
            
        # Reasonable execution time for complexity
        exec_time = result.get('execution_time', 0)
        if exec_time > 0:
            expected_time = self.baselines['execution_time'] * (1 + complexity)
            if exec_time < expected_time:
                score += 0.2
                
        return min(score, 1.0)
        
    def _score_resource_efficiency(self, result: Dict, context: Optional[Dict]) -> float:
        """Score resource usage efficiency"""
        resource_usage = result.get('resource_usage', 0.5)
        
        if resource_usage < 0.3:
            return 1.0  # Excellent
        elif resource_usage < 0.5:
            return 0.8  # Good
        elif resource_usage < 0.7:
            return 0.6  # Acceptable
        elif resource_usage < 0.9:
            return 0.4  # Poor
        else:
            return 0.2  # Very poor
            
    def _score_error_rate(self, result: Dict, context: Optional[Dict]) -> float:
        """Score based on error rate"""
        if result.get('error'):
            return 0.0  # Error occurred
            
        # Check historical error rate if available
        if context and 'error_rate' in context:
            error_rate = context['error_rate']
            if error_rate < 0.01:
                return 1.0
            elif error_rate < 0.05:
                return 0.8
            elif error_rate < 0.1:
                return 0.6
            else:
                return 0.4
                
        return 0.8  # Default good score if no errors
        
    def _score_cache_utilization(self, result: Dict, context: Optional[Dict]) -> float:
        """Score cache utilization"""
        if result.get('cached', False):
            return 1.0  # Cache hit
            
        # Check if query should have been cached
        if context:
            if context.get('is_repeated_query', False):
                return 0.2  # Should have been cached
            if context.get('cache_eligible', False):
                return 0.5  # Could have been cached
                
        return 0.7  # Not cached but acceptable
        
    def _calculate_confidence(self, scores: Dict, user_feedback: Optional[float]) -> float:
        """Calculate confidence in the scoring"""
        confidence = 0.5
        
        # Higher confidence with more data points
        if len(scores) >= 6:
            confidence += 0.2
            
        # User feedback increases confidence
        if user_feedback is not None:
            confidence += 0.2
            
        # Consistent scores increase confidence
        score_values = list(scores.values())
        if score_values:
            std_dev = np.std(score_values)
            if std_dev < 0.2:
                confidence += 0.1
                
        return min(confidence, 1.0)
        
    def _get_score_category(self, score: float) -> str:
        """Get category name for score"""
        if score >= self.thresholds['excellent']:
            return 'excellent'
        elif score >= self.thresholds['good']:
            return 'good'
        elif score >= self.thresholds['acceptable']:
            return 'acceptable'
        elif score >= self.thresholds['poor']:
            return 'poor'
        else:
            return 'critical'
            
    def _calculate_improvement_potential(self, scores: Dict) -> float:
        """Calculate potential for improvement"""
        # Find lowest scoring components
        if not scores:
            return 0.0
            
        min_score = min(scores.values())
        avg_score = np.mean(list(scores.values()))
        
        # Higher potential if there are low scores
        potential = (1 - min_score) * 0.5 + (1 - avg_score) * 0.5
        
        return potential
        
    def _add_to_history(self, score: QuerySuccessScore):
        """Add score to history for trend analysis"""
        self.score_history.append({
            'timestamp': score.timestamp,
            'total_score': score.total_score,
            'confidence': score.confidence
        })
        
        # Maintain history size
        if len(self.score_history) > self.max_history:
            self.score_history.pop(0)
            
    def get_score_trends(self, window_size: int = 100) -> Dict[str, Any]:
        """Analyze scoring trends"""
        if len(self.score_history) < window_size:
            return {}
            
        recent_scores = [s['total_score'] for s in self.score_history[-window_size:]]
        
        return {
            'avg_score': np.mean(recent_scores),
            'score_trend': np.polyfit(range(len(recent_scores)), recent_scores, 1)[0],
            'score_volatility': np.std(recent_scores),
            'improving': np.polyfit(range(len(recent_scores)), recent_scores, 1)[0] > 0
        }
        
    def update_weights(self, new_weights: ScoringWeights):
        """Update scoring weights"""
        new_weights.validate()
        self.weights = new_weights
        logger.info("Scoring weights updated")
        
    def calibrate_baselines(self, metrics: Dict[str, float]):
        """Calibrate baseline metrics based on observed performance"""
        for key, value in metrics.items():
            if key in self.baselines:
                # Moving average update
                self.baselines[key] = 0.7 * self.baselines[key] + 0.3 * value
                
        logger.info("Baselines calibrated", baselines=self.baselines)