#!/usr/bin/env python3
"""
Simple MCP server test - direct communication
"""
import asyncio
import json
import subprocess
import os

async def test_mcp_direct():
    """Test MCP server directly via stdio"""
    
    print("🚀 Testing MCP Server directly...")
    
    try:
        # Change to MCP server directory
        mcp_path = "/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/mcp-database-server"
        
        print("📡 Starting MCP server process...")
        
        # Start MCP server
        process = await asyncio.create_subprocess_exec(
            'node', 'dist/index.js',
            cwd=mcp_path,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        print(f"✅ MCP server started with PID: {process.pid}")
        
        # Test 1: List available tools
        print("🔧 Testing tool list...")
        
        list_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {}
        }
        
        request_json = json.dumps(list_request) + "\n"
        process.stdin.write(request_json.encode())
        await process.stdin.drain()
        
        # Read response
        response_line = await asyncio.wait_for(process.stdout.readline(), timeout=10.0)
        if response_line:
            response = json.loads(response_line.decode().strip())
            if "result" in response and "tools" in response["result"]:
                tools = response["result"]["tools"]
                print(f"📋 Found {len(tools)} available tools:")
                for tool in tools:
                    print(f"  - {tool['name']}: {tool['description']}")
            else:
                print(f"❌ Unexpected response: {response}")
        
        # Test 2: Connect to database
        print("🔗 Testing database connection...")
        
        connect_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "connect_database",
                "arguments": {
                    "connectionId": "test-adventureworks",
                    "config": {
                        "type": "postgresql",
                        "host": "localhost",
                        "port": 5433,
                        "database": "adventureworks2019",
                        "username": "postgres",
                        "password": "AdventureWorks123!"
                    }
                }
            }
        }
        
        request_json = json.dumps(connect_request) + "\n"
        process.stdin.write(request_json.encode())
        await process.stdin.drain()
        
        # Read response
        response_line = await asyncio.wait_for(process.stdout.readline(), timeout=15.0)
        if response_line:
            response = json.loads(response_line.decode().strip())
            if "result" in response:
                result = response["result"]
                print(f"🔗 Connection result: {result}")
                
                # Parse the content
                if result.get("content") and len(result["content"]) > 0:
                    content = json.loads(result["content"][0]["text"])
                    if content.get("success"):
                        print("✅ Successfully connected to AdventureWorks!")
                        
                        # Test 3: Inspect schema
                        print("🔍 Testing schema inspection...")
                        
                        schema_request = {
                            "jsonrpc": "2.0",
                            "id": 3,
                            "method": "tools/call",
                            "params": {
                                "name": "inspect_schema",
                                "arguments": {
                                    "connectionId": "test-adventureworks"
                                }
                            }
                        }
                        
                        request_json = json.dumps(schema_request) + "\n"
                        process.stdin.write(request_json.encode())
                        await process.stdin.drain()
                        
                        # Read schema response
                        schema_response_line = await asyncio.wait_for(process.stdout.readline(), timeout=20.0)
                        if schema_response_line:
                            schema_response = json.loads(schema_response_line.decode().strip())
                            if "result" in schema_response and schema_response["result"].get("content"):
                                schema_content = json.loads(schema_response["result"]["content"][0]["text"])
                                schema = schema_content.get("schema", {})
                                tables = schema.get("tables", [])
                                print(f"📊 Found {len(tables)} tables in AdventureWorks:")
                                for table in tables[:5]:
                                    name = table.get("name", "unknown")
                                    cols = len(table.get("columns", []))
                                    rows = table.get("rowCount", 0)
                                    print(f"  - {name}: {cols} columns, {rows} rows")
                                if len(tables) > 5:
                                    print(f"  ... and {len(tables) - 5} more tables")
                            else:
                                print(f"❌ Schema response error: {schema_response}")
                    else:
                        print(f"❌ Connection failed: {content}")
                else:
                    print(f"❌ Invalid connection response: {result}")
            else:
                print(f"❌ Connection error: {response}")
        else:
            print("❌ No response from MCP server")
        
    except asyncio.TimeoutError:
        print("⏰ Timeout waiting for MCP server response")
    except Exception as e:
        print(f"💥 Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        if 'process' in locals():
            print("🛑 Stopping MCP server...")
            process.terminate()
            await process.wait()
        print("✅ Test completed!")

if __name__ == "__main__":
    asyncio.run(test_mcp_direct())