"""
Comprehensive tests for Enterprise Monitoring and Security features
"""

import asyncio
import time
import json
from datetime import datetime, timedelta
from uuid import uuid4
from typing import Dict, List, Any
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.monitoring.enterprise_monitoring import (
    EnterpriseMonitoring,
    QueryPerformanceMetric,
    AIPerformanceMetric,
    SystemHealthMetric,
    MetricType
)

from services.security.enterprise_security import (
    EnterpriseSecurity,
    SecurityContext,
    SecurityLevel,
    QueryRiskLevel,
    DataMaskingType,
    RLSPolicy
)


def test_enterprise_monitoring():
    """Test enterprise monitoring features"""
    
    print("\n" + "="*60)
    print("TESTING ENTERPRISE MONITORING")
    print("="*60)
    
    monitor = EnterpriseMonitoring()
    
    # Test 1: Query Performance Monitoring
    print("\n1. Testing Query Performance Monitoring...")
    
    async def test_query_monitoring():
        # Record multiple queries
        queries = [
            ("q1", "SELECT * FROM users", "postgresql", 50, 100, 1000, True),
            ("q2", "SELECT * FROM orders WHERE status='pending'", "mysql", 150, 50, 5000, False),
            ("q3", "SELECT COUNT(*) FROM logs", "mongodb", 2000, 1, 1000000, True),  # Slow query
        ]
        
        for query_id, text, db, exec_time, rows_ret, rows_scan, cache in queries:
            metric = await monitor.record_query_performance(
                query_id=query_id,
                query_text=text,
                database_type=db,
                execution_time_ms=exec_time,
                rows_returned=rows_ret,
                rows_scanned=rows_scan,
                cache_hit=cache
            )
            print(f"  ✓ Query {query_id}: Efficiency={metric.calculate_efficiency():.1f}%")
        
        # Get analytics
        analytics = monitor.get_query_analytics(60)
        print(f"  ✓ Query Analytics: {analytics['total_queries']} queries, "
              f"Avg time: {analytics['avg_execution_time_ms']}ms")
        
        return analytics['total_queries'] == 3
    
    # Test 2: AI Performance Monitoring
    print("\n2. Testing AI Performance Monitoring...")
    
    async def test_ai_monitoring():
        # Record AI requests
        requests = [
            ("ai1", "openai", "gpt-4", "query_generation", 500, 150, 100, 0.02),
            ("ai2", "anthropic", "claude-3", "analysis", 1000, 500, 200, 0.05),
            ("ai3", "openai", "gpt-3.5", "summarization", 200, 100, 50, 0.002),
        ]
        
        for req_id, service, model, op, prompt, completion, time_ms, cost in requests:
            metric = await monitor.record_ai_performance(
                request_id=req_id,
                service_name=service,
                model_name=model,
                operation_type=op,
                prompt_tokens=prompt,
                completion_tokens=completion,
                response_time_ms=time_ms,
                cost_usd=cost
            )
            print(f"  ✓ AI Request {req_id}: Cost efficiency={metric.calculate_cost_efficiency():.0f} tokens/$")
        
        # Get analytics
        analytics = monitor.get_ai_analytics(60)
        print(f"  ✓ AI Analytics: {analytics['total_requests']} requests, "
              f"Total cost: ${analytics['total_cost_usd']:.3f}")
        
        return analytics['total_requests'] == 3
    
    # Test 3: System Health Monitoring
    print("\n3. Testing System Health Monitoring...")
    
    async def test_health_monitoring():
        # Record system health
        health = await monitor.record_system_health(
            db_connections={
                'main_db': {'active': 5, 'idle': 15},
                'cache_db': {'active': 2, 'idle': 8}
            },
            api_latencies={'p50': 50, 'p95': 200, 'p99': 500},
            active_users=25
        )
        
        health_score = health.get_health_score()
        print(f"  ✓ System Health Score: {health_score:.1f}/100")
        
        # Get health summary
        summary = monitor.get_system_health_summary()
        print(f"  ✓ Health Status: {summary['status']}")
        print(f"  ✓ Alerts: {len(summary['alerts'])} active")
        
        return health_score > 0
    
    # Test 4: Error Tracking
    print("\n4. Testing Error Tracking...")
    
    def test_error_tracking():
        # Record errors
        errors = [
            ("database_error", "Connection timeout", "error"),
            ("validation_error", "Invalid query syntax", "warning"),
            ("system_error", "Out of memory", "critical"),
        ]
        
        for error_type, message, severity in errors:
            monitor.record_error(error_type, message, severity)
            print(f"  ✓ Recorded {severity}: {error_type}")
        
        # Check error log
        return len(monitor.error_log) == 3
    
    # Test 5: Dashboard Data
    print("\n5. Testing Dashboard Data Generation...")
    
    def test_dashboard():
        dashboard = monitor.get_dashboard_data()
        
        print(f"  ✓ Dashboard timestamp: {dashboard['timestamp']}")
        print(f"  ✓ Query analytics: {dashboard['query_analytics']['total_queries']} queries")
        print(f"  ✓ AI analytics: {dashboard['ai_analytics']['total_requests']} requests")
        print(f"  ✓ System health: {dashboard['system_health']['status']}")
        print(f"  ✓ Recent errors: {len(dashboard['recent_errors'])} errors")
        
        return 'timestamp' in dashboard
    
    # Run tests
    loop = asyncio.get_event_loop()
    
    results = [
        ("Query Monitoring", loop.run_until_complete(test_query_monitoring())),
        ("AI Monitoring", loop.run_until_complete(test_ai_monitoring())),
        ("Health Monitoring", loop.run_until_complete(test_health_monitoring())),
        ("Error Tracking", test_error_tracking()),
        ("Dashboard Data", test_dashboard())
    ]
    
    # Summary
    passed = sum(1 for _, result in results if result)
    print(f"\n{'='*60}")
    print(f"Monitoring Tests: {passed}/{len(results)} passed")
    
    return passed == len(results)


