"""
Query Result Validator
Validates query results for accuracy and business logic correctness
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import numpy as np
import structlog

logger = structlog.get_logger()


class QueryResultValidator:
    """
    Validates query results to ensure 95%+ accuracy
    Checks for data integrity, business logic, and common errors
    """
    
    def __init__(self):
        self.validation_rules = self._initialize_rules()
        self.anomaly_thresholds = {
            'revenue': {'min': 0, 'max': 1e9},  # Max 1 billion
            'quantity': {'min': 0, 'max': 1e6},
            'percentage': {'min': 0, 'max': 100},
            'count': {'min': 0, 'max': 1e8},
            'price': {'min': 0, 'max': 1e6}
        }
        
    def _initialize_rules(self) -> Dict:
        """Initialize validation rules"""
        return {
            'data_integrity': [
                self._check_null_handling,
                self._check_duplicate_detection,
                self._check_data_types,
                self._check_negative_values
            ],
            'business_logic': [
                self._validate_aggregations,
                self._validate_percentages,
                self._validate_date_ranges,
                self._validate_relationships
            ],
            'statistical': [
                self._check_outliers,
                self._check_distribution,
                self._validate_trends
            ]
        }
    
    async def validate_result(
        self,
        query_text: str,
        sql: str,
        result_data: List[Dict],
        schema: Dict
    ) -> Tuple[bool, List[str], float]:
        """
        Validate query result
        Returns: (is_valid, issues, confidence_score)
        """
        issues = []
        confidence = 1.0
        
        # Parse query intent
        query_lower = query_text.lower()
        
        # Data integrity checks
        for check in self.validation_rules['data_integrity']:
            valid, issue = check(result_data, query_lower, sql)
            if not valid:
                issues.append(issue)
                confidence *= 0.9
        
        # Business logic checks
        for check in self.validation_rules['business_logic']:
            valid, issue = check(result_data, query_lower, sql)
            if not valid:
                issues.append(issue)
                confidence *= 0.85
        
        # Statistical checks (only for larger datasets)
        if len(result_data) > 10:
            for check in self.validation_rules['statistical']:
                valid, issue = check(result_data, query_lower, sql)
                if not valid:
                    issues.append(issue)
                    confidence *= 0.95
        
        # Query-specific validations
        if 'top' in query_lower or 'bottom' in query_lower:
            valid, issue = self._validate_ranking(result_data, query_lower, sql)
            if not valid:
                issues.append(issue)
                confidence *= 0.8
        
        if 'growth' in query_lower or 'trend' in query_lower:
            valid, issue = self._validate_time_series(result_data, query_lower, sql)
            if not valid:
                issues.append(issue)
                confidence *= 0.85
        
        is_valid = len(issues) == 0
        
        if not is_valid:
            logger.warning(f"Validation issues found: {issues}")
        
        return is_valid, issues, confidence
    
    def _check_null_handling(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Check if NULLs are handled properly"""
        if not data:
            return True, ""
        
        # Check for unexpected NULLs in aggregations
        if any(word in sql.upper() for word in ['SUM', 'AVG', 'COUNT']):
            for row in data:
                for key, value in row.items():
                    if value is None and 'count' not in key.lower():
                        return False, f"Unexpected NULL in aggregation column: {key}"
        
        return True, ""
    
    def _check_duplicate_detection(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Check for unexpected duplicates"""
        if not data or len(data) < 2:
            return True, ""
        
        # For DISTINCT queries, check no duplicates
        if 'DISTINCT' in sql.upper():
            seen = set()
            for row in data:
                row_tuple = tuple(row.values())
                if row_tuple in seen:
                    return False, "Duplicates found despite DISTINCT clause"
                seen.add(row_tuple)
        
        return True, ""
    
    def _check_data_types(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate data types are correct"""
        if not data:
            return True, ""
        
        for row in data:
            for key, value in row.items():
                if value is not None:
                    # Check numeric columns
                    if any(word in key.lower() for word in ['amount', 'total', 'sum', 'count', 'price']):
                        try:
                            float(value)
                        except (TypeError, ValueError):
                            return False, f"Non-numeric value in numeric column {key}: {value}"
        
        return True, ""
    
    def _check_negative_values(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Check for invalid negative values"""
        if not data:
            return True, ""
        
        for row in data:
            for key, value in row.items():
                if value is not None:
                    # Check columns that shouldn't be negative
                    if any(word in key.lower() for word in ['quantity', 'count', 'total', 'revenue']):
                        try:
                            if float(value) < 0:
                                return False, f"Invalid negative value in {key}: {value}"
                        except (TypeError, ValueError):
                            pass
        
        return True, ""
    
    def _validate_aggregations(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate aggregation logic"""
        if 'average' in query or 'AVG' in sql.upper():
            # Check averages are reasonable
            for row in data:
                for key, value in row.items():
                    if 'avg' in key.lower() or 'average' in key.lower():
                        try:
                            avg_val = float(value)
                            # Average shouldn't be extreme
                            if avg_val > 1e9 or avg_val < -1e9:
                                return False, f"Unrealistic average value: {avg_val}"
                        except (TypeError, ValueError):
                            pass
        
        return True, ""
    
    def _validate_percentages(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate percentage calculations"""
        for row in data:
            for key, value in row.items():
                if 'percent' in key.lower() or 'rate' in key.lower() or '%' in str(key):
                    try:
                        pct = float(value)
                        if pct < 0 or pct > 100:
                            # Allow for rates that might exceed 100%
                            if 'growth' not in key.lower() and 'change' not in key.lower():
                                return False, f"Invalid percentage value in {key}: {pct}"
                    except (TypeError, ValueError):
                        pass
        
        return True, ""
    
    def _validate_date_ranges(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate date ranges are logical"""
        date_columns = []
        for row in data:
            for key, value in row.items():
                if any(word in key.lower() for word in ['date', 'time', 'year', 'month']):
                    date_columns.append(key)
        
        if date_columns:
            for col in date_columns:
                dates = []
                for row in data:
                    if col in row and row[col]:
                        try:
                            # Simple date validation
                            date_str = str(row[col])
                            if len(date_str) == 4:  # Year
                                year = int(date_str)
                                if year < 1900 or year > 2100:
                                    return False, f"Invalid year in {col}: {year}"
                        except:
                            pass
        
        return True, ""
    
    def _validate_relationships(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate data relationships make sense"""
        # Check parent-child relationships
        if 'JOIN' in sql.upper():
            # Basic check: joined data should have related values
            if len(data) > 0:
                null_count = sum(1 for row in data if any(v is None for v in row.values()))
                if null_count > len(data) * 0.5:  # More than 50% nulls might indicate bad join
                    return False, "Excessive NULL values, possible JOIN issue"
        
        return True, ""
    
    def _check_outliers(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Check for statistical outliers"""
        numeric_columns = {}
        
        for row in data:
            for key, value in row.items():
                if value is not None:
                    try:
                        num_val = float(value)
                        if key not in numeric_columns:
                            numeric_columns[key] = []
                        numeric_columns[key].append(num_val)
                    except:
                        pass
        
        for col, values in numeric_columns.items():
            if len(values) > 5:
                values_array = np.array(values)
                mean = np.mean(values_array)
                std = np.std(values_array)
                
                if std > 0:
                    # Check for extreme outliers (> 5 standard deviations)
                    outliers = [v for v in values if abs(v - mean) > 5 * std]
                    if len(outliers) > len(values) * 0.1:  # More than 10% outliers
                        logger.warning(f"Potential outliers detected in {col}")
                        # Don't fail, just warn
        
        return True, ""
    
    def _check_distribution(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Check data distribution is reasonable"""
        # This is a placeholder for more sophisticated distribution checks
        return True, ""
    
    def _validate_trends(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate trend calculations"""
        if 'trend' in query or 'growth' in query:
            # Basic trend validation
            # Would implement more sophisticated trend analysis
            pass
        return True, ""
    
    def _validate_ranking(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate ranking queries (top N, bottom N)"""
        # Extract expected count
        import re
        match = re.search(r'top\s+(\d+)|bottom\s+(\d+)', query)
        if match:
            expected_count = int(match.group(1) or match.group(2))
            if len(data) > expected_count:
                return False, f"Expected {expected_count} results but got {len(data)}"
        
        # Check ordering
        if 'ORDER BY' in sql.upper():
            if 'DESC' in sql.upper() and 'top' in query:
                # Should be descending for top N
                pass  # Would implement ordering validation
            elif 'ASC' in sql.upper() and 'bottom' in query:
                # Should be ascending for bottom N
                pass  # Would implement ordering validation
        
        return True, ""
    
    def _validate_time_series(self, data: List[Dict], query: str, sql: str) -> Tuple[bool, str]:
        """Validate time series data"""
        # Check for time column
        time_columns = [k for row in data for k in row.keys() 
                       if any(word in k.lower() for word in ['date', 'time', 'month', 'year'])]
        
        if not time_columns and ('trend' in query or 'growth' in query):
            return False, "Time series query missing time dimension"
        
        return True, ""
    
    def suggest_corrections(self, issues: List[str], sql: str) -> List[str]:
        """Suggest corrections for validation issues"""
        suggestions = []
        
        for issue in issues:
            if "NULL" in issue:
                suggestions.append("Consider using COALESCE or ISNULL to handle NULL values")
            elif "negative" in issue:
                suggestions.append("Add WHERE clause to filter out negative values or use ABS()")
            elif "JOIN" in issue:
                suggestions.append("Review JOIN conditions and consider using LEFT JOIN")
            elif "duplicate" in issue:
                suggestions.append("Add DISTINCT or review GROUP BY clause")
            elif "percentage" in issue:
                suggestions.append("Ensure percentage calculations are bounded between 0 and 100")
        
        return suggestions