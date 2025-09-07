"""
SQL Validator for AI Intelligence
Validates and fixes common SQL generation errors before execution
"""
import re
import structlog
from typing import Tuple, List, Optional, Dict, Any

logger = structlog.get_logger()

class SQLValidator:
    """Validates and fixes SQL queries before execution"""
    
    def __init__(self, schema: Optional[Dict] = None):
        self.schema = schema
        self.common_errors = {
            'empty_group_by': r'GROUP\s+BY\s*\)',
            'incomplete_group_by': r'GROUP\s+BY\s*(?:ORDER|LIMIT|;|$)',
            'materialized_cte': r'WITH\s+MATERIALIZED',
            'missing_from': r'SELECT.*WHERE.*(?!FROM)',
            'unclosed_parens': r'(\((?:[^()]|(?1))*$)',
            'double_semicolon': r';;+',
            'trailing_comma': r',\s*(?:FROM|WHERE|GROUP|ORDER|LIMIT|;|$)',
        }
        self._build_schema_index()
    
    def _build_schema_index(self):
        """Build an index of all available columns by table"""
        self.table_columns = {}
        self.table_aliases = {}
        
        if not self.schema:
            return
            
        # Handle different schema formats
        if 'tables' in self.schema:
            # Format 1: tables list
            for table in self.schema.get('tables', []):
                if isinstance(table, dict):
                    full_name = table.get('full_name') or f"{table.get('schema', '')}.{table.get('name', '')}"
                    columns = []
                    for col in table.get('columns', []):
                        if isinstance(col, dict):
                            columns.append(col.get('name', '').lower())
                    self.table_columns[full_name.lower()] = columns
                    # Also store without schema prefix
                    table_name = table.get('name', '').lower()
                    if table_name:
                        self.table_columns[table_name] = columns
        
        elif 'schemas' in self.schema:
            # Format 2: nested schemas
            for schema_name, tables in self.schema.get('schemas', {}).items():
                for table in tables:
                    if hasattr(table, 'full_name'):
                        full_name = table.full_name.lower()
                    else:
                        full_name = f"{schema_name}.{table.get('table_name', '')}".lower()
                    
                    columns = []
                    if hasattr(table, 'columns'):
                        for col in table.columns:
                            columns.append(col.name.lower() if hasattr(col, 'name') else str(col).lower())
                    elif 'columns' in table:
                        for col in table['columns']:
                            columns.append(col.get('name', '').lower())
                    
                    self.table_columns[full_name] = columns
                    # Also store without schema prefix
                    table_name = table.get('table_name', '').lower() if isinstance(table, dict) else table.table_name.lower()
                    if table_name:
                        self.table_columns[table_name] = columns
    
    def validate_sql(self, sql: str) -> Tuple[str, List[str], Optional[Dict]]:
        """
        Validate and fix SQL query
        Returns: (fixed_sql, issues, suggestions)
        """
        logger.debug("🔍 SQL Validator: Starting validation", original_sql=sql[:100])
        
        # Check for column existence
        columns_valid, column_errors, column_suggestions = self._validate_columns_exist(sql)
        if not columns_valid:
            logger.error("🚨 SQL references non-existent columns", 
                        errors=column_errors,
                        suggestions=column_suggestions)
            # Return with column errors and suggestions
            return sql, column_errors, column_suggestions
        
        # First, check for structural issues that can't be fixed
        structure_validation = self.validate_sql_structure(sql)
        if structure_validation['has_critical_issues']:
            logger.error("🚨 SQL has critical structural issues that cannot be fixed automatically", 
                        issues=structure_validation['issues'])
            # Return the original SQL with a warning - let the database handle the error
            return sql, [f"Critical issue: {issue['message']}" for issue in structure_validation['issues']], None
        
        if structure_validation['warnings']:
            logger.warning("⚠️ SQL has structural warnings", warnings=structure_validation['warnings'])
        
        fixes_applied = []
        fixed_sql = sql
        
        # Apply fixes in order of importance
        fixed_sql, fixes = self._fix_group_by(fixed_sql)
        fixes_applied.extend(fixes)
        
        fixed_sql, fixes = self._fix_order_by(fixed_sql)
        fixes_applied.extend(fixes)
        
        fixed_sql, fixes = self._fix_limit(fixed_sql)
        fixes_applied.extend(fixes)
        
        fixed_sql, fixes = self._fix_aggregation(fixed_sql)
        fixes_applied.extend(fixes)
        
        # Final structure check after fixes
        final_validation = self.validate_sql_structure(fixed_sql)
        if final_validation['has_critical_issues']:
            logger.warning("SQL still has structural issues after fixes", 
                          issues=final_validation['issues'])
            # If we can't fix it, return the original
            return sql, fixes_applied + [f"Could not fix: {issue['message']}" for issue in final_validation['issues']]
        
        if fixes_applied:
            logger.info("✅ SQL Validator: Applied fixes", fixes=fixes_applied)
        else:
            logger.debug("✅ SQL Validator: No fixes needed - SQL is valid")
        
        return fixed_sql, fixes_applied, None
    
    def _validate_columns_exist(self, sql: str) -> Tuple[bool, List[str], Dict[str, List[str]]]:
        """
        Validate that all referenced columns exist in the schema
        Returns: (is_valid, error_messages, suggestions)
        """
        if not self.table_columns:
            # No schema available, can't validate
            return True, [], {}
        
        errors = []
        suggestions = {}
        
        # Parse table aliases from FROM and JOIN clauses
        table_aliases = {}
        
        # Find main table and alias from FROM clause
        from_pattern = r'FROM\s+([^\s]+)(?:\s+(?:AS\s+)?([^\s,]+))?'
        from_matches = re.finditer(from_pattern, sql, re.IGNORECASE)
        for match in from_matches:
            table_name = match.group(1).lower()
            alias = match.group(2).lower() if match.group(2) else table_name.split('.')[-1]
            table_aliases[alias] = table_name
        
        # Find joined tables and aliases
        join_pattern = r'JOIN\s+([^\s]+)(?:\s+(?:AS\s+)?([^\s]+))?\s+ON'
        join_matches = re.finditer(join_pattern, sql, re.IGNORECASE)
        for match in join_matches:
            table_name = match.group(1).lower()
            alias = match.group(2).lower() if match.group(2) else table_name.split('.')[-1]
            table_aliases[alias] = table_name
        
        # Find all column references (alias.column or just column)
        column_pattern = r'(?:^|\s|,|\()([a-zA-Z_]\w*)\.([a-zA-Z_]\w*)(?:\s|,|\)|$|;)'
        column_matches = re.finditer(column_pattern, sql)
        
        for match in column_matches:
            alias = match.group(1).lower()
            column = match.group(2).lower()
            
            # Skip SQL keywords
            if alias.upper() in ['SELECT', 'FROM', 'WHERE', 'GROUP', 'ORDER', 'HAVING', 'LIMIT', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER']:
                continue
            
            # Find the actual table for this alias
            table_name = table_aliases.get(alias, alias)
            
            # Check if column exists in table
            if table_name in self.table_columns:
                available_columns = self.table_columns[table_name]
                if column not in available_columns:
                    errors.append(f"Column '{alias}.{column}' does not exist in table '{table_name}'")
                    
                    # Find similar columns for suggestions
                    similar_columns = self._find_similar_columns(column, available_columns)
                    if similar_columns:
                        suggestions[f"{alias}.{column}"] = [f"{alias}.{col}" for col in similar_columns]
                    
                    # Also check if this column exists in other tables
                    other_tables_with_column = self._find_column_in_other_tables(column)
                    if other_tables_with_column:
                        if f"{alias}.{column}" not in suggestions:
                            suggestions[f"{alias}.{column}"] = []
                        suggestions[f"{alias}.{column}"].extend([f"Column '{column}' exists in tables: {', '.join(other_tables_with_column)}"])
        
        return len(errors) == 0, errors, suggestions
    
    def _find_similar_columns(self, column: str, available_columns: List[str]) -> List[str]:
        """Find columns with similar names"""
        similar = []
        column_lower = column.lower()
        
        for available in available_columns:
            # Check for partial matches
            if column_lower in available or available in column_lower:
                similar.append(available)
            # Check for common variations
            elif column_lower.replace('_', '') == available.replace('_', ''):
                similar.append(available)
            # Check for common column name patterns
            elif self._is_similar_column_pattern(column_lower, available):
                similar.append(available)
        
        return similar[:3]  # Return top 3 suggestions
    
    def _is_similar_column_pattern(self, col1: str, col2: str) -> bool:
        """Check if two columns follow similar naming patterns"""
        # Common column name variations
        patterns = [
            ('salary', 'salariedflag'),
            ('salary', 'wage'),
            ('salary', 'compensation'),
            ('salary', 'pay'),
            ('amount', 'total'),
            ('amount', 'sum'),
            ('count', 'quantity'),
            ('count', 'number'),
        ]
        
        for p1, p2 in patterns:
            if (p1 in col1 and p2 in col2) or (p2 in col1 and p1 in col2):
                return True
        return False
    
    def _find_column_in_other_tables(self, column: str) -> List[str]:
        """Find which other tables have this column"""
        tables_with_column = []
        column_lower = column.lower()
        
        for table, columns in self.table_columns.items():
            if column_lower in columns:
                tables_with_column.append(table)
        
        return tables_with_column[:3]  # Return top 3 tables
    
    def validate_sql_structure(self, sql: str) -> Dict[str, Any]:
        """Validate SQL structure and catch common issues"""
        issues = []
        warnings = []
        
        # Check for CTE structural issues
        if self._has_cte_structure_issues(sql):
            issues.append({
                'type': 'cte_structure',
                'severity': 'critical',
                'message': 'CTE structure is malformed - this will cause syntax errors',
                'suggestion': 'Review and fix the CTE structure before execution'
            })
        
        # Check for balanced parentheses
        if not self._check_balanced_parentheses(sql):
            issues.append({
                'type': 'parentheses',
                'severity': 'critical',
                'message': 'Unbalanced parentheses detected',
                'suggestion': 'Check for missing or extra parentheses'
            })
        
        # Check for orphaned CTE references
        orphaned_refs = self._find_orphaned_cte_references(sql)
        if orphaned_refs:
            issues.append({
                'type': 'orphaned_cte',
                'severity': 'critical',
                'message': f'Orphaned CTE references found: {", ".join(orphaned_refs)}',
                'suggestion': 'Ensure all CTEs are properly defined before use'
            })
        
        # Check for multiple WITH clauses (which can cause issues)
        if sql.upper().count('WITH') > 1:
            warnings.append({
                'type': 'multiple_with',
                'severity': 'warning',
                'message': 'Multiple WITH clauses detected - this may cause issues',
                'suggestion': 'Consider consolidating CTEs or using subqueries'
            })
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'has_critical_issues': any(issue['severity'] == 'critical' for issue in issues)
        }
    
    def _fix_group_by(self, sql: str) -> Tuple[str, List[str]]:
        """Fix GROUP BY clause issues"""
        fixes = []
        
        # Check for empty GROUP BY
        if re.search(r'GROUP\s+BY\s*\)', sql, re.IGNORECASE):
            # Extract SELECT columns to determine what should be in GROUP BY
            select_match = re.search(
                r'SELECT\s+(.*?)\s+FROM',
                sql,
                re.IGNORECASE | re.DOTALL
            )
            
            if select_match:
                select_clause = select_match.group(1)
                # Find non-aggregate columns
                non_agg_columns = self._extract_non_aggregate_columns(select_clause)
                
                if non_agg_columns:
                    # Replace empty GROUP BY with proper columns
                    sql = re.sub(
                        r'GROUP\s+BY\s*\)',
                        f"GROUP BY {', '.join(non_agg_columns)})",
                        sql,
                        flags=re.IGNORECASE
                    )
                    fixes.append(f"Fixed empty GROUP BY with columns: {', '.join(non_agg_columns)}")
                else:
                    # Remove the GROUP BY if all columns are aggregates
                    sql = re.sub(r'GROUP\s+BY\s*\)', ')', sql, flags=re.IGNORECASE)
                    fixes.append("Removed empty GROUP BY (all columns are aggregates)")
        
        # Check for incomplete GROUP BY at end of query
        if re.search(r'GROUP\s+BY\s*$', sql, re.IGNORECASE):
            # Try to infer what should be grouped
            select_match = re.search(
                r'SELECT\s+(.*?)\s+FROM',
                sql,
                re.IGNORECASE | re.DOTALL
            )
            
            if select_match:
                select_clause = select_match.group(1)
                non_agg_columns = self._extract_non_aggregate_columns(select_clause)
                
                if non_agg_columns:
                    sql = re.sub(
                        r'GROUP\s+BY\s*$',
                        f"GROUP BY {', '.join(non_agg_columns)}",
                        sql,
                        flags=re.IGNORECASE
                    )
                    fixes.append(f"Completed GROUP BY with: {', '.join(non_agg_columns)}")
        
        return sql, fixes
    
    def _fix_postgresql_syntax(self, sql: str) -> Tuple[str, List[str]]:
        """Fix PostgreSQL-specific syntax issues"""
        fixes = []
        
        # Remove MATERIALIZED keyword (not supported in PostgreSQL WITH clause)
        if 'MATERIALIZED' in sql.upper():
            sql = re.sub(r'WITH\s+MATERIALIZED', 'WITH', sql, flags=re.IGNORECASE)
            fixes.append("Removed MATERIALIZED keyword (not supported in PostgreSQL)")
        
        # Fix date functions
        sql = re.sub(r"DATE_FORMAT\((.*?),\s*'%Y-%m'\)", r"TO_CHAR(\1, 'YYYY-MM')", sql)
        if "DATE_FORMAT" in sql:
            fixes.append("Converted DATE_FORMAT to TO_CHAR")
        
        return sql, fixes
    
    def _fix_structural_issues(self, sql: str) -> Tuple[str, List[str]]:
        """Fix structural SQL issues"""
        fixes = []
        
        # Remove trailing commas
        if re.search(r',\s*(?:FROM|WHERE|GROUP|ORDER|LIMIT|;|$)', sql, re.IGNORECASE):
            sql = re.sub(r',\s*(?=FROM|WHERE|GROUP|ORDER|LIMIT|;|$)', ' ', sql, flags=re.IGNORECASE)
            fixes.append("Removed trailing commas")
        
        # Fix CTE reference issues
        if sql.upper().startswith('WITH'):
            # Find all CTE names defined
            cte_names = []
            cte_pattern = r'WITH\s+(\w+)\s+AS\s*\('
            for match in re.finditer(cte_pattern, sql, re.IGNORECASE):
                cte_names.append(match.group(1))
            
            # Also check for additional CTEs after commas
            additional_cte_pattern = r',\s*(\w+)\s+AS\s*\('
            for match in re.finditer(additional_cte_pattern, sql, re.IGNORECASE):
                cte_names.append(match.group(1))
            
            # Check if any CTEs are referenced that don't exist
            # Look for FROM clauses referencing CTEs
            from_pattern = r'FROM\s+(\w+)'
            for match in re.finditer(from_pattern, sql, re.IGNORECASE):
                table_ref = match.group(1)
                # Check if this table reference is a CTE that doesn't exist
                if table_ref not in cte_names and not '.' in table_ref:
                    # Check if it looks like it should be a CTE (e.g., SalesData, aggregated)
                    if any(name.lower() in table_ref.lower() for name in ['data', 'aggregated', 'temp', 'cte']):
                        # Try to find a similar CTE name
                        for cte_name in cte_names:
                            if cte_name.lower() in table_ref.lower() or table_ref.lower() in cte_name.lower():
                                sql = sql.replace(f'FROM {table_ref}', f'FROM {cte_name}')
                                sql = sql.replace(f'from {table_ref}', f'from {cte_name}')
                                fixes.append(f"Fixed CTE reference: {table_ref} -> {cte_name}")
                                break
        
        # Fix unclosed parentheses at end of CTEs
        if '))\nSELECT' in sql:
            # This might be an extra closing paren
            sql = sql.replace('))\nSELECT', ')\nSELECT')
            fixes.append("Fixed extra closing parenthesis in CTE")
        
        # Remove double semicolons
        if ';;' in sql:
            sql = re.sub(r';+', ';', sql)
            fixes.append("Removed duplicate semicolons")
        
        # Ensure query doesn't end with incomplete clause
        sql = re.sub(r'\s+(WHERE|AND|OR|GROUP BY|ORDER BY|HAVING)\s*$', '', sql, flags=re.IGNORECASE)
        
        return sql, fixes
    
    def _extract_non_aggregate_columns(self, select_clause: str) -> List[str]:
        """Extract non-aggregate columns from SELECT clause"""
        # Remove aggregate functions
        cleaned = re.sub(
            r'(SUM|COUNT|AVG|MIN|MAX|ARRAY_AGG|STRING_AGG)\s*\([^)]+\)',
            '',
            select_clause,
            flags=re.IGNORECASE
        )
        
        # Extract column references
        columns = []
        
        # Look for aliased columns (e.g., "t.column AS alias" or just "column")
        patterns = [
            r'(\w+\.\w+)\s+AS\s+\w+',  # table.column AS alias
            r'(\w+\.\w+)(?:\s*,|\s*$)',  # table.column
            r'(?:^|\s|,)\s*(\w+)\s+AS\s+\w+',  # column AS alias
            r'(?:^|\s|,)\s*(\w+)(?:\s*,|\s*$)',  # plain column
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, cleaned, re.IGNORECASE)
            columns.extend(matches)
        
        # Remove duplicates and clean up
        seen = set()
        unique_columns = []
        for col in columns:
            col = col.strip()
            if col and col.upper() not in ('AS', 'FROM', 'WHERE', 'GROUP', 'ORDER', 'BY', 'HAVING') and col not in seen:
                seen.add(col)
                unique_columns.append(col)
        
        return unique_columns
    
    def _is_valid_structure(self, sql: str) -> bool:
        """Check if SQL has valid basic structure"""
        # Basic checks
        if not sql:
            return False
        
        sql_upper = sql.upper()
        
        # Must have SELECT and FROM
        if 'SELECT' not in sql_upper:
            return False
        
        # Check parentheses balance
        if sql.count('(') != sql.count(')'):
            return False
        
        # Check for incomplete clauses
        if re.search(r'\b(WHERE|AND|OR|GROUP BY|ORDER BY|HAVING)\s*$', sql, re.IGNORECASE):
            return False
        
        return True
    
    def _has_cte_structure_issues(self, sql: str) -> bool:
        """Check for CTE structural issues"""
        sql_upper = sql.upper()
        
        # Check for the specific pattern that caused the current issue
        if 'SELECT * FROM aggregated' in sql_upper:
            return True
        
        # Check for incomplete CTE definitions
        if sql_upper.startswith('WITH'):
            # Count CTE definitions vs SELECT statements
            cte_count = sql_upper.count('WITH')
            select_count = sql_upper.count('SELECT')
            
            # Should have roughly equal numbers
            if abs(cte_count - select_count) > 1:
                return True
        
        # Check for malformed CTE syntax
        if 'WITH' in sql_upper and 'AS (' not in sql_upper:
            return True
        
        return False
    
    def _check_balanced_parentheses(self, sql: str) -> bool:
        """Check if parentheses are balanced"""
        stack = []
        
        for char in sql:
            if char == '(':
                stack.append(char)
            elif char == ')':
                if not stack:
                    return False
                stack.pop()
        
        return len(stack) == 0
    
    def _find_orphaned_cte_references(self, sql: str) -> List[str]:
        """Find CTE references that don't have corresponding definitions"""
        sql_upper = sql.upper()
        
        # Extract CTE names from WITH clauses
        cte_definitions = set()
        for match in re.finditer(r'WITH\s+(\w+)\s+AS|,\s*(\w+)\s+AS', sql_upper):
            if match.group(1):
                cte_definitions.add(match.group(1))
            if match.group(2):
                cte_definitions.add(match.group(2))
        
        # If no CTEs defined, no orphaned references possible
        if not cte_definitions:
            return []
        
        # Extract potential CTE references from FROM and JOIN clauses
        # Be careful not to match schema-qualified table names
        potential_refs = set()
        
        # Match FROM table_name (but not schema.table)
        for match in re.finditer(r'FROM\s+(\w+)(?:\s|$|,|\))', sql_upper):
            # Check it's not followed by a dot (schema.table pattern)
            pos = match.end(1)
            if pos < len(sql_upper) and sql_upper[pos:pos+1] != '.':
                potential_refs.add(match.group(1))
        
        # Match JOIN table_name (but not schema.table)
        for match in re.finditer(r'JOIN\s+(\w+)(?:\s|$|,|\))', sql_upper):
            pos = match.end(1)
            if pos < len(sql_upper) and sql_upper[pos:pos+1] != '.':
                potential_refs.add(match.group(1))
        
        # Find orphaned references (referenced but not defined)
        orphaned = []
        for ref in potential_refs:
            # Skip common SQL keywords and system tables
            if ref in ['DUAL', 'LATERAL', 'UNNEST', 'VALUES', 'TABLE']:
                continue
            # Check if it's a CTE reference that's not defined
            if ref in ['SALESDATA', 'MONTHLYSALES', 'LOWINVENTORY', 'AGGREGATED', 'CTE', 'TEMP']:
                # These look like CTE names
                if ref not in cte_definitions:
                    orphaned.append(ref)
        
        return orphaned
    
    def _fix_order_by(self, sql: str) -> Tuple[str, List[str]]:
        """Fix ORDER BY clause issues"""
        fixes = []
        
        # Check if ORDER BY is used without LIMIT (can cause performance issues)
        if 'ORDER BY' in sql.upper() and 'LIMIT' not in sql.upper():
            # Remove trailing semicolon if present before adding LIMIT
            sql_trimmed = sql.rstrip()
            if sql_trimmed.endswith(';'):
                sql = sql_trimmed[:-1].rstrip() + ' LIMIT 1000'
            else:
                sql = sql_trimmed + ' LIMIT 1000'
            fixes.append("Added LIMIT 1000 to ORDER BY clause for performance")
        
        return sql, fixes
    
    def _fix_limit(self, sql: str) -> Tuple[str, List[str]]:
        """Fix LIMIT clause issues"""
        fixes = []
        
        # Check if no LIMIT is specified (can cause performance issues)
        if 'LIMIT' not in sql.upper() and 'SELECT' in sql.upper():
            # Remove trailing semicolon if present before adding LIMIT
            sql_trimmed = sql.rstrip()
            if sql_trimmed.endswith(';'):
                sql = sql_trimmed[:-1].rstrip() + ' LIMIT 1000'
            else:
                sql = sql_trimmed + ' LIMIT 1000'
            fixes.append("Added LIMIT 1000 for performance")
        
        return sql, fixes
    
    def _fix_aggregation(self, sql: str) -> Tuple[str, List[str]]:
        """Fix aggregation function issues"""
        fixes = []
        
        # Check for common aggregation issues
        if 'GROUP BY' in sql.upper() and 'HAVING' not in sql.upper():
            # Check if we have aggregation functions in SELECT
            agg_functions = ['SUM(', 'AVG(', 'COUNT(', 'MAX(', 'MIN(']
            has_agg = any(func in sql.upper() for func in agg_functions)
            
            if has_agg:
                # This is fine - GROUP BY with aggregation functions
                pass
            else:
                # Add a note about potential issues
                fixes.append("Warning: GROUP BY without aggregation functions may return unexpected results")
        
        return sql, fixes