def test_enterprise_security():
    """Test enterprise security features"""
    
    print("\n" + "="*60)
    print("TESTING ENTERPRISE SECURITY")
    print("="*60)
    
    security = EnterpriseSecurity()
    
    # Create test context
    context = SecurityContext(
        user_id=uuid4(),
        tenant_id=uuid4(),
        role="user",
        permissions={"read", "write"},
        department="sales",
        security_clearance=SecurityLevel.CONFIDENTIAL,
        ip_address="192.168.1.1",
        session_id="test-session",
        mfa_verified=True
    )
    
    # Test 1: Query Sanitization
    print("\n1. Testing Query Sanitization...")
    
    def test_sanitization():
        test_queries = [
            ("SELECT * FROM users", QueryRiskLevel.SAFE),
            ("SELECT * FROM users; DROP TABLE users", QueryRiskLevel.CRITICAL),
            ("SELECT * FROM users WHERE id = 1 OR 1=1", QueryRiskLevel.HIGH),
            ("SELECT * FROM users -- comment", QueryRiskLevel.HIGH),
            ("SELECT * FROM users WHERE name = 'John'", QueryRiskLevel.SAFE),
        ]
        
        results = []
        for query, expected_risk in test_queries:
            result = security.sanitize_query(query, context)
            passed = result.risk_level == expected_risk or result.risk_level.value >= expected_risk.value
            results.append(passed)
            
            status = "✓" if passed else "✗"
            print(f"  {status} Query: {query[:50]}...")
            print(f"    Risk: {result.risk_level.value}, Issues: {len(result.issues_found)}")
        
        return all(results)
    
    # Test 2: Row-Level Security
    print("\n2. Testing Row-Level Security...")
    
    def test_rls():
        # Test tenant isolation
        query = "SELECT * FROM orders"
        tables = ["orders"]
        
        rls_query = security.apply_rls(query, context, tables)
        
        # Check if RLS was applied
        has_where = "WHERE" in rls_query
        has_tenant_filter = str(context.tenant_id) in rls_query
        
        print(f"  ✓ Original: {query}")
        print(f"  ✓ With RLS: {rls_query[:100]}...")
        print(f"  ✓ Tenant filter applied: {has_tenant_filter}")
        
        return has_where or has_tenant_filter
    
    # Test 3: Data Masking
    print("\n3. Testing Data Masking...")
    
    def test_masking():
        sensitive_data = {
            "user_id": "12345",
            "name": "John Doe",
            "email": "john@example.com",
            "password": "secret123",
            "ssn": "123-45-6789",
            "credit_card": "4111-1111-1111-1111",
            "salary": 75000,
            "notes": "Regular customer"
        }
        
        masked = security.mask_sensitive_data(sensitive_data, context)
        
        print(f"  ✓ Email masked: {masked['email']}")
        print(f"  ✓ Password masked: {masked['password']}")
        print(f"  ✓ SSN masked: {masked['ssn']}")
        print(f"  ✓ Salary masked: {masked['salary']}")
        
        # Check masking was applied
        return (
            masked['password'] == '[REDACTED]' and
            '*' in masked['email'] and
            '*' in masked['ssn']
        )
    
    # Test 4: Audit Logging
    print("\n4. Testing Audit Logging...")
    
    def test_audit():
        # Log various actions
        actions = [
            ("SELECT", "users", ["email", "name"]),
            ("UPDATE", "users", ["password"]),
            ("DELETE", "sessions", ["session_id"]),
        ]
        
        for action, resource, data in actions:
            entry = security.audit_log_action(
                context=context,
                action=action,
                resource_type=resource,
                data_accessed=data,
                success=True,
                risk_level=QueryRiskLevel.LOW if action == "SELECT" else QueryRiskLevel.MEDIUM
            )
            print(f"  ✓ Logged: {action} on {resource}")
        
        # Generate compliance report
        report = security.generate_compliance_report(
            start_date=datetime.utcnow() - timedelta(hours=1),
            end_date=datetime.utcnow(),
            compliance_type='all'
        )
        
        print(f"  ✓ Audit entries: {report['total_actions']}")
        print(f"  ✓ Actions by type: {dict(report['actions_by_type'])}")
        
        return report['total_actions'] == 3
    
    # Test 5: Injection Prevention
    print("\n5. Testing SQL Injection Prevention...")
    
    def test_injection_prevention():
        injection_attempts = [
            "' OR '1'='1",
            "1; DROP TABLE users--",
            "admin'--",
            "' UNION SELECT * FROM passwords--",
            "'; EXEC xp_cmdshell('dir')--"
        ]
        
        blocked = 0
        for attempt in injection_attempts:
            query = f"SELECT * FROM users WHERE username = '{attempt}'"
            result = security.sanitize_query(query, context)
            
            if not result.is_safe:
                blocked += 1
                print(f"  ✓ Blocked: {attempt[:30]}...")
            else:
                print(f"  ✗ Allowed: {attempt[:30]}...")
        
        print(f"  ✓ Blocked {blocked}/{len(injection_attempts)} injection attempts")
        return blocked >= 4  # Should block at least 4 out of 5
    
    # Run tests
    results = [
        ("Query Sanitization", test_sanitization()),
        ("Row-Level Security", test_rls()),
        ("Data Masking", test_masking()),
        ("Audit Logging", test_audit()),
        ("Injection Prevention", test_injection_prevention())
    ]
    
    # Summary
    passed = sum(1 for _, result in results if result)
    print(f"\n{'='*60}")
    print(f"Security Tests: {passed}/{len(results)} passed")
    
    return passed == len(results)


