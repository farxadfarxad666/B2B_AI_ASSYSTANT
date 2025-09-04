#!/usr/bin/env python3
"""
Test complex CTE query with the AI Intelligence system
"""
import asyncio
import aiohttp
import json
from datetime import datetime

# Configuration
API_URL = "http://localhost:8000/api/v1"
ACCESS_TOKEN = "REDACTED_TOKEN"
CONNECTION_ID = "530ec46b-56e7-4a3d-a643-7de4e7fa0a38"

# Complex query with CTEs
COMPLEX_QUERY = """Show me the top selling products from the last quarter of 2023, including their total revenue, number of orders, inventory levels, and which customers bought them most. Also analyze the sales trend by month and identify products with low inventory that need restocking."""

async def test_complex_query():
    """Test the complex CTE query"""
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "question": COMPLEX_QUERY,
        "connection_id": CONNECTION_ID
    }
    
    print(f"\n{'='*80}")
    print("🧪 TESTING COMPLEX CTE QUERY")
    print(f"{'='*80}")
    print(f"📝 Query: {COMPLEX_QUERY[:100]}...")
    print(f"🔗 Connection ID: {CONNECTION_ID}")
    print(f"⏰ Time: {datetime.now().isoformat()}")
    print(f"{'='*80}\n")
    
    async with aiohttp.ClientSession() as session:
        try:
            # Send the query
            print("📤 Sending query to backend...")
            async with session.post(
                f"{API_URL}/queries/ask",
                headers=headers,
                json=payload
            ) as response:
                result = await response.json()
                
                if response.status == 200:
                    query_id = result.get('query_id')
                    print(f"✅ Query accepted! ID: {query_id}")
                    
                    # Poll for results
                    print("\n⏳ Waiting for results...")
                    for i in range(30):  # Poll for up to 30 seconds
                        await asyncio.sleep(1)
                        
                        async with session.get(
                            f"{API_URL}/queries/{query_id}",
                            headers=headers
                        ) as status_response:
                            if status_response.status == 200:
                                query_result = await status_response.json()
                                status = query_result.get('status')
                                
                                print(f"   Status: {status}", end="\r")
                                
                                if status == 'completed':
                                    print(f"\n\n{'='*80}")
                                    print("✅ QUERY COMPLETED SUCCESSFULLY!")
                                    print(f"{'='*80}")
                                    
                                    # Display the generated SQL
                                    generated_sql = query_result.get('generated_sql', '')
                                    print("\n📋 Generated SQL:")
                                    print("-" * 40)
                                    print(generated_sql[:500] + "..." if len(generated_sql) > 500 else generated_sql)
                                    
                                    # Display results summary
                                    if query_result.get('result_count'):
                                        print(f"\n📊 Results: {query_result['result_count']} rows")
                                    
                                    # Check for any issues
                                    if query_result.get('error'):
                                        print(f"\n⚠️  Error: {query_result['error']}")
                                    
                                    # Display AI metadata if available
                                    ai_metadata = query_result.get('ai_metadata', {})
                                    if ai_metadata:
                                        print(f"\n🤖 AI Intelligence Metadata:")
                                        print(f"   - Confidence: {ai_metadata.get('confidence', 'N/A')}")
                                        print(f"   - Optimizations: {ai_metadata.get('optimizations', 'None')}")
                                        
                                    return query_result
                                    
                                elif status == 'failed':
                                    print(f"\n\n❌ Query failed!")
                                    print(f"Error: {query_result.get('error', 'Unknown error')}")
                                    return query_result
                    
                    print("\n⏱️  Query timed out after 30 seconds")
                    
                else:
                    print(f"❌ Failed to submit query: {response.status}")
                    print(f"Response: {result}")
                    
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_complex_query())