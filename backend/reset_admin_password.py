#!/usr/bin/env python3
"""
Script to reset admin password
"""
import asyncio
from passlib.context import CryptContext

# Create password context (same as used in the application)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return pwd_context.hash(password)

def main():
    # Generate hash for "admin123"
    password = "admin123"
    hashed = hash_password(password)
    
    print(f"Password: {password}")
    print(f"Hash: {hashed}")
    print("\nSQL command to update password:")
    print(f"UPDATE users SET hashed_password = '{hashed}' WHERE email = 'admin@example.com';")

if __name__ == "__main__":
    main()