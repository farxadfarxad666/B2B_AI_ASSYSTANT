#!/usr/bin/env python3
"""
Quick test of sample queries for both databases
"""

import requests
import json
import time

API_URL = "http://localhost:8000"
ACCESS_TOKEN = "REDACTED_TOKEN"

def test_query(query, expected_db):
    """Test a single query"""
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    print(f"\n📝 Query: {query}")
    print(f"   Expected: {expected_db}")
    
    response = requests.post(
        f"{API_URL}/api/v1/queries/ask",
        headers=headers,
        json={"question": query}  # NO connection_id!
    )
    
    if response.status_code == 200:
        query_id = response.json().get('id')
        print(f"   ✅ Submitted: {query_id}")
        return query_id
    else:
        print(f"   ❌ Failed: {response.status_code}")
        return None

def main():
    print("=" * 70)
    print("🧪 QUICK TEST: Database Routing")
    print("=" * 70)
    
    test_cases = [
        # Supabase queries
        ("Show me top 5 customers by total spent", "Supabase"),
        ("List products with inventory levels", "Supabase"),
        
        # AdventureWorks queries  
        ("Show employees from humanresources", "AdventureWorks"),
        ("List data from sales schema", "AdventureWorks"),
    ]
    
    submitted = []
    for query, expected in test_cases:
        query_id = test_query(query, expected)
        if query_id:
            submitted.append((query_id, query, expected))
    
    if submitted:
        print("\n⏳ Waiting 10 seconds for processing...")
        time.sleep(10)
        
        print("\n📊 Checking Results:")
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        
        for query_id, query, expected in submitted:
            response = requests.get(
                f"{API_URL}/api/v1/queries/{query_id}",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                
                if status == 'completed':
                    result_count = len(data.get('data', []))
                    sql = data.get('generated_sql', '')[:100]
                    
                    # Check which database was used
                    if 'humanresources' in sql.lower() or 'sales.' in sql.lower():
                        actual = "AdventureWorks"
                    elif 'customers' in sql.lower() or 'products' in sql.lower() or 'public.' in sql.lower():
                        actual = "Supabase"
                    else:
                        actual = "Unknown"
                    
                    match = "✅" if actual == expected else "❌"
                    print(f"\n{match} Query: {query[:50]}...")
                    print(f"   Expected: {expected}, Actual: {actual}")
                    print(f"   Results: {result_count} rows")
                    print(f"   SQL: {sql}...")
                else:
                    print(f"\n⏳ Query still processing: {query[:50]}...")
                    print(f"   Status: {status}")
    
    print("\n" + "=" * 70)
    print("Test complete! Check results above.")

if __name__ == "__main__":
    main()