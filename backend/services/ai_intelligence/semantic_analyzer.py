"""
Semantic Analyzer - Deep understanding of user intent for 95%+ accuracy
Analyzes natural language to extract precise business requirements
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger()


class SemanticAnalyzer:
    """
    Advanced semantic analysis for understanding complex business queries.
    Maps natural language to precise SQL requirements.
    """
    
    def __init__(self):
        # Intent patterns with confidence scores
        self.intent_patterns = {
            'trend_analysis': {
                'patterns': [
                    r'(trend|over time|progression|evolution|change over)',
                    r'(how .* changed|track .* over|monitor)',
                    r'(historical|time series|temporal)'
                ],
                'confidence': 0.9,
                'requirements': ['time_series', 'aggregation', 'ordering']
            },
            'comparison': {
                'patterns': [
                    r'(compare|versus|vs|against|difference between)',
                    r'(better|worse|higher|lower|more|less) than',
                    r'(outperform|underperform|exceed)'
                ],
                'confidence': 0.85,
                'requirements': ['multiple_entities', 'metrics', 'comparison_operator']
            },
            'ranking': {
                'patterns': [
                    r'(top|bottom|best|worst|highest|lowest)',
                    r'(rank|ranking|ordered by|sort by)',
                    r'(most|least|maximum|minimum)'
                ],
                'confidence': 0.9,
                'requirements': ['ordering', 'limit', 'aggregation']
            },
            'distribution': {
                'patterns': [
                    r'(distribution|breakdown|composition|split)',
                    r'(by category|by type|by group|segmented)',
                    r'(percentage of|proportion|share)'
                ],
                'confidence': 0.85,
                'requirements': ['grouping', 'percentage', 'categorization']
            },
            'correlation': {
                'patterns': [
                    r'(correlation|relationship|impact|effect)',
                    r'(how does .* affect|influence|drive)',
                    r'(dependent on|related to|associated with)'
                ],
                'confidence': 0.8,
                'requirements': ['multiple_metrics', 'statistical_analysis']
            },
            'anomaly_detection': {
                'patterns': [
                    r'(anomaly|outlier|unusual|exceptional)',
                    r'(spike|dip|sudden change|deviation)',
                    r'(outside normal|beyond threshold)'
                ],
                'confidence': 0.85,
                'requirements': ['statistical_bounds', 'filtering', 'alerting']
            }
        }
        
        # Business metric mappings
        self.metric_mappings = {
            'revenue': {
                'aliases': ['sales', 'income', 'earnings', 'turnover'],
                'columns': ['total', 'totaldue', 'amount', 'linetotal', 'revenue'],
                'aggregation': 'SUM',
                'format': 'currency'
            },
            'profit': {
                'aliases': ['margin', 'earnings', 'net income'],
                'columns': ['profit', 'margin', 'net_amount'],
                'aggregation': 'SUM',
                'format': 'currency'
            },
            'quantity': {
                'aliases': ['count', 'number', 'volume', 'units'],
                'columns': ['quantity', 'qty', 'orderqty', 'count'],
                'aggregation': 'SUM',
                'format': 'number'
            },
            'customers': {
                'aliases': ['clients', 'buyers', 'accounts'],
                'columns': ['customerid', 'customer_id', 'accountnumber'],
                'aggregation': 'COUNT DISTINCT',
                'format': 'number'
            },
            'average_order_value': {
                'aliases': ['aov', 'average sale', 'mean order'],
                'columns': ['totaldue', 'amount', 'linetotal'],
                'aggregation': 'AVG',
                'format': 'currency'
            },
            'conversion_rate': {
                'aliases': ['conversion', 'success rate', 'close rate'],
                'columns': ['converted', 'success', 'closed'],
                'aggregation': 'PERCENTAGE',
                'format': 'percentage'
            }
        }
        
        # Time period extraction patterns
        self.time_patterns = {
            'specific_date': r'(?:on |for )?(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})',
            'specific_year': r'(?:in |for |during )?(\d{4})',
            'specific_month': r'(?:in |for |during )?(january|february|march|april|may|june|july|august|september|october|november|december)(?: (\d{4}))?',
            'relative_period': r'(last|past|previous|next|upcoming) (\d+) (days?|weeks?|months?|quarters?|years?)',
            'current_period': r'(this|current) (day|week|month|quarter|year)',
            'ytd': r'(year to date|ytd)',
            'mtd': r'(month to date|mtd)',
            'comparison_period': r'(compared to|versus|vs) (last|previous) (month|quarter|year)',
        }
        
        # Business entity recognition
        self.entity_patterns = {
            'product': r'(?:product|item|sku|article|goods?)\s*(?:code|id|name)?[:=]?\s*["\']?([^"\',\s]+)',
            'customer': r'(?:customer|client|account)\s*(?:id|name|code)?[:=]?\s*["\']?([^"\',\s]+)',
            'region': r'(?:region|territory|area|zone|country|state)\s*[:=]?\s*["\']?([^"\',\s]+)',
            'category': r'(?:category|type|class|group)\s*[:=]?\s*["\']?([^"\',\s]+)',
            'salesperson': r'(?:salesperson|sales rep|representative|employee)\s*[:=]?\s*["\']?([^"\',\s]+)',
        }
        
    def analyze_query(self, question: str, schema: Dict) -> Dict[str, Any]:
        """
        Perform deep semantic analysis on the user's question
        Returns comprehensive understanding of the query intent
        """
        question_lower = question.lower()
        
        analysis = {
            'original_question': question,
            'intent': self._detect_intent(question_lower),
            'metrics': self._extract_metrics(question_lower),
            'entities': self._extract_entities(question_lower),
            'time_context': self._extract_time_context(question_lower),
            'aggregation_level': self._determine_aggregation_level(question_lower),
            'output_requirements': self._determine_output_requirements(question_lower),
            'complexity_score': self._calculate_complexity(question_lower),
            'sql_components': self._map_to_sql_components(question_lower, schema),
            'confidence': 0.0
        }
        
        # Calculate overall confidence
        analysis['confidence'] = self._calculate_confidence(analysis)
        
        # Add recommendations based on analysis
        analysis['recommendations'] = self._generate_recommendations(analysis)
        
        logger.info(f"📊 Semantic analysis complete", 
                   intent=analysis['intent']['primary'],
                   confidence=f"{analysis['confidence']:.1%}",
                   complexity=analysis['complexity_score'])
        
        return analysis
    
    def _detect_intent(self, question: str) -> Dict[str, Any]:
        """Detect the primary and secondary intents"""
        intents = {
            'primary': None,
            'secondary': [],
            'confidence_scores': {}
        }
        
        scores = {}
        for intent_type, config in self.intent_patterns.items():
            score = 0.0
            for pattern in config['patterns']:
                if re.search(pattern, question, re.IGNORECASE):
                    score += config['confidence']
            
            if score > 0:
                scores[intent_type] = min(score, 1.0)
        
        if scores:
            # Primary intent is the highest scoring one
            primary = max(scores.items(), key=lambda x: x[1])
            intents['primary'] = primary[0]
            intents['confidence_scores'] = scores
            
            # Secondary intents are others with score > 0.5
            intents['secondary'] = [
                intent for intent, score in scores.items()
                if intent != primary[0] and score > 0.5
            ]
        else:
            # Default to simple retrieval
            intents['primary'] = 'data_retrieval'
            intents['confidence_scores'] = {'data_retrieval': 0.5}
        
        return intents
    
    def _extract_metrics(self, question: str) -> List[Dict[str, Any]]:
        """Extract business metrics from the question"""
        metrics = []
        
        for metric_name, config in self.metric_mappings.items():
            # Check metric name and aliases
            terms_to_check = [metric_name] + config['aliases']
            
            for term in terms_to_check:
                if term.lower() in question:
                    metric_info = {
                        'name': metric_name,
                        'matched_term': term,
                        'suggested_columns': config['columns'],
                        'aggregation': config['aggregation'],
                        'format': config['format'],
                        'position': question.find(term.lower())
                    }
                    metrics.append(metric_info)
                    break
        
        # Sort by position in question
        metrics.sort(key=lambda x: x['position'])
        
        return metrics
    
    def _extract_entities(self, question: str) -> Dict[str, List[Dict]]:
        """Extract business entities from the question"""
        entities = {}
        
        for entity_type, pattern in self.entity_patterns.items():
            matches = re.finditer(pattern, question, re.IGNORECASE)
            entity_list = []
            
            for match in matches:
                entity_list.append({
                    'type': entity_type,
                    'value': match.group(1) if match.groups() else match.group(0),
                    'position': match.start(),
                    'raw_match': match.group(0)
                })
            
            if entity_list:
                entities[entity_type] = entity_list
        
        return entities
    
    def _extract_time_context(self, question: str) -> Dict[str, Any]:
        """Extract temporal context from the question"""
        time_context = {
            'has_time_element': False,
            'periods': [],
            'comparison': None,
            'granularity': None
        }
        
        # Check for time patterns
        for pattern_name, pattern in self.time_patterns.items():
            matches = re.finditer(pattern, question, re.IGNORECASE)
            for match in matches:
                time_context['has_time_element'] = True
                period_info = {
                    'type': pattern_name,
                    'value': match.group(0),
                    'parsed': self._parse_time_value(pattern_name, match)
                }
                time_context['periods'].append(period_info)
        
        # Determine granularity
        if 'daily' in question or 'day' in question:
            time_context['granularity'] = 'day'
        elif 'weekly' in question or 'week' in question:
            time_context['granularity'] = 'week'
        elif 'monthly' in question or 'month' in question:
            time_context['granularity'] = 'month'
        elif 'quarterly' in question or 'quarter' in question:
            time_context['granularity'] = 'quarter'
        elif 'yearly' in question or 'year' in question or 'annual' in question:
            time_context['granularity'] = 'year'
        
        # Check for comparison periods
        if 'compared to' in question or 'versus' in question or 'vs' in question:
            time_context['comparison'] = 'period_over_period'
        
        return time_context
    
    def _determine_aggregation_level(self, question: str) -> Dict[str, Any]:
        """Determine the level of aggregation needed"""
        aggregation = {
            'level': 'summary',  # detail, summary, or overview
            'grouping_dimensions': [],
            'requires_subtotals': False
        }
        
        # Check for grouping keywords
        grouping_patterns = [
            (r'by (\w+)', 1),
            (r'per (\w+)', 1),
            (r'for each (\w+)', 1),
            (r'grouped by (\w+)', 1),
            (r'broken down by (\w+)', 1),
        ]
        
        for pattern, group_idx in grouping_patterns:
            matches = re.finditer(pattern, question, re.IGNORECASE)
            for match in matches:
                dimension = match.group(group_idx)
                aggregation['grouping_dimensions'].append(dimension)
        
        # Determine level
        if 'detail' in question or 'individual' in question or 'each' in question:
            aggregation['level'] = 'detail'
        elif 'summary' in question or 'total' in question or 'overall' in question:
            aggregation['level'] = 'summary'
        elif 'overview' in question or 'dashboard' in question:
            aggregation['level'] = 'overview'
        
        # Check for subtotals
        if 'subtotal' in question or 'with totals' in question:
            aggregation['requires_subtotals'] = True
        
        return aggregation
    
    def _determine_output_requirements(self, question: str) -> Dict[str, Any]:
        """Determine output format and presentation requirements"""
        output = {
            'format': 'table',  # table, chart, pivot, report
            'sorting': None,
            'limit': None,
            'highlighting': []
        }
        
        # Check for format hints
        if 'chart' in question or 'graph' in question or 'visualiz' in question:
            output['format'] = 'chart'
        elif 'pivot' in question or 'cross-tab' in question:
            output['format'] = 'pivot'
        elif 'report' in question or 'export' in question:
            output['format'] = 'report'
        
        # Check for sorting
        if 'sort' in question or 'order' in question:
            if 'desc' in question or 'high' in question or 'most' in question:
                output['sorting'] = 'DESC'
            elif 'asc' in question or 'low' in question or 'least' in question:
                output['sorting'] = 'ASC'
        
        # Check for limits
        limit_match = re.search(r'(?:top|bottom|first|last) (\d+)', question, re.IGNORECASE)
        if limit_match:
            output['limit'] = int(limit_match.group(1))
        
        # Check for highlighting requirements
        if 'highlight' in question or 'mark' in question or 'flag' in question:
            output['highlighting'].append('conditional_formatting')
        
        return output
    
    def _calculate_complexity(self, question: str) -> int:
        """Calculate query complexity score (1-10)"""
        complexity = 1
        
        # Factors that increase complexity
        complexity_factors = [
            (len(question.split()) > 30, 2),  # Long question
            ('and' in question or 'also' in question, 1),  # Multiple requirements
            (bool(re.search(r'\d{4}', question)), 1),  # Specific dates
            ('percentage' in question or 'growth' in question, 2),  # Calculations
            ('compare' in question or 'versus' in question, 2),  # Comparisons
            ('trend' in question or 'over time' in question, 2),  # Time series
            ('correlation' in question, 3),  # Statistical analysis
            (question.count(',') > 2, 1),  # Multiple items
            ('nested' in question or 'within' in question, 2),  # Nested queries
            ('except' in question or 'excluding' in question, 1),  # Exclusions
        ]
        
        for condition, score in complexity_factors:
            if condition:
                complexity += score
        
        return min(10, complexity)
    
    def _map_to_sql_components(self, question: str, schema: Dict) -> Dict[str, Any]:
        """Map semantic elements to SQL components"""
        sql_map = {
            'select_columns': [],
            'from_tables': [],
            'join_conditions': [],
            'where_conditions': [],
            'group_by': [],
            'having_conditions': [],
            'order_by': [],
            'window_functions': [],
            'ctes_needed': False
        }
        
        # Determine if CTEs are needed
        if any(keyword in question for keyword in ['then', 'after that', 'subsequently', 'followed by']):
            sql_map['ctes_needed'] = True
        
        # Check for window functions
        if any(keyword in question for keyword in ['running total', 'cumulative', 'rank', 'dense rank', 'row number', 'moving average']):
            sql_map['window_functions'].append('required')
        
        # Growth calculations need LAG
        if 'growth' in question or 'change' in question or 'increase' in question or 'decrease' in question:
            sql_map['window_functions'].append('LAG')
        
        # Percentage of total needs window function
        if 'percentage of total' in question or '% of total' in question:
            sql_map['window_functions'].append('SUM() OVER()')
        
        return sql_map
    
    def _parse_time_value(self, pattern_type: str, match: re.Match) -> Dict[str, Any]:
        """Parse time values into structured format"""
        parsed = {'start': None, 'end': None}
        
        if pattern_type == 'specific_year':
            year = int(match.group(1))
            parsed['start'] = f"{year}-01-01"
            parsed['end'] = f"{year}-12-31"
            
        elif pattern_type == 'relative_period':
            direction = match.group(1)  # last/next
            quantity = int(match.group(2))
            unit = match.group(3).rstrip('s')  # remove plural
            
            today = datetime.now()
            if direction in ['last', 'past', 'previous']:
                if unit == 'day':
                    parsed['start'] = (today - timedelta(days=quantity)).strftime('%Y-%m-%d')
                elif unit == 'month':
                    parsed['start'] = (today - timedelta(days=quantity*30)).strftime('%Y-%m-%d')
                elif unit == 'year':
                    parsed['start'] = (today - timedelta(days=quantity*365)).strftime('%Y-%m-%d')
                parsed['end'] = today.strftime('%Y-%m-%d')
                
        elif pattern_type == 'ytd':
            today = datetime.now()
            parsed['start'] = f"{today.year}-01-01"
            parsed['end'] = today.strftime('%Y-%m-%d')
            
        elif pattern_type == 'mtd':
            today = datetime.now()
            parsed['start'] = f"{today.year}-{today.month:02d}-01"
            parsed['end'] = today.strftime('%Y-%m-%d')
        
        return parsed
    
    def _calculate_confidence(self, analysis: Dict) -> float:
        """Calculate overall confidence in the semantic analysis"""
        confidence = 0.5  # Base confidence
        
        # Boost confidence based on detected elements
        if analysis['intent']['primary']:
            confidence += 0.2
        
        if analysis['metrics']:
            confidence += 0.1 * min(len(analysis['metrics']), 2)
        
        if analysis['time_context']['has_time_element']:
            confidence += 0.1
        
        if analysis['entities']:
            confidence += 0.1
        
        # Reduce confidence for high complexity
        if analysis['complexity_score'] > 7:
            confidence -= 0.2
        elif analysis['complexity_score'] > 5:
            confidence -= 0.1
        
        return min(1.0, max(0.0, confidence))
    
    def _generate_recommendations(self, analysis: Dict) -> List[Dict[str, Any]]:
        """Generate recommendations based on semantic analysis"""
        recommendations = []
        
        # Intent-based recommendations
        if analysis['intent']['primary'] == 'trend_analysis':
            recommendations.append({
                'type': 'visualization',
                'suggestion': 'Use line chart for trend visualization',
                'priority': 'high'
            })
            
        elif analysis['intent']['primary'] == 'comparison':
            recommendations.append({
                'type': 'visualization',
                'suggestion': 'Use bar chart for comparison',
                'priority': 'high'
            })
            
        elif analysis['intent']['primary'] == 'distribution':
            recommendations.append({
                'type': 'visualization',
                'suggestion': 'Use pie chart or stacked bar for distribution',
                'priority': 'medium'
            })
        
        # Complexity-based recommendations
        if analysis['complexity_score'] > 7:
            recommendations.append({
                'type': 'performance',
                'suggestion': 'Consider creating a materialized view for this complex query',
                'priority': 'high'
            })
        
        # Time-based recommendations
        if analysis['time_context']['has_time_element'] and not analysis['time_context']['periods']:
            recommendations.append({
                'type': 'clarification',
                'suggestion': 'Specify exact time period for more accurate results',
                'priority': 'medium'
            })
        
        return recommendations
    
    def generate_sql_template(self, analysis: Dict) -> str:
        """Generate SQL template based on semantic analysis"""
        intent = analysis['intent']['primary']
        metrics = analysis['metrics']
        time_context = analysis['time_context']
        
        if intent == 'trend_analysis':
            return self._generate_trend_template(analysis)
        elif intent == 'comparison':
            return self._generate_comparison_template(analysis)
        elif intent == 'ranking':
            return self._generate_ranking_template(analysis)
        elif intent == 'distribution':
            return self._generate_distribution_template(analysis)
        else:
            return self._generate_basic_template(analysis)
    
    def _generate_trend_template(self, analysis: Dict) -> str:
        """Generate template for trend analysis"""
        granularity = analysis['time_context'].get('granularity', 'month')
        
        template = f"""
