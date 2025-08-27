#!/usr/bin/env python3
"""
Script to add 3 new departments to the AdventureWorks database
Database: PostgreSQL running on port 5433
"""

import psycopg2
from datetime import datetime
import sys

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'port': 5433,
    'database': 'postgres',  # Start with postgres database first
    'user': 'postgres',
    'password': ''  # Try empty password first
}

# New departments to add
NEW_DEPARTMENTS = [
    {
        'name': 'Data Analytics',
        'groupname': 'Research and Development'
    },
    {
        'name': 'AI Innovation',
        'groupname': 'Research and Development'
    },
    {
        'name': 'Digital Marketing',
        'groupname': 'Sales and Marketing'
    }
]

def get_next_department_id(cursor):
    """Get the next available department ID"""
    cursor.execute("SELECT COALESCE(MAX(departmentid), 0) + 1 FROM humanresources.department")
    return cursor.fetchone()[0]

def department_exists(cursor, name):
    """Check if a department with the given name already exists"""
    cursor.execute("SELECT COUNT(*) FROM humanresources.department WHERE LOWER(name) = LOWER(%s)", (name,))
    return cursor.fetchone()[0] > 0

def add_departments():
    """Add new departments to the database"""
    conn = None
    cursor = None
    
    try:
        # Connect to the database
        print("🔌 Connecting to PostgreSQL database...")
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("✅ Connected successfully!")
        print(f"📊 Current departments in database:")
        
        # Show current departments
        cursor.execute("SELECT departmentid, name, groupname FROM humanresources.department ORDER BY departmentid")
        current_departments = cursor.fetchall()
        
        for dept in current_departments:
            print(f"   ID: {dept[0]} | Name: {dept[1]} | Group: {dept[2]}")
        
        print(f"\n🆕 Adding {len(NEW_DEPARTMENTS)} new departments...")
        
        # Get starting department ID
        next_id = get_next_department_id(cursor)
        
        added_count = 0
        for i, dept in enumerate(NEW_DEPARTMENTS):
            dept_name = dept['name']
            
            # Check if department already exists
            if department_exists(cursor, dept_name):
                print(f"⚠️  Department '{dept_name}' already exists, skipping...")
                continue
            
            current_id = next_id + i
            
            # Insert the new department
            insert_query = """
            INSERT INTO humanresources.department (departmentid, name, groupname, modifieddate)
            VALUES (%s, %s, %s, %s)
            """
            
            values = (
                current_id,
                dept['name'],
                dept['groupname'],
                datetime.now()
            )
            
            cursor.execute(insert_query, values)
            added_count += 1
            
            print(f"✅ Added: ID {current_id} | {dept['name']} | {dept['groupname']}")
        
        # Commit the changes
        if added_count > 0:
            conn.commit()
            print(f"\n🎉 Successfully added {added_count} new departments!")
        else:
            print(f"\n⚡ No new departments were added (all already existed)")
        
        # Show updated department list
        print(f"\n📊 Updated departments list:")
        cursor.execute("SELECT departmentid, name, groupname FROM humanresources.department ORDER BY departmentid")
        updated_departments = cursor.fetchall()
        
        for dept in updated_departments:
            print(f"   ID: {dept[0]} | Name: {dept[1]} | Group: {dept[2]}")
        
        print(f"\n📈 Total departments: {len(updated_departments)}")
        
    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
        if conn:
            conn.rollback()
        return False
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        print("🔌 Database connection closed")
    
    return True

if __name__ == "__main__":
    print("🏢 AdventureWorks Department Manager")
    print("=" * 40)
    
    success = add_departments()
    
    if success:
        print("\n✨ Operation completed successfully!")
        sys.exit(0)
    else:
        print("\n💥 Operation failed!")
        sys.exit(1)