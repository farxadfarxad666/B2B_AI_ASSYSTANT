#!/usr/bin/env python3
"""
Test database connection and list available databases
"""

import psycopg2
import sys

def test_connection(password=''):
    """Test database connection with different passwords"""
    configs = [
        {'host': 'localhost', 'port': 5433, 'database': 'postgres', 'user': 'postgres', 'password': password},
        {'host': 'localhost', 'port': 5433, 'database': 'adventureworks', 'user': 'postgres', 'password': password},
        {'host': 'localhost', 'port': 5433, 'database': 'AdventureWorks', 'user': 'postgres', 'password': password},
    ]
    
    passwords_to_try = ['', 'postgres', 'admin', 'password', 'adventureworks']
    
    print("🔌 Testing database connections...")
    
    for pwd in passwords_to_try:
        print(f"\n🔐 Trying password: '{pwd}' (empty if blank)")
        
        for config in configs:
            config['password'] = pwd
            try:
                conn = psycopg2.connect(**config)
                cursor = conn.cursor()
                
                print(f"✅ Connected to database: {config['database']}")
                
                # List all databases
                cursor.execute("SELECT datname FROM pg_database WHERE datistemplate = false;")
                databases = cursor.fetchall()
                
                print(f"📊 Available databases:")
                for db in databases:
                    print(f"   - {db[0]}")
                
                # Check if humanresources schema exists
                cursor.execute("""
                    SELECT schema_name 
                    FROM information_schema.schemata 
                    WHERE schema_name = 'humanresources';
                """)
                
                hr_schema = cursor.fetchone()
                if hr_schema:
                    print(f"✅ humanresources schema found!")
                    
                    # Check if department table exists
                    cursor.execute("""
                        SELECT table_name 
                        FROM information_schema.tables 
                        WHERE table_schema = 'humanresources' 
                        AND table_name = 'department';
                    """)
                    
                    dept_table = cursor.fetchone()
                    if dept_table:
                        print(f"✅ department table found!")
                        
                        # Show current departments
                        cursor.execute("SELECT departmentid, name, groupname FROM humanresources.department LIMIT 5")
                        departments = cursor.fetchall()
                        
                        print(f"📋 Sample departments:")
                        for dept in departments:
                            print(f"   ID: {dept[0]} | Name: {dept[1]} | Group: {dept[2]}")
                    else:
                        print(f"❌ department table not found")
                else:
                    print(f"❌ humanresources schema not found")
                
                cursor.close()
                conn.close()
                
                print(f"🎉 Success! Use password: '{pwd}' and database: '{config['database']}'")
                return config
                
            except psycopg2.Error as e:
                print(f"❌ Failed to connect to {config['database']}: {e}")
                continue
    
    print(f"💥 Could not connect to any database configuration")
    return None

if __name__ == "__main__":
    print("🏢 AdventureWorks Database Connection Test")
    print("=" * 50)
    
    success_config = test_connection()
    
    if success_config:
        print(f"\n✨ Use this configuration:")
        print(f"   Database: {success_config['database']}")
        print(f"   Password: '{success_config['password']}'")
    else:
        print(f"\n💥 No working configuration found")