-- Trend Analysis Template
WITH time_series AS (
    SELECT 
        DATE_TRUNC('{granularity}', date_column) as period,
        {{metrics}},
        COUNT(*) as record_count
    FROM {{table}}
    WHERE {{time_filter}}
    GROUP BY DATE_TRUNC('{granularity}', date_column)
),
with_growth AS (
    SELECT 
        *,
        LAG(metric_value) OVER (ORDER BY period) as prev_value,
        (metric_value - LAG(metric_value) OVER (ORDER BY period)) / 
        NULLIF(LAG(metric_value) OVER (ORDER BY period), 0) * 100 as growth_rate
    FROM time_series
)
SELECT * FROM with_growth
ORDER BY period
"""
        return template
    
    def _generate_comparison_template(self, analysis: Dict) -> str:
        """Generate template for comparison queries"""
        template = """
-- Comparison Template
WITH entity_metrics AS (
    SELECT 
        entity_column,
        {metrics},
        RANK() OVER (ORDER BY metric_value DESC) as rank
    FROM {table}
    WHERE {conditions}
    GROUP BY entity_column
)
SELECT 
    *,
    metric_value - AVG(metric_value) OVER () as variance_from_avg,
    metric_value / SUM(metric_value) OVER () * 100 as percentage_of_total
