#!/usr/bin/env python3
"""
Debug frontend issue with tenants not showing
"""
import requests
import json
from datetime import datetime

print("=" * 60)
print("Testing Admin API Endpoints for Frontend Issue")
print("=" * 60)

# Login as super admin
print("\n1. Logging in as super_admin...")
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
print(f"   Token (first 50 chars): {token[:50]}...")

# Headers for authenticated requests
headers = {"Authorization": f"Bearer {token}"}

# Test stats endpoint
print("\n2. Testing /api/v1/admin/stats...")
stats_response = requests.get(
    "http://localhost:8000/api/v1/admin/stats",
    headers=headers
)

print(f"   Status: {stats_response.status_code}")
if stats_response.status_code == 200:
    stats = stats_response.json()
    print(f"   ✅ Stats:")
    print(f"      Total users: {stats['total_users']}")
    print(f"      Total tenants: {stats['total_tenants']}")
    print(f"      Total connections: {stats['total_connections']}")
else:
    print(f"   ❌ Error: {stats_response.text}")

# Test tenants endpoint (exact same call as frontend)
print("\n3. Testing /api/v1/admin/tenants (mimicking frontend)...")
params = {
    'skip': '0',
    'limit': '20'
}
tenants_url = "http://localhost:8000/api/v1/admin/tenants"
tenants_response = requests.get(
    tenants_url,
    headers=headers,
    params=params
)

print(f"   Status: {tenants_response.status_code}")
print(f"   URL called: {tenants_response.url}")
if tenants_response.status_code == 200:
    data = tenants_response.json()
    print(f"   ✅ Response:")
    print(f"      Total tenants: {data.get('total', 0)}")
    print(f"      Items returned: {len(data.get('items', []))}")
    if data.get('items'):
        for tenant in data['items']:
            print(f"      - {tenant['name']} (ID: {tenant['id'][:8]}...)")
else:
    print(f"   ❌ Error: {tenants_response.text[:200]}")

# Test users endpoint
print("\n4. Testing /api/v1/admin/users...")
users_response = requests.get(
    "http://localhost:8000/api/v1/admin/users",
    headers=headers,
    params={'skip': '0', 'limit': '20'}
)

print(f"   Status: {users_response.status_code}")
if users_response.status_code == 200:
    data = users_response.json()
    print(f"   ✅ Response:")
    print(f"      Total users: {data.get('total', 0)}")
    print(f"      Items returned: {len(data.get('items', []))}")
else:
    print(f"   ❌ Error: {users_response.text[:200]}")

print("\n" + "=" * 60)
print("Summary:")
print("If the backend returns data but frontend shows 0, check:")
print("1. Browser console for JavaScript errors")
print("2. Network tab in browser DevTools")
print("3. localStorage for stale tokens")
print("4. React component state updates")
print("=" * 60)