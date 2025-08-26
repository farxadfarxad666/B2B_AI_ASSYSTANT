#!/usr/bin/env python3
"""
Test MCP Bridge Service with AdventureWorks database
"""
import asyncio
import sys
import os

# Add the backend path to sys.path
sys.path.append('/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend')

from services.mcp_bridge_service import mcp_bridge

async def test_mcp_connection():
    """Test MCP connection to AdventureWorks database"""
    
    print("🚀 Testing MCP Bridge Service with AdventureWorks...")
    
    try:
        # Database configuration for AdventureWorks
        connection_id = "test-adventureworks"
        db_config = {
            'database_type': 'postgresql',
            'host': 'localhost',
            'port': 5433,  # AdventureWorks container port
            'database': 'adventureworks',
            'username': 'postgres',
            'password': 'postgres123'
        }
        
        print(f"📡 Starting MCP server...")
        
        # Test connection
        print(f"🔗 Connecting to AdventureWorks database...")
        connected = await mcp_bridge.connect_to_database(connection_id, db_config)
        
        if connected:
            print("✅ Successfully connected to AdventureWorks!")
            
            # Test schema inspection
            print("🔍 Getting database schema...")
            schema = await mcp_bridge.get_schema_context(connection_id)
            
            print(f"📊 Found {len(schema)} tables:")
            for table in schema[:5]:  # Show first 5 tables
                table_name = table.get('table_name', 'unknown')
                row_count = table.get('row_count', 0)
                col_count = len(table.get('columns', []))
                print(f"  - {table_name}: {col_count} columns, {row_count} rows")
            
            if len(schema) > 5:
                print(f"  ... and {len(schema) - 5} more tables")
            
            # Test simple query
            print("🔍 Testing simple query...")
            result = await mcp_bridge.execute_query(
                connection_id=connection_id,
                sql="SELECT COUNT(*) as department_count FROM humanresources.department",
                limit=10
            )
            
            if result.success:
                print(f"✅ Query executed successfully!")
                print(f"📊 Result: {result.data}")
                print(f"⏱️  Execution time: {result.execution_time_ms}ms")
            else:
                print(f"❌ Query failed: {result.error_message}")
        else:
            print("❌ Failed to connect to AdventureWorks database")
            
    except Exception as e:
        print(f"💥 Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print("🛑 Stopping MCP server...")
        await mcp_bridge.stop_mcp_server()
        print("✅ Test completed!")

if __name__ == "__main__":
    asyncio.run(test_mcp_connection())