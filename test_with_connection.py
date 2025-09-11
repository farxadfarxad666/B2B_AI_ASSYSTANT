#!/usr/bin/env python3
"""
Test database queries with specific connection ID
"""

import requests
import json
import time

API_URL = "http://localhost:8000"

# New token
ACCESS_TOKEN = "REDACTED_TOKEN"

# AdventureWorks connection ID
CONNECTION_ID = "530ec46b-56e7-4a3d-a643-7de4e7fa0a38"

def test_database():
    """Test database queries with connection ID"""
    
    print("🚀 Testing Database with Connection ID")
    print("=" * 60)
    print(f"Connection ID: {CONNECTION_ID}")
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # Test query
    query = "Show me employee distribution by department in humanresources"
    
    print(f"\n📝 Testing query: {query}")
    
    # Submit query with connection ID
    request_body = {
        "question": query,
        "connection_id": CONNECTION_ID
    }
    
    print(f"Request body: {json.dumps(request_body, indent=2)}")
    
    response = requests.post(
        f"{API_URL}/api/v1/queries/ask",
        headers=headers,
        json=request_body
    )
    
    print(f"Submit response: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        query_id = result.get('id')
        print(f"✅ Query submitted: {query_id}")
        
        # Wait longer for processing
        print("⏳ Waiting for processing...")
        time.sleep(10)
        
        # Get result
        result_response = requests.get(
            f"{API_URL}/api/v1/queries/{query_id}",
            headers=headers
        )
        
        print(f"Result response: {result_response.status_code}")
        
        if result_response.status_code == 200:
            query_result = result_response.json()
            
            # Print full result for debugging
            print("\n📊 Full Result:")
            print(json.dumps(query_result, indent=2, default=str))
            
            # Analyze result
            if 'generated_sql' in query_result:
                print(f"\n✅ SQL Generated: {query_result['generated_sql'][:200]}...")
            
            if 'data' in query_result and query_result['data']:
                data = query_result['data']
                print(f"\n✅ Data returned: {len(data)} rows")
                if data:
                    print(f"First row: {data[0]}")
            elif 'error' in query_result:
                print(f"\n❌ Error in result: {query_result['error']}")
            else:
                print("\n⚠️ No data in result")
        else:
            print(f"❌ Failed to get result: {result_response.status_code}")
            print(f"Response: {result_response.text}")
    else:
        print(f"❌ Failed to submit: {response.status_code}")
        print(f"Response: {response.text}")

if __name__ == "__main__":
    test_database()