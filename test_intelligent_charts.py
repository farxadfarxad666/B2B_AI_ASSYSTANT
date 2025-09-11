#!/usr/bin/env python3
"""
Test script to verify intelligent chart visualization system
Tests the full flow from query submission to chart rendering
"""

import httpx
import json
from datetime import datetime
import time

# API Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
ACCESS_TOKEN = "REDACTED_TOKEN"
TENANT_ID = "0836d1ea-185d-4a98-9a16-3fcb40cbc6bb"

# Test queries designed to trigger different visualization types
TEST_QUERIES = [
    {
        "name": "Time Series Analysis",
        "question": "Show me daily order trends for the last 30 days",
        "expected_chart": ["line", "time_series", "area"],
        "expected_insights": True
    },
    {
        "name": "Category Distribution",
        "question": "Show product distribution by category",
        "expected_chart": ["bar", "pie", "treemap"],
        "expected_insights": True
    },
    {
        "name": "Department Employee Count",
        "question": "Show employee count by department in humanresources",
        "expected_chart": ["bar", "column", "pie"],
        "expected_insights": True
    },
    {
        "name": "Sales Performance",
        "question": "Show top 10 products by sales revenue",
        "expected_chart": ["bar", "column", "horizontal_bar"],
        "expected_insights": True
    },
    {
        "name": "Customer Segmentation",
        "question": "Analyze customer distribution by total spent",
        "expected_chart": ["scatter", "bubble", "histogram"],
        "expected_insights": True
    }
]

def test_intelligent_visualization():
    """Test the complete intelligent visualization pipeline"""
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    with httpx.Client(timeout=30.0) as client:
        print("=" * 80)
        print("🧪 Testing Intelligent Chart Visualization System")
        print("=" * 80)
        
        successful_tests = 0
        failed_tests = 0
        
        for test_case in TEST_QUERIES:
            print(f"\n📊 Test: {test_case['name']}")
            print(f"   Question: {test_case['question']}")
            print(f"   Expected charts: {', '.join(test_case['expected_chart'])}")
            
            # Submit query with auto_visualize enabled
            payload = {
                "question": test_case["question"],
                "tenant_id": TENANT_ID,
                "auto_visualize": True,
                "session_id": f"test_session_{datetime.now().timestamp()}"
            }
            
            try:
                # Submit the query
                print("\n   1️⃣ Submitting query with auto_visualize=true...")
                response = client.post(
                    f"{API_BASE_URL}/queries/ask",
                    headers=headers,
                    json=payload
                )
                
                if response.status_code != 200:
                    print(f"      ❌ Failed to submit query: {response.status_code}")
                    print(f"      Error: {response.text[:200]}")
                    failed_tests += 1
                    continue
                
                result = response.json()
                query_id = result.get("id")
                print(f"      ✅ Query submitted: {query_id}")
                
                # Poll for completion
                print("\n   2️⃣ Waiting for query completion...")
                max_attempts = 15
                attempt = 0
                query_result = None
                
                while attempt < max_attempts:
                    time.sleep(2)
                    status_response = client.get(
                        f"{API_BASE_URL}/queries/{query_id}",
                        headers=headers
                    )
                    
                    if status_response.status_code == 200:
                        query_result = status_response.json()
                        status = query_result.get("status", "unknown")
                        
                        if status == "completed":
                            print(f"      ✅ Query completed successfully")
                            break
                        elif status == "failed":
                            print(f"      ❌ Query failed: {query_result.get('error_message', 'Unknown error')}")
                            failed_tests += 1
                            break
                        else:
                            print(f"      ⏳ Status: {status} (attempt {attempt + 1}/{max_attempts})")
                    
                    attempt += 1
                
                if not query_result or query_result.get("status") != "completed":
                    print("      ❌ Query did not complete in time")
                    failed_tests += 1
                    continue
                
                # Analyze visualization results
                print("\n   3️⃣ Analyzing visualization results...")
                visualizations = query_result.get("visualizations", [])
                
                if visualizations and len(visualizations) > 0:
                    viz = visualizations[0]
                    primary_chart = viz.get("primary", {})
                    alternatives = viz.get("alternatives", [])
                    insights = viz.get("insights", [])
                    confidence = viz.get("confidence", 0)
                    
                    print(f"      ✅ Visualization data received")
                    print(f"      📊 Primary chart type: {primary_chart.get('type', 'N/A')}")
                    print(f"      📈 Confidence score: {confidence:.2%}")
                    
                    # Check if primary chart matches expected
                    chart_type = primary_chart.get('type', '').lower()
                    if any(expected in chart_type for expected in test_case['expected_chart']):
                        print(f"      ✅ Chart type matches expected")
                    else:
                        print(f"      ⚠️  Chart type doesn't match expected")
                    
                    # Check alternatives
                    if alternatives:
                        print(f"      🔄 Alternative charts available: {len(alternatives)}")
                        for alt in alternatives[:3]:
                            print(f"         - {alt.get('type')}: {alt.get('confidence', 0):.2%} confidence")
                    
                    # Check insights
                    if insights:
                        print(f"      💡 Data insights: {len(insights)} insights generated")
                        for insight in insights[:2]:
                            print(f"         - {insight[:100]}...")
                    elif test_case['expected_insights']:
                        print(f"      ⚠️  No insights generated (expected)")
                    
                    # Check for interactive features
                    interactive = viz.get("interactive_features", {})
                    if interactive:
                        print(f"      🎮 Interactive features available")
                    
                    successful_tests += 1
                    print(f"      ✅ Test passed!")
                    
                else:
                    print(f"      ❌ No visualization data returned")
                    failed_tests += 1
                
            except Exception as e:
                print(f"      ❌ Error: {e}")
                failed_tests += 1
            
            print("-" * 40)
        
        # Summary
        print("\n" + "=" * 80)
        print("📊 Test Summary")
        print("=" * 80)
        print(f"✅ Successful tests: {successful_tests}/{len(TEST_QUERIES)}")
        print(f"❌ Failed tests: {failed_tests}/{len(TEST_QUERIES)}")
        
        if successful_tests == len(TEST_QUERIES):
            print("\n🎉 All tests passed! Intelligent visualization system is working correctly!")
        elif successful_tests > 0:
            print("\n⚠️  Some tests passed. The system is partially working.")
        else:
            print("\n❌ All tests failed. Please check the backend configuration.")
        
        return successful_tests == len(TEST_QUERIES)

if __name__ == "__main__":
    success = test_intelligent_visualization()
    exit(0 if success else 1)