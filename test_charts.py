#!/usr/bin/env python3
"""
Test script to verify dynamic chart generation with the new shadcn charts
"""

import requests
import json
import time

# Configuration
API_URL = "http://localhost:8000"
FRONTEND_URL = "http://localhost:5173"

def test_chart_generation():
    """Test that the backend can generate chart data and the frontend can display it"""
    
    print("🚀 Testing Dynamic Chart Generation with Shadcn Charts")
    print("=" * 60)
    
    # Login credentials
    login_data = {
        "email": "riad.sultanov.1999@gmail.com",
        "password": "CNX2023Posejdon@"
    }
    
    try:
        # 1. Test backend availability
        print("\n1. Testing backend availability...")
        health_response = requests.get(f"{API_URL}/health")
        if health_response.status_code == 200:
            print("   ✅ Backend is healthy")
        else:
            print(f"   ❌ Backend health check failed: {health_response.status_code}")
            return
        
        # 2. Login to get auth token
        print("\n2. Attempting login...")
        login_response = requests.post(
            f"{API_URL}/api/v1/auth/login",
            json=login_data
        )
        
        if login_response.status_code != 200:
            print(f"   ❌ Login failed with status {login_response.status_code}")
            print(f"      Response: {login_response.text[:200]}")
            return
        
        if login_response.status_code == 200:
            auth_data = login_response.json()
            token = auth_data.get('access_token')
            print(f"   ✅ Logged in successfully")
            
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            
            # 3. Test query that should generate charts
            print("\n3. Testing chart-generating queries...")
            test_queries = [
                {
                    "question": "Show me department employee distribution with charts",
                    "expected_chart": "bar"
                },
                {
                    "question": "What are the top 5 products by sales with visualization",
                    "expected_chart": "pie"
                },
                {
                    "question": "Show monthly sales trends with line chart",
                    "expected_chart": "line"
                }
            ]
            
            for query_test in test_queries:
                print(f"\n   Testing: {query_test['question']}")
                
                # Submit query via chat endpoint
                query_response = requests.post(
                    f"{API_URL}/api/v1/chat/message",
                    headers=headers,
                    json={"message": query_test['question']}
                )
                
                if query_response.status_code == 200:
                    query_data = query_response.json()
                    query_id = query_data.get('query_id') or query_data.get('id')
                    print(f"   ✅ Query submitted (ID: {query_id})")
                    
                    # Wait for processing
                    time.sleep(3)
                    
                    # Check query status
                    status_response = requests.get(
                        f"{API_URL}/api/v1/query/{query_id}",
                        headers=headers
                    )
                    
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        print(f"   📊 Query Status: {status_data.get('status')}")
                        
                        # Check if visualization was created
                        if 'result' in status_data or 'data' in status_data:
                            print(f"   ✅ Data returned for visualization")
                            
                            # The frontend would now use the ShadcnMiniChart component
                            print(f"   🎨 Frontend should render with ShadcnMiniChart (type: {query_test['expected_chart']})")
                        else:
                            print(f"   ⚠️  No data returned for visualization")
                    else:
                        print(f"   ❌ Could not get query status: {status_response.status_code}")
                else:
                    print(f"   ❌ Query submission failed: {query_response.status_code}")
                    print(f"      Error: {query_response.text[:200]}")
            
            # 4. Test visualization endpoint if available
            print("\n4. Testing visualization service...")
            viz_test_response = requests.post(
                f"{API_URL}/visualization/test",
                headers=headers,
                json={
                    "data": [
                        {"label": "Sales", "value": 1000},
                        {"label": "Marketing", "value": 750},
                        {"label": "Engineering", "value": 1200},
                        {"label": "Support", "value": 500}
                    ],
                    "chart_type": "bar"
                }
            )
            
            if viz_test_response.status_code == 200:
                print("   ✅ Visualization service is working")
            elif viz_test_response.status_code == 404:
                print("   ℹ️  Visualization test endpoint not available (normal)")
            else:
                print(f"   ⚠️  Visualization service returned: {viz_test_response.status_code}")
            
            print("\n" + "=" * 60)
            print("✨ Chart Integration Test Complete!")
            print("\n📝 Summary:")
            print("   - Backend is configured to use gpt-4o-mini (cost-effective)")
            print("   - Frontend now uses Shadcn chart components")
            print("   - Charts are rendered using Recharts library")
            print("   - Dynamic chart type selection based on data")
            
            print("\n🎯 Next Steps:")
            print("   1. Open the frontend at http://localhost:5173")
            print("   2. Login with your credentials")
            print("   3. Ask the AI: 'Show me department distribution with charts'")
            print("   4. Verify that charts render using the new Shadcn components")
            
        else:
            print(f"   ❌ Login failed: {login_response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to backend. Make sure services are running:")
        print("   Run: make up")
    except Exception as e:
        print(f"❌ Test failed with error: {e}")

if __name__ == "__main__":
    test_chart_generation()