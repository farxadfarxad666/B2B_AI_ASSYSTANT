#!/usr/bin/env python3
"""
Test Vector Database Implementation
Tests the new vector-based query intelligence system
"""

import requests
import json
import time
from typing import Dict, List

TOKEN = "REDACTED_TOKEN"

API_URL = "http://localhost:8000/api/v1/queries/ask"

def submit_query(question: str) -> Dict:
    """Submit a query and return the response"""
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json"
        },
        json={"question": question}
    )
    return response.json()

def get_result(query_id: str) -> Dict:
    """Get query result"""
    response = requests.get(
        f"http://localhost:8000/api/v1/queries/{query_id}",
        headers={"Authorization": f"Bearer {TOKEN}"}
    )
    return response.json()

def test_vector_similarity():
    """Test vector similarity matching"""
    print("=" * 80)
    print("TESTING VECTOR DATABASE IMPLEMENTATION")
    print("=" * 80)
    
    test_queries = [
        # First time queries - will generate embeddings
        ("What is the total number of employees?", "initial"),
        ("Show me the count of all employees", "similar"),  # Similar to above
        ("How many employees do we have?", "similar"),  # Very similar
        
        # Different semantic queries  
        ("What is the average product price?", "initial"),
        ("Show me mean price of products", "similar"),  # Similar meaning
        
        # Complex queries
        ("List top 5 customers by revenue", "initial"),
        ("Show best 5 customers by sales", "similar"),  # Similar intent
    ]
    
    results = []
    
    for i, (question, query_type) in enumerate(test_queries, 1):
        print(f"\n🔍 Query {i} ({query_type}): {question}")
        
        # Submit query
        response = submit_query(question)
        query_id = response.get("id")
        
        if not query_id:
            print(f"  ❌ Failed to submit: {response}")
            continue
            
        print(f"  📝 Query ID: {query_id}")
        
        # Wait for processing
        time.sleep(3)
        
        # Get result
        result = get_result(query_id)
        
        # Check for vector similarity indicators
        ai_metadata = result.get("ai_metadata", {})
        similarity = ai_metadata.get("similarity", 0)
        used_cache = ai_metadata.get("used_cache", False)
        vector_match = ai_metadata.get("vector_match", False)
        
        print(f"  ✅ Status: {result.get('status')}")
        print(f"  📊 Similarity Score: {similarity:.3f}")
        print(f"  💾 Used Cache: {used_cache}")
        print(f"  🔮 Vector Match: {vector_match}")
        
        if result.get("row_count"):
            print(f"  📈 Rows: {result.get('row_count')}")
            
        results.append({
            "question": question,
            "type": query_type,
            "similarity": similarity,
            "used_cache": used_cache,
            "vector_match": vector_match,
            "status": result.get("status")
        })
    
    # Summary
    print("\n" + "=" * 80)
    print("VECTOR DATABASE PERFORMANCE SUMMARY")
    print("=" * 80)
    
    initial_queries = [r for r in results if r["type"] == "initial"]
    similar_queries = [r for r in results if r["type"] == "similar"]
    
    print(f"\n📊 Initial Queries: {len(initial_queries)}")
    print(f"  ✅ Successful: {sum(1 for r in initial_queries if r['status'] == 'completed')}")
    
    print(f"\n🔮 Similar Queries: {len(similar_queries)}")
    print(f"  ✅ Vector Matches: {sum(1 for r in similar_queries if r['vector_match'])}")
    print(f"  📈 Avg Similarity: {sum(r['similarity'] for r in similar_queries) / len(similar_queries):.3f}")
    
    # Test embedding storage
    print("\n" + "=" * 80)
    print("TESTING EMBEDDING STORAGE")
    print("=" * 80)
    
    # Submit same query multiple times
    test_question = "What is the total revenue from sales?"
    
    for i in range(3):
        print(f"\n🔄 Iteration {i+1}: {test_question}")
        response = submit_query(test_question)
        query_id = response.get("id")
        
        time.sleep(2)
        result = get_result(query_id)
        
        ai_metadata = result.get("ai_metadata", {})
        print(f"  Similarity: {ai_metadata.get('similarity', 0):.3f}")
        print(f"  Vector Match: {ai_metadata.get('vector_match', False)}")
        
        if i > 0 and ai_metadata.get('similarity', 0) > 0.95:
            print("  ✅ Vector embedding reuse working!")

if __name__ == "__main__":
    test_vector_similarity()