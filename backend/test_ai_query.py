#!/usr/bin/env python3
import asyncio
import aiohttp
import json
import time

TOKEN = "REDACTED_TOKEN"

async def test_query():
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with aiohttp.ClientSession() as session:
        # Submit a query
        query_data = {
            "question": "Show me total sales by year"
        }
        
        print("Submitting query:", query_data["question"])
        async with session.post(
            "http://localhost:8000/api/queries/ask",
            headers=headers,
            json=query_data
        ) as response:
            if response.status != 200:
                text = await response.text()
                print(f"Error submitting query: {response.status} - {text}")
                return
            
            result = await response.json()
            query_id = result["id"]
            print(f"Query submitted with ID: {query_id}")
        
        # Poll for results
        max_attempts = 30
        for attempt in range(max_attempts):
            await asyncio.sleep(2)
            
            async with session.get(
                f"http://localhost:8000/api/queries/{query_id}",
                headers=headers
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    print(f"Error getting result: {response.status} - {text}")
                    return
                
                result = await response.json()
                status = result.get("status")
                print(f"Attempt {attempt + 1}: Status = {status}")
                
                if status == "completed":
                    print("\n=== Query Completed ===")
                    print(f"Generated SQL:\n{result.get('generated_sql', 'N/A')}")
                    print(f"\nRows returned: {result.get('row_count', 0)}")
                    
                    # Show first few results
                    data = result.get("data", [])
                    if data:
                        print("\nFirst 5 results:")
                        for i, row in enumerate(data[:5]):
                            print(f"  {i+1}. {row}")
                    
                    # Check for AI Intelligence metadata
                    ai_intel = result.get("ai_intelligence")
                    if ai_intel:
                        print("\n=== AI Intelligence Metadata ===")
                        print(json.dumps(ai_intel, indent=2))
                    
                    return
                
                elif status == "failed":
                    print(f"\nQuery failed: {result.get('error_message', 'Unknown error')}")
                    return
                
                elif status == "discovering_schema":
                    details = result.get("processing_details", {})
                    print(f"  Schema discovery: {details.get('message', 'Processing...')}")
        
        print("Query timed out after 60 seconds")

if __name__ == "__main__":
    asyncio.run(test_query())