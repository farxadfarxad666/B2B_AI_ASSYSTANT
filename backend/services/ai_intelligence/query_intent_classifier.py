"""
Advanced Query Intent Classification System
Provides deep understanding of user query intentions for intelligent routing and processing
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from enum import Enum
import structlog
import numpy as np
from dataclasses import dataclass

logger = structlog.get_logger()


class QueryIntent(Enum):
    """Enumeration of query intent types"""
    AGGREGATION = "aggregation"
    COMPARISON = "comparison"
    TREND_ANALYSIS = "trend_analysis"
    ANOMALY_DETECTION = "anomaly_detection"
    PREDICTIVE = "predictive"
    EXPLORATION = "exploration"
    REPORTING = "reporting"
    DRILL_DOWN = "drill_down"
    CORRELATION = "correlation"
    DISTRIBUTION = "distribution"
    RANKING = "ranking"
    SEGMENTATION = "segmentation"


@dataclass
class IntentClassification:
    """Structured intent classification result"""
    primary_intent: QueryIntent
    secondary_intents: List[QueryIntent]
    confidence: float
    complexity_score: float
    required_features: List[str]
    suggested_optimizations: List[str]
    metadata: Dict[str, Any]


class QueryIntentClassifier:
    """
    Advanced intent classification system for understanding query purposes
    and intelligently routing them to appropriate processing pipelines
    """
    
    def __init__(self):
        self.intent_patterns = self._initialize_intent_patterns()
        self.complexity_indicators = self._initialize_complexity_indicators()
        self.feature_requirements = self._initialize_feature_requirements()
        
    def _initialize_intent_patterns(self) -> Dict[QueryIntent, Dict]:
        """Initialize comprehensive intent detection patterns"""
        return {
            QueryIntent.AGGREGATION: {
                'keywords': ['sum', 'total', 'count', 'average', 'mean', 'median', 'aggregate'],
                'patterns': [
                    r'(total|sum|count|average) (of|for)',
                    r'how (many|much)',
                    r'(group by|grouped)',
                    r'(aggregate|aggregation)'
                ],
                'sql_indicators': ['SUM', 'COUNT', 'AVG', 'GROUP BY'],
                'confidence_weight': 0.9
            },
            QueryIntent.COMPARISON: {
                'keywords': ['compare', 'versus', 'vs', 'difference', 'better', 'worse'],
                'patterns': [
                    r'(compare|contrast|versus|vs)',
                    r'(difference|delta) between',
                    r'(higher|lower|better|worse) than',
                    r'(outperform|underperform)',
                    r'year over year|month over month|quarter over quarter'
                ],
                'sql_indicators': ['JOIN', 'UNION', 'CASE WHEN'],
                'confidence_weight': 0.85
            },
            QueryIntent.TREND_ANALYSIS: {
                'keywords': ['trend', 'growth', 'decline', 'pattern', 'evolution', 'trajectory'],
                'patterns': [
                    r'(trend|pattern|growth|decline) (in|of|over)',
                    r'over (time|period|last)',
                    r'(historical|temporal) (analysis|data)',
                    r'(evolution|progression|trajectory)',
                    r'time series'
                ],
                'sql_indicators': ['DATE', 'WINDOW', 'LAG', 'LEAD', 'ORDER BY'],
                'confidence_weight': 0.88
            },
            QueryIntent.ANOMALY_DETECTION: {
                'keywords': ['anomaly', 'outlier', 'unusual', 'exception', 'spike', 'deviation'],
                'patterns': [
                    r'(anomaly|outlier|unusual|abnormal)',
                    r'(spike|dip|surge) in',
                    r'(deviation|variance) from',
                    r'(exception|irregular)',
                    r'outside (normal|range|threshold)'
                ],
                'sql_indicators': ['STDDEV', 'VARIANCE', 'PERCENTILE'],
                'confidence_weight': 0.82
            },
            QueryIntent.PREDICTIVE: {
                'keywords': ['predict', 'forecast', 'estimate', 'project', 'anticipate', 'future'],
                'patterns': [
                    r'(predict|forecast|project) (future|next)',
                    r'(estimate|anticipate|expect)',
                    r'what (will|would) happen',
                    r'(likely|probable) (outcome|result)',
                    r'if .* then what'
                ],
                'sql_indicators': ['FORECAST', 'PREDICT', 'REGR'],
                'confidence_weight': 0.75
            },
            QueryIntent.EXPLORATION: {
                'keywords': ['show', 'list', 'display', 'find', 'search', 'explore'],
                'patterns': [
                    r'(show|display|list) (me|all)',
                    r'(find|search|look for)',
                    r'what (is|are)',
                    r'(explore|investigate)',
                    r'give me'
                ],
                'sql_indicators': ['SELECT', 'WHERE', 'LIKE'],
                'confidence_weight': 0.95
            },
            QueryIntent.REPORTING: {
                'keywords': ['report', 'summary', 'overview', 'dashboard', 'metrics', 'kpi'],
                'patterns': [
                    r'(report|summary|overview) (of|for)',
                    r'(dashboard|scorecard)',
                    r'key (metrics|indicators|kpis)',
                    r'(monthly|quarterly|annual) report',
                    r'executive summary'
                ],
                'sql_indicators': ['WITH', 'CTE', 'ROLLUP', 'CUBE'],
                'confidence_weight': 0.87
            },
            QueryIntent.DRILL_DOWN: {
                'keywords': ['detail', 'breakdown', 'decompose', 'specific', 'granular'],
                'patterns': [
                    r'(drill down|break down)',
                    r'(detail|detailed) (view|analysis)',
                    r'(specific|particular) (item|record)',
                    r'(granular|micro) level',
                    r'zoom in'
                ],
                'sql_indicators': ['PARTITION BY', 'DISTINCT', 'HAVING'],
                'confidence_weight': 0.83
            },
            QueryIntent.CORRELATION: {
                'keywords': ['correlation', 'relationship', 'impact', 'influence', 'association'],
                'patterns': [
                    r'(correlation|relationship) between',
                    r'how does .* (affect|impact|influence)',
                    r'(associated|linked|connected) with',
                    r'(cause|effect|dependency)',
                    r'what drives'
                ],
                'sql_indicators': ['CORR', 'COVAR', 'JOIN'],
                'confidence_weight': 0.78
            },
            QueryIntent.DISTRIBUTION: {
                'keywords': ['distribution', 'spread', 'allocation', 'proportion', 'percentage'],
                'patterns': [
                    r'(distribution|spread) (of|across)',
                    r'(proportion|percentage) of',
                    r'(allocation|breakdown) by',
                    r'how is .* distributed',
                    r'(share|portion) of'
                ],
                'sql_indicators': ['PERCENT', 'RATIO', 'NTILE'],
                'confidence_weight': 0.84
            },
            QueryIntent.RANKING: {
                'keywords': ['top', 'bottom', 'best', 'worst', 'rank', 'highest', 'lowest'],
                'patterns': [
                    r'(top|bottom) (\d+|ten|five)',
                    r'(best|worst) performing',
                    r'(rank|ranking) (by|of)',
                    r'(highest|lowest) (value|score)',
                    r'(first|last) in'
                ],
                'sql_indicators': ['RANK', 'ROW_NUMBER', 'DENSE_RANK', 'LIMIT'],
                'confidence_weight': 0.91
            },
            QueryIntent.SEGMENTATION: {
                'keywords': ['segment', 'cluster', 'group', 'categorize', 'classify'],
                'patterns': [
                    r'(segment|cluster) (by|into)',
                    r'(group|categorize) (customers|products)',
                    r'(classify|bucket) into',
                    r'(cohort|demographic) analysis',
                    r'customer segments'
                ],
                'sql_indicators': ['CASE', 'GROUP BY', 'CLUSTER'],
                'confidence_weight': 0.80
            }
        }
        
    def _initialize_complexity_indicators(self) -> Dict[str, float]:
        """Initialize query complexity indicators"""
        return {
            'simple_select': 0.1,
            'single_join': 0.3,
            'multiple_joins': 0.5,
            'aggregation': 0.4,
            'window_functions': 0.6,
            'complex_subqueries': 0.7,
            'recursive_cte': 0.8,
            'statistical_functions': 0.7,
            'time_series': 0.6,
            'cross_database': 0.9
        }
        
    def _initialize_feature_requirements(self) -> Dict[QueryIntent, List[str]]:
        """Initialize feature requirements for each intent"""
        return {
            QueryIntent.AGGREGATION: ['grouping', 'aggregation_functions', 'having_clause'],
            QueryIntent.COMPARISON: ['joins', 'case_statements', 'conditional_logic'],
            QueryIntent.TREND_ANALYSIS: ['time_functions', 'window_functions', 'ordering'],
            QueryIntent.ANOMALY_DETECTION: ['statistical_functions', 'standard_deviation', 'thresholds'],
            QueryIntent.PREDICTIVE: ['ml_functions', 'regression', 'forecasting'],
            QueryIntent.EXPLORATION: ['basic_select', 'filtering', 'pattern_matching'],
            QueryIntent.REPORTING: ['cte', 'multiple_aggregations', 'formatting'],
            QueryIntent.DRILL_DOWN: ['subqueries', 'detailed_filtering', 'partitioning'],
            QueryIntent.CORRELATION: ['join_operations', 'correlation_functions', 'multi_table'],
            QueryIntent.DISTRIBUTION: ['percentage_calc', 'ratio_functions', 'grouping'],
            QueryIntent.RANKING: ['ranking_functions', 'ordering', 'limiting'],
            QueryIntent.SEGMENTATION: ['case_statements', 'grouping', 'classification']
        }
        
    def classify_intent(self, query: str, context: Optional[Dict] = None) -> IntentClassification:
        """
        Classify query intent with advanced pattern matching and context analysis
        """
        query_lower = query.lower()
        intent_scores = {}
        detected_features = []
        
        # Score each intent based on patterns and keywords
        for intent, config in self.intent_patterns.items():
            score = 0.0
            matches = 0
            
            # Check keywords
            for keyword in config['keywords']:
                if keyword in query_lower:
                    score += 0.3 * config['confidence_weight']
                    matches += 1
                    
            # Check patterns
            for pattern in config['patterns']:
                if re.search(pattern, query_lower, re.IGNORECASE):
                    score += 0.5 * config['confidence_weight']
                    matches += 1
                    
            # Check SQL indicators if query contains SQL
            if any(indicator in query.upper() for indicator in config['sql_indicators']):
                score += 0.2 * config['confidence_weight']
                matches += 1
                
            # Apply context boost if available
            if context and 'previous_intent' in context:
                if context['previous_intent'] == intent.value:
                    score *= 1.2  # Boost for consistency
                    
            if matches > 0:
                intent_scores[intent] = score / matches
                
        # Determine primary and secondary intents
        if not intent_scores:
            # Default to exploration if no specific intent detected
            primary_intent = QueryIntent.EXPLORATION
            confidence = 0.5
        else:
            sorted_intents = sorted(intent_scores.items(), key=lambda x: x[1], reverse=True)
            primary_intent = sorted_intents[0][0]
            confidence = sorted_intents[0][1]
            
        # Get secondary intents (those with score > 0.3)
        secondary_intents = [
            intent for intent, score in intent_scores.items()
            if intent != primary_intent and score > 0.3
        ]
        
        # Calculate complexity score
        complexity_score = self._calculate_complexity(query, primary_intent)
        
        # Determine required features
        required_features = self.feature_requirements.get(primary_intent, [])
        
        # Generate optimization suggestions
        suggested_optimizations = self._generate_optimizations(
            primary_intent, complexity_score, context
        )
        
        # Build metadata
        metadata = {
            'query_length': len(query),
            'detected_patterns': matches if 'matches' in locals() else 0,
            'has_context': context is not None,
            'timestamp': datetime.now().isoformat(),
            'all_scores': {k.value: v for k, v in intent_scores.items()}
        }
        
        classification = IntentClassification(
            primary_intent=primary_intent,
            secondary_intents=secondary_intents,
            confidence=min(confidence, 1.0),
            complexity_score=complexity_score,
            required_features=required_features,
            suggested_optimizations=suggested_optimizations,
            metadata=metadata
        )
        
        logger.info(
            "Query intent classified",
            primary_intent=primary_intent.value,
            confidence=confidence,
            complexity=complexity_score,
            secondary_intents=[i.value for i in secondary_intents]
        )
        
        return classification
        
    def _calculate_complexity(self, query: str, intent: QueryIntent) -> float:
        """Calculate query complexity score"""
        complexity = 0.0
        query_upper = query.upper()
        
        # Check for complexity indicators
        if 'JOIN' in query_upper:
            join_count = query_upper.count('JOIN')
            if join_count == 1:
                complexity += self.complexity_indicators['single_join']
            else:
                complexity += self.complexity_indicators['multiple_joins']
                
        if any(agg in query_upper for agg in ['SUM', 'COUNT', 'AVG', 'MAX', 'MIN']):
            complexity += self.complexity_indicators['aggregation']
            
        if any(win in query_upper for win in ['OVER', 'PARTITION BY', 'ROW_NUMBER']):
            complexity += self.complexity_indicators['window_functions']
            
        if 'WITH' in query_upper or 'CTE' in query_upper:
            complexity += self.complexity_indicators['complex_subqueries']
            
        if any(stat in query_upper for stat in ['STDDEV', 'VARIANCE', 'CORR']):
            complexity += self.complexity_indicators['statistical_functions']
            
        # Intent-specific complexity adjustments
        intent_complexity_map = {
            QueryIntent.PREDICTIVE: 0.8,
            QueryIntent.ANOMALY_DETECTION: 0.7,
            QueryIntent.CORRELATION: 0.6,
            QueryIntent.TREND_ANALYSIS: 0.5,
            QueryIntent.COMPARISON: 0.4,
            QueryIntent.AGGREGATION: 0.3,
            QueryIntent.EXPLORATION: 0.2
        }
        
        base_complexity = intent_complexity_map.get(intent, 0.3)
        complexity = (complexity + base_complexity) / 2
        
        return min(complexity, 1.0)
        
    def _generate_optimizations(
        self, 
        intent: QueryIntent, 
        complexity: float,
        context: Optional[Dict]
    ) -> List[str]:
        """Generate optimization suggestions based on intent and complexity"""
        optimizations = []
        
        # General optimizations based on complexity
        if complexity > 0.7:
            optimizations.append("Consider breaking into smaller queries")
            optimizations.append("Use materialized views for complex aggregations")
            
        if complexity > 0.5:
            optimizations.append("Implement query result caching")
            optimizations.append("Add appropriate indexes")
            
        # Intent-specific optimizations
        intent_optimizations = {
            QueryIntent.AGGREGATION: [
                "Use pre-aggregated tables if available",
                "Consider ROLLUP or CUBE for multi-level aggregations"
            ],
            QueryIntent.TREND_ANALYSIS: [
                "Implement time-series specific indexes",
                "Use window functions for efficient calculations"
            ],
            QueryIntent.ANOMALY_DETECTION: [
                "Cache statistical baselines",
                "Use approximate algorithms for large datasets"
            ],
            QueryIntent.COMPARISON: [
                "Optimize JOIN operations",
                "Use UNION ALL instead of UNION when possible"
            ],
            QueryIntent.PREDICTIVE: [
                "Pre-compute feature vectors",
                "Use specialized ML extensions if available"
            ],
            QueryIntent.RANKING: [
                "Use covering indexes for ranking columns",
                "Implement pagination for large result sets"
            ]
        }
        
        if intent in intent_optimizations:
            optimizations.extend(intent_optimizations[intent])
            
        # Context-based optimizations
        if context:
            if context.get('repeated_query'):
                optimizations.append("Enable query result caching")
            if context.get('large_dataset'):
                optimizations.append("Implement sampling for initial exploration")
                
        return optimizations[:5]  # Return top 5 optimizations
        
    def get_intent_complexity_matrix(self) -> Dict[str, Dict[str, float]]:
        """Get complexity matrix for all intents"""
        matrix = {}
        for intent in QueryIntent:
            matrix[intent.value] = {
                'base_complexity': self._get_base_complexity(intent),
                'avg_processing_time': self._estimate_processing_time(intent),
                'resource_intensity': self._calculate_resource_intensity(intent)
            }
        return matrix
        
    def _get_base_complexity(self, intent: QueryIntent) -> float:
        """Get base complexity for an intent"""
        complexity_map = {
            QueryIntent.EXPLORATION: 0.2,
            QueryIntent.AGGREGATION: 0.3,
            QueryIntent.RANKING: 0.3,
            QueryIntent.DISTRIBUTION: 0.4,
            QueryIntent.COMPARISON: 0.5,
            QueryIntent.DRILL_DOWN: 0.5,
            QueryIntent.REPORTING: 0.6,
            QueryIntent.SEGMENTATION: 0.6,
            QueryIntent.TREND_ANALYSIS: 0.7,
            QueryIntent.CORRELATION: 0.7,
            QueryIntent.ANOMALY_DETECTION: 0.8,
            QueryIntent.PREDICTIVE: 0.9
        }
        return complexity_map.get(intent, 0.5)
        
    def _estimate_processing_time(self, intent: QueryIntent) -> float:
        """Estimate processing time in seconds for an intent"""
        time_map = {
            QueryIntent.EXPLORATION: 0.5,
            QueryIntent.AGGREGATION: 1.0,
            QueryIntent.RANKING: 0.8,
            QueryIntent.DISTRIBUTION: 1.2,
            QueryIntent.COMPARISON: 1.5,
            QueryIntent.DRILL_DOWN: 1.0,
            QueryIntent.REPORTING: 2.0,
            QueryIntent.SEGMENTATION: 1.8,
            QueryIntent.TREND_ANALYSIS: 2.5,
            QueryIntent.CORRELATION: 2.0,
            QueryIntent.ANOMALY_DETECTION: 3.0,
            QueryIntent.PREDICTIVE: 4.0
        }
        return time_map.get(intent, 1.5)
        
    def _calculate_resource_intensity(self, intent: QueryIntent) -> float:
        """Calculate resource intensity for an intent"""
        resource_map = {
            QueryIntent.EXPLORATION: 0.2,
            QueryIntent.RANKING: 0.3,
            QueryIntent.AGGREGATION: 0.4,
            QueryIntent.DISTRIBUTION: 0.4,
            QueryIntent.DRILL_DOWN: 0.5,
            QueryIntent.COMPARISON: 0.6,
            QueryIntent.SEGMENTATION: 0.6,
            QueryIntent.REPORTING: 0.7,
            QueryIntent.TREND_ANALYSIS: 0.7,
            QueryIntent.CORRELATION: 0.8,
            QueryIntent.ANOMALY_DETECTION: 0.8,
            QueryIntent.PREDICTIVE: 0.9
        }
        return resource_map.get(intent, 0.5)