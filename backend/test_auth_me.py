#!/usr/bin/env python3
"""
Test /auth/me endpoint for super_admin
"""
import requests
import json

print("Testing /auth/me endpoint for super_admin")
print("=" * 50)

# Login as super admin
login_response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    json={"email": "admin@example.com", "password": "admin123"}
)

if login_response.status_code != 200:
    print(f"❌ Login failed: {login_response.text}")
    exit(1)

login_data = login_response.json()
token = login_data["access_token"]

print(f"✅ Login successful!")
print(f"   Role: {login_data['role']}")
print(f"   Tenant ID: {login_data['tenant_id']}")

# Headers for authenticated requests
headers = {"Authorization": f"Bearer {token}"}

# Test /auth/me endpoint
print("\n📍 Testing /auth/me endpoint...")
me_response = requests.get(
    "http://localhost:8000/api/v1/auth/me",
    headers=headers
)

print(f"   Status: {me_response.status_code}")
if me_response.status_code == 200:
    me_data = me_response.json()
    print(f"✅ /auth/me working!")
    print(f"   User ID: {me_data['id']}")
    print(f"   Email: {me_data['email']}")
    print(f"   Role: {me_data['role']}")
    print(f"   Tenant ID: {me_data.get('tenant_id', 'None')}")
    print(f"   Full Name: {me_data.get('full_name', 'N/A')}")
    print(f"   Active: {me_data['is_active']}")
else:
    print(f"❌ Failed: {me_response.text[:200]}")

print("\n" + "=" * 50)