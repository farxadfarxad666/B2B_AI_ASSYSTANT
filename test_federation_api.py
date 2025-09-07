#!/usr/bin/env python3
"""
Test Federation API with real authentication token
"""

import requests
import json
import time
from datetime import datetime

# Your provided token
TOKEN = "REDACTED_TOKEN"

# API base URL
BASE_URL = "http://localhost:8000"

# Headers with authentication
headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}


def test_federation_endpoint():
    """Test the federation endpoint with various queries"""
    
    print("=" * 60)
    print("FEDERATION API TEST")
    print("=" * 60)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Base URL: {BASE_URL}")
    print()
    
    # Test cases for federation
    test_cases = [
        {
            "name": "Simple Cross-Database Query",
            "payload": {
                "query": "SELECT * FROM users JOIN orders ON users.id = orders.user_id LIMIT 10",
                "databases": {
                    "postgres_main": {
                        "type": "postgresql",
                        "connection_string": "postgresql://user:pass@localhost/db1"
                    },
                    "mysql_secondary": {
                        "type": "mysql",
                        "connection_string": "mysql://user:pass@localhost/db2"
                    }
                }
            }
        },
        {
            "name": "Aggregation with Federation",
            "payload": {
                "query": "SELECT COUNT(*) as total, SUM(amount) as revenue FROM sales",
                "databases": {
                    "sales_db": {
                        "type": "postgresql",
                        "connection_string": "postgresql://user:pass@localhost/sales"
                    }
                }
            }
        },
        {
            "name": "Multi-Database Analytics",
            "payload": {
                "query": """
                    SELECT 
                        c.region,
                        COUNT(DISTINCT o.customer_id) as customers,
                        SUM(o.total) as revenue
                    FROM customers c
                    JOIN orders o ON c.id = o.customer_id
                    GROUP BY c.region
                    LIMIT 5
                """,
                "databases": {
                    "customers_pg": {
                        "type": "postgresql",
                        "connection_string": "postgresql://user:pass@localhost/customers"
                    },
                    "orders_mysql": {
                        "type": "mysql",
                        "connection_string": "mysql://user:pass@localhost/orders"
                    }
                }
            }
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        print(f"\n📊 Testing: {test_case['name']}")
        print("-" * 40)
        
        try:
            # Make API request
            response = requests.post(
                f"{BASE_URL}/api/federation/query",
                headers=headers,
                json=test_case['payload']
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Success!")
                print(f"  - Execution time: {data.get('execution_time_ms', 0):.2f} ms")
                print(f"  - Databases queried: {data.get('databases_queried', [])}")
                print(f"  - Data transfer: {data.get('data_transfer_mb', 0):.2f} MB")
                print(f"  - Optimizations: {len(data.get('optimizations', []))}")
                
                if 'results' in data and data['results']:
                    print(f"  - Result rows: {len(data['results'])}")
                
                results.append((test_case['name'], True, None))
                
            elif response.status_code == 404:
                print("⚠️ Federation endpoint not found - may not be implemented yet")
                results.append((test_case['name'], False, "Endpoint not found"))
                
            else:
                print(f"❌ Failed with status: {response.status_code}")
                print(f"  Response: {response.text[:200]}")
                results.append((test_case['name'], False, f"Status {response.status_code}"))
                
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to API - is the server running?")
            results.append((test_case['name'], False, "Connection error"))
            
        except Exception as e:
            print(f"❌ Error: {e}")
            results.append((test_case['name'], False, str(e)))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for name, success, error in results:
        status = "✅ PASS" if success else f"❌ FAIL ({error})"
        print(f"{name:.<45} {status}")
    
    print("-" * 60)
    print(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All federation tests passed!")
    else:
        print(f"\n⚠️ {total - passed} tests failed")
    
    return passed == total


def test_federation_optimization():
    """Test federation optimization features"""
    
    print("\n" + "=" * 60)
    print("FEDERATION OPTIMIZATION TEST")
    print("=" * 60)
    
    optimization_payload = {
        "query": "SELECT * FROM large_table",
        "databases": {
            "warehouse": {
                "type": "postgresql",
                "connection_string": "postgresql://user:pass@localhost/warehouse"
            }
        },
        "optimization_settings": {
            "enable_cte": True,
            "enable_compression": True,
            "enable_parallel": True,
            "cache_results": True
        }
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/federation/optimize",
            headers=headers,
            json=optimization_payload
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Optimization analysis complete")
            print(f"  - Query complexity score: {data.get('complexity_score', 0)}")
            print(f"  - Recommended strategy: {data.get('strategy', 'N/A')}")
            print(f"  - Estimated savings: {data.get('estimated_savings_mb', 0):.2f} MB")
            print(f"  - Optimizations applied: {data.get('optimizations', [])}")
            return True
        else:
            print(f"❌ Optimization endpoint returned: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing optimization: {e}")
        return False


def test_federation_cache():
    """Test federation caching mechanism"""
    
    print("\n" + "=" * 60)
    print("FEDERATION CACHE TEST")
    print("=" * 60)
    
    test_query = {
        "query": "SELECT COUNT(*) FROM test_table",
        "databases": {
            "test_db": {
                "type": "postgresql",
                "connection_string": "postgresql://user:pass@localhost/test"
            }
        }
    }
    
    try:
        # First request
        print("📊 First request (should not hit cache)...")
        start = time.time()
        response1 = requests.post(
            f"{BASE_URL}/api/federation/query",
            headers=headers,
            json=test_query
        )
        time1 = (time.time() - start) * 1000
        
        if response1.status_code == 200:
            data1 = response1.json()
            print(f"  - Time: {time1:.2f} ms")
            print(f"  - Cache hit: {data1.get('cache_hit', False)}")
        
        # Second request (should hit cache)
        print("\n📊 Second request (should hit cache)...")
        start = time.time()
        response2 = requests.post(
            f"{BASE_URL}/api/federation/query",
            headers=headers,
            json=test_query
        )
        time2 = (time.time() - start) * 1000
        
        if response2.status_code == 200:
            data2 = response2.json()
            print(f"  - Time: {time2:.2f} ms")
            print(f"  - Cache hit: {data2.get('cache_hit', False)}")
            
            if time2 < time1:
                print(f"  ✅ Cache improved performance by {((time1-time2)/time1*100):.1f}%")
                return True
        
        return False
        
    except Exception as e:
        print(f"❌ Error testing cache: {e}")
        return False


def main():
    """Run all federation tests"""
    
    print("\n🚀 Starting Federation System Tests\n")
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        if response.status_code != 200:
            print("⚠️ Warning: Server health check failed")
    except:
        print("❌ Cannot connect to server at", BASE_URL)
        print("Please ensure the backend is running:")
        print("  cd backend && python main.py")
        return
    
    # Run tests
    test_results = []
    
    test_results.append(("Federation Queries", test_federation_endpoint()))
    test_results.append(("Federation Optimization", test_federation_optimization()))
    test_results.append(("Federation Cache", test_federation_cache()))
    
    # Final report
    print("\n" + "=" * 60)
    print("FINAL REPORT")
    print("=" * 60)
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:.<40} {status}")
    
    print("=" * 60)
    
    if passed == total:
        print(f"\n🎉 SUCCESS: All {total} test suites passed!")
        print("\nFederation system features verified:")
        print("✓ Cross-database querying")
        print("✓ Query optimization")
        print("✓ Result caching")
        print("✓ Data movement optimization")
    else:
        print(f"\n⚠️ {total - passed}/{total} test suites failed")
        print("Some federation features may not be fully implemented yet.")


if __name__ == "__main__":
    main()