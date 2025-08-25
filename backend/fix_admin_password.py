#!/usr/bin/env python3
"""
Script to fix admin password using SHA-512 with salt
"""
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

def main():
    # Get the secret key from the environment
    secret_key = "your-super-secret-key-change-this-in-production-123456789"  # From environment.env
    
    # Generate hash for "admin123"
    password = "admin123"
    hashed = create_password_hash(password, secret_key)
    
    print(f"Password: {password}")
    print(f"Hash: {hashed}")
    print("\nSQL command to update password:")
    print(f"UPDATE users SET hashed_password = '{hashed}' WHERE email = 'admin@example.com';")

if __name__ == "__main__":
    main()