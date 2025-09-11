#!/usr/bin/env python3
"""
Script to create settings tables in the database
"""

import asyncio
import sys
import os
sys.path.insert(0, '/app')
os.chdir('/app')

from infrastructure.database.base import Base
from infrastructure.database.internal_db import internal_db
from infrastructure.database.models.settings_model import (
    SettingsModel, 
    SettingsHistoryModel, 
    SettingsDefaultsModel
)


async def create_settings_tables():
    """Create settings tables if they don't exist"""
    try:
        # Create tables
        async with internal_db.engine.begin() as conn:
            # Create only the settings tables
            await conn.run_sync(Base.metadata.create_all, tables=[
                SettingsModel.__table__,
                SettingsHistoryModel.__table__,
                SettingsDefaultsModel.__table__
            ])
        
        print("✅ Settings tables created successfully")
        
        # Verify tables exist
        from sqlalchemy import text
        async with internal_db.engine.connect() as conn:
            result = await conn.execute(
                text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('settings', 'settings_history', 'settings_defaults')
                ORDER BY table_name;
                """)
            )
            tables = result.fetchall()
            print("\n📊 Created tables:")
            for table in tables:
                print(f"  - {table[0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating settings tables: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await internal_db.engine.dispose()


if __name__ == "__main__":
    success = asyncio.run(create_settings_tables())
    sys.exit(0 if success else 1)