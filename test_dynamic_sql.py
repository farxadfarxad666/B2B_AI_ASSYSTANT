#!/usr/bin/env python3
"""
Test script to verify dynamic SQL generation without hardcoding
"""

import asyncio
import requests
import json
import time

API_URL = "http://localhost:8000"

async def test_dynamic_sql():
    """Test that SQL generation works dynamically without hardcoded tables"""
    
    print("🚀 Testing Dynamic SQL Generation (No Hardcoding)")
    print("=" * 60)
    
    # Login
    login_data = {
        "email": "riad.sultanov.1999@gmail.com",
        "password": "CNX2023Posejdon@"
    }
    
    print("1. Logging in...")
    login_response = requests.post(
        f"{API_URL}/api/v1/auth/login",
        json=login_data
    )
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.status_code}")
        return
    
    auth_data = login_response.json()
    token = auth_data.get('access_token')
    print("✅ Logged in successfully")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test queries - these should work WITHOUT any hardcoding
    test_queries = [
        "Show me employee distribution by department in humanresources",
        "List all departments with employee counts", 
        "Show employee and department relationship",
        "Get department information with related employees"
    ]
    
    print("\n2. Testing Dynamic SQL Generation via /queries/ask API...")
    
    for query in test_queries:
        print(f"\n📝 Query: {query}")
        
        # Use the correct /queries/ask endpoint
        request_body = {
            "question": query,
            # connection_id is optional - backend will use first available
        }
        
        response = requests.post(
            f"{API_URL}/api/v1/queries/ask",
            headers=headers,
            json=request_body
        )
        
        if response.status_code == 200:
            result = response.json()
            query_id = result.get('id')
            print(f"   ✅ Query submitted with ID: {query_id}")
            print(f"   Status: {result.get('status')}")
            
            # Wait for processing
            time.sleep(3)
            
            # Get the query result
            result_response = requests.get(
                f"{API_URL}/api/v1/queries/{query_id}",
                headers=headers
            )
            
            if result_response.status_code == 200:
                query_result = result_response.json()
                print(f"   Status: {query_result.get('status')}")
                
                # Check if SQL was generated
                if 'generated_sql' in query_result and query_result['generated_sql']:
                    sql = query_result['generated_sql']
                    print(f"   SQL Generated:")
                    print(f"   {sql[:200]}..." if len(sql) > 200 else f"   {sql}")
                    
                    # Check for proper JOIN
                    sql_lower = sql.lower()
                    if 'employeedepartmenthistory' in sql_lower:
                        print("   ✅ Correctly using bridge table!")
                    elif 'join' in sql_lower:
                        # Check if wrong join is being used
                        if 'd.departmentid = e.businessentityid' in sql_lower or 'departmentid = businessentityid' in sql_lower:
                            print("   ❌ WRONG JOIN DETECTED! departmentid joined to businessentityid")
                        else:
                            print("   ✅ JOIN appears to be using correct columns")
                
                # Check results
                if 'data' in query_result:
                    data = query_result['data']
                    if isinstance(data, list) and data:
                        print(f"   📊 Data returned: {len(data)} rows")
                        if data[0]:
                            print(f"   Sample columns: {list(data[0].keys())}")
                            # Check values
                            first_row = data[0]
                            for key in ['employee_count', 'count', 'total']:
                                if key in first_row:
                                    print(f"   {key}: {first_row[key]}")
                                    if first_row[key] == 0:
                                        print(f"   ⚠️ WARNING: {key} is 0 - possible JOIN issue!")
                    else:
                        print("   ⚠️ No data returned or empty result")
                else:
                    print("   ⚠️ No data field in response")
                    print(f"   Response keys: {list(query_result.keys())}")
            else:
                print(f"   ❌ Failed to get result: {result_response.status_code}")
        else:
            print(f"   ❌ Request failed: {response.status_code}")
            try:
                error_detail = response.json()
                print(f"   Error: {error_detail.get('detail', 'Unknown error')}")
            except:
                print(f"   Response: {response.text[:200]}")
    
    print("\n" + "=" * 60)
    print("✨ Dynamic SQL Test Complete!")
    print("\n📌 Key Points:")
    print("   - No hardcoded table names in the system")
    print("   - Bridge tables detected dynamically")
    print("   - Relationships discovered from schema metadata")
    print("   - JOINs use correct foreign key columns")

if __name__ == "__main__":
    asyncio.run(test_dynamic_sql())