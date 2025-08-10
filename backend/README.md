# AI Data Analyst Assistant - Backend

FastAPI-based backend for the AI Data Analyst Assistant with DDD architecture.

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose (for containerized setup)
- PostgreSQL 15+ (for local development)
- Redis 7+ (for caching and Celery)

### Option 1: Local Development Setup

1. **Create virtual environment and install dependencies:**
   ```bash
   make setup-dev
   ```

2. **Set up environment variables:**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Run the development server:**
   ```bash
   make run-dev
   ```

### Option 2: Docker Setup

1. **Start all services with Docker Compose:**
   ```bash
   docker-compose up -d
   ```

2. **View logs:**
   ```bash
   make docker-compose-logs
   ```

3. **Stop services:**
   ```bash
   make docker-compose-down
   ```

## 📁 Project Structure

```
backend/
├── main.py                 # FastAPI application entry point
├── config.py              # Configuration settings
├── requirements.txt       # Production dependencies
├── requirements-dev.txt   # Development dependencies
├── Makefile              # Build and development commands
├── Dockerfile            # Docker image definition
├── docker-compose.yml    # Multi-service orchestration
├── .dockerignore         # Docker build exclusions
├── env.example           # Environment variables template
├── init.sql              # Database initialization script
├── models/               # Domain models and entities
├── services/             # Business logic services
├── routes/               # API route handlers
└── utils/                # Utility functions
```

## 🛠️ Available Commands

### Makefile Commands

```bash
# Development
make help              # Show all available commands
make setup-dev         # Setup development environment
make run-dev           # Run development server with auto-reload
make test              # Run tests
make test-cov          # Run tests with coverage
make lint              # Run code linting
make format            # Format code with black

# Production
make setup             # Setup production environment
make run               # Run production server
make migrate           # Run database migrations

# Docker
make docker-build      # Build Docker image
make docker-run        # Run Docker container
make docker-stop       # Stop Docker container
make docker-compose-up # Start all services
make docker-compose-down # Stop all services

# Maintenance
make clean             # Clean up virtual environments and cache
```

## 🔧 Configuration

### Environment Variables

Copy `env.example` to `.env` and configure:

- **Database**: PostgreSQL connection string
- **Redis**: Redis connection for caching and Celery
- **Security**: JWT secret key and encryption key
- **AI Services**: OpenAI and Anthropic API keys
- **File Storage**: MinIO configuration

### Database Setup

The application uses PostgreSQL with the following extensions:
- `uuid-ossp` for UUID generation
- `pgvector` for vector operations

Tables are automatically created from `init.sql` when using Docker Compose.

## 🐳 Docker Services

The `docker-compose.yml` includes:

- **backend**: FastAPI application
- **postgres**: PostgreSQL database
- **redis**: Redis for caching and Celery
- **celery-worker**: Background task processing
- **celery-beat**: Scheduled task processing
- **minio**: Object storage for file uploads

## 🔍 API Endpoints

- `GET /` - Health check
- `GET /health` - Detailed health status
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

## 🧪 Testing

```bash
# Run all tests
make test

# Run tests with coverage
make test-cov

# Run specific test file
pytest tests/test_auth.py -v
```

## 📊 Monitoring

- **Health Checks**: Built-in health check endpoints
- **Logging**: Structured JSON logging with structlog
- **Metrics**: Prometheus metrics (if configured)

## 🔒 Security

- JWT-based authentication
- Password hashing with bcrypt
- Encrypted database credentials
- CORS configuration
- Rate limiting (if configured)

## 🚀 Deployment

### Production Docker

```bash
# Build production image
make docker-build

# Run with environment variables
docker run -d --name ai-backend \
  -p 8000:8000 \
  --env-file .env \
  ai-data-analyst-backend
```

### Environment Variables for Production

Ensure all required environment variables are set:
- `SECRET_KEY`: Strong secret key for JWT
- `ENCRYPTION_KEY`: Key for encrypting database credentials
- `INTERNAL_DATABASE_URL`: Production database URL
- `REDIS_URL`: Production Redis URL

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `make test`
5. Format code: `make format`
6. Submit a pull request

## 📝 License

This project is licensed under the MIT License.