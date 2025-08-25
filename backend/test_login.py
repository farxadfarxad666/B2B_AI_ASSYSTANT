#!/usr/bin/env python3
"""
Test login directly
"""
import asyncio
import sys
sys.path.append('/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend')

from sqlalchemy import select
from infrastructure.database.internal_db import internal_db
from infrastructure.database.models.user_model import UserModel
from domain.value_objects.password import Password

async def test_login():
    # Connect to database
    await internal_db.connect()
    session = internal_db.get_session()
    
    try:
        # Get the admin user
        async with session() as db:
            result = await db.execute(
                select(UserModel).where(UserModel.email == "admin@example.com")
            )
            user = result.scalar_one_or_none()
            
            if not user:
                print("❌ User not found!")
                return
            
            print(f"✅ User found: {user.email}")
            print(f"   Role: {user.role}")
            print(f"   Active: {user.is_active}")
            print(f"   Tenant ID: {user.tenant_id}")
            print(f"   Password hash: {user.hashed_password[:50]}...")
            
            # Test password verification
            secret_key = "your-super-secret-key-change-this-in-production-123456789"
            password_obj = Password.create_from_hash(user.hashed_password)
            
            # Test with admin123
            test_password = "admin123"
            is_valid = password_obj.verify(test_password, secret_key)
            
            print(f"\n🔐 Password verification for '{test_password}': {is_valid}")
            
            if not is_valid:
                print("\n❌ Password verification failed!")
                print("   This means the hash doesn't match the expected password")
                
                # Let's create the correct hash
                new_password_obj = Password.create_from_plain(test_password, secret_key)
                print(f"\n📝 Correct hash should be:")
                print(f"   {new_password_obj.hashed_password}")
                
                # Update the database
                user.hashed_password = new_password_obj.hashed_password
                await db.commit()
                print("\n✅ Password updated in database!")
            
    finally:
        await internal_db.disconnect()

if __name__ == "__main__":
    asyncio.run(test_login())