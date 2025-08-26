#!/usr/bin/env python3
"""
Create a new super_admin user without tenant_id
"""
import psycopg2
import hashlib
import secrets
import uuid
from datetime import datetime
import sys

def create_password_hash(plain_password: str, secret_word: str) -> str:
    """Create a password hash using SHA-512 with salt."""
    salt = secrets.token_hex(32)
    combined = plain_password + secret_word + salt
    hashed_password = hashlib.sha512(combined.encode()).hexdigest()
    stored_hash = f"{hashed_password}${salt}"
    return stored_hash

def main():
    if len(sys.argv) < 3:
        print("Usage: python create_super_admin.py <email> <password>")
        print("Example: python create_super_admin.py superadmin@company.com SecurePass123")
        sys.exit(1)
    
    email = sys.argv[1]
    password = sys.argv[2]
    full_name = sys.argv[3] if len(sys.argv) > 3 else "Super Administrator"
    
    # Validate password length
    if len(password) < 8:
        print("❌ Password must be at least 8 characters long")
        sys.exit(1)
    
    # Connect to database
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        database="ai_analyst",
        user="postgres",
        password="password"
    )
    
    cursor = conn.cursor()
    
    # Check if user already exists
    cursor.execute("SELECT email FROM users WHERE email = %s", (email,))
    if cursor.fetchone():
        print(f"❌ User with email {email} already exists")
        cursor.close()
        conn.close()
        sys.exit(1)
    
    # Create password hash
    secret_key = "your-secret-key-here"  # Should match backend config
    password_hash = create_password_hash(password, secret_key)
    
    # Create new super_admin user
    user_id = str(uuid.uuid4())
    now = datetime.now()
    
    cursor.execute("""
        INSERT INTO users (
            id, tenant_id, email, hashed_password, full_name, 
            role, is_active, created_at, updated_at
        ) VALUES (
            %s, NULL, %s, %s, %s, 
            'super_admin', true, %s, %s
        )
    """, (user_id, email, password_hash, full_name, now, now))
    
    conn.commit()
    
    print(f"✅ Super Admin created successfully!")
    print(f"   Email: {email}")
    print(f"   Password: {password}")
    print(f"   Full Name: {full_name}")
    print(f"   Role: super_admin")
    print(f"   Tenant: None (can access all tenants)")
    print(f"   User ID: {user_id}")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    main()