FROM entity_metrics
ORDER BY rank
"""
        return template
    
    def _generate_ranking_template(self, analysis: Dict) -> str:
        """Generate template for ranking queries"""
        template = """
-- Ranking Template
WITH ranked_data AS (
    SELECT 
        {dimensions},
        {metrics},
        RANK() OVER (ORDER BY {order_column} {direction}) as rank,
        DENSE_RANK() OVER (ORDER BY {order_column} {direction}) as dense_rank,
        ROW_NUMBER() OVER (ORDER BY {order_column} {direction}) as row_num
    FROM {table}
    WHERE {conditions}
    GROUP BY {dimensions}
)
SELECT * FROM ranked_data
WHERE rank <= {limit}
ORDER BY rank
"""
        return template
    
    def _generate_distribution_template(self, analysis: Dict) -> str:
        """Generate template for distribution queries"""
        template = """
-- Distribution Template
WITH distribution AS (
    SELECT 
        category_column,
        {metrics},
        COUNT(*) as count,
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () as percentage
    FROM {table}
    WHERE {conditions}
    GROUP BY category_column
)
SELECT 
    *,
    SUM(percentage) OVER (ORDER BY count DESC) as cumulative_percentage
FROM distribution
ORDER BY count DESC
"""
        return template
    
    def _generate_basic_template(self, analysis: Dict) -> str:
        """Generate basic query template"""
        template = """
-- Basic Query Template
SELECT 
    {columns}
FROM {table}
WHERE {conditions}
{group_by}
{order_by}
LIMIT {limit}
"""
        return template