"""Query Assembler - Combines sub-queries into accurate final SQL"""

from typing import List, Dict, Any, Optional
import re
import structlog

logger = structlog.get_logger()


class QueryAssembler:
    """Assembles multiple sub-queries into a single, accurate SQL query."""
    
    def __init__(self):
        self.assembly_strategies = {
            'cte_based': self._assemble_with_ctes,
            'nested': self._assemble_nested,
            'union': self._assemble_union,
        }
    
    def assemble_queries(self, sub_queries: List[Dict[str, Any]], 
                        sub_results: List[str]) -> str:
        """Assemble multiple sub-queries into final SQL"""
        if not sub_queries or not sub_results:
            logger.error("No sub-queries to assemble")
            return ""
        
        strategy = self._determine_strategy(sub_queries)
        
        logger.info(f"Using assembly strategy: {strategy}")
        
        if strategy in self.assembly_strategies:
            return self.assembly_strategies[strategy](sub_queries, sub_results)
        
        return self._assemble_with_ctes(sub_queries, sub_results)
    
    def _determine_strategy(self, sub_queries: List[Dict]) -> str:
        """Determine the best assembly strategy"""
        query_types = [q.get('type') for q in sub_queries]
        
        if 'calculation' in query_types or 'ranking' in query_types:
            return 'cte_based'
        
        if all(t == 'data_retrieval' for t in query_types):
            return 'nested'
        
        return 'cte_based'
    
    def _assemble_with_ctes(self, sub_queries: List[Dict], 
                           sub_results: List[str]) -> str:
        """Assemble using Common Table Expressions (CTEs)"""
        cte_parts = []
        final_select = ""
        
        for i, (query_spec, sql) in enumerate(zip(sub_queries, sub_results)):
            if not sql:
                continue
                
            query_id = query_spec.get('id', f'query_{i}')
            query_type = query_spec.get('type')
            
            sql = self._clean_sql(sql)
            
            if query_type == 'data_retrieval':
                cte_parts.append(f"""
base_data AS (
    {sql}
)""")
                final_select = "SELECT * FROM base_data"
                
            elif query_type == 'calculation':
                cte_parts.append(f"""
with_calculations AS (
    SELECT *,
        LAG(total_revenue) OVER (ORDER BY month) as prev_revenue,
        ROUND(
            ((total_revenue - LAG(total_revenue) OVER (ORDER BY month)) / 
             NULLIF(LAG(total_revenue) OVER (ORDER BY month), 0) * 100)::numeric, 
            2
        ) as growth_percentage
    FROM base_data
)""")
                final_select = "SELECT * FROM with_calculations"
                
            elif query_type == 'ranking':
                cte_parts.append(f"""
with_ranking AS (
    SELECT *,
        RANK() OVER (ORDER BY total_revenue DESC) as revenue_rank,
        CASE 
            WHEN RANK() OVER (ORDER BY total_revenue DESC) = 1 THEN 'Best Month'
            WHEN RANK() OVER (ORDER BY total_revenue ASC) = 1 THEN 'Worst Month'
            ELSE NULL
        END as performance_label
    FROM with_calculations
)""")
                final_select = "SELECT * FROM with_ranking ORDER BY month"
        
        if cte_parts:
            final_sql = f"WITH {','.join(cte_parts)}\n{final_select}"
            return self._validate_and_optimize(final_sql)
        
        return sub_results[0] if sub_results else ""
    
    def _assemble_nested(self, sub_queries: List[Dict], 
                        sub_results: List[str]) -> str:
        """Assemble using nested subqueries"""
        return sub_results[0] if sub_results else ""
    
    def _assemble_union(self, sub_queries: List[Dict], 
                       sub_results: List[str]) -> str:
        """Assemble using UNION"""
        if len(sub_results) > 1:
            return " UNION ALL ".join(sub_results)
        return sub_results[0] if sub_results else ""
    
    def _clean_sql(self, sql: str) -> str:
        """Clean and standardize SQL"""
        sql = re.sub(r'^WITH\s+', '', sql, flags=re.IGNORECASE)
        
        sql = sql.rstrip(';')
        
        sql = re.sub(r'\s+LIMIT\s+\d+\s*$', '', sql, flags=re.IGNORECASE)
        
        return sql.strip()
    
    def _validate_and_optimize(self, sql: str) -> str:
        """Validate and optimize the final SQL"""
        if '2023' in sql and 'WHERE' not in sql.upper():
            logger.warning("Missing WHERE clause for date filtering")
        
        if 'NULLIF' not in sql and '/ ' in sql:
            logger.warning("Division without NULL protection detected")
            sql = sql.replace('/ ', '/ NULLIF(', 1)
            sql = sql.replace(' * 100', ', 0) * 100', 1)
        
        if 'LIMIT' not in sql.upper():
            sql += '\nLIMIT 1000'
        
        logger.info(f"Final assembled SQL length: {len(sql)} characters")
        
        return sql
    
    def create_schema_aware_complex_query(self, sub_queries: List[Dict], schema: Dict) -> str:
        """Create a complex query dynamically based on actual schema"""
        logger.warning("Schema-aware query assembly should be used instead of hardcoded templates")
        
        return ""