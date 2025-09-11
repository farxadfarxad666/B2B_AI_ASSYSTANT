#!/usr/bin/env python3
"""
Verify that intelligent routing fix is working
"""

import subprocess
import time
from datetime import datetime

def check_logs_for_routing():
    """Check backend logs for routing activity"""
    
    print("🔍 Checking Intelligent Database Routing Status")
    print("=" * 60)
    
    # Get current time for reference
    current_time = datetime.now().strftime("%Y-%m-%dT%H:%M")
    print(f"Current time: {current_time}")
    
    # Check for router initialization
    print("\n📊 Router Initialization:")
    result = subprocess.run(
        ["docker", "logs", "ai-backend", "--since", "5m"],
        capture_output=True,
        text=True
    )
    
    logs = result.stdout + result.stderr
    
    # Check for successful initialization
    if "Intelligent Database Router initialized" in logs:
        print("✅ Router initialized successfully")
        init_count = logs.count("Intelligent Database Router initialized")
        print(f"   Initialization count: {init_count}")
    else:
        print("❌ Router not initialized")
    
    # Check for routing errors
    print("\n🚨 Checking for Errors:")
    if "'get_cached_schema'" in logs:
        print("❌ OLD ERROR still present: get_cached_schema method not found")
        error_count = logs.count("get_cached_schema")
        print(f"   Error count: {error_count}")
    elif "'get_or_discover_schema'" in logs and "error" in logs.lower():
        print("⚠️ NEW ERROR: get_or_discover_schema has issues")
    else:
        print("✅ No method errors found")
    
    # Check for routing activity
    print("\n📍 Routing Activity:")
    if "Starting intelligent database routing" in logs:
        routing_count = logs.count("Starting intelligent database routing")
        print(f"✅ Routing attempts: {routing_count}")
        
        # Check for successful routing
        if "Database routing complete" in logs:
            complete_count = logs.count("Database routing complete")
            print(f"✅ Successful routings: {complete_count}")
        else:
            print("⚠️ No completed routings found")
            
        # Check confidence scores
        if "confidence" in logs:
            # Extract last confidence score
            for line in logs.split('\n'):
                if "Intelligent routing selected database" in line and "confidence" in line:
                    print(f"📊 Last routing: {line}")
                    break
    else:
        print("⚠️ No routing activity in last 5 minutes")
    
    # Check for schema discovery
    print("\n💾 Schema Discovery:")
    if "get_or_discover_schema" in logs and "error" not in logs.lower():
        print("✅ Using correct method: get_or_discover_schema")
    
    if "Schema discovered" in logs:
        schema_count = logs.count("Schema discovered")
        print(f"✅ Schemas discovered: {schema_count}")
    
    # Check file modification times
    print("\n📝 File Modification Check:")
    router_file = "/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend/services/intelligent_database_router.py"
    result = subprocess.run(
        ["stat", "-c", "%y", router_file],
        capture_output=True,
        text=True
    )
    mod_time = result.stdout.strip()
    print(f"Router file last modified: {mod_time[:19]}")
    
    # Summary
    print("\n" + "=" * 60)
    print("📌 SUMMARY:")
    
    if "'get_cached_schema'" not in logs and "Intelligent Database Router initialized" in logs:
        print("✅ Fix appears to be applied and working")
        print("   - Router initialized without errors")
        print("   - Old get_cached_schema error is gone")
    else:
        print("❌ Fix may not be fully applied or working")
        print("   - Check if backend needs restart")
        print("   - Verify file changes were saved")

if __name__ == "__main__":
    check_logs_for_routing()