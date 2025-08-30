#!/usr/bin/env python3
"""
Test script to verify schema caching functionality
"""
import asyncio
import sys
import os
from pathlib import Path
from uuid import UUID

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

from infrastructure.database.internal_db import get_internal_db
from infrastructure.repositories.connection_repository import ConnectionRepository
from services.schema_cache_service import SchemaCacheService
from services.query_service import QueryService
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.external_services.llm_service import LLMService
import structlog

logger = structlog.get_logger()


async def test_schema_discovery():
    """Test schema discovery and caching"""
    
    print("\n" + "="*60)
    print("Testing Schema Cache Service")
    print("="*60)
    
    async for session in get_internal_db():
        try:
            # Initialize repositories and services
            connection_repo = ConnectionRepository(session)
            schema_service = SchemaCacheService(connection_repo)
            
            # Get active connection
            connections = await connection_repo.get_all()
            active_connection = next((c for c in connections if c.is_active), None)
            
            if not active_connection:
                print("❌ No active database connection found")
                return
            
            print(f"\n✅ Found active connection: {active_connection.database_name}")
            print(f"   Type: {active_connection.database_type}")
            print(f"   Host: {active_connection.host}:{active_connection.port}")
            
            # Test schema discovery
            print("\n📊 Discovering database schema...")
            schema = await schema_service.get_or_discover_schema(
                connection_id=active_connection.id,
                force_refresh=True  # Force refresh for testing
            )
            
            if schema:
                print(f"\n✅ Schema discovered successfully!")
                print(f"   Database: {schema.database_name}")
                print(f"   Type: {schema.database_type}")
                print(f"   Total Schemas: {schema.statistics.get('total_schemas', 0)}")
                print(f"   Total Tables: {schema.statistics.get('total_tables', 0)}")
                print(f"   Total Columns: {schema.statistics.get('total_columns', 0)}")
                print(f"   Total Relationships: {schema.statistics.get('total_relationships', 0)}")
                
                # Show sample tables
                print("\n📋 Sample Tables:")
                table_count = 0
                for schema_name, tables in schema.schemas.items():
                    for table in tables[:3]:  # Show first 3 tables per schema
                        table_count += 1
                        print(f"   {table_count}. {table.full_name}")
                        print(f"      - Columns: {len(table.columns)}")
                        print(f"      - Rows: {table.row_count or 'unknown'}")
                        if table.primary_keys:
                            print(f"      - Primary Keys: {', '.join(table.primary_keys)}")
                        if table_count >= 5:
                            break
                    if table_count >= 5:
                        break
                
                # Check cache file
                cache_file = schema_service.get_cache_file_path(
                    active_connection.database_name,
                    active_connection.id
                )
                if cache_file.exists():
                    print(f"\n✅ Schema cached at: {cache_file}")
                    print(f"   File size: {cache_file.stat().st_size / 1024:.2f} KB")
                
                # Test loading from cache
                print("\n🔄 Testing cache loading...")
                cached_schema = await schema_service.get_or_discover_schema(
                    connection_id=active_connection.id,
                    force_refresh=False  # Use cache
                )
                
                if cached_schema:
                    print("✅ Schema loaded from cache successfully!")
                
                # Generate summary for LLM
                print("\n📝 Schema Summary for LLM:")
                summary = schema_service.get_schema_summary(schema)
                print(summary[:500] + "..." if len(summary) > 500 else summary)
                
            else:
                print("❌ Failed to discover schema")
            
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            await session.close()


async def test_enhanced_query_generation():
    """Test query generation with cached schema"""
    
    print("\n" + "="*60)
    print("Testing Enhanced Query Generation")
    print("="*60)
    
    async for session in get_internal_db():
        try:
            # Initialize services
            connection_repo = ConnectionRepository(session)
            query_repo = QueryRepository(session)
            llm_service = LLMService()
            query_service = QueryService(query_repo, llm_service, connection_repo)
            
            # Get active connection
            connections = await connection_repo.get_all()
            active_connection = next((c for c in connections if c.is_active), None)
            
            if not active_connection:
                print("❌ No active database connection found")
                return
            
            print(f"\n✅ Using connection: {active_connection.database_name}")
            
            # Test queries
            test_queries = [
                "Show me department employee distribution",
                "What are the top products by price?",
                "Give me customer demographics breakdown"
            ]
            
            for question in test_queries:
                print(f"\n🔍 Testing query: '{question}'")
                
                # Get cached schema
                schema = await query_service.schema_cache_service.get_or_discover_schema(
                    active_connection.id
                )
                
                if schema:
                    print(f"   Using schema with {schema.statistics.get('total_tables', 0)} tables")
                    
                    # Test multi-query generation
                    if llm_service.openai_client:
                        print("   Generating multiple queries...")
                        multi_result = await llm_service.generate_multi_sql(
                            question=question,
                            cached_schema=schema,
                            connection_id=active_connection.id,
                            max_queries=2
                        )
                        
                        if multi_result and 'queries' in multi_result:
                            print(f"   ✅ Generated {len(multi_result['queries'])} queries:")
                            for i, query_obj in enumerate(multi_result['queries'], 1):
                                print(f"      Query {i}: {query_obj.get('purpose', 'Unknown purpose')}")
                                sql = query_obj.get('sql', '')
                                if sql:
                                    print(f"      SQL Preview: {sql[:100]}...")
                        else:
                            print("   ⚠️  Single query generated (fallback)")
                    else:
                        print("   ⚠️  OpenAI API not configured, skipping multi-query test")
                else:
                    print("   ❌ No schema available")
                
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            await session.close()


async def main():
    """Run all tests"""
    
    print("\n🚀 Starting Schema Cache System Tests")
    print("="*60)
    
    # Test schema discovery and caching
    await test_schema_discovery()
    
    # Test enhanced query generation
    await test_enhanced_query_generation()
    
    print("\n" + "="*60)
    print("✅ All tests completed!")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())