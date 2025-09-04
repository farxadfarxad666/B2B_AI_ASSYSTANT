"""
Schema-Aware Query Enhancer - Dynamic query improvement for ANY database
Works with any schema without hardcoding
"""

import re
from typing import Dict, List, Any, Optional, Tuple
import structlog

logger = structlog.get_logger()


class SchemaAwareEnhancer:
    """
    Enhances queries dynamically based on the ACTUAL database schema.
    No hardcoded table names or assumptions about database structure.
    """
    
    def __init__(self):
        # Pattern recognition for common business concepts
        # These map concepts to likely column patterns, NOT specific tables
        self.concept_patterns = {
            'temporal': {
                'indicators': ['monthly', 'yearly', 'daily', 'weekly', 'quarterly', 'time', 'trend'],
                'column_patterns': ['date', 'time', 'created', 'modified', 'timestamp', 'period'],
                'functions': ['DATE_TRUNC', 'EXTRACT', 'TO_CHAR']
            },
            'financial': {
                'indicators': ['revenue', 'sales', 'profit', 'cost', 'price', 'amount', 'total'],
                'column_patterns': ['amount', 'total', 'price', 'cost', 'value', 'sum', 'revenue', 'sales'],
                'aggregations': ['SUM', 'AVG', 'MIN', 'MAX']
            },
            'growth': {
                'indicators': ['growth', 'increase', 'decrease', 'change', 'trend', 'progression'],
                'requires': ['window_functions', 'lag_lead'],
                'pattern': 'LAG({metric}) OVER (ORDER BY {time_column})'
            },
            'ranking': {
                'indicators': ['top', 'bottom', 'best', 'worst', 'highest', 'lowest', 'rank'],
                'requires': ['window_functions', 'ordering'],
                'pattern': 'RANK() OVER (ORDER BY {metric} {direction})'
            },
            'comparison': {
                'indicators': ['compare', 'versus', 'vs', 'against', 'difference'],
                'requires': ['multiple_entities', 'calculations']
            },
            'percentage': {
                'indicators': ['percentage', 'percent', '%', 'portion', 'share'],
                'pattern': 'ROUND(({value} * 100.0 / {total})::numeric, 2)'
            }
        }
        
    def enhance_query_for_schema(
        self, 
        question: str, 
        base_sql: str,
        schema: Dict[str, Any]
    ) -> Tuple[str, Dict]:
        """
        Enhance a query based on the actual database schema
        No hardcoded assumptions about table/column names
        """
        enhancements = {
            'original_sql': base_sql,
            'enhanced_sql': base_sql,
            'improvements': [],
            'confidence': 0.0
        }
        
        if not base_sql or not schema:
            return base_sql, enhancements
        
        # Analyze what the question needs
        requirements = self._analyze_requirements(question)
        
        # Find relevant schema elements dynamically
        schema_elements = self._find_schema_elements(requirements, schema)
        
        # Apply enhancements based on requirements and available schema
        enhanced_sql = base_sql
        
        for requirement in requirements:
            if requirement['type'] == 'temporal_aggregation':
                enhanced_sql = self._add_temporal_aggregation(
                    enhanced_sql, 
                    requirement,
                    schema_elements
                )
                enhancements['improvements'].append('Added temporal aggregation')
                
            elif requirement['type'] == 'growth_calculation':
                enhanced_sql = self._add_growth_calculation(
                    enhanced_sql,
                    requirement,
                    schema_elements
                )
                enhancements['improvements'].append('Added growth calculation')
                
            elif requirement['type'] == 'percentage':
                enhanced_sql = self._add_percentage_calculation(
                    enhanced_sql,
                    requirement,
                    schema_elements
                )
                enhancements['improvements'].append('Added percentage calculation')
                
            elif requirement['type'] == 'ranking':
                enhanced_sql = self._add_ranking(
                    enhanced_sql,
                    requirement,
                    schema_elements
                )
                enhancements['improvements'].append('Added ranking')
        
        # Add safety features
        enhanced_sql = self._add_safety_features(enhanced_sql)
        
        enhancements['enhanced_sql'] = enhanced_sql
        enhancements['confidence'] = self._calculate_confidence(
            question,
            enhanced_sql,
            len(enhancements['improvements'])
        )
        
        return enhanced_sql, enhancements
    
    def _analyze_requirements(self, question: str) -> List[Dict]:
        """Analyze what the question requires without assuming schema"""
        requirements = []
        question_lower = question.lower()
        
        # Check for temporal requirements
        for indicator in self.concept_patterns['temporal']['indicators']:
            if indicator in question_lower:
                requirements.append({
                    'type': 'temporal_aggregation',
                    'granularity': self._extract_granularity(question_lower),
                    'needs_grouping': True
                })
                break
        
        # Check for growth/trend requirements
        for indicator in self.concept_patterns['growth']['indicators']:
            if indicator in question_lower:
                requirements.append({
                    'type': 'growth_calculation',
                    'needs_window_function': True,
                    'calculation': 'percentage_change'
                })
                break
        
        # Check for ranking requirements
        for indicator in self.concept_patterns['ranking']['indicators']:
            if indicator in question_lower:
                requirements.append({
                    'type': 'ranking',
                    'direction': 'DESC' if any(
                        x in question_lower for x in ['top', 'best', 'highest']
                    ) else 'ASC',
                    'limit': self._extract_limit(question_lower)
                })
                break
        
        # Check for percentage requirements
        for indicator in self.concept_patterns['percentage']['indicators']:
            if indicator in question_lower:
                requirements.append({
                    'type': 'percentage',
                    'calculation': 'portion_of_total'
                })
                break
        
        return requirements
    
    def _find_schema_elements(
        self, 
        requirements: List[Dict],
        schema: Dict
    ) -> Dict[str, Any]:
        """
        Dynamically find relevant schema elements based on requirements
        Works with ANY database schema
        """
        elements = {
            'date_columns': [],
            'numeric_columns': [],
            'id_columns': [],
            'tables': []
        }
        
        # Extract tables from schema
        tables = schema.get('tables', [])
        
        for table in tables:
            table_name = table.get('full_name', table.get('name', ''))
            columns = table.get('columns', [])
            
            elements['tables'].append(table_name)
            
            for column in columns:
                col_name = column.get('name', '')
                col_type = column.get('type', '').lower()
                
                # Find date/time columns dynamically
                if any(pattern in col_name.lower() 
                       for pattern in self.concept_patterns['temporal']['column_patterns']):
                    elements['date_columns'].append({
                        'table': table_name,
                        'column': col_name,
                        'full_name': f"{table_name}.{col_name}"
                    })
                
                # Find numeric columns dynamically
                if any(pattern in col_name.lower() 
                       for pattern in self.concept_patterns['financial']['column_patterns']):
                    elements['numeric_columns'].append({
                        'table': table_name,
                        'column': col_name,
                        'full_name': f"{table_name}.{col_name}"
                    })
                elif 'numeric' in col_type or 'decimal' in col_type or 'float' in col_type or 'int' in col_type:
                    elements['numeric_columns'].append({
                        'table': table_name,
                        'column': col_name,
                        'full_name': f"{table_name}.{col_name}"
                    })
                
                # Find ID columns
                if 'id' in col_name.lower() or column.get('is_primary_key'):
                    elements['id_columns'].append({
                        'table': table_name,
                        'column': col_name,
                        'full_name': f"{table_name}.{col_name}"
                    })
        
        return elements
    
    def _add_temporal_aggregation(
        self,
        sql: str,
        requirement: Dict,
        schema_elements: Dict
    ) -> str:
        """Add temporal aggregation dynamically based on found date columns"""
        if not schema_elements['date_columns']:
            logger.warning("No date columns found in schema for temporal aggregation")
            return sql
        
        # Use the first date column found (in real query it should be detected from SQL)
        date_col = schema_elements['date_columns'][0]['column']
        granularity = requirement.get('granularity', 'month')
        
        # Check if DATE_TRUNC is already present
        if 'DATE_TRUNC' in sql.upper():
            return sql
        
        # Try to intelligently add DATE_TRUNC to existing date column references
        # This is database-agnostic and works with any schema
        pattern = rf'(\b{date_col}\b)'
        replacement = f"DATE_TRUNC('{granularity}', {date_col})"
        
        # Only replace in SELECT and GROUP BY clauses
        sql_parts = sql.split('FROM')
        if len(sql_parts) > 1:
            select_part = sql_parts[0]
            rest = 'FROM'.join(sql_parts[1:])
            
            # Replace in SELECT
            select_part = re.sub(pattern, replacement, select_part, count=1)
            
            # Also add to GROUP BY if present
            if 'GROUP BY' in rest.upper():
                rest = re.sub(f'GROUP BY(.*)({date_col})', 
                             f"GROUP BY\\1DATE_TRUNC('{granularity}', {date_col})", 
                             rest, flags=re.IGNORECASE)
            
            sql = select_part + 'FROM' + rest
        
        return sql
    
    def _add_growth_calculation(
        self,
        sql: str,
        requirement: Dict,
        schema_elements: Dict
    ) -> str:
        """Add growth calculation using window functions - schema agnostic"""
        if 'LAG' in sql.upper():
            return sql  # Already has growth calculation
        
        # Wrap in CTE to add growth calculation
        # This works with ANY schema and ANY columns
        if 'WITH' not in sql.upper():
            # Find what's being aggregated (works with any column)
            agg_pattern = r'(SUM|AVG|COUNT|MAX|MIN)\(([^)]+)\)\s+(?:as\s+)?(\w+)?'
            agg_match = re.search(agg_pattern, sql, re.IGNORECASE)
            
            if agg_match:
                metric_alias = agg_match.group(3) or 'metric_value'
                
                # Find ordering column (date column if available)
                order_col = 'period'  # default
                if schema_elements['date_columns']:
                    # Try to find which date column is used in the query
                    for date_info in schema_elements['date_columns']:
                        if date_info['column'] in sql:
                            order_col = date_info['column']
                            break
                
                # Wrap original query and add growth calculation
                enhanced = f"""WITH base_data AS (
    {sql}
)
SELECT *,
    LAG({metric_alias}) OVER (ORDER BY {order_col}) as prev_{metric_alias},
    ROUND(
        (({metric_alias} - LAG({metric_alias}) OVER (ORDER BY {order_col})) * 100.0 / 
         NULLIF(LAG({metric_alias}) OVER (ORDER BY {order_col}), 0))::numeric,
        2
    ) as growth_percentage
FROM base_data
ORDER BY {order_col}"""
                return enhanced
        
        return sql
    
    def _add_percentage_calculation(
        self,
        sql: str,
        requirement: Dict,
        schema_elements: Dict
    ) -> str:
        """Add percentage calculation - works with any schema"""
        if '* 100' in sql or 'percentage' in sql.lower():
            return sql  # Already has percentage
        
        # Find aggregated metrics
        agg_pattern = r'(SUM|COUNT)\(([^)]+)\)\s+(?:as\s+)?(\w+)?'
        agg_match = re.search(agg_pattern, sql, re.IGNORECASE)
        
        if agg_match:
            agg_func = agg_match.group(1)
            agg_col = agg_match.group(2)
            alias = agg_match.group(3) or 'value'
            
            # Add percentage calculation using window function
            percentage_calc = f"""
    ROUND(
        ({agg_func}({agg_col}) * 100.0 / 
         SUM({agg_func}({agg_col})) OVER ())::numeric,
        2
    ) as {alias}_percentage"""
            
            # Insert after the original aggregation
            insert_pos = agg_match.end()
            sql = sql[:insert_pos] + ',' + percentage_calc + sql[insert_pos:]
        
        return sql
    
    def _add_ranking(
        self,
        sql: str,
        requirement: Dict,
        schema_elements: Dict
    ) -> str:
        """Add ranking - works with any schema"""
        if 'RANK()' in sql.upper() or 'ROW_NUMBER()' in sql.upper():
            return sql
        
        # Find what to rank by (any numeric column in SELECT)
        numeric_pattern = r'(SUM|AVG|COUNT|MAX|MIN)\(([^)]+)\)\s+(?:as\s+)?(\w+)?'
        numeric_match = re.search(numeric_pattern, sql, re.IGNORECASE)
        
        if numeric_match:
            metric_alias = numeric_match.group(3) or 'metric'
            direction = requirement.get('direction', 'DESC')
            
            # Add ranking
            ranking = f",\n    RANK() OVER (ORDER BY {metric_alias} {direction}) as rank"
            
            # Find where to insert (after SELECT clause)
            from_pos = sql.upper().find('FROM')
            if from_pos > 0:
                sql = sql[:from_pos].rstrip() + ranking + '\n' + sql[from_pos:]
            
            # Add LIMIT if specified
            limit = requirement.get('limit')
            if limit and 'LIMIT' not in sql.upper():
                sql += f'\nLIMIT {limit}'
        
        return sql
    
    def _add_safety_features(self, sql: str) -> str:
        """Add safety features that work with any database"""
        # Add NULLIF for division operations (universal SQL)
        division_pattern = r'(\w+)\s*/\s*(\w+)(?![\s)]*\))'
        
        def add_nullif(match):
            numerator = match.group(1)
            denominator = match.group(2)
            # Only add NULLIF if not already present
            if 'NULLIF' not in match.group(0):
                return f"{numerator} / NULLIF({denominator}, 0)"
            return match.group(0)
        
        sql = re.sub(division_pattern, add_nullif, sql)
        
        # Add LIMIT if missing (safety feature)
        if 'LIMIT' not in sql.upper():
            sql += '\nLIMIT 1000'
        
        return sql
    
    def _extract_granularity(self, question: str) -> str:
        """Extract time granularity from question"""
        if 'daily' in question or 'day' in question:
            return 'day'
        elif 'weekly' in question or 'week' in question:
            return 'week'
        elif 'monthly' in question or 'month' in question:
            return 'month'
        elif 'quarterly' in question or 'quarter' in question:
            return 'quarter'
        elif 'yearly' in question or 'year' in question:
            return 'year'
        return 'month'  # default
    
    def _extract_limit(self, question: str) -> Optional[int]:
        """Extract limit from question"""
        limit_match = re.search(r'top\s+(\d+)|bottom\s+(\d+)', question, re.IGNORECASE)
        if limit_match:
            return int(limit_match.group(1) or limit_match.group(2))
        return 10  # default
    
    def _calculate_confidence(self, question: str, sql: str, improvements: int) -> float:
        """Calculate confidence in the enhancement"""
        confidence = 0.5  # base
        
        # Check if key requirements are met
        question_lower = question.lower()
        sql_upper = sql.upper()
        
        if 'monthly' in question_lower and 'DATE_TRUNC' in sql_upper:
            confidence += 0.2
        
        if 'growth' in question_lower and 'LAG' in sql_upper:
            confidence += 0.2
        
        if 'percentage' in question_lower and '* 100' in sql:
            confidence += 0.15
        
        # Boost for improvements made
        confidence += min(0.15, improvements * 0.05)
        
        return min(1.0, confidence)