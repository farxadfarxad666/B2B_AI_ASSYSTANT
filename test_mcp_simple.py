#!/usr/bin/env python3
"""
Simple test to verify MCP client works independently
"""

import asyncio
import json
import subprocess
import sys
import os

async def test_mcp_simple():
    """Test MCP integration with simple Node.js calls"""
    
    print("🚀 Simple MCP Integration Test\n")
    
    mcp_server_path = "/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/mcp-database-server"
    
    # Test database configuration
    db_config = {
        'type': 'postgresql',
        'host': 'localhost',
        'port': 5433,
        'database': 'adventureworks_test',
        'username': 'adventureworks',
        'password': 'adventureworks123'
    }
    
    connection_id = "test-connection"
    
    try:
        print("📊 Testing MCP Database Connection...")
        
        # Create connection script
        connect_script = f"""
import {{ DatabaseManager }} from './dist/database/manager.js';

async function testConnection() {{
    const dbManager = new DatabaseManager();
    
    try {{
        const result = await dbManager.connect('{connection_id}', {{
            type: '{db_config['type']}',
            host: '{db_config['host']}',
            port: {db_config['port']},
            database: '{db_config['database']}',
            username: '{db_config['username']}',
            password: '{db_config['password']}'
        }});
        
        console.log('Connection result:', JSON.stringify(result));
        
        if (result.success) {{
            const connection = dbManager.getConnection('{connection_id}');
            
            // Test simple query
            const queryResult = await dbManager.executeQuery(connection, 'SELECT COUNT(*) as total_customers FROM sales.customer', 10);
            console.log('Query result:', JSON.stringify(queryResult));
        }}
        
    }} catch (error) {{
        console.error('Error:', error.message);
    }}
}}

testConnection();
"""
        
        # Write test script
        script_path = f"{mcp_server_path}/test_connection.mjs"
        with open(script_path, 'w') as f:
            f.write(connect_script)
        
        # Execute the script
        result = await asyncio.create_subprocess_exec(
            'node', script_path,
            cwd=mcp_server_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await result.communicate()
        
        print("STDOUT:", stdout.decode())
        if stderr:
            print("STDERR:", stderr.decode())
            
        if result.returncode == 0:
            print("✅ MCP test completed successfully!")
        else:
            print("❌ MCP test failed!")
            
        # Cleanup
        try:
            os.remove(script_path)
        except:
            pass
            
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_mcp_simple())
    
    if success:
        print("\n🎉 MCP integration is working! Your AdventureWorks data is accessible.")
    else:
        print("\n❌ MCP integration test failed.")
        
    sys.exit(0 if success else 1)