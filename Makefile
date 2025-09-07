# B2B AI Assistant - Enterprise Features Makefile

.PHONY: help build up down restart logs test clean monitoring security

# Default target
help:
	@echo "B2B AI Assistant - Enterprise Features"
	@echo "======================================="
	@echo ""
	@echo "Available commands:"
	@echo "  make build       - Build all Docker images"
	@echo "  make up          - Start all services"
	@echo "  make down        - Stop all services"
	@echo "  make restart     - Restart all services"
	@echo "  make logs        - View logs from all services"
	@echo "  make test        - Run enterprise feature tests"
	@echo "  make monitoring  - View monitoring dashboard URLs"
	@echo "  make security    - Run security scan"
	@echo "  make clean       - Clean up volumes and containers"
	@echo ""
	@echo "Enterprise commands:"
	@echo "  make metrics     - View Prometheus metrics"
	@echo "  make dashboard   - Open Grafana dashboard"
	@echo "  make compliance  - Generate compliance report"
	@echo "  make audit       - View audit logs"
	@echo ""

# Build all services
build:
	@echo "Building enterprise services..."
	docker-compose -f docker-compose-enterprise.yml build --no-cache

# Start all services
up:
	@echo "Starting enterprise services..."
	docker-compose -f docker-compose-enterprise.yml up -d
	@echo ""
	@echo "Services started!"
	@echo "================="
	@echo "API:        http://localhost:8000"
	@echo "Metrics:    http://localhost:9090/metrics"
	@echo "Prometheus: http://localhost:9091"
	@echo "Grafana:    http://localhost:3000 (admin/admin)"
	@echo "pgAdmin:    http://localhost:5050 (admin@example.com/admin)"
	@echo ""

# Stop all services
down:
	@echo "Stopping enterprise services..."
	docker-compose -f docker-compose-enterprise.yml down

# Restart all services
restart: down up

# View logs
logs:
	docker-compose -f docker-compose-enterprise.yml logs -f

# View backend logs only
logs-backend:
	docker-compose -f docker-compose-enterprise.yml logs -f backend

# Run tests in Docker
test:
	@echo "Running enterprise feature tests..."
	docker-compose -f docker-compose-enterprise.yml exec backend python3 tests/test_enterprise_features.py

# View monitoring dashboards
monitoring:
	@echo "Monitoring Dashboards"
	@echo "===================="
	@echo "Prometheus: http://localhost:9091"
	@echo "Grafana:    http://localhost:3000"
	@echo "Metrics:    http://localhost:9090/metrics"
	@echo ""
	@echo "Opening dashboards..."
	@command -v xdg-open >/dev/null 2>&1 && xdg-open http://localhost:3000 || \
		command -v open >/dev/null 2>&1 && open http://localhost:3000 || \
		echo "Please open http://localhost:3000 in your browser"

# View current metrics
metrics:
	@echo "Current Metrics"
	@echo "==============="
	@curl -s http://localhost:9090/metrics | grep -E "^(query_|llm_|system_|error_)" | head -20

# View dashboard data
dashboard:
	@echo "Dashboard Data"
	@echo "=============="
	@curl -s http://localhost:8000/api/dashboard | python3 -m json.tool

# Generate compliance report
compliance:
	@echo "Generating compliance report..."
	@curl -s "http://localhost:8000/api/compliance-report?start_date=2025-01-01&end_date=2025-01-07" | python3 -m json.tool

# View recent audit logs
audit:
	@echo "Recent Audit Logs"
	@echo "================="
	@docker-compose -f docker-compose-enterprise.yml exec backend python3 -c \
		"from services.security.enterprise_security import enterprise_security; \
		import json; \
		logs = enterprise_security.export_audit_logs('json'); \
		parsed = json.loads(logs); \
		for log in parsed[-10:]: print(json.dumps(log, indent=2))"

# Security scan
security:
	@echo "Running security scan..."
	@echo ""
	@echo "1. Checking SQL injection prevention..."
	@curl -X POST http://localhost:8000/api/query \
		-H "Content-Type: application/json" \
		-d '{"query": "SELECT * FROM users; DROP TABLE users"}' 2>/dev/null | \
		grep -q "blocked" && echo "✓ SQL injection blocked" || echo "✗ SQL injection not blocked"
	@echo ""
	@echo "2. Checking RLS enforcement..."
	@curl -s http://localhost:8000/api/test/rls | grep -q "applied" && \
		echo "✓ RLS is active" || echo "✗ RLS not active"
	@echo ""
	@echo "3. Checking audit logging..."
	@curl -s http://localhost:8000/api/audit/count | grep -q "[0-9]" && \
		echo "✓ Audit logging active" || echo "✗ Audit logging not active"

# Clean up everything
clean:
	@echo "Cleaning up..."
	docker-compose -f docker-compose-enterprise.yml down -v
	@echo "Cleaned up all containers and volumes"

# Database operations
db-shell:
	docker-compose -f docker-compose-enterprise.yml exec postgres psql -U postgres -d b2b_assistant

db-backup:
	@echo "Backing up database..."
	docker-compose -f docker-compose-enterprise.yml exec postgres \
		pg_dump -U postgres b2b_assistant > backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "Database backed up to backup_*.sql"

# Development helpers
shell:
	docker-compose -f docker-compose-enterprise.yml exec backend /bin/bash

python-shell:
	docker-compose -f docker-compose-enterprise.yml exec backend python3

# Health checks
health:
	@echo "Checking service health..."
	@echo ""
	@echo -n "Backend:    "
	@curl -s http://localhost:8000/health | grep -q "ok" && echo "✓ Healthy" || echo "✗ Unhealthy"
	@echo -n "Postgres:   "
	@docker-compose -f docker-compose-enterprise.yml exec postgres pg_isready -q && echo "✓ Ready" || echo "✗ Not ready"
	@echo -n "Redis:      "
	@docker-compose -f docker-compose-enterprise.yml exec redis redis-cli ping | grep -q "PONG" && echo "✓ Ready" || echo "✗ Not ready"
	@echo -n "Prometheus: "
	@curl -s http://localhost:9091/-/ready | grep -q "ready" && echo "✓ Ready" || echo "✗ Not ready"
	@echo -n "Grafana:    "
	@curl -s http://localhost:3000/api/health | grep -q "ok" && echo "✓ Ready" || echo "✗ Not ready"

# Performance test
perf-test:
	@echo "Running performance test..."
	@echo "Sending 100 queries..."
	@for i in {1..100}; do \
		curl -s -X POST http://localhost:8000/api/query \
			-H "Content-Type: application/json" \
			-d '{"query": "SELECT * FROM test_table LIMIT 10"}' > /dev/null; \
	done
	@echo "Complete! Check metrics at http://localhost:9090/metrics"

# View slow queries
slow-queries:
	@echo "Recent Slow Queries (>1s)"
	@echo "========================"
	@curl -s http://localhost:8000/api/monitoring/slow-queries | python3 -m json.tool

# Token cost report
cost-report:
	@echo "AI/LLM Cost Report"
	@echo "=================="
	@curl -s http://localhost:8000/api/monitoring/ai-costs | python3 -m json.tool