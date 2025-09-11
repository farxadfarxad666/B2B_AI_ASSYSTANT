#!/usr/bin/env python3
"""
Force schema discovery by directly calling the backend endpoint
"""

import requests
import json
import time

API_URL = "http://localhost:8000"
ACCESS_TOKEN = "REDACTED_TOKEN"
CONNECTION_ID = "530ec46b-56e7-4a3d-a643-7de4e7fa0a38"

def force_discovery():
    """Force schema discovery by calling the connection schema endpoint"""
    
    print("🚀 Forcing Schema Discovery")
    print("=" * 60)
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # First, get the current schema from the connection endpoint
    print("1. Getting schema from connection endpoint...")
    response = requests.get(
        f"{API_URL}/api/v1/connections/{CONNECTION_ID}/schema",
        headers=headers
    )
    
    if response.status_code == 200:
        schema_data = response.json()
        schemas = schema_data.get('schemas', [])
        
        total_tables = 0
        for schema in schemas:
            tables = schema.get('tables', [])
            total_tables += len(tables)
            print(f"   Schema: {schema['name']} - {len(tables)} tables")
        
        print(f"✅ Schema discovered: {total_tables} total tables")
        
        # Now make a simple query to trigger caching
        print("\n2. Making a query to trigger schema caching...")
        query_response = requests.post(
            f"{API_URL}/api/v1/queries/ask",
            headers=headers,
            json={
                "question": "Show me all tables in the database",
                "connection_id": CONNECTION_ID
            }
        )
        
        if query_response.status_code == 200:
            query_id = query_response.json().get('id')
            print(f"   Query submitted: {query_id}")
            
            # Wait and check result
            time.sleep(3)
            result_response = requests.get(
                f"{API_URL}/api/v1/queries/{query_id}",
                headers=headers
            )
            
            if result_response.status_code == 200:
                result = result_response.json()
                if result.get('generated_sql'):
                    print("   ✅ SQL generated - schema should be cached now")
                else:
                    print("   ⚠️ No SQL generated")
                    print(f"   Status: {result.get('status')}")
            elif result_response.status_code == 400:
                error = result_response.json()
                print(f"   ❌ Query failed: {error.get('detail')}")
    else:
        print(f"❌ Failed to get schema: {response.status_code}")

if __name__ == "__main__":
    force_discovery()
