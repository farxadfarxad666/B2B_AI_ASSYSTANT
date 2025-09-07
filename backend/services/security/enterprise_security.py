"""
Enterprise Security Enhancements
Query injection prevention, row-level security, and comprehensive audit logging
"""

import re
import hashlib
import json
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from uuid import UUID, uuid4
import structlog
from sqlalchemy import text
from sqlalchemy.sql import visitors
import sqlparse
from collections import defaultdict

logger = structlog.get_logger()


class SecurityLevel(Enum):
    """Security levels for different operations"""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    TOP_SECRET = "top_secret"


class QueryRiskLevel(Enum):
    """Risk levels for queries"""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    BLOCKED = "blocked"


class DataMaskingType(Enum):
    """Types of data masking"""
    NONE = "none"
    PARTIAL = "partial"
    HASH = "hash"
    REDACT = "redact"
    ENCRYPT = "encrypt"


@dataclass
class SecurityContext:
    """Security context for a user/request"""
    user_id: UUID
    tenant_id: UUID
    role: str
    permissions: Set[str]
    department: Optional[str] = None
    security_clearance: SecurityLevel = SecurityLevel.PUBLIC
    ip_address: Optional[str] = None
    session_id: Optional[str] = None
    mfa_verified: bool = False
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has specific permission"""
        return permission in self.permissions or 'admin' in self.permissions
    
    def can_access_security_level(self, level: SecurityLevel) -> bool:
        """Check if user can access data at given security level"""
        level_hierarchy = {
            SecurityLevel.PUBLIC: 0,
            SecurityLevel.INTERNAL: 1,
            SecurityLevel.CONFIDENTIAL: 2,
            SecurityLevel.RESTRICTED: 3,
            SecurityLevel.TOP_SECRET: 4
        }
        return level_hierarchy[self.security_clearance] >= level_hierarchy[level]


@dataclass
class QuerySanitizationResult:
    """Result of query sanitization"""
    original_query: str
    sanitized_query: str
    risk_level: QueryRiskLevel
    issues_found: List[str]
    parameters: Dict[str, Any]
    is_safe: bool
    blocked_reason: Optional[str] = None


@dataclass
class RLSPolicy:
    """Row-Level Security policy"""
    table_name: str
    policy_name: str
    filter_condition: str
    enabled: bool = True
    applies_to_roles: List[str] = field(default_factory=list)
    
    def generate_sql_filter(self, context: SecurityContext) -> str:
        """Generate SQL filter based on context"""
        # Replace placeholders with actual values
        filter_sql = self.filter_condition
        filter_sql = filter_sql.replace('{tenant_id}', f"'{context.tenant_id}'")
        filter_sql = filter_sql.replace('{user_id}', f"'{context.user_id}'")
        filter_sql = filter_sql.replace('{department}', f"'{context.department or ''}'")
        filter_sql = filter_sql.replace('{role}', f"'{context.role}'")
        return filter_sql


@dataclass
class AuditLogEntry:
    """Comprehensive audit log entry"""
    id: UUID
    timestamp: datetime
    user_id: UUID
    tenant_id: UUID
    action: str
    resource_type: str
    resource_id: Optional[str]
    query: Optional[str]
    data_accessed: List[str]
    data_modified: Dict[str, Any]
    security_context: Dict[str, Any]
    ip_address: str
    user_agent: Optional[str]
    session_id: str
    success: bool
    error_message: Optional[str]
    risk_level: QueryRiskLevel
    compliance_tags: List[str]
    
    def to_json(self) -> str:
        """Convert to JSON for storage"""
        data = asdict(self)
        data['id'] = str(data['id'])
        data['user_id'] = str(data['user_id'])
        data['tenant_id'] = str(data['tenant_id'])
        data['timestamp'] = data['timestamp'].isoformat()
        data['risk_level'] = data['risk_level'].value if isinstance(data['risk_level'], QueryRiskLevel) else data['risk_level']
        return json.dumps(data)


class EnterpriseSecurity:
    """
    Enterprise security system with injection prevention, RLS, and audit logging
    """
    
    def __init__(self):
        self._initialize_patterns()
        self._initialize_policies()
        self.audit_log = []
        self.query_whitelist = set()
        self.blocked_patterns = set()
        self.sensitive_tables = set()
        self.sensitive_columns = defaultdict(set)
        
    def _initialize_patterns(self):
        """Initialize SQL injection patterns"""
        
        # SQL Injection patterns
        self.injection_patterns = [
            # Comments
            (r'--[^\n]*', 'SQL comment detected'),
            (r'/\*.*?\*/', 'Multi-line comment detected'),
            
            # Union attacks
            (r'\bUNION\b.*\bSELECT\b', 'UNION SELECT detected'),
            
            # Stacked queries
            (r';\s*(?:DELETE|UPDATE|INSERT|DROP|CREATE|ALTER)', 'Stacked query detected'),
            
            # Boolean-based blind
            (r'\bOR\b\s+\d+\s*=\s*\d+', 'Boolean injection detected'),
            (r'\bAND\b\s+\d+\s*=\s*\d+', 'Boolean injection detected'),
            (r"'\s*OR\s+'[^']*'\s*=\s*'", 'String injection detected'),
            
            # Time-based blind
            (r'\b(?:SLEEP|WAITFOR|PG_SLEEP|BENCHMARK)\b', 'Time-based injection detected'),
            
            # System functions
            (r'\b(?:VERSION|DATABASE|USER|CURRENT_USER|SESSION_USER)\s*\(', 'System function detected'),
            
            # File operations
            (r'\b(?:LOAD_FILE|INTO\s+OUTFILE|INTO\s+DUMPFILE)\b', 'File operation detected'),
            
            # Dangerous functions
            (r'\b(?:EXEC|EXECUTE|SP_EXECUTESQL|XP_CMDSHELL)\b', 'Dangerous function detected'),
            
            # Hex encoding
            (r'0x[0-9a-fA-F]+', 'Hex encoding detected'),
            
            # Special characters in suspicious positions
            (r"['\"].*?(?:;|--|\*/|/\*)", 'Suspicious character sequence detected'),
        ]
        
        # Whitelisted query patterns (safe patterns)
        self.safe_patterns = [
            r'^SELECT\s+[\w\s,.*]+\s+FROM\s+\w+(?:\s+WHERE\s+[\w\s=<>]+)?$',
            r'^INSERT\s+INTO\s+\w+\s*\([^)]+\)\s+VALUES\s*\([^)]+\)$',
            r'^UPDATE\s+\w+\s+SET\s+[\w\s=,]+\s+WHERE\s+[\w\s=]+$',
            r'^DELETE\s+FROM\s+\w+\s+WHERE\s+[\w\s=]+$',
        ]
        
    def _initialize_policies(self):
        """Initialize default RLS policies"""
        
        self.rls_policies = {
            'tenant_isolation': RLSPolicy(
                table_name='*',
                policy_name='tenant_isolation',
                filter_condition='tenant_id = {tenant_id}',
                applies_to_roles=['user', 'manager', 'analyst']
            ),
            'department_access': RLSPolicy(
                table_name='department_data',
                policy_name='department_access',
                filter_condition='department = {department} OR visibility = "public"',
                applies_to_roles=['user', 'manager']
            ),
            'user_own_data': RLSPolicy(
                table_name='user_data',
                policy_name='user_own_data',
                filter_condition='user_id = {user_id} OR is_public = true',
                applies_to_roles=['user']
            ),
            'sensitive_data': RLSPolicy(
                table_name='sensitive_*',
                policy_name='sensitive_data',
                filter_condition='security_level <= {security_clearance}',
                applies_to_roles=['user', 'manager', 'analyst']
            )
        }
        
    def sanitize_query(
        self,
        query: str,
        context: Optional[SecurityContext] = None,
        allow_dangerous: bool = False
    ) -> QuerySanitizationResult:
        """
        Sanitize query to prevent SQL injection
        """
        
        issues = []
        risk_level = QueryRiskLevel.SAFE
        parameters = {}
        
        # Normalize query
        normalized_query = query.strip()
        original_query = normalized_query
        
        # Check if query is whitelisted
        query_hash = hashlib.sha256(normalized_query.encode()).hexdigest()
        if query_hash in self.query_whitelist:
            return QuerySanitizationResult(
                original_query=original_query,
                sanitized_query=normalized_query,
                risk_level=QueryRiskLevel.SAFE,
                issues_found=[],
                parameters={},
                is_safe=True
            )
        
        # Check against injection patterns
        for pattern, message in self.injection_patterns:
            if re.search(pattern, normalized_query, re.IGNORECASE):
                issues.append(message)
                risk_level = max(risk_level, QueryRiskLevel.HIGH)
        
        # Check for blocked patterns
        for pattern in self.blocked_patterns:
            if re.search(pattern, normalized_query, re.IGNORECASE):
                return QuerySanitizationResult(
                    original_query=original_query,
                    sanitized_query="",
                    risk_level=QueryRiskLevel.BLOCKED,
                    issues_found=[f"Blocked pattern detected: {pattern}"],
                    parameters={},
                    is_safe=False,
                    blocked_reason="Query contains blocked pattern"
                )
        
        # Parse query for detailed analysis
        try:
            parsed = sqlparse.parse(normalized_query)[0]
            
            # Check for multiple statements
            if len(sqlparse.split(normalized_query)) > 1:
                issues.append("Multiple statements detected")
                risk_level = max(risk_level, QueryRiskLevel.CRITICAL)
            
            # Check query type
            query_type = parsed.get_type()
            if query_type in ['DROP', 'CREATE', 'ALTER', 'TRUNCATE']:
                if not allow_dangerous:
                    issues.append(f"DDL statement not allowed: {query_type}")
                    risk_level = QueryRiskLevel.CRITICAL
            
            # Extract and parameterize values
            sanitized_query, extracted_params = self._parameterize_query(normalized_query)
            parameters.update(extracted_params)
            
        except Exception as e:
            issues.append(f"Query parsing error: {str(e)}")
            risk_level = max(risk_level, QueryRiskLevel.MEDIUM)
            sanitized_query = normalized_query
        
        # Determine final risk level
        if len(issues) == 0:
            risk_level = QueryRiskLevel.SAFE
        elif len(issues) <= 2 and risk_level < QueryRiskLevel.HIGH:
            risk_level = QueryRiskLevel.LOW
        
        # Block if critical
        is_safe = risk_level not in [QueryRiskLevel.CRITICAL, QueryRiskLevel.BLOCKED]
        
        if not is_safe and not allow_dangerous:
            sanitized_query = ""
            
        return QuerySanitizationResult(
            original_query=original_query,
            sanitized_query=sanitized_query,
            risk_level=risk_level,
            issues_found=issues,
            parameters=parameters,
            is_safe=is_safe,
            blocked_reason="High risk query" if not is_safe else None
        )
    
    def _parameterize_query(self, query: str) -> Tuple[str, Dict[str, Any]]:
        """
        Convert query to parameterized form
        """
        
        parameters = {}
        param_count = 0
        
        # Replace string literals
        def replace_string(match):
            nonlocal param_count
            param_count += 1
            param_name = f"param_{param_count}"
            parameters[param_name] = match.group(1)
            return f":{param_name}"
        
        # Replace single-quoted strings
        parameterized = re.sub(r"'([^']*)'", replace_string, query)
        
        # Replace numeric literals
        def replace_number(match):
            nonlocal param_count
            param_count += 1
            param_name = f"param_{param_count}"
            value = match.group(0)
            parameters[param_name] = float(value) if '.' in value else int(value)
            return f":{param_name}"
        
        # Replace numbers not part of identifiers
        parameterized = re.sub(r'\b\d+\.?\d*\b', replace_number, parameterized)
        
        return parameterized, parameters
    
    def apply_rls(
        self,
        query: str,
        context: SecurityContext,
        tables: List[str]
    ) -> str:
        """
        Apply Row-Level Security policies to query
        """
        
        # Parse query
        try:
            parsed = sqlparse.parse(query)[0]
            query_type = parsed.get_type()
            
            # Only apply to SELECT, UPDATE, DELETE
            if query_type not in ['SELECT', 'UPDATE', 'DELETE']:
                return query
            
            # Find applicable policies
            applicable_policies = []
            for policy in self.rls_policies.values():
                if not policy.enabled:
                    continue
                    
                # Check if policy applies to role
                if policy.applies_to_roles and context.role not in policy.applies_to_roles:
                    if context.role != 'admin':  # Admin bypasses RLS
                        continue
                
                # Check if policy applies to tables
                for table in tables:
                    if self._table_matches_pattern(table, policy.table_name):
                        applicable_policies.append((table, policy))
            
            # Apply policies
            if not applicable_policies:
                return query
            
            # Build WHERE clause additions
            where_conditions = []
            for table, policy in applicable_policies:
                condition = policy.generate_sql_filter(context)
                if table != '*':
                    condition = f"{table}.{condition}"
                where_conditions.append(f"({condition})")
            
            # Add to query
            if where_conditions:
                rls_filter = ' AND '.join(where_conditions)
                
                # Simple WHERE clause addition (would need proper SQL parsing for complex queries)
                if 'WHERE' in query.upper():
                    query = re.sub(
                        r'(WHERE\s+)',
                        f'\\1({rls_filter}) AND ',
                        query,
                        flags=re.IGNORECASE
                    )
                else:
                    # Add WHERE clause before ORDER BY, GROUP BY, or end
                    for keyword in ['ORDER BY', 'GROUP BY', 'LIMIT', ';', '$']:
                        pattern = f'({keyword})'
                        if keyword in query.upper() or keyword in [';', '$']:
                            query = re.sub(
                                pattern,
                                f' WHERE {rls_filter} \\1',
                                query + ('$' if keyword == '$' else ''),
                                flags=re.IGNORECASE
                            ).rstrip('$')
                            break
            
            logger.info(
                "RLS applied",
                original_query=query[:100],
                policies_applied=len(applicable_policies),
                user_role=context.role
            )
            
        except Exception as e:
            logger.error(f"Error applying RLS: {e}")
            # Return original query if RLS fails (safer to deny)
            raise ValueError(f"Failed to apply row-level security: {e}")
        
        return query
    
    def _table_matches_pattern(self, table: str, pattern: str) -> bool:
        """Check if table matches pattern (supports wildcards)"""
        if pattern == '*':
            return True
        if '*' in pattern:
            regex_pattern = pattern.replace('*', '.*')
            return bool(re.match(f'^{regex_pattern}$', table))
        return table == pattern
    
    def mask_sensitive_data(
        self,
        data: Any,
        context: SecurityContext,
        masking_rules: Optional[Dict[str, DataMaskingType]] = None
    ) -> Any:
        """
        Mask sensitive data based on rules and context
        """
        
        if masking_rules is None:
            masking_rules = self._get_default_masking_rules()
        
        if isinstance(data, dict):
            masked = {}
            for key, value in data.items():
                if key in masking_rules:
                    masked[key] = self._apply_masking(value, masking_rules[key], context)
                elif isinstance(value, (dict, list)):
                    masked[key] = self.mask_sensitive_data(value, context, masking_rules)
                else:
                    masked[key] = value
            return masked
            
        elif isinstance(data, list):
            return [self.mask_sensitive_data(item, context, masking_rules) for item in data]
            
        else:
            # Check if data needs masking based on content
            if self._is_sensitive_value(str(data)):
                return self._apply_masking(data, DataMaskingType.PARTIAL, context)
            return data
    
    def _apply_masking(
        self,
        value: Any,
        masking_type: DataMaskingType,
        context: SecurityContext
    ) -> Any:
        """Apply specific masking type to value"""
        
        if value is None:
            return None
            
        value_str = str(value)
        
        if masking_type == DataMaskingType.NONE:
            return value
            
        elif masking_type == DataMaskingType.PARTIAL:
            # Show first and last characters
            if len(value_str) <= 4:
                return '*' * len(value_str)
            return value_str[0] + '*' * (len(value_str) - 2) + value_str[-1]
            
        elif masking_type == DataMaskingType.HASH:
            # Return hash of value
            return hashlib.sha256(value_str.encode()).hexdigest()[:8]
            
        elif masking_type == DataMaskingType.REDACT:
            # Complete redaction
            return '[REDACTED]'
            
        elif masking_type == DataMaskingType.ENCRYPT:
            # Would use actual encryption here
            return f"[ENCRYPTED:{len(value_str)}]"
            
        return value
    
    def _get_default_masking_rules(self) -> Dict[str, DataMaskingType]:
        """Get default masking rules for common sensitive fields"""
        
        return {
            'password': DataMaskingType.REDACT,
            'ssn': DataMaskingType.PARTIAL,
            'social_security_number': DataMaskingType.PARTIAL,
            'credit_card': DataMaskingType.PARTIAL,
            'card_number': DataMaskingType.PARTIAL,
            'cvv': DataMaskingType.REDACT,
            'pin': DataMaskingType.REDACT,
            'api_key': DataMaskingType.PARTIAL,
            'secret': DataMaskingType.REDACT,
            'token': DataMaskingType.PARTIAL,
            'email': DataMaskingType.PARTIAL,
            'phone': DataMaskingType.PARTIAL,
            'phone_number': DataMaskingType.PARTIAL,
            'address': DataMaskingType.PARTIAL,
            'salary': DataMaskingType.HASH,
            'income': DataMaskingType.HASH,
            'date_of_birth': DataMaskingType.PARTIAL,
            'dob': DataMaskingType.PARTIAL,
        }
    
    def _is_sensitive_value(self, value: str) -> bool:
        """Check if value appears to be sensitive"""
        
        # Patterns for sensitive data
        patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Credit card
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # Phone
        ]
        
        for pattern in patterns:
            if re.search(pattern, value):
                return True
                
        return False
    
    def audit_log_action(
        self,
        context: SecurityContext,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        query: Optional[str] = None,
        data_accessed: List[str] = None,
        data_modified: Dict[str, Any] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        risk_level: QueryRiskLevel = QueryRiskLevel.SAFE
    ) -> AuditLogEntry:
        """
        Create comprehensive audit log entry
        """
        
        # Determine compliance tags
        compliance_tags = []
        
        # GDPR compliance
        if resource_type in ['user_data', 'personal_information']:
            compliance_tags.append('GDPR')
            
        # HIPAA compliance
        if resource_type in ['medical_records', 'health_data']:
            compliance_tags.append('HIPAA')
            
        # PCI compliance
        if resource_type in ['payment_data', 'credit_card']:
            compliance_tags.append('PCI-DSS')
            
        # SOC2 compliance
        if action in ['DELETE', 'UPDATE'] or not success:
            compliance_tags.append('SOC2')
        
        entry = AuditLogEntry(
            id=uuid4(),
            timestamp=datetime.utcnow(),
            user_id=context.user_id,
            tenant_id=context.tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            query=query[:1000] if query else None,  # Truncate long queries
            data_accessed=data_accessed or [],
            data_modified=data_modified or {},
            security_context={
                'role': context.role,
                'permissions': list(context.permissions),
                'security_clearance': context.security_clearance.value,
                'mfa_verified': context.mfa_verified
            },
            ip_address=context.ip_address or 'unknown',
            user_agent=None,
            session_id=context.session_id or 'unknown',
            success=success,
            error_message=error_message,
            risk_level=risk_level,
            compliance_tags=compliance_tags
        )
        
        # Store in audit log
        self.audit_log.append(entry)
        
        # Log high-risk actions
        if risk_level in [QueryRiskLevel.HIGH, QueryRiskLevel.CRITICAL]:
            logger.warning(
                "High-risk action logged",
                action=action,
                user_id=str(context.user_id),
                risk_level=risk_level.value,
                resource_type=resource_type
            )
        
        # Alert on failures
        if not success:
            logger.error(
                "Action failed",
                action=action,
                user_id=str(context.user_id),
                error=error_message
            )
        
        return entry
    
    def generate_compliance_report(
        self,
        start_date: datetime,
        end_date: datetime,
        compliance_type: str = 'all'
    ) -> Dict[str, Any]:
        """
        Generate compliance report from audit logs
        """
        
        relevant_logs = [
            log for log in self.audit_log
            if start_date <= log.timestamp <= end_date
        ]
        
        if compliance_type != 'all':
            relevant_logs = [
                log for log in relevant_logs
                if compliance_type in log.compliance_tags
            ]
        
        # Analyze logs
        report = {
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'compliance_type': compliance_type,
            'total_actions': len(relevant_logs),
            'actions_by_type': defaultdict(int),
            'actions_by_user': defaultdict(int),
            'failed_actions': 0,
            'high_risk_actions': 0,
            'data_access_summary': defaultdict(int),
            'compliance_violations': [],
            'recommendations': []
        }
        
        for log in relevant_logs:
            report['actions_by_type'][log.action] += 1
            report['actions_by_user'][str(log.user_id)] += 1
            
            if not log.success:
                report['failed_actions'] += 1
                
            if log.risk_level in [QueryRiskLevel.HIGH, QueryRiskLevel.CRITICAL]:
                report['high_risk_actions'] += 1
                
            for data in log.data_accessed:
                report['data_access_summary'][data] += 1
        
        # Check for violations
        if report['failed_actions'] > len(relevant_logs) * 0.1:
            report['compliance_violations'].append({
                'type': 'high_failure_rate',
                'description': f"Failure rate exceeds 10%: {report['failed_actions']/len(relevant_logs)*100:.1f}%",
                'severity': 'medium'
            })
        
        if report['high_risk_actions'] > 0:
            report['compliance_violations'].append({
                'type': 'high_risk_actions',
                'description': f"High risk actions detected: {report['high_risk_actions']}",
                'severity': 'high'
            })
        
        # Add recommendations
        if report['compliance_violations']:
            report['recommendations'].append("Review and address compliance violations immediately")
            report['recommendations'].append("Implement additional access controls for high-risk operations")
            
        if report['failed_actions'] > 0:
            report['recommendations'].append("Investigate failed actions for potential security issues")
        
        return report
    
    def whitelist_query(self, query: str):
        """Add query to whitelist"""
        query_hash = hashlib.sha256(query.strip().encode()).hexdigest()
        self.query_whitelist.add(query_hash)
        logger.info(f"Query whitelisted: {query_hash[:8]}...")
    
    def add_blocked_pattern(self, pattern: str):
        """Add pattern to blocked list"""
        self.blocked_patterns.add(pattern)
        logger.info(f"Pattern blocked: {pattern}")
    
    def mark_table_sensitive(self, table_name: str, columns: Optional[List[str]] = None):
        """Mark table or columns as sensitive"""
        self.sensitive_tables.add(table_name)
        if columns:
            self.sensitive_columns[table_name].update(columns)
        logger.info(f"Marked sensitive: {table_name} with columns {columns}")
    
    def export_audit_logs(
        self,
        format: str = 'json',
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> str:
        """Export audit logs for external analysis"""
        
        logs = self.audit_log
        
        if start_date:
            logs = [log for log in logs if log.timestamp >= start_date]
        if end_date:
            logs = [log for log in logs if log.timestamp <= end_date]
        
        if format == 'json':
            return json.dumps([log.to_json() for log in logs], indent=2)
        elif format == 'csv':
            # Simple CSV export
            import csv
            import io
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Header
            writer.writerow([
                'timestamp', 'user_id', 'action', 'resource_type',
                'success', 'risk_level', 'compliance_tags'
            ])
            
            # Data
            for log in logs:
                writer.writerow([
                    log.timestamp.isoformat(),
                    str(log.user_id),
                    log.action,
                    log.resource_type,
                    log.success,
                    log.risk_level.value,
                    ','.join(log.compliance_tags)
                ])
            
            return output.getvalue()
        
        return ""


# Global security instance
enterprise_security = EnterpriseSecurity()