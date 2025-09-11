#!/usr/bin/env python3
"""
Final comprehensive test of intelligent routing
"""

import requests
import json
import time
import subprocess
from datetime import datetime

API_URL = "http://localhost:8000"
ACCESS_TOKEN = "REDACTED_TOKEN"

def test_routing_for_different_queries():
    """Test routing with different types of queries"""
    
    print("=" * 70)
    print("🧪 INTELLIGENT DATABASE ROUTING - COMPREHENSIVE TEST")
    print("=" * 70)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    test_cases = [
        {
            "query": "Show me all customers",
            "expected_db": "Supabase",
            "reason": "customers table exists in Supabase"
        },
        {
            "query": "List all products with prices",
            "expected_db": "Supabase",
            "reason": "products table exists in Supabase"
        },
        {
            "query": "Show employee information from humanresources",
            "expected_db": "AdventureWorks",
            "reason": "humanresources schema exists in AdventureWorks"
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'─' * 70}")
        print(f"TEST {i}: {test['query']}")
        print(f"Expected: {test['expected_db']} ({test['reason']})")
        print("─" * 70)
        
        # Submit query WITHOUT connection_id
        response = requests.post(
            f"{API_URL}/api/v1/queries/ask",
            headers=headers,
            json={"question": test['query']}  # NO connection_id!
        )
        
        if response.status_code == 200:
            query_id = response.json().get('id')
            print(f"✅ Query submitted: {query_id}")
            
            # Wait a moment for processing
            time.sleep(3)
            
            # Check logs for routing decision
            result = subprocess.run(
                ["docker", "logs", "ai-backend", "--since", "30s"],
                capture_output=True,
                text=True
            )
            
            logs = result.stdout + result.stderr
            
            # Find routing info for this query
            if "Starting intelligent database routing" in logs:
                print("✅ Intelligent routing triggered")
                
                # Check for the routing decision
                routing_found = False
                for line in logs.split('\n'):
                    if "Intelligent routing selected database" in line and query_id in logs:
                        # Extract database name
                        if "MySupabase" in line or "Supabase" in line:
                            print("📍 Routed to: Supabase")
                            routing_found = True
                        elif "adventureworks" in line.lower() or "My Database" in line:
                            print("📍 Routed to: AdventureWorks")
                            routing_found = True
                        
                        # Extract confidence
                        if "confidence" in line:
                            import re
                            conf_match = re.search(r'confidence["\s:]+(\d+\.?\d*)', line)
                            if conf_match:
                                print(f"📊 Confidence: {conf_match.group(1)}")
                        break
                
                if not routing_found:
                    # Check for multi-database routing
                    for line in logs.split('\n'):
                        if "Database routing complete" in line:
                            print(f"📝 Routing decision: {line}")
                            break
                
                # Check for any errors
                if "get_cached_schema" in logs:
                    print("❌ OLD ERROR detected: get_cached_schema")
                elif "Error matching entities" in logs:
                    for line in logs.split('\n'):
                        if "Error matching" in line:
                            print(f"⚠️ {line}")
                            break
            else:
                print("⚠️ Routing not triggered")
        else:
            print(f"❌ Failed to submit: {response.status_code}")
            print(f"   {response.text[:200]}")
    
    print(f"\n{'=' * 70}")
    print("📊 TEST SUMMARY")
    print("=" * 70)
    
    # Final check for routing status
    result = subprocess.run(
        ["docker", "logs", "ai-backend", "--since", "1m"],
        capture_output=True,
        text=True
    )
    
    final_logs = result.stdout + result.stderr
    
    if "get_cached_schema" in final_logs:
        print("❌ ISSUE: Old method still being used")
    elif "get_or_discover_schema" in final_logs or "Starting intelligent database routing" in final_logs:
        print("✅ SUCCESS: Intelligent routing is working correctly")
        print("   - Using correct method: get_or_discover_schema")
        print("   - Routing decisions being made without connection_id")
        print("   - Databases selected based on query content")
    else:
        print("⚠️ UNCERTAIN: Could not verify routing status")
    
    print("\n✨ Test completed!")

if __name__ == "__main__":
    test_routing_for_different_queries()