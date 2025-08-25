#!/usr/bin/env python3
"""
Simple test and fix for admin login
"""
import psycopg2
import hashlib
import secrets

def create_password_hash(plain_password: str, secret_word: str) -> str:
    """Create a password hash using SHA-512 with salt."""
    salt = secrets.token_hex(32)  # 64 character hex string
    combined = plain_password + secret_word + salt
    hashed_password = hashlib.sha512(combined.encode()).hexdigest()
    # Store as hash$salt format
    stored_hash = f"{hashed_password}${salt}"
    return stored_hash

def verify_password(stored_hash: str, plain_password: str, secret_word: str) -> bool:
    """Verify a plain password against the stored hash."""
    if "$" in stored_hash:
        # New format: hash$salt
        hashed_password, salt = stored_hash.split("$", 1)
        combined = plain_password + secret_word + salt
        hashed = hashlib.sha512(combined.encode()).hexdigest()
        return hashed == hashed_password
    return False

def main():
    # Connect to database
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        database="ai_analyst",
        user="postgres",
        password="password"
    )
    
    cursor = conn.cursor()
    
    # Get current admin password
    cursor.execute("SELECT email, hashed_password, role, tenant_id FROM users WHERE email = 'admin@example.com'")
    result = cursor.fetchone()
    
    if result:
        email, current_hash, role, tenant_id = result
        print(f"✅ User found: {email}")
        print(f"   Role: {role}")
        print(f"   Tenant ID: {tenant_id}")
        print(f"   Current hash: {current_hash[:50]}...")
        
        # Test if current password works
        secret_key = "your-super-secret-key-change-this-in-production-123456789"
        test_password = "admin123"
        
        is_valid = verify_password(current_hash, test_password, secret_key)
        print(f"\n🔐 Current password '{test_password}' valid: {is_valid}")
        
        if not is_valid:
            # Create new hash
            new_hash = create_password_hash(test_password, secret_key)
            print(f"\n📝 Creating new password hash...")
            print(f"   New hash: {new_hash[:50]}...")
            
            # Update in database
            cursor.execute(
                "UPDATE users SET hashed_password = %s WHERE email = 'admin@example.com'",
                (new_hash,)
            )
            conn.commit()
            print("\n✅ Password updated successfully!")
            print(f"   You can now login with:")
            print(f"   Email: admin@example.com")
            print(f"   Password: {test_password}")
    else:
        print("❌ Admin user not found!")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    main()