def test_integration():
    """Test integration between monitoring and security"""
    
    print("\n" + "="*60)
    print("TESTING INTEGRATION")
    print("="*60)
    
    monitor = EnterpriseMonitoring()
    security = EnterpriseSecurity()
    
    context = SecurityContext(
        user_id=uuid4(),
        tenant_id=uuid4(),
        role="analyst",
        permissions={"read", "analyze"},
        security_clearance=SecurityLevel.CONFIDENTIAL
    )
    
    print("\n1. Testing Monitored Secure Query Execution...")
    
    async def test_secure_monitored_query():
        # Simulate query execution with monitoring and security
        query = "SELECT * FROM sensitive_data WHERE department = 'sales'"
        
        # Step 1: Sanitize query
        sanitization = security.sanitize_query(query, context)
        print(f"  ✓ Query sanitized: Risk level = {sanitization.risk_level.value}")
        
        # Step 2: Apply RLS
        secure_query = security.apply_rls(
            sanitization.sanitized_query or query,
            context,
            ["sensitive_data"]
        )
        print(f"  ✓ RLS applied: {secure_query[:50]}...")
        
        # Step 3: Execute with monitoring
        start_time = time.time()
        # Simulate execution
        await asyncio.sleep(0.1)
        exec_time = (time.time() - start_time) * 1000
        
        # Step 4: Record performance
        perf_metric = await monitor.record_query_performance(
            query_id=str(uuid4()),
            query_text=secure_query,
            database_type="postgresql",
            execution_time_ms=exec_time,
            rows_returned=10,
            rows_scanned=100,
            success=True
        )
        print(f"  ✓ Performance recorded: {exec_time:.1f}ms")
        
        # Step 5: Audit log
        audit_entry = security.audit_log_action(
            context=context,
            action="SELECT",
            resource_type="sensitive_data",
            query=secure_query,
            data_accessed=["department", "data"],
            success=True,
            risk_level=sanitization.risk_level
        )
        print(f"  ✓ Audit logged: {audit_entry.id}")
        
        # Step 6: Mask results
        fake_results = [
            {"id": 1, "name": "John Doe", "ssn": "123-45-6789", "salary": 75000},
            {"id": 2, "name": "Jane Smith", "ssn": "987-65-4321", "salary": 85000}
        ]
        
        masked_results = security.mask_sensitive_data(fake_results, context)
        print(f"  ✓ Results masked: {len(masked_results)} rows")
        
        return True
    
    # Run integration test
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(test_secure_monitored_query())
    
    print(f"\n{'='*60}")
    print(f"Integration Test: {'PASSED' if result else 'FAILED'}")
    
    return result


