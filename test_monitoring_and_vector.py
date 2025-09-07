#!/usr/bin/env python3
"""
Comprehensive Test Suite for Monitoring and Vector Database
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, List, Any
import sys

# Configuration
BASE_URL = "http://localhost:8000"

# Use provided JWT token directly
TOKEN = "REDACTED_TOKEN"

def test_monitoring():
    """Test all monitoring endpoints"""
    print("\n" + "="*80)
    print("📊 TESTING MONITORING SYSTEM")
    print("="*80)
    
    tests = []
    
    # Test 1: Basic health check
    print("\n1️⃣ Testing Basic Health Check")
    response = requests.get(f"{BASE_URL}/health")
    tests.append({
        "name": "Basic Health",
        "endpoint": "/health",
        "status": response.status_code,
        "success": response.status_code == 200
    })
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Health Status: {data.get('status')}")
        print(f"   📅 Timestamp: {data.get('timestamp')}")
        print(f"   🏷️ Version: {data.get('version')}")
    else:
        print(f"   ❌ Failed: {response.status_code}")
    
    # Test 2: Readiness check
    print("\n2️⃣ Testing Readiness Check")
    response = requests.get(f"{BASE_URL}/health/ready")
    tests.append({
        "name": "Readiness",
        "endpoint": "/health/ready",
        "status": response.status_code,
        "success": response.status_code == 200
    })
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Ready: {data.get('ready')}")
        for check in data.get('checks', []):
            status_icon = "✅" if check['status'] == 'healthy' else "❌"
            print(f"   {status_icon} {check['component']}: {check['status']}")
    else:
        print(f"   ❌ Failed: {response.status_code}")
    
    # Test 3: Liveness check
    print("\n3️⃣ Testing Liveness Check")
    response = requests.get(f"{BASE_URL}/health/live")
    tests.append({
        "name": "Liveness",
        "endpoint": "/health/live",
        "status": response.status_code,
        "success": response.status_code == 200
    })
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Status: {data.get('status')}")
        print(f"   ⏱️ Uptime: {data.get('uptime_seconds'):.2f} seconds")
    else:
        print(f"   ❌ Failed: {response.status_code}")
    
    # Test 4: Detailed health check
    print("\n4️⃣ Testing Detailed Health Check")
    response = requests.get(f"{BASE_URL}/health/detailed")
    tests.append({
        "name": "Detailed Health",
        "endpoint": "/health/detailed",
        "status": response.status_code,
        "success": response.status_code == 200
    })
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Overall Status: {data.get('status')}")
        
        # Show metrics
        metrics = data.get('metrics', {})
        if 'database' in metrics:
            print(f"   📊 Database Connections:")
            for db_name, db_info in metrics['database'].items():
                print(f"      - {db_name}: {db_info}")
        
        if 'system' in metrics:
            system = metrics['system']
            if isinstance(system, dict) and 'cpu' in system:
                print(f"   💻 System Resources:")
                print(f"      - CPU: {system.get('cpu', {}).get('usage_percent', 'N/A')}%")
                print(f"      - Memory: {system.get('memory', {}).get('usage_percent', 'N/A')}%")
                print(f"      - Disk: {system.get('disk', {}).get('usage_percent', 'N/A')}%")
            else:
                print(f"   ℹ️ System metrics: {system}")
    else:
        print(f"   ❌ Failed: {response.status_code}")
    
    # Test 5: Prometheus metrics endpoint
    print("\n5️⃣ Testing Prometheus Metrics Endpoint")
    response = requests.get(f"{BASE_URL}/metrics")
    tests.append({
        "name": "Prometheus Metrics",
        "endpoint": "/metrics",
        "status": response.status_code,
        "success": response.status_code in [200, 503]  # 503 if not available
    })
    if response.status_code == 200:
        print(f"   ✅ Metrics available")
        # Show first few lines
        lines = response.text.split('\n')[:5]
        for line in lines:
            if line:
                print(f"      {line[:80]}...")
    elif response.status_code == 503:
        print(f"   ℹ️ Metrics not available (prometheus-client not installed)")
    else:
        print(f"   ❌ Failed: {response.status_code}")
    
    # Summary
    print("\n" + "="*80)
    print("📊 MONITORING TEST SUMMARY")
    print("="*80)
    success_count = sum(1 for t in tests if t['success'])
    total_count = len(tests)
    
    for test in tests:
        icon = "✅" if test['success'] else "❌"
        print(f"{icon} {test['name']}: {test['status']}")
    
    print(f"\n✅ Success Rate: {success_count}/{total_count} ({success_count*100/total_count:.0f}%)")
    
    return success_count == total_count

def test_vector_database(token: str):
    """Test vector database functionality"""
    print("\n" + "="*80)
    print("🔮 TESTING VECTOR DATABASE IMPLEMENTATION")
    print("="*80)
    
    headers = {"Authorization": f"Bearer {token}"}
    test_results = []
    
    # Test queries for vector similarity
    test_queries = [
        {
            "original": "What is the total number of employees?",
            "similar": [
                "Show me the employee count",
                "How many employees are there?",
                "Count all employees"
            ]
        },
        {
            "original": "What is the average product price?",
            "similar": [
                "Show mean price of all products",
                "Calculate average cost of products",
                "What's the avg product price?"
            ]
        },
        {
            "original": "List top 5 customers by revenue",
            "similar": [
                "Show best 5 customers by sales",
                "Get top five clients by income",
                "Display 5 highest revenue customers"
            ]
        }
    ]
    
    query_ids = []
    
    print("\n📝 Phase 1: Submitting Original Queries")
    print("-" * 40)
    
    for i, test_set in enumerate(test_queries, 1):
        print(f"\n{i}. Original Query: '{test_set['original']}'")
        
        # Submit original query
        response = requests.post(
            f"{BASE_URL}/api/v1/queries/ask",
            headers=headers,
            json={"question": test_set['original']}
        )
        
        if response.status_code == 200:
            data = response.json()
            query_id = data.get("id")
            query_ids.append(query_id)
            print(f"   ✅ Submitted - ID: {query_id[:8]}...")
            
            # Wait for processing
            time.sleep(3)
            
            # Check result
            result_response = requests.get(
                f"{BASE_URL}/api/v1/queries/{query_id}",
                headers=headers
            )
            
            if result_response.status_code == 200:
                result = result_response.json()
                status = result.get("status")
                row_count = result.get("row_count", 0)
                print(f"   📊 Status: {status}, Rows: {row_count}")
                
                test_results.append({
                    "query": test_set['original'],
                    "type": "original",
                    "status": status,
                    "success": status == "completed"
                })
            else:
                print(f"   ❌ Failed to get result: {result_response.status_code}")
        else:
            print(f"   ❌ Failed to submit: {response.status_code}")
            print(f"   Error: {response.text[:200]}")
    
    print("\n📝 Phase 2: Testing Vector Similarity with Similar Queries")
    print("-" * 40)
    
    time.sleep(2)  # Give time for embeddings to be stored
    
    for i, test_set in enumerate(test_queries, 1):
        print(f"\n{i}. Testing similarity for: '{test_set['original']}'")
        
        for similar_query in test_set['similar']:
            print(f"   🔍 Similar: '{similar_query}'")
            
            # Submit similar query
            response = requests.post(
                f"{BASE_URL}/api/v1/queries/ask",
                headers=headers,
                json={"question": similar_query}
            )
            
            if response.status_code == 200:
                data = response.json()
                query_id = data.get("id")
                
                # Wait briefly
                time.sleep(2)
                
                # Check result
                result_response = requests.get(
                    f"{BASE_URL}/api/v1/queries/{query_id}",
                    headers=headers
                )
                
                if result_response.status_code == 200:
                    result = result_response.json()
                    status = result.get("status")
                    
                    # Check if AI metadata indicates vector match
                    ai_metadata = result.get("ai_metadata", {})
                    similarity_score = ai_metadata.get("similarity", 0)
                    vector_match = ai_metadata.get("vector_match", False)
                    used_cache = ai_metadata.get("used_cache", False)
                    
                    if similarity_score > 0:
                        print(f"      ✅ Vector Match! Similarity: {similarity_score:.3f}")
                    elif used_cache:
                        print(f"      ✅ Cache Hit!")
                    else:
                        print(f"      ℹ️ New query generated")
                    
                    test_results.append({
                        "query": similar_query,
                        "type": "similar",
                        "status": status,
                        "similarity": similarity_score,
                        "vector_match": vector_match,
                        "success": status == "completed"
                    })
                else:
                    print(f"      ❌ Failed to get result")
            else:
                print(f"      ❌ Failed to submit: {response.status_code}")
    
    print("\n📝 Phase 3: Testing Embedding Persistence")
    print("-" * 40)
    
    # Test the same query multiple times
    test_query = "What is the total sales amount?"
    print(f"\nRepeating query 3 times: '{test_query}'")
    
    for i in range(3):
        print(f"\n   Attempt {i+1}:")
        response = requests.post(
            f"{BASE_URL}/api/v1/queries/ask",
            headers=headers,
            json={"question": test_query}
        )
        
        if response.status_code == 200:
            data = response.json()
            query_id = data.get("id")
            
            time.sleep(2)
            
            result_response = requests.get(
                f"{BASE_URL}/api/v1/queries/{query_id}",
                headers=headers
            )
            
            if result_response.status_code == 200:
                result = result_response.json()
                ai_metadata = result.get("ai_metadata", {})
                similarity = ai_metadata.get("similarity", 0)
                
                if i == 0:
                    print(f"      🆕 First run - Creating embeddings")
                elif similarity > 0.95:
                    print(f"      ✅ Vector reuse! Similarity: {similarity:.3f}")
                else:
                    print(f"      ℹ️ Similarity: {similarity:.3f}")
    
    # Summary
    print("\n" + "="*80)
    print("🔮 VECTOR DATABASE TEST SUMMARY")
    print("="*80)
    
    original_queries = [r for r in test_results if r['type'] == 'original']
    similar_queries = [r for r in test_results if r['type'] == 'similar']
    
    print(f"\n📊 Original Queries:")
    print(f"   Total: {len(original_queries)}")
    print(f"   Successful: {sum(1 for r in original_queries if r['success'])}")
    
    print(f"\n🔍 Similar Queries:")
    print(f"   Total: {len(similar_queries)}")
    print(f"   Successful: {sum(1 for r in similar_queries if r['success'])}")
    
    vector_matches = [r for r in similar_queries if r.get('similarity', 0) > 0]
    if vector_matches:
        avg_similarity = sum(r['similarity'] for r in vector_matches) / len(vector_matches)
        print(f"   Vector Matches: {len(vector_matches)}")
        print(f"   Average Similarity: {avg_similarity:.3f}")
    
    success_rate = sum(1 for r in test_results if r.get('success', False)) / len(test_results) * 100
    print(f"\n✅ Overall Success Rate: {success_rate:.1f}%")
    
    if vector_matches:
        print("\n🎉 Vector Database is WORKING! Embeddings are being generated and matched!")
    else:
        print("\n⚠️ No vector matches detected. Check embedding service configuration.")
    
    return success_rate > 80

def main():
    """Main test execution"""
    print("="*80)
    print("🧪 B2B AI ASSISTANT - COMPREHENSIVE SYSTEM TEST")
    print("="*80)
    print(f"📅 Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 Target: {BASE_URL}")
    
    # Use the global TOKEN that's already set
    print(f"🔑 Using provided JWT token")
    
    # Run tests
    monitoring_success = test_monitoring()
    vector_success = test_vector_database(TOKEN)
    
    # Final summary
    print("\n" + "="*80)
    print("🏁 FINAL TEST RESULTS")
    print("="*80)
    
    if monitoring_success:
        print("✅ Monitoring System: PASSED")
    else:
        print("❌ Monitoring System: FAILED")
    
    if vector_success:
        print("✅ Vector Database: PASSED")
    else:
        print("⚠️ Vector Database: PARTIAL")
    
    if monitoring_success and vector_success:
        print("\n🎉 ALL SYSTEMS OPERATIONAL!")
    else:
        print("\n⚠️ Some systems need attention")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    main()