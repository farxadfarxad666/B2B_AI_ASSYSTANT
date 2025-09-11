#!/usr/bin/env python3
"""
Check database schemas and suggest test queries
"""

import json
import sys

def check_supabase():
    """Check Supabase database schema"""
    with open('/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend/cache/schemas/postgres_281d7b68-3f23-4698-9299-25f39680c3c3_schema.json', 'r') as f:
        data = json.load(f)
    
    print("=" * 70)
    print("📦 SUPABASE DATABASE (E-Commerce Data)")
    print("=" * 70)
    
    # Get public schema tables
    public_tables = data.get('schemas', {}).get('public', [])
    
    print("\nAvailable Tables with Data:")
    tables_with_data = []
    for table in public_tables:
        name = table.get('table_name', table.get('name', 'unknown'))
        rows = table.get('row_count', 0)
        if rows > 0:
            tables_with_data.append((name, rows))
            print(f"  ✓ {name}: {rows} rows")
    
    # Show sample columns for key tables
    print("\nKey Tables Structure:")
    key_tables = ['customers', 'products', 'orders', 'order_items']
    for table_name in key_tables:
        for table in public_tables:
            if table.get('table_name', table.get('name', '')) == table_name:
                print(f"\n{table_name.upper()}:")
                columns = table.get('columns', [])[:8]
                for col in columns:
                    col_name = col.get('column_name', col.get('name', 'unknown'))
                    col_type = col.get('data_type', col.get('type', 'unknown'))
                    print(f"  - {col_name} ({col_type})")
                break
    
    return tables_with_data

def check_adventureworks():
    """Check AdventureWorks database schema"""
    with open('/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/backend/cache/schemas/adventureworks2019_530ec46b-56e7-4a3d-a643-7de4e7fa0a38_schema.json', 'r') as f:
        data = json.load(f)
    
    print("\n" + "=" * 70)
    print("🏢 ADVENTUREWORKS DATABASE (Business Data)")
    print("=" * 70)
    
    schemas = data.get('schemas', {})
    
    # Show each schema
    schema_summary = {}
    for schema_name, tables in schemas.items():
        if schema_name != 'dbo':  # Skip dbo for now
            tables_with_data = []
            for table in tables[:10]:
                name = table.get('table_name', table.get('name', 'unknown'))
                rows = table.get('row_count', 0)
                if rows > 0:
                    tables_with_data.append((name, rows))
            
            if tables_with_data:
                schema_summary[schema_name] = tables_with_data
    
    # Print schemas with data
    print("\nSchemas with Data:")
    for schema_name, tables in schema_summary.items():
        print(f"\n{schema_name.upper()} Schema:")
        for table_name, row_count in tables[:5]:
            print(f"  ✓ {table_name}: {row_count} rows")
    
    # Show humanresources schema details
    if 'humanresources' in schemas:
        print("\nHUMANRESOURCES Schema Details:")
        hr_tables = schemas['humanresources']
        for table in hr_tables[:6]:
            name = table.get('table_name', table.get('name', 'unknown'))
            rows = table.get('row_count', 0)
            if rows > 0:
                print(f"  - {name}: {rows} rows")
                # Show some columns
                columns = table.get('columns', [])[:5]
                for col in columns:
                    col_name = col.get('column_name', col.get('name', 'unknown'))
                    print(f"      • {col_name}")
    
    return schema_summary

def suggest_queries():
    """Suggest test queries for both databases"""
    
    print("\n" + "=" * 70)
    print("🎯 SUGGESTED TEST QUERIES")
    print("=" * 70)
    
    print("\n📦 SUPABASE QUERIES (E-Commerce):")
    print("-" * 40)
    supabase_queries = [
        "Show me all customers with their total orders and total spent amounts",
        "List the top 10 best-selling products with their prices and inventory levels",
        "Show me all orders placed in the last month with customer details and total amounts",
        "Display products that are low in stock (less than 10 items) with their categories"
    ]
    
    for i, query in enumerate(supabase_queries, 1):
        print(f"{i}. {query}")
    
    print("\n🏢 ADVENTUREWORKS QUERIES (Business):")
    print("-" * 40)
    adventureworks_queries = [
        "Show me all employees from the humanresources department with their job titles",
        "List all products from the production schema with their standard costs",
        "Display sales orders from the sales schema with customer information",
        "Show employee department history with start and end dates from humanresources"
    ]
    
    for i, query in enumerate(adventureworks_queries, 1):
        print(f"{i}. {query}")
    
    return supabase_queries, adventureworks_queries

if __name__ == "__main__":
    try:
        supabase_tables = check_supabase()
        adventureworks_schemas = check_adventureworks()
        supabase_q, adventureworks_q = suggest_queries()
        
        print("\n" + "=" * 70)
        print("✅ ANALYSIS COMPLETE")
        print("=" * 70)
        print(f"Supabase: {len(supabase_tables)} tables with data")
        print(f"AdventureWorks: {len(adventureworks_schemas)} schemas with data")
        print("\nQueries are ready for testing in the frontend!")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()