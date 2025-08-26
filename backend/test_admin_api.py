#!/usr/bin/env python3
"""
Test admin API endpoints
"""
import requests
import json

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
role = login_data["role"]

print(f"✅ Logged in as: {role}")

# Headers for authenticated requests
headers = {"Authorization": f"Bearer {token}"}

# Test tenants endpoint
print("\n🏢 Testing /api/v1/admin/tenants...")
tenants_response = requests.get(
    "http://localhost:8000/api/v1/admin/tenants",
    headers=headers
)

print(f"Status: {tenants_response.status_code}")
if tenants_response.status_code == 200:
    data = tenants_response.json()
    print(f"Response: {json.dumps(data, indent=2)}")
else:
    print(f"Error: {tenants_response.text}")

# Test users endpoint
print("\n👥 Testing /api/v1/admin/users...")
users_response = requests.get(
    "http://localhost:8000/api/v1/admin/users",
    headers=headers
)

print(f"Status: {users_response.status_code}")
if users_response.status_code == 200:
    data = users_response.json()
    print(f"Total users: {data.get('total', 0)}")
    print(f"Users: {json.dumps(data.get('items', []), indent=2)}")
else:
    print(f"Error: {users_response.text}")