# Authentication System Documentation

This document describes the comprehensive authentication system implemented following Domain-Driven Design (DDD) principles.

## Features

✅ **Complete Authentication Flow**
- User registration with email validation
- Login with email/password
- Access token (JWT) with 30-minute expiration
- Refresh token with 30-day expiration  
- Token refresh mechanism
- Logout (single device)
- Logout all devices
- Password change with automatic token revocation

✅ **Security Features**
- SHA-512 password hashing with salt
- Secret word integration for enhanced security
- JWT tokens with JTI (JWT ID) for revocation
- Refresh token revocation in database
- Automatic cleanup of expired tokens
- Role-based access control (RBAC)

✅ **DDD Architecture**
- Domain entities (`User`, `RefreshToken`)
- Value objects (`Password`, `JWTPayload`)
- Use cases for business logic
- Repository pattern for data access
- Clean separation of concerns

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - Logout (revoke refresh token)
- `POST /api/v1/auth/logout-all` - Logout from all devices
- `POST /api/v1/auth/change-password` - Change password
- `GET /api/v1/auth/me` - Get current user info

## Architecture Overview

```
├── domain/
│   ├── entities/
│   │   ├── user.py              # User entity with password methods
│   │   └── refresh_token.py     # Refresh token entity with validation
│   └── value_objects/
│       ├── password.py          # SHA-512 password hashing
│       └── jwt_payload.py       # JWT payload structure
│
├── application/
│   └── use_cases/
│       └── auth_use_cases.py    # Business logic use cases
│
├── infrastructure/
│   ├── database/
│   │   └── models/
│   │       ├── user_model.py         # SQLAlchemy user model
│   │       └── refresh_token_model.py # SQLAlchemy refresh token model
│   └── repositories/
│       ├── user_repository.py         # User data access
│       └── refresh_token_repository.py # Token data access
│
├── services/
│   └── jwt_service.py           # JWT token management
│
└── presentation/
    ├── api/
    │   └── auth_controller.py   # FastAPI endpoints
    └── schemas/
        └── auth_schemas.py      # Pydantic request/response models
```

## Password Security

The system uses SHA-512 hashing with the following features:

1. **Salt Generation**: Each password gets a unique 64-character salt
2. **Secret Word**: Additional secret from environment for extra security
3. **Combination**: `password + secret_word + salt` before hashing
4. **Storage**: Hash and salt stored separately in database

## JWT Token System

### Access Tokens
- **Purpose**: API authorization
- **Expiration**: 30 minutes (configurable)
- **Type**: Stateless JWT
- **Claims**: user_id, tenant_id, email, role, jti, exp, iat, type

### Refresh Tokens
- **Purpose**: Renew access tokens
- **Expiration**: 30 days (configurable)
- **Type**: JWT + Database storage
- **Revocation**: Stored in database for instant revocation
- **JTI**: Unique identifier for each token

## Database Schema

### Users Table
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(128) NOT NULL,  -- SHA-512 hash
    password_salt VARCHAR(64) NOT NULL,     -- Unique salt
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL DEFAULT 'viewer',
    is_active BOOLEAN DEFAULT true,
    last_login TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### Refresh Tokens Table
```sql
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    jti VARCHAR(36) UNIQUE NOT NULL,        -- JWT ID
    expires_at TIMESTAMP NOT NULL,
    is_revoked BOOLEAN DEFAULT false,
    revoked_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

## Configuration

Required environment variables:

```bash
# Security (required)
SECRET_KEY=your-super-secret-key-at-least-32-characters
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30

# Database (required)
INTERNAL_DATABASE_URL=postgresql+asyncpg://user:pass@host/db
```

## Usage Examples

### Registration
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "123e4567-e89b-12d3-a456-426614174000",
    "email": "user@example.com",
    "password": "secure_password123",
    "full_name": "John Doe",
    "role": "viewer"
  }'
```

### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password123"
  }'
```

### Using Access Token
```bash
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:8000/api/v1/auth/me
```

### Token Refresh
```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

## Testing

Run the test suite:

```bash
cd backend
python test_auth.py
```

The test suite validates:
- Password hashing and verification
- JWT token creation and validation
- Complete authentication flow
- Token refresh mechanism
- Token revocation
- Error handling

## Security Considerations

1. **Password Storage**: Never store plain passwords
2. **JWT Secrets**: Use strong, random secret keys
3. **Token Expiration**: Short-lived access tokens
4. **Token Revocation**: Refresh tokens can be instantly revoked
5. **HTTPS**: Always use HTTPS in production
6. **Secret Management**: Store secrets in environment variables
7. **Rate Limiting**: Implement rate limiting for auth endpoints
8. **Password Policies**: Enforce strong password requirements

## Migration

To apply the authentication database changes:

1. Run the migration:
   ```bash
   alembic upgrade head
   ```

2. For existing users, passwords will need to be reset as the hashing method has changed.

## Monitoring

Key metrics to monitor:
- Failed login attempts
- Token refresh frequency  
- Active refresh tokens per user
- Expired token cleanup efficiency

## Production Checklist

- [ ] Strong SECRET_KEY (32+ characters)
- [ ] HTTPS enabled
- [ ] Database connection secured
- [ ] Rate limiting on auth endpoints
- [ ] Password complexity requirements
- [ ] Token cleanup scheduled job
- [ ] Monitoring and alerting setup
- [ ] Backup strategy for user data

## Future Enhancements

- Multi-factor authentication (MFA)
- OAuth2/OIDC integration
- Password reset via email
- Account lockout after failed attempts
- Audit logging for security events
- Session management improvements