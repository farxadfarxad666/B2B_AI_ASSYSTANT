#!/usr/bin/env python3
"""
Debug the login process
"""
import asyncio
import sys
sys.path.append('/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend')

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from infrastructure.database.models.user_model import UserModel
from domain.value_objects.password import Password
from config import settings

async def debug_login():
    # Create async engine
    engine = create_async_engine(
        "postgresql+asyncpg://postgres:password@localhost:5432/ai_analyst",
        echo=True
    )
    
    # Create session factory
    SessionLocal = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with SessionLocal() as session:
        # Find user
        result = await session.execute(
            select(UserModel).where(UserModel.email == "admin@example.com")
        )
        user = result.scalar_one_or_none()
        
        if not user:
            print("❌ User not found!")
            return
        
        print(f"\n✅ User found in database:")
        print(f"   Email: {user.email}")
        print(f"   Role: {user.role}")
        print(f"   Active: {user.is_active}")
        print(f"   Tenant ID: {user.tenant_id}")
        print(f"   Password hash: {user.hashed_password[:80]}...")
        
        # Test password verification
        test_password = "admin123"
        
        # Check the secret key
        print(f"\n🔑 Secret key from settings: {settings.secret_key[:30]}...")
        
        # Create password object from stored hash
        password_obj = Password.create_from_hash(user.hashed_password)
        print(f"\n📝 Password object created:")
        print(f"   Hash format: {'New (with salt)' if '$' in user.hashed_password else 'Legacy'}")
        
        # Test verification
        is_valid = password_obj.verify(test_password, settings.secret_key)
        print(f"\n🔐 Password '{test_password}' verification: {is_valid}")
        
        if not is_valid:
            print("\n❌ Password verification failed!")
            
            # Create a new hash with the correct secret
            new_password = Password.create_from_plain(test_password, settings.secret_key)
            print(f"\n📝 New password hash created:")
            print(f"   Hash: {new_password.hashed_password[:80]}...")
            
            # Update in database
            user.hashed_password = new_password.hashed_password
            await session.commit()
            print("\n✅ Password updated in database!")
        else:
            print("\n✅ Password is correct!")
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(debug_login())