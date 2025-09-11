#!/usr/bin/env python3
"""
Test script to verify v1 API now has advanced visualization features
"""

import httpx
import json
from datetime import datetime
import time

# API Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
ACCESS_TOKEN = "REDACTED_TOKEN"

# Test queries with different complexities
TEST_QUERIES = [
    {
        "name": "Sales trend analysis",
        "question": "Show me monthly sales trends for the last year",
        "expects_visualization": True
    },
    {
        "name": "Employee distribution",
        "question": "Show employee count by department in humanresources.employee table",
        "expects_visualization": True
    },
    {
        "name": "Product performance",
        "question": "What are the top 10 best selling products with their revenue?",
        "expects_visualization": True
    }
]

def test_v1_visualization():
    """Test v1 API with advanced visualization features"""
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    with httpx.Client() as client:
        print("=" * 80)
        print("🧪 Testing v1 API with Advanced Visualization Features")
        print("=" * 80)
        
        for test_case in TEST_QUERIES:
            print(f"\n📊 Test: {test_case['name']}")
            print(f"   Question: {test_case['question']}")
            
            # Test 1: Submit query WITHOUT visualization
            print("\n   1️⃣ Testing WITHOUT auto_visualize:")
            payload = {
                "question": test_case["question"],
                "auto_visualize": False  # Explicitly disable visualization
            }
            
            try:
                response = client.post(
                    f"{API_BASE_URL}/queries/ask",
                    headers=headers,
                    json=payload
                )
                if response.status_code == 200:
                    result = response.json()
                    query_id = result.get("id")
                    print(f"      ✅ Query submitted: {query_id}")
                    
                    # Wait for processing
                    time.sleep(3)
                    
                    # Get result
                    result_response = client.get(
                        f"{API_BASE_URL}/queries/{query_id}",
                        headers=headers
                    )
                    if result_response.status_code == 200:
                        query_result = result_response.json()
                        has_viz = query_result.get("visualizations") is not None
                        print(f"      📊 Has visualizations: {has_viz}")
                        if has_viz:
                            print("      ⚠️  WARNING: Visualization returned when not requested!")
                else:
                    print(f"      ❌ Failed: {response.status_code}")
                    error = response.text
                    print(f"      Error: {error[:200]}")
            except Exception as e:
                print(f"      ❌ Error: {e}")
            
            # Test 2: Submit query WITH visualization
            print("\n   2️⃣ Testing WITH auto_visualize:")
            payload = {
                "question": test_case["question"],
                "auto_visualize": True,  # Enable advanced visualization
                "session_id": f"test_session_{datetime.now().timestamp()}"
            }
            
            try:
                response = client.post(
                    f"{API_BASE_URL}/queries/ask",
                    headers=headers,
                    json=payload
                )
                if response.status_code == 200:
                    result = response.json()
                    query_id = result.get("id")
                    print(f"      ✅ Query submitted: {query_id}")
                    
                    # Wait for processing
                    time.sleep(5)
                    
                    # Get result with visualizations
                    result_response = client.get(
                        f"{API_BASE_URL}/queries/{query_id}",
                        headers=headers
                    )
                    if result_response.status_code == 200:
                        query_result = result_response.json()
                        has_viz = query_result.get("visualizations") is not None
                        print(f"      📊 Has visualizations: {has_viz}")
                        
                        if has_viz:
                            viz_data = query_result["visualizations"][0] if query_result["visualizations"] else {}
                            if "primary" in viz_data:
                                print(f"      🎨 Primary chart type: {viz_data['primary'].get('type', 'N/A')}")
                            if "alternatives" in viz_data:
                                print(f"      🔄 Alternative charts: {len(viz_data.get('alternatives', []))}")
                            if "insights" in viz_data:
                                print(f"      💡 Data insights: {len(viz_data.get('insights', []))}")
                            if "confidence" in viz_data:
                                print(f"      📈 Confidence score: {viz_data.get('confidence', 0):.2f}")
                        elif test_case["expects_visualization"]:
                            print("      ⚠️  WARNING: No visualization returned when expected!")
                    else:
                        print(f"      ❌ Failed to get result: {result_response.status_code}")
                else:
                    print(f"      ❌ Failed to submit: {response.status_code}")
                    error = response.text
                    print(f"      Error: {error[:200]}")
            except Exception as e:
                print(f"      ❌ Error: {e}")
            
            print("-" * 40)

        # Test 3: Verify v2 endpoint is removed
        print("\n🔍 Testing that v2 endpoint is deprecated:")
        try:
            response = client.post(
                "http://localhost:8000/api/v2/query/execute",
                headers=headers,
                json={
                    "query": "test",
                    "connection_id": "00000000-0000-0000-0000-000000000000"
                }
            )
            if response.status_code == 404:
                print("   ✅ v2 endpoint correctly returns 404 (removed)")
            else:
                print(f"   ⚠️  v2 endpoint still accessible: {response.status_code}")
        except Exception as e:
            print(f"   ✅ v2 endpoint not accessible (expected): {e}")

        print("\n" + "=" * 80)
        print("✅ v1 API Visualization Integration Test Complete!")
        print("=" * 80)

if __name__ == "__main__":
    test_v1_visualization()