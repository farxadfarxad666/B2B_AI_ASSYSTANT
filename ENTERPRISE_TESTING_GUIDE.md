# Enterprise Features Testing Guide

## 🐳 Docker-Based Testing Only

All enterprise features should be tested using Docker to ensure consistency and proper environment setup.

---

## 🚀 Quick Start

### 1. Prerequisites
```bash
# Ensure Docker and Docker Compose are installed
docker --version
docker-compose --version

# Set environment variables
export OPENAI_API_KEY="your-key-here"
export JWT_SECRET="your-secret-here"
export ENCRYPTION_KEY="your-encryption-key"
```

### 2. Build and Start Services
```bash
# Build all services with enterprise features
make build

# Start all services
make up

# Check health status
make health
```

### 3. Verify Installation
```bash
# Check if services are running
docker-compose -f docker-compose-enterprise.yml ps

# View logs
make logs
```

---

## 🧪 Testing Enterprise Features

### 1. Monitoring Tests

#### Query Performance Monitoring
```bash
# Send test queries
curl -X POST http://localhost:8000/api/query \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM users LIMIT 100",
    "database": "postgresql"
  }'

# View metrics
curl http://localhost:9090/metrics | grep query_

# Check slow queries
make slow-queries
```

#### AI/LLM Cost Tracking
```bash
# Trigger AI query generation
curl -X POST http://localhost:8000/api/ai/generate-query \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me top customers by revenue"
  }'

# View AI costs
make cost-report

# Check token usage
curl http://localhost:9090/metrics | grep llm_
```

#### System Health
```bash
# View health status
make health

# Get dashboard data
make dashboard

# Check Prometheus
open http://localhost:9091
```

### 2. Security Tests

#### SQL Injection Prevention
```bash
# Test injection attempts (should be blocked)
curl -X POST http://localhost:8000/api/query \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM users; DROP TABLE users--"
  }'

# Check if blocked
# Response should contain: "risk_level": "BLOCKED"
```

#### Row-Level Security
```bash
# Test RLS (should add tenant filter)
curl -X POST http://localhost:8000/api/query \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM customer_data",
    "enable_rls": true
  }'

# Verify tenant isolation in response
```

#### Data Masking
```bash
# Query sensitive data (should be masked)
curl -X GET http://localhost:8000/api/users/sensitive \
  -H "Authorization: Bearer ${TOKEN}"

# Check response for masked fields:
# - email: j***@example.com
# - ssn: 1**-**-***9
# - password: [REDACTED]
```

#### Audit Logging
```bash
# View recent audit logs
make audit

# Generate compliance report
make compliance

# Export audit logs
curl http://localhost:8000/api/audit/export?format=json
```

---

## 📊 Monitoring Dashboards

### Grafana (http://localhost:3000)
```bash
# Open Grafana
make monitoring

# Default credentials
Username: admin
Password: admin

# Available dashboards:
- Query Performance
- AI/LLM Usage
- System Health
- Security Events
```

### Prometheus (http://localhost:9091)
```bash
# View Prometheus UI
open http://localhost:9091

# Example queries:
rate(query_execution_time_seconds_sum[5m])
sum(llm_tokens_used_total) by (model)
system_health_score
```

---

## 🔍 Verification Checklist

### Monitoring Features
```bash
# ✓ Query metrics are being collected
curl http://localhost:9090/metrics | grep -c "query_" 
# Should return > 5

# ✓ AI metrics are tracked
curl http://localhost:9090/metrics | grep -c "llm_"
# Should return > 4

# ✓ System health is monitored
curl http://localhost:9090/metrics | grep "system_health_score"
# Should return a value 0-100
```

### Security Features
```bash
# ✓ SQL injection is blocked
make security
# All checks should pass

# ✓ Audit logs are created
curl http://localhost:8000/api/audit/count
# Should return a number > 0

# ✓ RLS is enforced
curl http://localhost:8000/api/test/rls
# Should show "rls_applied": true
```

---

## 🛠️ Troubleshooting

### Common Issues

#### 1. Services not starting
```bash
# Check logs
docker-compose -f docker-compose-enterprise.yml logs backend

# Restart services
make restart
```

#### 2. Metrics not appearing
```bash
# Check Prometheus targets
curl http://localhost:9091/api/v1/targets

# Verify metrics endpoint
curl http://localhost:9090/metrics
```

#### 3. Database connection issues
```bash
# Check database
make db-shell

# Test connection
\conninfo
```

---

## 🎯 Performance Testing

### Load Testing
```bash
# Run performance test (100 queries)
make perf-test

# Check metrics after test
make metrics

# View slow queries
make slow-queries
```

### Stress Testing
```bash
# Using Apache Bench
ab -n 1000 -c 10 -H "Authorization: Bearer ${TOKEN}" \
   http://localhost:8000/api/query

# Monitor during test
watch -n 1 'curl -s http://localhost:9090/metrics | grep -E "query_execution|system_health"'
```

---

## 📝 Test Scenarios

### Scenario 1: High Query Load
1. Start monitoring: `make monitoring`
2. Run load test: `make perf-test`
3. Check slow queries: `make slow-queries`
4. View alerts in Prometheus

### Scenario 2: Security Breach Attempt
1. Enable audit logging
2. Attempt SQL injection
3. Check audit logs: `make audit`
4. Generate compliance report: `make compliance`

### Scenario 3: Cost Optimization
1. Generate multiple AI queries
2. Check cost report: `make cost-report`
3. View token usage in Grafana
4. Analyze cost per model

---

## 🧹 Cleanup

```bash
# Stop all services
make down

# Clean up volumes and data
make clean

# Remove all Docker images
docker-compose -f docker-compose-enterprise.yml down --rmi all
```

---

## 📚 Additional Resources

- [Prometheus Queries](http://localhost:9091/graph)
- [Grafana Dashboards](http://localhost:3000/dashboards)
- [API Documentation](http://localhost:8000/docs)
- [Metrics Endpoint](http://localhost:9090/metrics)

---

## ✅ Success Criteria

Your enterprise features are working correctly if:

1. **Monitoring:**
   - Metrics appear at http://localhost:9090/metrics
   - Grafana dashboards show data
   - Slow queries are logged

2. **Security:**
   - SQL injections are blocked
   - RLS filters are applied
   - Sensitive data is masked
   - Audit logs are generated

3. **Performance:**
   - Query efficiency > 70%
   - API latency p95 < 1000ms
   - System health score > 80

---

*Use `make help` for all available commands*