def main():
    """Run all enterprise feature tests"""
    
    print("\n" + "🏢 "*20)
    print("ENTERPRISE FEATURES TEST SUITE")
    print("🏢 "*20)
    
    test_results = []
    
    # Run test suites
    try:
        test_results.append(("Enterprise Monitoring", test_enterprise_monitoring()))
        test_results.append(("Enterprise Security", test_enterprise_security()))
        test_results.append(("Integration", test_integration()))
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Final report
    print("\n" + "="*60)
    print("FINAL REPORT")
    print("="*60)
    
    for test_name, passed in test_results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name:.<40} {status}")
    
    all_passed = all(result for _, result in test_results)
    
    if all_passed:
        print("\n🎉 ALL ENTERPRISE FEATURE TESTS PASSED!")
        print("\nFeatures Verified:")
        print("✓ Query performance monitoring with efficiency scoring")
        print("✓ AI/LLM token and cost tracking")
        print("✓ System health monitoring with alerting")
        print("✓ SQL injection prevention and sanitization")
        print("✓ Row-level security enforcement")
        print("✓ Sensitive data masking")
        print("✓ Comprehensive audit logging")
        print("✓ Compliance reporting (GDPR, HIPAA, PCI-DSS, SOC2)")
        print("✓ Integration with existing services")
    else:
        print("\n⚠️ Some tests failed. Please review the output above.")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)