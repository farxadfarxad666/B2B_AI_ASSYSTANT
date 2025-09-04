import asyncio
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import json
from collections import defaultdict, deque
import sqlparse
from difflib import SequenceMatcher
import numpy as np
import structlog

logger = structlog.get_logger()

class QueryError:
    """Represents a query error with metadata"""
    def __init__(self, error_type: str, message: str, query: str, position: int = None):
        self.error_type = error_type
        self.message = message
        self.query = query
        self.position = position
        self.timestamp = datetime.now()

class SelfHealingQueryEngine:
    """
    Advanced self-healing query system with automatic error correction.
    Learns from errors and automatically fixes common issues.
    """
    
    def __init__(self):
        self.error_patterns = self._initialize_error_patterns()
        self.correction_history = deque(maxlen=5000)
        self.success_cache = {}
        self.failure_patterns = defaultdict(list)
        self.healing_strategies = self._initialize_healing_strategies()
        self.schema_cache = {}
        self.column_mappings = defaultdict(dict)
        self.learned_corrections = defaultdict(list)
        
    def _initialize_error_patterns(self) -> Dict:
        """Initialize common error patterns and their fixes"""
        return {
            'syntax_errors': {
                r"syntax error at or near \"(\w+)\"": self._fix_syntax_error,
                r"missing FROM-clause entry": self._fix_missing_from,
                r"column .* does not exist": self._fix_column_not_found,
                r"table .* does not exist": self._fix_table_not_found,
                r"function .* does not exist": self._fix_function_not_found,
                r"operator does not exist": self._fix_operator_error,
                r"invalid input syntax": self._fix_invalid_syntax
            },
            'semantic_errors': {
                r"column .* must appear in the GROUP BY": self._fix_groupby_error,
                r"aggregate functions are not allowed": self._fix_aggregate_error,
                r"subquery returns more than one row": self._fix_subquery_error,
                r"division by zero": self._fix_division_by_zero,
                r"data type mismatch": self._fix_type_mismatch
            },
            'performance_errors': {
                r"query timeout": self._optimize_slow_query,
                r"out of memory": self._reduce_memory_usage,
                r"too many rows": self._add_limit_clause
            },
            'permission_errors': {
                r"permission denied": self._handle_permission_error,
                r"access denied": self._handle_access_denied
            }
        }
    
    def _initialize_healing_strategies(self) -> Dict:
        """Initialize healing strategies for different error types"""
        return {
            'typo_correction': {
                'enabled': True,
                'max_distance': 2,
                'confidence_threshold': 0.8
            },
            'schema_inference': {
                'enabled': True,
                'use_cache': True,
                'refresh_interval': 3600
            },
            'query_rewriting': {
                'enabled': True,
                'max_attempts': 3,
                'strategies': ['simplify', 'decompose', 'optimize']
            },
            'fallback': {
                'enabled': True,
                'strategies': ['relax_constraints', 'use_approximate', 'sample_data']
            }
        }
    
    async def heal_query(self, query: str, error: str, schema: Dict = None) -> Tuple[str, Dict]:
        """
        Main method to heal a broken query
        """
        logger.info("🔧 Starting query self-healing", error_preview=error[:100])
        healing_result = {
            'original_query': query,
            'error': error,
            'healed_query': None,
            'corrections_applied': [],
            'confidence': 0,
            'strategy_used': None,
            'success': False,
            'iterations': 0
        }
        
        # Update schema cache if provided
        if schema:
            self.schema_cache = schema
        
        # Try to heal the query
        max_iterations = 5
        current_query = query
        current_error = error
        
        for iteration in range(max_iterations):
            healing_result['iterations'] = iteration + 1
            
            # Identify error type
            error_type = self._identify_error_type(current_error)
            
            if not error_type:
                # Try generic healing strategies
                current_query = await self._apply_generic_healing(current_query, current_error)
            else:
                # Apply specific healing strategy
                current_query = await self._apply_specific_healing(
                    current_query, current_error, error_type
                )
            
            # Validate the healed query
            validation_result = await self._validate_query(current_query)
            
            if validation_result['valid']:
                healing_result['healed_query'] = current_query
                healing_result['success'] = True
                healing_result['confidence'] = validation_result['confidence']
                break
            else:
                current_error = validation_result.get('error', '')
                healing_result['corrections_applied'].append({
                    'iteration': iteration + 1,
                    'correction': validation_result.get('correction_type', 'unknown'),
                    'details': validation_result.get('details', '')
                })
        
        # Learn from this healing attempt
        self._learn_from_healing(healing_result)
        
        # Cache successful healing
        if healing_result['success']:
            cache_key = self._get_cache_key(query, error)
            self.success_cache[cache_key] = healing_result
        
        return healing_result['healed_query'] or query, healing_result
    
    def _identify_error_type(self, error: str) -> Optional[str]:
        """Identify the type of error from error message"""
        error_lower = error.lower()
        
        for error_category, patterns in self.error_patterns.items():
            for pattern in patterns:
                if re.search(pattern, error_lower):
                    return error_category
        
        return None
    
    async def _apply_specific_healing(self, query: str, error: str, error_type: str) -> str:
        """Apply specific healing strategy based on error type"""
        if error_type in self.error_patterns:
            for pattern, fix_function in self.error_patterns[error_type].items():
                if re.search(pattern, error.lower()):
                    return await fix_function(query, error)
        
        return query
    
    async def _apply_generic_healing(self, query: str, error: str) -> str:
        """Apply generic healing strategies when specific pattern not found"""
        strategies = [
            self._fix_common_typos,
            self._normalize_query_structure,
            self._infer_missing_elements,
            self._simplify_complex_query
        ]
        
        healed_query = query
        for strategy in strategies:
            try:
                healed_query = await strategy(healed_query, error)
                # Test if the strategy improved the query
                if healed_query != query:
                    return healed_query
            except:
                continue
        
        return healed_query
    
    async def _fix_syntax_error(self, query: str, error: str) -> str:
        """Fix common syntax errors"""
        # Fix missing commas
        query = re.sub(r'SELECT\s+(\w+)\s+(\w+)\s+FROM', r'SELECT \1, \2 FROM', query)
        
        # Fix missing quotes
        query = re.sub(r"WHERE\s+(\w+)\s*=\s*([a-zA-Z]+)(?!['\"])", r"WHERE \1 = '\2'", query)
        
        # Fix extra commas
        query = re.sub(r',\s*FROM', ' FROM', query)
        query = re.sub(r',\s*WHERE', ' WHERE', query)
        query = re.sub(r',\s*$', '', query)
        
        # Fix missing spaces
        query = re.sub(r'(\w)(SELECT|FROM|WHERE|GROUP|ORDER|HAVING)', r'\1 \2', query)
        
        return query
    
    async def _fix_missing_from(self, query: str, error: str) -> str:
        """Fix missing FROM clause"""
        # Extract column references
        columns = re.findall(r'SELECT\s+(.*?)\s+WHERE', query, re.IGNORECASE)
        if not columns:
            columns = re.findall(r'SELECT\s+(.*?)$', query, re.IGNORECASE)
        
        if columns:
            # Try to infer table from column names
            inferred_table = await self._infer_table_from_columns(columns[0])
            if inferred_table:
                # Insert FROM clause
                query = re.sub(
                    r'(SELECT\s+.*?)(\s+WHERE|$)',
                    rf'\1 FROM {inferred_table}\2',
                    query,
                    flags=re.IGNORECASE
                )
        
        return query
    
    async def _fix_column_not_found(self, query: str, error: str) -> str:
        """Fix column not found errors"""
        # Extract the problematic column
        match = re.search(r'column "?([^"]*)"? does not exist', error, re.IGNORECASE)
        if match:
            bad_column = match.group(1)
            
            # Find closest matching column
            closest_column = await self._find_closest_column(bad_column)
            if closest_column:
                query = query.replace(bad_column, closest_column)
            else:
                # Remove the column from query
                query = re.sub(rf'\b{bad_column}\b,?\s*', '', query)
        
        return query
    
    async def _fix_table_not_found(self, query: str, error: str) -> str:
        """Fix table not found errors"""
        # Extract the problematic table
        match = re.search(r'table "?([^"]*)"? does not exist', error, re.IGNORECASE)
        if match:
            bad_table = match.group(1)
            
            # Find closest matching table
            closest_table = await self._find_closest_table(bad_table)
            if closest_table:
                query = query.replace(bad_table, closest_table)
        
        return query
    
    async def _fix_function_not_found(self, query: str, error: str) -> str:
        """Fix function not found errors"""
        # Common function replacements
        replacements = {
            'GETDATE': 'CURRENT_DATE',
            'NOW': 'CURRENT_TIMESTAMP',
            'LEN': 'LENGTH',
            'ISNULL': 'COALESCE',
            'DATEADD': 'DATE_ADD',
            'DATEDIFF': 'DATE_DIFF'
        }
        
        for old_func, new_func in replacements.items():
            query = re.sub(rf'\b{old_func}\b', new_func, query, flags=re.IGNORECASE)
        
        return query
    
    async def _fix_operator_error(self, query: str, error: str) -> str:
        """Fix operator errors"""
        # Fix common operator issues
        query = re.sub(r'<>', '!=', query)
        query = re.sub(r'\|\|', 'CONCAT', query)
        query = re.sub(r'==', '=', query)
        
        return query
    
    async def _fix_invalid_syntax(self, query: str, error: str) -> str:
        """Fix invalid syntax errors"""
        # Fix date format issues
        query = re.sub(
            r"'(\d{4})/(\d{2})/(\d{2})'",
            r"'\1-\2-\3'",
            query
        )
        
        # Fix boolean values
        query = re.sub(r'\btrue\b', "'true'", query, flags=re.IGNORECASE)
        query = re.sub(r'\bfalse\b', "'false'", query, flags=re.IGNORECASE)
        
        return query
    
    async def _fix_groupby_error(self, query: str, error: str) -> str:
        """Fix GROUP BY errors"""
        # Extract SELECT columns
        select_match = re.search(r'SELECT\s+(.*?)\s+FROM', query, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_columns = select_match.group(1)
            
            # Extract non-aggregate columns
            non_agg_columns = []
            for col in select_columns.split(','):
                col = col.strip()
                if not any(agg in col.upper() for agg in ['SUM', 'COUNT', 'AVG', 'MAX', 'MIN']):
                    # Extract just the column name
                    col_name = re.sub(r'\s+AS\s+.*', '', col, flags=re.IGNORECASE)
                    non_agg_columns.append(col_name)
            
            if non_agg_columns:
                # Add or update GROUP BY clause
                if 'GROUP BY' in query.upper():
                    query = re.sub(
                        r'GROUP BY\s+.*?(?=ORDER|HAVING|LIMIT|$)',
                        f"GROUP BY {', '.join(non_agg_columns)} ",
                        query,
                        flags=re.IGNORECASE
                    )
                else:
                    # Insert GROUP BY before ORDER BY or at end
                    if 'ORDER BY' in query.upper():
                        query = re.sub(
                            r'(\s+ORDER BY)',
                            f" GROUP BY {', '.join(non_agg_columns)}\\1",
                            query,
                            flags=re.IGNORECASE
                        )
                    else:
                        query += f" GROUP BY {', '.join(non_agg_columns)}"
        
        return query
    
    async def _fix_aggregate_error(self, query: str, error: str) -> str:
        """Fix aggregate function errors"""
        # Wrap non-aggregate columns in MAX() or remove them
        query = re.sub(
            r'SELECT\s+(.*?)\s+FROM',
            lambda m: self._wrap_non_aggregates(m.group(0)),
            query,
            flags=re.IGNORECASE
        )
        
        return query
    
    async def _fix_subquery_error(self, query: str, error: str) -> str:
        """Fix subquery returning multiple rows"""
        # Add LIMIT 1 to subqueries
        query = re.sub(
            r'(\(SELECT\s+.*?\))',
            lambda m: m.group(1)[:-1] + ' LIMIT 1)',
            query,
            flags=re.IGNORECASE
        )
        
        # Or change = to IN for subqueries
        query = re.sub(
            r'=\s*(\(SELECT\s+.*?\))',
            r'IN \1',
            query,
            flags=re.IGNORECASE
        )
        
        return query
    
    async def _fix_division_by_zero(self, query: str, error: str) -> str:
        """Fix division by zero errors"""
        # Wrap divisions in NULLIF
        query = re.sub(
            r'(\w+)\s*/\s*(\w+)',
            r'\1 / NULLIF(\2, 0)',
            query
        )
        
        return query
    
    async def _fix_type_mismatch(self, query: str, error: str) -> str:
        """Fix data type mismatch errors"""
        # Add explicit casting
        # Try to identify numeric comparisons with strings
        query = re.sub(
            r"(\w+)\s*=\s*'(\d+)'",
            r"\1 = \2",
            query
        )
        
        # Add CAST for date comparisons
        query = re.sub(
            r"(\w+_date)\s*=\s*'([^']+)'",
            r"\1 = CAST('\2' AS DATE)",
            query
        )
        
        return query
    
    async def _optimize_slow_query(self, query: str, error: str) -> str:
        """Optimize queries that timeout"""
        # Add LIMIT if not present
        if 'LIMIT' not in query.upper():
            query += ' LIMIT 1000'
        
        # Simplify complex JOINs
        join_count = query.upper().count('JOIN')
        if join_count > 3:
            # Try to reduce JOINs by using subqueries
            query = await self._convert_joins_to_subqueries(query)
        
        # Add hints for parallel execution
        query = f"/*+ PARALLEL(4) */\n{query}"
        
        return query
    
    async def _reduce_memory_usage(self, query: str, error: str) -> str:
        """Reduce memory usage for queries"""
        # Reduce selected columns
        if 'SELECT *' in query.upper():
            query = await self._replace_star_with_columns(query)
        
        # Add sampling
        if 'TABLESAMPLE' not in query.upper():
            query = re.sub(
                r'FROM\s+(\w+)',
                r'FROM \1 TABLESAMPLE SYSTEM (10)',
                query,
                flags=re.IGNORECASE
            )
        
        return query
    
    async def _add_limit_clause(self, query: str, error: str) -> str:
        """Add LIMIT clause to queries returning too many rows"""
        if 'LIMIT' not in query.upper():
            query += ' LIMIT 10000'
        else:
            # Reduce existing limit
            query = re.sub(
                r'LIMIT\s+(\d+)',
                lambda m: f"LIMIT {min(10000, int(m.group(1)))}",
                query,
                flags=re.IGNORECASE
            )
        
        return query
    
    async def _handle_permission_error(self, query: str, error: str) -> str:
        """Handle permission errors"""
        # Try to use a view instead
        table_match = re.search(r'FROM\s+(\w+)', query, re.IGNORECASE)
        if table_match:
            table = table_match.group(1)
            view_name = f"v_{table}"
            query = query.replace(table, view_name)
        
        return query
    
    async def _handle_access_denied(self, query: str, error: str) -> str:
        """Handle access denied errors"""
        # Similar to permission error
        return await self._handle_permission_error(query, error)
    
    async def _fix_common_typos(self, query: str, error: str) -> str:
        """Fix common typos in queries"""
        typo_corrections = {
            'SELCT': 'SELECT',
            'FORM': 'FROM',
            'WEHRE': 'WHERE',
            'GRUOP': 'GROUP',
            'ORDR': 'ORDER',
            'LIMT': 'LIMIT',
            'JION': 'JOIN',
            'CRETE': 'CREATE',
            'TABEL': 'TABLE'
        }
        
        for typo, correction in typo_corrections.items():
            query = re.sub(rf'\b{typo}\b', correction, query, flags=re.IGNORECASE)
        
        return query
    
    async def _normalize_query_structure(self, query: str, error: str) -> str:
        """Normalize query structure"""
        # Parse and reformat query
        try:
            formatted = sqlparse.format(
                query,
                reindent=True,
                keyword_case='upper',
                identifier_case='lower',
                strip_comments=True
            )
            return formatted
        except:
            return query
    
    async def _infer_missing_elements(self, query: str, error: str) -> str:
        """Infer missing query elements"""
        # Check if query is missing SELECT
        if not query.upper().startswith('SELECT'):
            if 'FROM' in query.upper():
                query = 'SELECT * ' + query
        
        # Check if missing semicolon
        if not query.rstrip().endswith(';'):
            query = query.rstrip() + ';'
        
        return query
    
    async def _simplify_complex_query(self, query: str, error: str) -> str:
        """Simplify overly complex queries"""
        # Convert complex nested queries to CTEs
        nested_count = query.count('(SELECT')
        if nested_count > 2:
            query = await self._convert_to_cte(query)
        
        return query
    
    async def _validate_query(self, query: str) -> Dict:
        """Validate a healed query"""
        validation_result = {
            'valid': True,
            'confidence': 0.5,
            'error': None,
            'warnings': []
        }
        
        # Basic syntax validation
        try:
            parsed = sqlparse.parse(query)
            if not parsed:
                validation_result['valid'] = False
                validation_result['error'] = 'Failed to parse query'
                return validation_result
        except Exception as e:
            validation_result['valid'] = False
            validation_result['error'] = str(e)
            return validation_result
        
        # Check for required clauses
        query_upper = query.upper()
        if 'SELECT' not in query_upper:
            validation_result['warnings'].append('Missing SELECT clause')
            validation_result['confidence'] -= 0.1
        
        if 'FROM' not in query_upper and 'SELECT' in query_upper:
            # Some queries don't need FROM (e.g., SELECT 1)
            if not re.search(r'SELECT\s+\d+', query_upper):
                validation_result['warnings'].append('Missing FROM clause')
                validation_result['confidence'] -= 0.1
        
        # Calculate confidence based on query structure
        validation_result['confidence'] = min(1.0, max(0.1, 
            1.0 - len(validation_result['warnings']) * 0.1))
        
        return validation_result
    
    async def _infer_table_from_columns(self, columns: str) -> Optional[str]:
        """Infer table name from column names"""
        if not self.schema_cache:
            return None
        
        column_list = [c.strip() for c in columns.split(',')]
        
        # Find table that contains most of these columns
        best_match = None
        best_score = 0
        
        for table, table_info in self.schema_cache.items():
            if 'columns' in table_info:
                table_columns = table_info['columns']
                matches = sum(1 for col in column_list if col in table_columns)
                if matches > best_score:
                    best_score = matches
                    best_match = table
        
        return best_match if best_score > 0 else None
    
    async def _find_closest_column(self, column: str) -> Optional[str]:
        """Find closest matching column name"""
        if not self.schema_cache:
            return None
        
        all_columns = []
        for table_info in self.schema_cache.values():
            if 'columns' in table_info:
                all_columns.extend(table_info['columns'])
        
        if not all_columns:
            return None
        
        # Find closest match using edit distance
        best_match = None
        best_score = 0
        
        for candidate in all_columns:
            score = SequenceMatcher(None, column.lower(), candidate.lower()).ratio()
            if score > best_score and score > 0.8:  # 80% similarity threshold
                best_score = score
                best_match = candidate
        
        return best_match
    
    async def _find_closest_table(self, table: str) -> Optional[str]:
        """Find closest matching table name"""
        if not self.schema_cache:
            return None
        
        best_match = None
        best_score = 0
        
        for candidate in self.schema_cache.keys():
            score = SequenceMatcher(None, table.lower(), candidate.lower()).ratio()
            if score > best_score and score > 0.8:
                best_score = score
                best_match = candidate
        
        return best_match
    
    def _wrap_non_aggregates(self, select_clause: str) -> str:
        """Wrap non-aggregate columns in MAX()"""
        # This is a simplified implementation
        return select_clause
    
    async def _convert_joins_to_subqueries(self, query: str) -> str:
        """Convert some JOINs to subqueries for performance"""
        # This is a simplified implementation
        return query
    
    async def _replace_star_with_columns(self, query: str) -> str:
        """Replace SELECT * with specific columns"""
        if not self.schema_cache:
            return query
        
        # Find the table
        table_match = re.search(r'FROM\s+(\w+)', query, re.IGNORECASE)
        if table_match:
            table = table_match.group(1)
            if table in self.schema_cache and 'columns' in self.schema_cache[table]:
                columns = self.schema_cache[table]['columns'][:10]  # Limit to 10 columns
                column_list = ', '.join(columns)
                query = re.sub(r'SELECT\s+\*', f'SELECT {column_list}', query, flags=re.IGNORECASE)
        
        return query
    
    async def _convert_to_cte(self, query: str) -> str:
        """Convert nested queries to CTEs"""
        # This is a simplified implementation
        cte_counter = 0
        ctes = []
        
        def replace_subquery(match):
            nonlocal cte_counter
            cte_counter += 1
            cte_name = f"cte_{cte_counter}"
            ctes.append(f"{cte_name} AS {match.group(0)}")
            return cte_name
        
        # Replace nested SELECT statements
        modified_query = re.sub(
            r'\(SELECT\s+.*?\)',
            replace_subquery,
            query,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        if ctes:
            return f"WITH {', '.join(ctes)} {modified_query}"
        
        return query
    
    def _learn_from_healing(self, result: Dict):
        """Learn from healing attempts to improve future performance"""
        if result['success']:
            # Store successful correction
            key = f"{result['error'][:50]}"  # Use first 50 chars of error as key
            self.learned_corrections[key].append({
                'original': result['original_query'][:100],
                'healed': result['healed_query'][:100],
                'corrections': result['corrections_applied'],
                'timestamp': datetime.now()
            })
            
            # Keep only recent corrections
            if len(self.learned_corrections[key]) > 10:
                self.learned_corrections[key] = self.learned_corrections[key][-10:]
        else:
            # Store failure pattern
            self.failure_patterns[result['error'][:50]].append({
                'query': result['original_query'][:100],
                'attempts': result['iterations'],
                'timestamp': datetime.now()
            })
    
    def _get_cache_key(self, query: str, error: str) -> str:
        """Generate cache key for query-error pair"""
        return f"{hash(query)}_{hash(error)}"
    
    async def get_healing_suggestions(self, query: str) -> List[Dict]:
        """Get proactive healing suggestions before query execution"""
        suggestions = []
        
        # Check for common issues
        query_upper = query.upper()
        
        if 'SELECT *' in query_upper:
            suggestions.append({
                'type': 'performance',
                'issue': 'SELECT * can be slow',
                'suggestion': 'Consider selecting specific columns',
                'severity': 'medium'
            })
        
        if query_upper.count('JOIN') > 4:
            suggestions.append({
                'type': 'complexity',
                'issue': 'Too many JOINs',
                'suggestion': 'Consider breaking into smaller queries or using CTEs',
                'severity': 'high'
            })
        
        if 'LIKE' in query_upper and not 'INDEX' in query_upper:
            suggestions.append({
                'type': 'performance',
                'issue': 'LIKE without index hint',
                'suggestion': 'Consider using full-text search or adding index hint',
                'severity': 'medium'
            })
        
        return suggestions