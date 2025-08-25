# Backend Makefile for AI Data Analyst Assistant

.PHONY: help install install-dev venv venv-dev clean test test-cov lint format run run-dev docker-build docker-run docker-stop migrate migrate-dev build up down logs

# Variables
PYTHON = python3
VENV_NAME = venv
VENV_DEV_NAME = venv-dev
PIP = $(VENV_NAME)/bin/pip
PIP_DEV = $(VENV_DEV_NAME)/bin/pip
PYTHON_VENV = $(VENV_NAME)/bin/python
PYTHON_DEV = $(VENV_DEV_NAME)/bin/python
UVICORN = $(VENV_NAME)/bin/uvicorn
UVICORN_DEV = $(VENV_DEV_NAME)/bin/uvicorn

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

venv: ## Create production virtual environment
	@echo "Creating production virtual environment..."
	$(PYTHON) -m venv $(VENV_NAME)
	@echo "Virtual environment created. Activate with: source $(VENV_NAME)/bin/activate"

venv-dev: ## Create development virtual environment
	@echo "Creating development virtual environment..."
	$(PYTHON) -m venv $(VENV_DEV_NAME)
	@echo "Development virtual environment created. Activate with: source $(VENV_DEV_NAME)/bin/activate"

install: venv ## Install production dependencies
	@echo "Installing production dependencies..."
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "Production dependencies installed"

install-dev: venv-dev ## Install development dependencies
	@echo "Installing development dependencies..."
	$(PIP_DEV) install --upgrade pip
	$(PIP_DEV) install -r requirements.txt
	$(PIP_DEV) install -r requirements-dev.txt
	@echo "Development dependencies installed"

clean: ## Clean up virtual environments and cache
	@echo "Cleaning up..."
	rm -rf $(VENV_NAME)
	rm -rf $(VENV_DEV_NAME)
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	@echo "Cleanup complete"

test: ## Run tests
	@echo "Running tests..."
	$(PYTHON_VENV) -m pytest tests/ -v

test-cov: ## Run tests with coverage
	@echo "Running tests with coverage..."
	$(PYTHON_VENV) -m pytest tests/ --cov=. --cov-report=html --cov-report=term

lint: ## Run linting
	@echo "Running linting..."
	$(PYTHON_VENV) -m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	$(PYTHON_VENV) -m flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

format: ## Format code with black
	@echo "Formatting code..."
	$(PYTHON_VENV) -m black . --line-length=127

run: ## Run production server
	@echo "Starting production server..."
	$(UVICORN) main:app --host 0.0.0.0 --port 8000 --workers 4

run-dev: ## Run development server with auto-reload
	@echo "Starting development server..."
	$(UVICORN_DEV) main:app --host 0.0.0.0 --port 8000 --reload

migrate: ## Run database migrations
	@echo "Running database migrations..."
	$(PYTHON_VENV) -m alembic upgrade head

migrate-dev: ## Run database migrations (development)
	@echo "Running database migrations (development)..."
	$(PYTHON_DEV) -m alembic upgrade head

docker-build: ## Build Docker image
	@echo "Building Docker image..."
	docker build -t ai-data-analyst-backend .

docker-run: ## Run Docker container
	@echo "Running Docker container..."
	docker run -d --name ai-backend -p 8000:8000 --env-file .env ai-data-analyst-backend

docker-stop: ## Stop Docker container
	@echo "Stopping Docker container..."
	docker stop ai-backend || true
	docker rm ai-backend || true

docker-compose-up: ## Start services with docker-compose
	@echo "Starting services with docker-compose..."
	docker-compose up -d

docker-compose-down: ## Stop services with docker-compose
	@echo "Stopping services with docker-compose..."
	docker-compose down

docker-compose-logs: ## View docker-compose logs
	@echo "Viewing docker-compose logs..."
	docker-compose logs -f

setup: install ## Setup production environment
	@echo "Production environment setup complete"

setup-dev: install-dev ## Setup development environment
	@echo "Development environment setup complete"

build: ## Build Docker Compose services
	@echo "Building Docker Compose services..."
	docker-compose build

up: ## Start services with Docker Compose
	@echo "Starting services with Docker Compose..."
	docker-compose up -d

down: ## Stop services with Docker Compose
	@echo "Stopping services with Docker Compose..."
	docker-compose down

logs: ## View Docker Compose logs (follow mode)
	@echo "Viewing Docker Compose logs..."
	docker-compose logs -f 