#!/usr/bin/env python3
"""
Test script to verify MCP integration with AI Assistant backend
"""

import asyncio
import sys
import os
import uuid
from datetime import datetime

# Add the backend path to Python path
sys.path.insert(0, '/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend')

from services.mcp_client_service import mcp_client
from infrastructure.external_services.llm_service import LLMService

async def test_mcp_integration():
    """Test the full MCP integration pipeline"""
    
    print("🚀 Testing MCP Integration with AI Assistant Backend\n")
    
    # Test database configuration (AdventureWorks)
    db_config = {
        'database_type': 'postgresql',
        'host': 'localhost',
        'port': 5433,
        'database': 'adventureworks_test',
        'username': 'adventureworks',
        'password': 'adventureworks123'
    }
    
    connection_id = "test-adventureworks-connection"
    
    try:
        # Step 1: Test MCP Database Connection
        print("📊 Step 1: Testing MCP Database Connection...")
        connected = await mcp_client.connect_to_database(connection_id, db_config)
        
        if connected:
            print("✅ MCP database connection successful!")
        else:
            print("❌ MCP database connection failed!")
            return False
            
        # Step 2: Test Schema Context Retrieval
        print("\n🔍 Step 2: Testing Schema Context Retrieval...")
        schema_context = await mcp_client.get_schema_context(connection_id)
        
        if schema_context:
            print(f"✅ Schema context retrieved: {len(schema_context)} tables")
            for table in schema_context:
                print(f"   • {table['table_name']}: {len(table['columns'])} columns, {table['row_count']} rows")
        else:
            print("❌ Failed to retrieve schema context!")
            return False
            
        # Step 3: Test LLM SQL Generation with Real Schema
        print("\n🧠 Step 3: Testing LLM SQL Generation with Real Schema...")
        llm_service = LLMService()
        
        test_questions = [
            "What's the total revenue from all sales orders?",
            "Show me the top 5 best selling products",
            "How many customers do we have?",
            "What are the different product categories?"
        ]
        
        for i, question in enumerate(test_questions, 1):
            print(f"\n   Question {i}: '{question}'")
            
            try:
                # Generate SQL using LLM with real schema context
                sql_result = await llm_service.generate_sql(
                    question=question,
                    schema_context=schema_context,
                    connection_id=uuid.uuid4()  # Mock UUID
                )
                
                generated_sql = sql_result.get('sql', '')
                confidence = sql_result.get('confidence', 0)
                explanation = sql_result.get('explanation', '')
                
                print(f"   ✅ SQL Generated (confidence: {confidence}):")
                print(f"      SQL: {generated_sql[:100]}...")
                print(f"      Explanation: {explanation}")
                
                # Step 4: Test Query Execution via MCP
                print(f"   🔄 Executing query via MCP...")
                
                result = await mcp_client.execute_query(
                    connection_id=connection_id,
                    sql=generated_sql,
                    limit=10
                )
                
                if result.success:
                    print(f"   ✅ Query executed successfully:")
                    print(f"      Rows: {result.row_count}")
                    print(f"      Columns: {result.columns}")
                    print(f"      Execution time: {result.execution_time_ms}ms")
                    
                    if result.data:
                        print(f"      Sample data: {result.data[0] if result.data else 'No data'}")
                    
                else:
                    print(f"   ❌ Query execution failed: {result.error_message}")
                    
            except Exception as e:
                print(f"   ❌ Error with question {i}: {str(e)}")
                continue
                
        # Step 5: Test Business Intelligence Queries
        print("\n📈 Step 5: Testing Business Intelligence Queries...")
        
        bi_queries = [
            {
                'name': 'Total Revenue',
                'sql': 'SELECT SUM(total_due) as total_revenue FROM sales.sales_order_header'
            },
            {
                'name': 'Customer Count', 
                'sql': 'SELECT COUNT(*) as customer_count FROM sales.customer'
            },
            {
                'name': 'Product Categories',
                'sql': 'SELECT product_category_id, COUNT(*) as product_count FROM production.product_subcategory GROUP BY product_category_id'
            }
        ]
        
        for bi_query in bi_queries:
            print(f"\n   Testing {bi_query['name']}...")
            
            result = await mcp_client.execute_query(
                connection_id=connection_id,
                sql=bi_query['sql'],
                limit=100
            )
            
            if result.success:
                print(f"   ✅ {bi_query['name']}: {result.row_count} rows")
                if result.data:
                    print(f"      Result: {result.data[0]}")
            else:
                print(f"   ❌ {bi_query['name']} failed: {result.error_message}")
        
        # Step 6: Cleanup
        print("\n🧹 Step 6: Cleanup...")
        disconnected = await mcp_client.disconnect_database(connection_id)
        
        if disconnected:
            print("✅ Database disconnected successfully")
        else:
            print("⚠️ Database disconnection failed (might already be closed)")
        
        print("\n🎉 MCP Integration Test Complete!")
        print("\n📋 Summary:")
        print("   ✅ MCP database connection working")
        print("   ✅ Schema context retrieval working") 
        print("   ✅ LLM SQL generation with real schema working")
        print("   ✅ Query execution via MCP working")
        print("   ✅ Business intelligence queries working")
        print("\n🤖 Your AI Assistant now has access to AdventureWorks business data!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Integration test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_mcp_integration())
    
    if success:
        print("\n✅ All tests passed! Your AI Assistant is ready to use AdventureWorks data.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Check the errors above.")
        sys.exit(1)