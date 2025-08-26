#!/usr/bin/env python3

import psycopg2
from psycopg2.extras import RealDictCursor
import sys

def test_connection():
    """Test connection to AdventureWorks PostgreSQL database"""
    
    # Connection parameters
    conn_params = {
        'host': 'localhost',
        'port': 5433,
        'database': 'adventureworks2019',
        'user': 'postgres',
        'password': 'AdventureWorks123!'
    }
    
    try:
        # Connect to the database
        print("Connecting to AdventureWorks database...")
        conn = psycopg2.connect(**conn_params)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Test basic connectivity
        cur.execute("SELECT version();")
        version = cur.fetchone()
        print(f"✅ Connected successfully!")
        print(f"PostgreSQL version: {version['version'][:50]}...")
        
        # Test schemas
        print("\n📊 Available schemas:")
        cur.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name NOT IN ('information_schema', 'pg_catalog', 'pg_toast', 'pg_temp_1', 'pg_toast_temp_1');")
        schemas = cur.fetchall()
        for schema in schemas:
            print(f"  - {schema['schema_name']}")
        
        # Test tables in each schema
        for schema in schemas:
            schema_name = schema['schema_name']
            cur.execute(f"SELECT table_name FROM information_schema.tables WHERE table_schema = '{schema_name}';")
            tables = cur.fetchall()
            print(f"\n📋 Tables in {schema_name} schema:")
            for table in tables:
                # Get row count
                cur.execute(f"SELECT COUNT(*) as count FROM {schema_name}.{table['table_name']};")
                count = cur.fetchone()
                print(f"  - {table['table_name']} ({count['count']} rows)")
        
        # Test sample queries
        print("\n🔍 Sample queries:")
        
        # Top 5 customers
        print("\nTop 5 customers by total purchases:")
        cur.execute("""
        SELECT 
            p.firstname || ' ' || p.lastname as customer_name,
            c.accountnumber,
            SUM(soh.totaldue) as total_spent
        FROM sales.salesorderheader soh
        JOIN sales.customer c ON soh.customerid = c.customerid
        JOIN person.person p ON c.personid = p.businessentityid
        GROUP BY p.firstname, p.lastname, c.accountnumber
        ORDER BY total_spent DESC
        LIMIT 5;
        """)
        
        customers = cur.fetchall()
        for customer in customers:
            print(f"  {customer['customer_name']} ({customer['accountnumber']}): ${customer['total_spent']:.2f}")
        
        # Top 5 products by sales
        print("\nTop 5 products by revenue:")
        cur.execute("""
        SELECT 
            pr.name as product_name,
            pr.productnumber,
            SUM(sod.linetotal) as total_revenue,
            SUM(sod.orderqty) as total_quantity
        FROM sales.salesorderdetail sod
        JOIN production.product pr ON sod.productid = pr.productid
        GROUP BY pr.name, pr.productnumber
        ORDER BY total_revenue DESC
        LIMIT 5;
        """)
        
        products = cur.fetchall()
        for product in products:
            print(f"  {product['product_name']}: ${product['total_revenue']:.2f} ({product['total_quantity']} units)")
        
        cur.close()
        conn.close()
        
        print("\n✅ All tests passed! AdventureWorks database is ready to use.")
        
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)