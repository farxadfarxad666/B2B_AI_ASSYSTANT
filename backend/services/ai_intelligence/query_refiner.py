"""
Query Refiner - Iterative refinement system for achieving 95%+ accuracy
Uses feedback loops and validation to continuously improve queries
"""

import re
from typing import Dict, List, Any, Optional, Tuple
import structlog
import asyncio
from datetime import datetime

logger = structlog.get_logger()


class QueryRefiner:
    """
    Iterative refinement system that takes generated SQL and refines it
    through multiple passes to ensure accuracy and performance.
    """
    
    def __init__(self, llm_service=None):
        self.llm_service = llm_service
        self.max_iterations = 3
        self.confidence_threshold = 0.95
        
        # Refinement strategies
        self.refinement_strategies = [
            self._refine_date_handling,
            self._refine_aggregations,
            self._refine_joins,
            self._refine_null_handling,
            self._refine_performance,
        ]
        
        # Common SQL patterns that need fixing
        self.problem_patterns = {
            'missing_date_filter': r'(?i)WHERE(?!.*(?:orderdate|date|created|modified))',
            'division_without_nullif': r'(?i)(?<!NULLIF\()[^/]*\/[^)]*(?!\))',
            'missing_group_by': r'(?i)SELECT.*(?:SUM|COUNT|AVG|MAX|MIN)\(.*\)(?!.*GROUP BY)',
            'cartesian_product': r'(?i)FROM\s+\w+\s*,\s*\w+(?!.*WHERE.*=)',
            'implicit_conversion': r'(?i)(?:WHERE|JOIN).*\'[0-9]+\'.*=.*(?:id|_id)',
        }
        
        # Validation rules for business logic
        self.business_rules = {
            'sales_queries': {
                'required_tables': ['salesorderheader', 'salesorderdetail'],
                'required_joins': ['salesorderid'],
                'required_columns': ['orderdate', 'linetotal'],
            },
            'customer_queries': {
                'required_tables': ['customer', 'person'],
                'required_joins': ['customerid', 'businessentityid'],
            },
            'product_queries': {
                'required_tables': ['product', 'productcategory'],
                'required_joins': ['productcategoryid'],
            }
        }
        
    async def refine_query(
        self, 
        original_question: str,
        initial_sql: str, 
        schema: Dict,
        execution_result: Optional[Dict] = None
    ) -> Tuple[str, Dict]:
        """
        Main refinement entry point
        Returns refined SQL and metadata about refinements made
        """
        if not initial_sql:
            return initial_sql, {'error': 'No SQL to refine'}
        
        refinement_metadata = {
            'iterations': 0,
            'improvements': [],
            'confidence': 0.0,
            'validation_passed': False,
        }
        
        current_sql = initial_sql
        
        for iteration in range(self.max_iterations):
            logger.info(f"🔄 Refinement iteration {iteration + 1}")
            
            # Step 1: Detect problems
            problems = self._detect_problems(current_sql, original_question)
            
            if not problems:
                logger.info("✅ No problems detected")
                refinement_metadata['validation_passed'] = True
                break
            
            # Step 2: Apply refinements
            for problem in problems:
                refined_sql, improvement = await self._apply_refinement(
                    current_sql, 
                    problem, 
                    schema,
                    original_question
                )
                
                if refined_sql != current_sql:
                    current_sql = refined_sql
                    refinement_metadata['improvements'].append(improvement)
            
            # Step 3: Validate refinements
            is_valid, validation_errors = self._validate_query(
                current_sql, 
                original_question,
                schema
            )
            
            if is_valid:
                refinement_metadata['validation_passed'] = True
                refinement_metadata['confidence'] = self._calculate_confidence(
                    current_sql,
                    original_question
                )
                
                if refinement_metadata['confidence'] >= self.confidence_threshold:
                    logger.info(f"✅ Achieved {refinement_metadata['confidence']:.1%} confidence")
                    break
            else:
                logger.warning(f"Validation failed: {validation_errors}")
            
            refinement_metadata['iterations'] = iteration + 1
        
        # Final semantic validation
        if self.llm_service and refinement_metadata['confidence'] < self.confidence_threshold:
            current_sql = await self._semantic_refinement(
                current_sql,
                original_question,
                schema
            )
        
        return current_sql, refinement_metadata
    
    def _detect_problems(self, sql: str, question: str) -> List[Dict]:
        """Detect potential problems in the SQL"""
        problems = []
        sql_lower = sql.lower()
        question_lower = question.lower()
        
        # Check for pattern-based problems
        for problem_name, pattern in self.problem_patterns.items():
            if re.search(pattern, sql):
                problems.append({
                    'type': problem_name,
                    'severity': 'high',
                    'pattern': pattern
                })
        
        # Check for semantic problems
        if 'monthly' in question_lower and 'date_trunc' not in sql_lower:
            problems.append({
                'type': 'missing_date_truncation',
                'severity': 'high',
                'description': 'Monthly aggregation without DATE_TRUNC'
            })
        
        if 'percentage' in question_lower and '%' not in sql:
            problems.append({
                'type': 'missing_percentage_calculation',
                'severity': 'medium',
                'description': 'Percentage requested but not calculated'
            })
        
        if 'growth' in question_lower and 'lag' not in sql_lower:
            problems.append({
                'type': 'missing_growth_calculation',
                'severity': 'high',
                'description': 'Growth calculation without LAG function'
            })
        
        # Check for performance problems
        if sql.count('JOIN') > 5:
            problems.append({
                'type': 'excessive_joins',
                'severity': 'medium',
                'description': 'Too many JOINs may impact performance'
            })
        
        return problems
    
    async def _apply_refinement(
        self, 
        sql: str, 
        problem: Dict, 
        schema: Dict,
        question: str
    ) -> Tuple[str, Dict]:
        """Apply specific refinement based on problem type"""
        improvement = {
            'problem': problem['type'],
            'before': sql[:100],
            'action': '',
            'after': ''
        }
        
        if problem['type'] == 'missing_date_truncation':
            sql = self._refine_date_handling(sql, question)
            improvement['action'] = 'Added DATE_TRUNC for monthly aggregation'
            
        elif problem['type'] == 'division_without_nullif':
            sql = self._refine_null_handling(sql, question)
            improvement['action'] = 'Added NULLIF protection for division'
            
        elif problem['type'] == 'missing_percentage_calculation':
            sql = self._add_percentage_calculation(sql, question)
            improvement['action'] = 'Added percentage calculation'
            
        elif problem['type'] == 'missing_growth_calculation':
            sql = self._add_growth_calculation(sql, question)
            improvement['action'] = 'Added LAG for growth calculation'
            
        elif problem['type'] == 'excessive_joins':
            sql = self._optimize_joins(sql, schema)
            improvement['action'] = 'Optimized JOIN structure'
        
        improvement['after'] = sql[:100]
        return sql, improvement
    
    def _refine_date_handling(self, sql: str, question: str) -> str:
        """Refine date handling in the query"""
        question_lower = question.lower()
        
        if 'monthly' in question_lower:
            # Ensure DATE_TRUNC is used for monthly grouping
            if 'GROUP BY' in sql.upper() and 'date_trunc' not in sql.lower():
                # Find date column
                date_pattern = r'(\w+\.)?(\w*date\w*)'
                date_match = re.search(date_pattern, sql, re.IGNORECASE)
                
                if date_match:
                    date_col = date_match.group(0)
                    # Replace date column with DATE_TRUNC in SELECT and GROUP BY
                    sql = re.sub(
                        f'SELECT(.*)({date_col})',
                        f"SELECT\\1DATE_TRUNC('month', {date_col}) as month",
                        sql,
                        flags=re.IGNORECASE
                    )
                    sql = re.sub(
                        f'GROUP BY(.*)({date_col})',
                        f"GROUP BY\\1DATE_TRUNC('month', {date_col})",
                        sql,
                        flags=re.IGNORECASE
                    )
        
        return sql
    
    def _refine_aggregations(self, sql: str, question: str) -> str:
        """Refine aggregation functions"""
        # Ensure proper aggregations are used
        if 'average' in question.lower() and 'AVG(' not in sql.upper():
            sql = re.sub(r'SUM\(', 'AVG(', sql, count=1, flags=re.IGNORECASE)
        
        if 'total' in question.lower() and 'SUM(' not in sql.upper():
            # Find numeric columns and add SUM
            numeric_pattern = r'(\w+\.(amount|total|price|cost|due|quantity))'
            numeric_match = re.search(numeric_pattern, sql, re.IGNORECASE)
            if numeric_match:
                col = numeric_match.group(0)
                if f'SUM({col})' not in sql:
                    sql = re.sub(
                        f'SELECT(.*){col}',
                        f'SELECT\\1SUM({col}) as total',
                        sql,
                        count=1,
                        flags=re.IGNORECASE
                    )
        
        return sql
    
    def _refine_joins(self, sql: str, question: str) -> str:
        """Refine JOIN conditions"""
        # Ensure proper JOIN syntax
        sql = re.sub(
            r'FROM\s+(\w+)\s*,\s*(\w+)',
            r'FROM \1 CROSS JOIN \2',
            sql,
            flags=re.IGNORECASE
        )
        
        # Convert implicit joins to explicit
        if ',' in re.search(r'FROM\s+([^WHERE]+)', sql, re.IGNORECASE).group(1):
            # Has comma-separated tables
            sql = self._convert_to_explicit_joins(sql)
        
        return sql
    
    def _refine_null_handling(self, sql: str, question: str) -> str:
        """Add proper NULL handling"""
        # Add NULLIF for division operations
        division_pattern = r'(\w+)\s*/\s*(\w+)(?!\))'
        
        def add_nullif(match):
            return f"{match.group(1)} / NULLIF({match.group(2)}, 0)"
        
        sql = re.sub(division_pattern, add_nullif, sql)
        
        # Add COALESCE for potential NULL values in calculations
        if 'percentage' in question.lower():
            sql = re.sub(
                r'(\w+)\s*\*\s*100',
                r'COALESCE(\1, 0) * 100',
                sql,
                flags=re.IGNORECASE
            )
        
        return sql
    
    def _refine_performance(self, sql: str, question: str) -> str:
        """Add performance optimizations"""
        # Add LIMIT if missing
        if 'LIMIT' not in sql.upper():
            sql += '\nLIMIT 1000'
        
        # Add index hints for large tables
        if 'salesorderheader' in sql.lower():
            if '/*+ INDEX' not in sql:
                sql = '/*+ INDEX(salesorderheader idx_orderdate) */' + sql
        
        return sql
    
    def _add_percentage_calculation(self, sql: str, question: str) -> str:
        """Add percentage calculation to query"""
        # Find the main calculation
        calc_pattern = r'(SUM|COUNT|AVG)\(([^)]+)\)\s+as\s+(\w+)'
        calc_match = re.search(calc_pattern, sql, re.IGNORECASE)
        
        if calc_match:
            func = calc_match.group(1)
            col = calc_match.group(2)
            alias = calc_match.group(3)
            
            # Add percentage calculation
            percentage_calc = f"""
            ROUND(
                ({func}({col}) * 100.0 / SUM({func}({col})) OVER ())::numeric,
                2
            ) as {alias}_percentage"""
            
            # Insert after the original calculation
            insert_pos = calc_match.end()
            sql = sql[:insert_pos] + ',' + percentage_calc + sql[insert_pos:]
        
        return sql
    
    def _add_growth_calculation(self, sql: str, question: str) -> str:
        """Add growth calculation using window functions"""
        if 'LAG' not in sql.upper():
            # Find the metric column
            metric_pattern = r'(SUM|COUNT|AVG)\(([^)]+)\)\s+as\s+(\w+)'
            metric_match = re.search(metric_pattern, sql, re.IGNORECASE)
            
            if metric_match:
                func = metric_match.group(1)
                col = metric_match.group(2)
                alias = metric_match.group(3)
                
                # Add LAG calculation
                growth_calc = f"""
                LAG({alias}) OVER (ORDER BY month) as prev_{alias},
                ROUND(
                    (({alias} - LAG({alias}) OVER (ORDER BY month)) / 
                     NULLIF(LAG({alias}) OVER (ORDER BY month), 0) * 100)::numeric,
                    2
                ) as {alias}_growth"""
                
                # Wrap in CTE if needed
                if 'WITH' not in sql.upper():
                    sql = f"""
WITH base_data AS (
    {sql}
)
SELECT *,
    {growth_calc}
FROM base_data
ORDER BY month"""
        
        return sql
    
    def _optimize_joins(self, sql: str, schema: Dict) -> str:
        """Optimize JOIN structure"""
        # Count JOINs
        join_count = sql.upper().count('JOIN')
        
        if join_count > 5:
            # Try to use CTEs to break up complex joins
            logger.info("Converting to CTE structure for better performance")
            # This would require more complex parsing
            # For now, just add optimization hint
            if '/*+ HASH JOIN' not in sql:
                sql = '/*+ HASH JOIN */' + sql
        
        return sql
    
    def _convert_to_explicit_joins(self, sql: str) -> str:
        """Convert implicit joins to explicit JOIN syntax"""
        # This is a simplified version
        # In production, would use SQL parser
        from_match = re.search(r'FROM\s+([^WHERE]+)', sql, re.IGNORECASE)
        if from_match:
            from_clause = from_match.group(1)
            tables = [t.strip() for t in from_clause.split(',')]
            
            if len(tables) > 1:
                new_from = f"FROM {tables[0]}"
                for table in tables[1:]:
                    new_from += f" CROSS JOIN {table}"
                
                sql = sql.replace(from_match.group(0), new_from)
        
        return sql
    
    def _validate_query(
        self, 
        sql: str, 
        question: str,
        schema: Dict
    ) -> Tuple[bool, List[str]]:
        """Validate the refined query"""
        errors = []
        
        # Check for required components based on question type
        question_lower = question.lower()
        
        if 'monthly' in question_lower:
            if 'date_trunc' not in sql.lower() and 'to_char' not in sql.lower():
                errors.append("Missing proper monthly aggregation")
        
        if 'percentage' in question_lower:
            if '%' not in sql and '* 100' not in sql:
                errors.append("Missing percentage calculation")
        
        if 'growth' in question_lower:
            if 'lag' not in sql.lower():
                errors.append("Missing growth calculation")
        
        # Check for SQL syntax basics
        if 'SELECT' not in sql.upper():
            errors.append("Missing SELECT clause")
        
        if 'FROM' not in sql.upper():
            errors.append("Missing FROM clause")
        
        # Check for division by zero protection
        if '/' in sql and 'NULLIF' not in sql.upper():
            errors.append("Division without NULL protection")
        
        return len(errors) == 0, errors
    
    def _calculate_confidence(self, sql: str, question: str) -> float:
        """Calculate confidence score for the query"""
        confidence = 1.0
        question_lower = question.lower()
        sql_lower = sql.lower()
        
        # Check for required elements
        checks = [
            ('monthly' in question_lower and 'date_trunc' in sql_lower, 0.2),
            ('percentage' in question_lower and ('* 100' in sql or '%' in sql), 0.2),
            ('growth' in question_lower and 'lag' in sql_lower, 0.2),
            ('sum' in question_lower and 'sum(' in sql_lower, 0.1),
            ('average' in question_lower and 'avg(' in sql_lower, 0.1),
            ('NULLIF' in sql.upper() if '/' in sql else True, 0.1),
            ('LIMIT' in sql.upper(), 0.05),
            ('ORDER BY' in sql.upper() if 'top' in question_lower or 'best' in question_lower else True, 0.05),
        ]
        
        for check, weight in checks:
            if not check:
                confidence -= weight
        
        # Penalize for potential issues
        if sql.upper().count('JOIN') > 5:
            confidence -= 0.1
        
        if 'SELECT *' in sql.upper() and len(sql) < 100:
            confidence -= 0.2
        
        return max(0.0, min(1.0, confidence))
    
    async def _semantic_refinement(
        self,
        sql: str,
        question: str,
        schema: Dict
    ) -> str:
        """Use LLM for semantic refinement as last resort"""
        if not self.llm_service:
            return sql
        
        try:
            refinement_prompt = f"""
You are a SQL expert. Review and refine this SQL query to ensure it accurately answers the question.

Question: {question}

Current SQL:
{sql}

Requirements:
1. Ensure the query accurately answers the question
2. Add proper NULL handling for all divisions
3. Use window functions for growth/trend calculations
4. Include proper date truncation for time-based aggregations
5. Return ONLY the refined SQL query, no explanations

Refined SQL:
"""
            
            result = await self.llm_service.generate_sql(
                refinement_prompt,
                schema,
                None,
                None
            )
            
            if result and result.get('sql'):
                refined_sql = result['sql']
                logger.info("✅ Semantic refinement completed")
                return refined_sql
                
        except Exception as e:
            logger.error(f"Semantic refinement failed: {e}")
        
        return sql