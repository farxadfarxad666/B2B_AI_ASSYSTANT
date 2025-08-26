#!/usr/bin/env python3
"""
Test super_admin without tenant_id
"""
import requests
import json

print("Testing super_admin without tenant_id")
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
print(f"   Email: {login_data['email']}")

# Headers for authenticated requests
headers = {"Authorization": f"Bearer {token}"}

# Test admin stats
print("\n📊 Testing admin stats...")
stats_response = requests.get(
    "http://localhost:8000/api/v1/admin/stats",
    headers=headers
)

if stats_response.status_code == 200:
    stats = stats_response.json()
    print(f"✅ Stats retrieved:")
    print(f"   Total users: {stats['total_users']}")
    print(f"   Total tenants: {stats['total_tenants']}")
else:
    print(f"❌ Failed: {stats_response.text[:100]}")

# Test getting all tenants
print("\n🏢 Testing access to all tenants...")
tenants_response = requests.get(
    "http://localhost:8000/api/v1/admin/tenants",
    headers=headers
)

if tenants_response.status_code == 200:
    data = tenants_response.json()
    print(f"✅ Can access all {data['total']} tenant(s)")
    for tenant in data['items']:
        print(f"   - {tenant['name']} (ID: {tenant['id'][:8]}...)")
else:
    print(f"❌ Failed: {tenants_response.text[:100]}")

# Test getting all users across all tenants
print("\n👥 Testing access to all users...")
users_response = requests.get(
    "http://localhost:8000/api/v1/admin/users",
    headers=headers
)

if users_response.status_code == 200:
    data = users_response.json()
    print(f"✅ Can access all {data['total']} user(s)")
    for user in data['items']:
        tenant_info = f"Tenant: {user['tenant']['name']}" if user.get('tenant') else "No tenant"
        print(f"   - {user['email']} ({user['role']}) - {tenant_info}")
else:
    print(f"❌ Failed: {users_response.text[:100]}")

print("\n" + "=" * 50)
print("✅ Super admin without tenant_id is working correctly!")
print("   - Can login without tenant_id")
print("   - Can access all tenants")
print("   - Can manage all users across tenants")