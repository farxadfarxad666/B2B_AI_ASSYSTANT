#!/usr/bin/env python3
"""
Test super admin functionality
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

print(f"✅ Logged in successfully")
print(f"   Role: {role}")
print(f"   Email: {login_data['email']}")

# Headers for authenticated requests
headers = {"Authorization": f"Bearer {token}"}

# Test admin stats
print("\n📊 Testing admin stats endpoint...")
stats_response = requests.get(
    "http://localhost:8000/api/v1/admin/stats",
    headers=headers
)

if stats_response.status_code == 200:
    stats = stats_response.json()
    print(f"✅ Stats retrieved successfully:")
    print(f"   Total users: {stats['total_users']}")
    print(f"   Total tenants: {stats['total_tenants']}")
    print(f"   Total connections: {stats['total_connections']}")
    print(f"   Total queries: {stats['total_queries']}")
else:
    print(f"❌ Failed to get stats: {stats_response.text}")

# Test tenants endpoint
print("\n🏢 Testing tenants endpoint...")
tenants_response = requests.get(
    "http://localhost:8000/api/v1/admin/tenants",
    headers=headers
)

if tenants_response.status_code == 200:
    tenants_data = tenants_response.json()
    print(f"✅ Tenants retrieved successfully:")
    print(f"   Total tenants: {tenants_data['total']}")
    if tenants_data['items']:
        for tenant in tenants_data['items']:
            print(f"   - {tenant['name']} (ID: {tenant['id'][:8]}...)")
else:
    print(f"❌ Failed to get tenants: {tenants_response.text}")

# Test users endpoint
print("\n👥 Testing users endpoint...")
users_response = requests.get(
    "http://localhost:8000/api/v1/admin/users",
    headers=headers
)

if users_response.status_code == 200:
    users_data = users_response.json()
    print(f"✅ Users retrieved successfully:")
    print(f"   Total users: {users_data['total']}")
    if users_data['items']:
        for user in users_data['items']:
            print(f"   - {user['email']} ({user['role']}) - Tenant: {user.get('tenant', {}).get('name', 'N/A')}")
else:
    print(f"❌ Failed to get users: {users_response.text}")

print("\n✨ Super admin functionality test complete!")