#!/usr/bin/env python3
"""
Simple test script for authentication system
Run this to validate the complete authentication flow
"""

import asyncio
import sys
from datetime import datetime
from uuid import uuid4

from domain.entities.user import User
from domain.entities.refresh_token import RefreshToken
from domain.value_objects.password import Password
from domain.value_objects.jwt_payload import JWTPayload
from services.jwt_service import JWTService
from application.use_cases.auth_use_cases import RegisterUserUseCase, LoginUseCase
from shared.constants import UserRole
from config import settings


class MockRefreshTokenRepository:
    """Mock repository for testing."""
    
    def __init__(self):
        self.tokens = {}
    
    async def create(self, refresh_token: RefreshToken) -> RefreshToken:
        self.tokens[refresh_token.jti] = refresh_token
        return refresh_token
    
    async def get_by_jti(self, jti: str):
        return self.tokens.get(jti)
    
    async def update(self, refresh_token: RefreshToken):
        self.tokens[refresh_token.jti] = refresh_token
        return refresh_token
    
    async def get_active_tokens_for_user(self, user_id):
        return [token for token in self.tokens.values() 
                if token.user_id == user_id and token.is_valid()]
    
    async def delete_expired_tokens(self):
        expired = [jti for jti, token in self.tokens.items() if token.is_expired()]
        for jti in expired:
            del self.tokens[jti]
        return len(expired)


class MockUserRepository:
    """Mock user repository for testing."""
    
    def __init__(self):
        self.users = {}
        self.users_by_email = {}
    
    async def create(self, tenant_id, email, password, full_name, role=UserRole.VIEWER, is_active=True):
        user = User(
            tenant_id=tenant_id,
            email=email,
            password=password,
            full_name=full_name,
            role=role,
            is_active=is_active
        )
        self.users[user.id] = user
        self.users_by_email[email] = user
        return user
    
    async def find_by_email(self, email):
        return self.users_by_email.get(email)
    
    async def get_by_id(self, user_id):
        return self.users.get(user_id)
    
    async def update(self, user):
        self.users[user.id] = user
        return user


class MockTenantRepository:
    """Mock tenant repository for testing."""
    
    def __init__(self):
        self.tenant_id = uuid4()
    
    async def get_by_id(self, tenant_id):
        return {"id": tenant_id, "name": "Test Tenant"}


async def test_password_hashing():
    """Test SHA-512 password hashing."""
    print("🔐 Testing SHA-512 password hashing...")
    
    password = Password.create_from_plain("test_password123", settings.secret_key)
    
    # Verify correct password
    assert password.verify("test_password123", settings.secret_key), "Password verification failed"
    
    # Verify incorrect password fails
    assert not password.verify("wrong_password", settings.secret_key), "Wrong password should fail"
    
    print("✅ Password hashing tests passed")


async def test_jwt_tokens():
    """Test JWT token creation and verification."""
    print("🎟️ Testing JWT tokens...")
    
    mock_refresh_repo = MockRefreshTokenRepository()
    jwt_service = JWTService(mock_refresh_repo)
    
    # Create test payload
    payload = JWTPayload(
        user_id=uuid4(),
        tenant_id=uuid4(),
        email="test@example.com",
        role="viewer"
    )
    
    # Test access token
    access_token = jwt_service.create_access_token(payload)
    assert access_token, "Access token creation failed"
    
    verified_payload = await jwt_service.verify_access_token(access_token)
    assert verified_payload is not None, "Access token verification failed"
    assert verified_payload.email == payload.email, "Payload mismatch"
    
    # Test refresh token
    refresh_token, refresh_entity = await jwt_service.create_refresh_token(payload)
    assert refresh_token, "Refresh token creation failed"
    assert refresh_entity.is_valid(), "Refresh token should be valid"
    
    verified_refresh = await jwt_service.verify_refresh_token(refresh_token)
    assert verified_refresh is not None, "Refresh token verification failed"
    
    print("✅ JWT token tests passed")


async def test_authentication_flow():
    """Test complete authentication flow."""
    print("🔑 Testing complete authentication flow...")
    
    # Setup mocks
    user_repo = MockUserRepository()
    tenant_repo = MockTenantRepository()
    refresh_repo = MockRefreshTokenRepository()
    jwt_service = JWTService(refresh_repo)
    
    # Test registration
    register_use_case = RegisterUserUseCase(user_repo, tenant_repo)
    user = await register_use_case.execute(
        tenant_id=tenant_repo.tenant_id,
        email="test@example.com",
        password="test_password123",
        full_name="Test User",
        role=UserRole.VIEWER
    )
    
    assert user.email == "test@example.com", "User registration failed"
    print("✅ User registration successful")
    
    # Test login
    login_use_case = LoginUseCase(user_repo, jwt_service)
    login_result = await login_use_case.execute("test@example.com", "test_password123")
    
    assert "access_token" in login_result, "Login should return access token"
    assert "refresh_token" in login_result, "Login should return refresh token"
    assert login_result["user"]["email"] == "test@example.com", "User data mismatch"
    
    print("✅ User login successful")
    
    # Test token refresh
    refresh_token = login_result["refresh_token"]
    new_tokens = await jwt_service.refresh_access_token(refresh_token)
    
    assert new_tokens is not None, "Token refresh failed"
    new_access, new_refresh = new_tokens
    assert new_access != login_result["access_token"], "New access token should be different"
    
    print("✅ Token refresh successful")
    
    # Test token revocation
    revoke_success = await jwt_service.revoke_refresh_token(
        (await jwt_service.verify_refresh_token(new_refresh)).jti
    )
    assert revoke_success, "Token revocation failed"
    
    # Verify revoked token doesn't work
    revoked_tokens = await jwt_service.refresh_access_token(new_refresh)
    assert revoked_tokens is None, "Revoked token should not work"
    
    print("✅ Token revocation successful")


async def test_wrong_credentials():
    """Test authentication with wrong credentials."""
    print("❌ Testing wrong credentials...")
    
    user_repo = MockUserRepository()
    tenant_repo = MockTenantRepository()
    refresh_repo = MockRefreshTokenRepository()
    jwt_service = JWTService(refresh_repo)
    
    # Create a user
    register_use_case = RegisterUserUseCase(user_repo, tenant_repo)
    await register_use_case.execute(
        tenant_id=tenant_repo.tenant_id,
        email="test@example.com",
        password="correct_password",
        full_name="Test User"
    )
    
    # Try login with wrong password
    login_use_case = LoginUseCase(user_repo, jwt_service)
    try:
        await login_use_case.execute("test@example.com", "wrong_password")
        assert False, "Login should fail with wrong password"
    except Exception as e:
        assert "Invalid email or password" in str(e), f"Unexpected error: {e}"
    
    print("✅ Wrong credentials properly rejected")


async def main():
    """Run all tests."""
    print("🚀 Starting Authentication System Tests")
    print(f"Secret Key: {settings.secret_key[:10]}...")
    print(f"Access Token Expiry: {settings.access_token_expire_minutes} minutes")
    print(f"Refresh Token Expiry: {settings.refresh_token_expire_days} days")
    print("-" * 50)
    
    try:
        await test_password_hashing()
        await test_jwt_tokens()
        await test_authentication_flow()
        await test_wrong_credentials()
        
        print("-" * 50)
        print("🎉 All authentication tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())