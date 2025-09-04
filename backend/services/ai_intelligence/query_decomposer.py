"""
Query Decomposer - Breaks complex queries into manageable sub-queries
For business-critical accuracy in data analysis
"""

import re
from typing import List, Dict, Any, Tuple, Optional
import structlog

logger = structlog.get_logger()


class QueryDecomposer:
    """
    Decomposes complex queries into smaller, manageable sub-queries
    that can be processed individually and then combined.
    """
    
    def __init__(self):
        self.decomposition_patterns = {
            'temporal_aggregation': r'(monthly|yearly|daily|weekly|quarterly)',
            'comparison': r'(compare|versus|vs|against|difference)',
            'calculation': r'(percentage|growth|increase|decrease|change|rate)',
            'ranking': r'(best|worst|top|bottom|highest|lowest)',
            'multiple_metrics': r'(and|also|with|including|plus)',
        }
        
        self.metric_keywords = {
            'revenue': ['revenue', 'sales', 'income', 'earnings'],
            'orders': ['orders', 'transactions', 'purchases'],
            'average': ['average', 'avg', 'mean'],
            'count': ['number', 'count', 'quantity', 'total'],
            'growth': ['growth', 'increase', 'decrease', 'change'],
        }
    
    def should_decompose(self, question: str) -> bool:
        """
        Determine if a query is complex enough to require decomposition
        """
        question_lower = question.lower()
        
        # Count complexity indicators
        complexity_score = 0
        
        # Check for multiple time-based requirements
        if re.search(r'month.*month|year.*year', question_lower):
            complexity_score += 2
            
        # Check for multiple metrics
        metrics_found = sum(1 for metric in self.metric_keywords.values() 
                          for keyword in metric if keyword in question_lower)
        if metrics_found >= 3:
            complexity_score += 2
            
        # Check for calculations
        if any(calc in question_lower for calc in ['percentage', 'growth', 'rate']):
            complexity_score += 1
            
        # Check for comparisons
        if any(comp in question_lower for comp in ['compare', 'best', 'worst']):
            complexity_score += 1
            
        # Check query length
        if len(question.split()) > 20:
            complexity_score += 1
            
        logger.debug(f"Query complexity score: {complexity_score}")
        return complexity_score >= 3
    
    def decompose_query(self, question: str) -> List[Dict[str, Any]]:
        """
        Break down a complex query into sub-queries
        Returns a list of sub-query specifications
        """
        question_lower = question.lower()
        sub_queries = []
        
        # Extract time period
        time_period = self._extract_time_period(question_lower)
        
        # Extract metrics requested
        metrics = self._extract_metrics(question_lower)
        
        # Check if comparison is needed
        needs_comparison = self._needs_comparison(question_lower)
        
        # Check if ranking is needed
        needs_ranking = self._needs_ranking(question_lower)
        
        # Create base data query
        if metrics:
            # Query 1: Get base data with all metrics
            base_query = {
                'id': 'base_data',
                'type': 'data_retrieval',
                'description': f"Get {', '.join(metrics)} for {time_period}",
                'metrics': metrics,
                'time_period': time_period,
                'dependencies': []
            }
            sub_queries.append(base_query)
            
            # Query 2: If growth/percentage calculation needed
            if any(calc in question_lower for calc in ['growth', 'percentage', 'change']):
                calc_query = {
                    'id': 'calculations',
                    'type': 'calculation',
                    'description': f"Calculate growth percentages and changes",
                    'calculation_type': 'growth_percentage',
                    'dependencies': ['base_data']
                }
                sub_queries.append(calc_query)
            
            # Query 3: If ranking needed
            if needs_ranking:
                ranking_query = {
                    'id': 'ranking',
                    'type': 'ranking',
                    'description': f"Identify best and worst performing periods",
                    'ranking_criteria': metrics[0] if metrics else 'value',
                    'dependencies': ['base_data', 'calculations'] if 'calculations' in [q['id'] for q in sub_queries] else ['base_data']
                }
                sub_queries.append(ranking_query)
        
        logger.info(f"Decomposed query into {len(sub_queries)} sub-queries")
        return sub_queries
    
    def _extract_time_period(self, question: str) -> str:
        """Extract time period from question"""
        # Look for year
        year_match = re.search(r'(20\d{2}|19\d{2})', question)
        year = year_match.group(1) if year_match else 'current year'
        
        # Look for granularity
        if 'monthly' in question or 'month' in question:
            return f"monthly data for {year}"
        elif 'yearly' in question or 'year' in question:
            return f"yearly data"
        elif 'daily' in question:
            return f"daily data for {year}"
        elif 'quarterly' in question:
            return f"quarterly data for {year}"
        
        return year
    
    def _extract_metrics(self, question: str) -> List[str]:
        """Extract requested metrics from question"""
        metrics = []
        
        if any(word in question for word in ['revenue', 'sales', 'income']):
            metrics.append('total_revenue')
        
        if any(word in question for word in ['orders', 'transactions']):
            metrics.append('order_count')
        
        if any(word in question for word in ['average', 'avg']):
            metrics.append('average_value')
        
        if 'customer' in question:
            metrics.append('customer_metrics')
        
        if 'product' in question:
            metrics.append('product_metrics')
            
        return metrics
    
    def _needs_comparison(self, question: str) -> bool:
        """Check if comparison is needed"""
        comparison_words = ['compare', 'versus', 'vs', 'against', 'difference']
        return any(word in question for word in comparison_words)
    
    def _needs_ranking(self, question: str) -> bool:
        """Check if ranking is needed"""
        ranking_words = ['best', 'worst', 'top', 'bottom', 'highest', 'lowest']
        return any(word in question for word in ranking_words)
    
    def generate_sub_query_prompt(self, sub_query: Dict[str, Any], schema: Any) -> str:
        """
        Generate a specific prompt for a sub-query
        This creates smaller, focused prompts that won't overwhelm the LLM
        """
        query_type = sub_query['type']
        
        if query_type == 'data_retrieval':
            return self._generate_data_retrieval_prompt(sub_query, schema)
        elif query_type == 'calculation':
            return self._generate_calculation_prompt(sub_query)
        elif query_type == 'ranking':
            return self._generate_ranking_prompt(sub_query)
        
        return ""
    
    def _generate_data_retrieval_prompt(self, sub_query: Dict, schema: Any) -> str:
        """Generate prompt for data retrieval"""
        metrics = sub_query.get('metrics', [])
        time_period = sub_query.get('time_period', '')
        
        prompt = f"""Generate a SQL query to retrieve {', '.join(metrics)} {time_period}.
        
Focus on:
- Accurate date filtering
- Proper aggregation
- Correct joins between tables
- Use appropriate GROUP BY for time periods

Return only the SQL query for getting the raw data."""
        
        return prompt
    
    def _generate_calculation_prompt(self, sub_query: Dict) -> str:
        """Generate prompt for calculations"""
        calc_type = sub_query.get('calculation_type', '')
        
        if calc_type == 'growth_percentage':
            return """Add month-over-month growth percentage calculation using window functions.
Use LAG() to get previous period value and calculate percentage change."""
        
        return ""
    
    def _generate_ranking_prompt(self, sub_query: Dict) -> str:
        """Generate prompt for ranking"""
        criteria = sub_query.get('ranking_criteria', '')
        
        return f"""Identify the best and worst performing periods based on {criteria}.
Use window functions or subqueries to rank and identify top/bottom performers."""