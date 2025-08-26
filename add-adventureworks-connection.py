#!/usr/bin/env python3
"""
Add AdventureWorks database connection to the system
"""

import asyncio
import requests
import json
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
LOGIN_CREDENTIALS = {
    "email": "admin@example.com",
    "password": "admin123"
}

ADVENTUREWORKS_CONNECTION = {
    "name": "AdventureWorks 2019",
    "database_type": "postgresql",
    "host": "localhost",  # This will be resolved to localhost by the backend
    "port": 5433,
    "database_name": "adventureworks2019",
    "username": "postgres",
    "password": "AdventureWorks123!",
    "ssl_enabled": False
}

async def add_adventureworks_connection():
    """Add AdventureWorks database connection via API"""
    
    session = requests.Session()
    
    try:
        # 1. Login to get access token
        print("🔐 Logging in...")
        login_response = session.post(
            f"{API_BASE_URL}/auth/login",
            json=LOGIN_CREDENTIALS
        )
        login_response.raise_for_status()
        
        login_data = login_response.json()
        access_token = login_data["access_token"]
        
        # Debug: Print user info to check role
        print(f"📋 User info: {login_data.get('user', {})}")
        print(f"📋 User role: {login_data.get('user', {}).get('role', 'Unknown')}")
        
        # Set authorization header for future requests
        session.headers.update({
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        })
        
        print("✅ Login successful!")
        
        # 2. Check if AdventureWorks connection already exists
        print("🔍 Checking existing connections...")
        connections_response = session.get(f"{API_BASE_URL}/connections")
        connections_response.raise_for_status()
        
        existing_connections = connections_response.json()
        adventureworks_exists = any(
            conn["name"] == ADVENTUREWORKS_CONNECTION["name"] 
            for conn in existing_connections
        )
        
        if adventureworks_exists:
            print("ℹ️  AdventureWorks connection already exists")
            return
        
        # 3. Test the connection first (optional - skip if permission issues)
        print("🧪 Testing AdventureWorks connection...")
        test_response = session.post(
            f"{API_BASE_URL}/connections/test",
            json=ADVENTUREWORKS_CONNECTION
        )
        
        if test_response.status_code == 200:
            test_result = test_response.json()
            if test_result.get("success"):
                print(f"✅ Connection test successful! ({test_result.get('connection_time_ms', 0)}ms)")
            else:
                print(f"❌ Connection test failed: {test_result.get('message', 'Unknown error')}")
                print("⚠️  Proceeding with connection creation anyway...")
        elif test_response.status_code == 403:
            print("⚠️  Connection test requires ANALYST role - skipping test, proceeding with creation...")
        else:
            print(f"❌ Connection test failed with status {test_response.status_code}")
            print(f"Response: {test_response.text}")
            print("⚠️  Proceeding with connection creation anyway...")
        
        # 4. Create the connection
        print("📝 Creating AdventureWorks connection...")
        create_response = session.post(
            f"{API_BASE_URL}/connections",
            json=ADVENTUREWORKS_CONNECTION
        )
        if create_response.status_code != 200:
            print(f"❌ Connection creation failed with status {create_response.status_code}")
            print(f"Response: {create_response.text}")
        create_response.raise_for_status()
        
        connection_data = create_response.json()
        connection_id = connection_data["id"]
        
        print(f"✅ AdventureWorks connection created successfully!")
        print(f"   Connection ID: {connection_id}")
        print(f"   Name: {connection_data['name']}")
        print(f"   Type: {connection_data['database_type']}")
        print(f"   Host: {ADVENTUREWORKS_CONNECTION['host']}:{ADVENTUREWORKS_CONNECTION['port']}")
        print(f"   Database: {ADVENTUREWORKS_CONNECTION['database_name']}")
        print(f"   Status: {'Active' if connection_data.get('is_active', False) else 'Inactive'}")
        
        # 5. Verify the connection appears in the list
        print("🔄 Verifying connection in list...")
        updated_connections_response = session.get(f"{API_BASE_URL}/connections")
        updated_connections_response.raise_for_status()
        
        updated_connections = updated_connections_response.json()
        adventureworks_conn = next(
            (conn for conn in updated_connections if conn["id"] == connection_id),
            None
        )
        
        if adventureworks_conn:
            print("✅ AdventureWorks connection verified in connection list")
        else:
            print("⚠️  AdventureWorks connection not found in connection list")
        
        print("\n" + "="*60)
        print("🎉 AdventureWorks Database Connection Setup Complete!")
        print("="*60)
        print("You can now:")
        print("• View the connection in the Data Sources page")
        print("• Test the connection using the Test button")
        print("• Use it for AI queries and analysis")
        print("• Create dashboards with AdventureWorks data")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ HTTP Error: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Status Code: {e.response.status_code}")
            print(f"Response: {e.response.text}")
    except Exception as e:
        print(f"❌ Error: {e}")

def test_adventureworks_database():
    """Test direct connection to AdventureWorks database"""
    try:
        import psycopg2
        
        print("🔌 Testing direct database connection...")
        
        conn = psycopg2.connect(
            host="localhost",
            port=5433,
            database="adventureworks2019",
            user="postgres",
            password="AdventureWorks123!"
        )
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM person.person;")
        person_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM sales.salesorderheader;")
        order_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM production.product;")
        product_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print("✅ Direct database connection successful!")
        print(f"   📊 Data Summary:")
        print(f"   • People: {person_count}")
        print(f"   • Sales Orders: {order_count}")  
        print(f"   • Products: {product_count}")
        print()
        
        return True
        
    except ImportError:
        print("ℹ️  psycopg2 not available for direct testing")
        return True
    except Exception as e:
        print(f"❌ Direct database connection failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 AdventureWorks Connection Setup")
    print("=" * 40)
    
    # Test database first
    if test_adventureworks_database():
        # Add connection via API
        asyncio.run(add_adventureworks_connection())
    else:
        print("❌ Cannot proceed - database connection failed")