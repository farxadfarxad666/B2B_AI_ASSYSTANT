#!/usr/bin/env python3
"""
Script to update the SettingsCategory enum in the database
"""

import asyncio
import sys
import os
sys.path.insert(0, '/app')
os.chdir('/app')

from infrastructure.database.internal_db import internal_db
from sqlalchemy import text


async def update_settings_category_enum():
    """Update the SettingsCategory enum to include new values"""
    try:
        async with internal_db.engine.begin() as conn:
            # First, check if the enum values already exist
            result = await conn.execute(text("""
                SELECT enumlabel 
                FROM pg_enum 
                WHERE enumtypid = (
                    SELECT oid FROM pg_type WHERE typname = 'settingscategory'
                )
                ORDER BY enumsortorder;
            """))
            existing_values = [row[0] for row in result.fetchall()]
            print(f"Existing enum values: {existing_values}")
            
            # Define all required values
            required_values = [
                'general', 'security', 'performance', 'ai_models',
                'query_execution', 'data_governance', 'caching',
                'integrations', 'notifications', 'webhooks',
                'appearance', 'dashboards', 'visualizations',
                'monitoring', 'audit', 'compliance',
                'machine_learning', 'natural_language', 'federation'
            ]
            
            # Add missing values
            for value in required_values:
                if value not in existing_values:
                    try:
                        await conn.execute(text(f"""
                            ALTER TYPE settingscategory ADD VALUE IF NOT EXISTS '{value}';
                        """))
                        print(f"✅ Added enum value: {value}")
                    except Exception as e:
                        # Some PostgreSQL versions don't support IF NOT EXISTS
                        try:
                            await conn.execute(text(f"""
                                ALTER TYPE settingscategory ADD VALUE '{value}';
                            """))
                            print(f"✅ Added enum value: {value}")
                        except Exception as e2:
                            print(f"⚠️ Could not add {value}: {e2}")
            
            # Verify the update
            result = await conn.execute(text("""
                SELECT enumlabel 
                FROM pg_enum 
                WHERE enumtypid = (
                    SELECT oid FROM pg_type WHERE typname = 'settingscategory'
                )
                ORDER BY enumsortorder;
            """))
            updated_values = [row[0] for row in result.fetchall()]
            print(f"\n📊 Updated enum values: {updated_values}")
            
        return True
        
    except Exception as e:
        print(f"❌ Error updating enum: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await internal_db.engine.dispose()


if __name__ == "__main__":
    success = asyncio.run(update_settings_category_enum())
    sys.exit(0 if success else 1)