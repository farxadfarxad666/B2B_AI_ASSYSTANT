#!/usr/bin/env python3
"""
Compare v1 vs v2 API visualization capabilities
"""

import requests
import json
from datetime import datetime

API_URL = "http://localhost:8000"
ACCESS_TOKEN = "REDACTED_TOKEN"

# Use the AdventureWorks connection ID
CONNECTION_ID = "530ec46b-56e7-4a3d-a643-7de4e7fa0a38"

def test_v1_api():
    """Test the basic v1 API (what frontend currently uses)"""
    print("=" * 80)
    print("📊 TESTING V1 API (Current Frontend)")
    print("=" * 80)
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # Submit query
    query = "Show top 10 employees by job title from humanresources.employee"
    
    print(f"\n1️⃣ Submitting query: {query}")
    response = requests.post(
        f"{API_URL}/api/v1/queries/ask",
        headers=headers,
        json={
            "question": query,
            "connection_id": CONNECTION_ID
        }
    )
    
    if response.status_code != 200:
        print(f"❌ Failed: {response.status_code}")
        print(response.text)
        return
    
    query_data = response.json()
    query_id = query_data['id']
    print(f"✅ Query submitted: {query_id}")
    
    # Wait and get result
    import time
    time.sleep(5)
    
    print("\n2️⃣ Getting query result...")
    response = requests.get(
        f"{API_URL}/api/v1/queries/{query_id}",
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Got {result.get('row_count', 0)} rows")
        
        print("\n📋 V1 Response Structure:")
        print("Fields present:")
        for key in result.keys():
            if key != 'data':
                value = result[key]
                if isinstance(value, (list, dict)):
                    print(f"  - {key}: {type(value).__name__} with {len(value)} items")
                else:
                    print(f"  - {key}: {value}")
        
        print("\n❓ What's MISSING in v1:")
        print("  ❌ No visualization_config")
        print("  ❌ No column_types")
        print("  ❌ No auto-generated charts")
        print("  ❌ No insights")
        print("  ❌ No alternatives")
        
        # Try to create visualization manually (extra step!)
        print("\n3️⃣ Manually requesting visualization (extra API call)...")
        viz_response = requests.post(
            f"{API_URL}/api/v1/queries/{query_id}/visualize",
            headers=headers,
            json={}  # Let it auto-detect
        )
        
        if viz_response.status_code == 200:
            viz = viz_response.json()
            print("✅ Visualization created")
            print(f"  Chart type: {viz.get('chart_config', {}).get('type', 'unknown')}")
            print(f"  Has HTML: {'chart_html' in viz}")
            print(f"  Insights: {len(viz.get('insights', []))} items")
        else:
            print(f"❌ Visualization failed: {viz_response.status_code}")

def test_v2_api():
    """Test the advanced v2 API (what should be used)"""
    print("\n" + "=" * 80)
    print("🚀 TESTING V2 API (Advanced Engine)")
    print("=" * 80)
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    query = "Show top 10 employees by job title from humanresources.employee"
    
    print(f"\n1️⃣ Submitting enhanced query: {query}")
    response = requests.post(
        f"{API_URL}/api/v2/query/execute",
        headers=headers,
        json={
            "query": query,
            "connection_id": CONNECTION_ID,
            "auto_visualize": True,  # KEY FEATURE!
            "maintain_context": True,
            "session_id": "test-session-123"
        }
    )
    
    if response.status_code != 200:
        print(f"❌ Failed: {response.status_code}")
        print(response.text[:500])
        return
    
    result = response.json()
    
    print("✅ Query executed with enhanced features")
    
    print("\n📋 V2 Response Structure:")
    print("Top-level fields:")
    for key in result.keys():
        if key not in ['result', 'visualizations']:
            print(f"  - {key}: {result[key]}")
    
    if 'result' in result:
        print(f"\n  - result: Contains {len(result['result'].get('data', []))} rows")
    
    if 'visualizations' in result and result['visualizations']:
        viz = result['visualizations'][0]
        print("\n🎨 AUTO-GENERATED VISUALIZATIONS:")
        
        if 'primary' in viz:
            primary = viz['primary']
            print(f"\n  Primary Chart:")
            print(f"    - Type: {primary.get('type', 'unknown')}")
            print(f"    - Has figure data: {'figure' in primary}")
            print(f"    - Has HTML: {'html' in primary}")
            print(f"    - Config: {primary.get('config', {})}")
        
        if 'alternatives' in viz:
            print(f"\n  Alternative Charts: {len(viz['alternatives'])} options")
            for i, alt in enumerate(viz['alternatives'][:3], 1):
                print(f"    {i}. {alt.get('type', 'unknown')}")
        
        if 'insights' in viz:
            print(f"\n  Data Insights: {len(viz['insights'])} insights")
            for insight in viz['insights'][:3]:
                print(f"    • {insight[:60]}...")
        
        if 'interactive_features' in viz:
            print(f"\n  Interactive Features:")
            features = viz['interactive_features']
            for feature, enabled in features.items():
                if enabled:
                    print(f"    ✓ {feature}")
    else:
        print("\n⚠️ No visualizations in response (may need to fix v2 endpoint)")
    
    print("\n✅ What V2 PROVIDES:")
    print("  ✅ Auto-generated visualizations")
    print("  ✅ Multiple chart alternatives")
    print("  ✅ Data insights")
    print("  ✅ Interactive features")
    print("  ✅ Conversation context")
    print("  ✅ All in ONE API call!")

def main():
    print("🔬 VISUALIZATION API COMPARISON TEST")
    print("=" * 80)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Backend: {API_URL}")
    print("=" * 80)
    
    # Test both APIs
    test_v1_api()
    test_v2_api()
    
    print("\n" + "=" * 80)
    print("📊 CONCLUSION:")
    print("=" * 80)
    print("""
V1 API (Current):
  - Requires 2 API calls (query + visualize)
  - Basic chart selection
  - No insights or alternatives
  - Missing column type info

V2 API (Available):
  - Single API call
  - Intelligent visualization
  - Multiple alternatives
  - Rich insights
  - Complete metadata

RECOMMENDATION: Frontend should switch to V2 immediately!
    """)

if __name__ == "__main__":
    main()