#!/usr/bin/env python3
"""
Test intelligent routing LIVE - create a test query now
"""

import requests
import json
import time
import subprocess
from datetime import datetime

API_URL = "http://localhost:8000"

def test_routing_now():
    """Test routing without auth - just to trigger the routing logic"""
    
    print("🚀 LIVE TEST: Intelligent Database Routing")
    print("=" * 60)
    print(f"Test time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # First, let's try without auth to at least trigger the routing code
    print("\n1️⃣ Attempting query without auth (will fail but triggers routing):")
    
    headers = {
        "Content-Type": "application/json"
    }
    
    query = "Show me all customers from the customers table"
    
    response = requests.post(
        f"{API_URL}/api/v1/queries/ask",
        headers=headers,
        json={"question": query}
    )
    
    print(f"   Response: {response.status_code}")
    
    # Now check the logs immediately
    print("\n2️⃣ Checking logs for routing activity:")
    time.sleep(2)
    
    result = subprocess.run(
        ["docker", "logs", "ai-backend", "--since", "1m"],
        capture_output=True,
        text=True
    )
    
    logs = result.stdout + result.stderr
    
    # Check for routing activity
    print("\n📊 Routing Analysis:")
    
    if "Starting intelligent database routing" in logs:
        print("✅ Routing was triggered!")
        
        # Check for errors
        if "get_cached_schema" in logs:
            print("❌ OLD ERROR: Still using get_cached_schema")
        elif "get_or_discover_schema" in logs:
            print("✅ CORRECT: Using get_or_discover_schema")
            
            # Check if it's working
            if "error" in logs.lower() and "get_or_discover_schema" in logs:
                print("⚠️ New method has errors")
                # Find the error
                for line in logs.split('\n'):
                    if "get_or_discover_schema" in line and "error" in line.lower():
                        print(f"   Error: {line}")
            else:
                print("✅ Method working without errors")
        
        if "Database routing complete" in logs:
            print("✅ Routing completed")
            
            # Find the routing decision
            for line in logs.split('\n'):
                if "Intelligent routing selected database" in line:
                    print(f"📍 Decision: {line}")
                    break
                elif "confidence" in line and "routing" in line.lower():
                    print(f"📊 Confidence: {line}")
                    break
    else:
        print("⚠️ No routing triggered in the last minute")
        
        # Check if router is initialized
        if "Intelligent Database Router initialized" in logs:
            print("✅ Router is initialized")
        else:
            print("❌ Router not initialized")
    
    # Show recent relevant logs
    print("\n3️⃣ Recent Relevant Logs:")
    relevant_lines = []
    for line in logs.split('\n'):
        if any(keyword in line.lower() for keyword in ['intelligent', 'routing', 'schema', 'database']):
            relevant_lines.append(line)
    
    for line in relevant_lines[-10:]:
        print(f"   {line[:150]}")
    
    print("\n" + "=" * 60)
    print("📌 SUMMARY:")
    
    if "get_or_discover_schema" in logs and "get_cached_schema" not in logs:
        print("✅ FIX IS ACTIVE - Using correct method")
    elif "get_cached_schema" in logs:
        print("❌ FIX NOT ACTIVE - Still using old method")
    else:
        print("⚠️ Cannot determine - no schema method calls found")

if __name__ == "__main__":
    test_routing_now()