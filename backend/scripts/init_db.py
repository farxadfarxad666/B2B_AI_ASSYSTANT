#!/usr/bin/env python3
"""Database initialization script for the AI Data Analyst Assistant."""

import asyncio
import sys
import os
from pathlib import Path

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from infrastructure.database.internal_db import internal_db
from infrastructure.database.base import Base
from sqlalchemy import text


async def init_database():
    """Initialize the database with schema and initial data."""
    try:
        async with internal_db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            
            await conn.execute(text("""
                INSERT INTO tenants (id, name, domain, is_active, created_at, updated_at)
                VALUES (
                    '00000000-0000-0000-0000-000000000001',
                    'Default Tenant',
                    'default.local',
                    true,
                    NOW(),
                    NOW()
                )
                ON CONFLICT (id) DO NOTHING;
            """))
            
            print("✅ Database initialized successfully!")
            
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        sys.exit(1)


async def drop_database():
    """Drop all tables (use with caution!)."""
    try:
        async with internal_db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            print("✅ Database tables dropped successfully!")
            
    except Exception as e:
        print(f"❌ Error dropping database: {e}")
        sys.exit(1)


async def reset_database():
    """Reset the database by dropping and recreating all tables."""
    print("🔄 Resetting database...")
    await drop_database()
    await init_database()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Database initialization script")
    parser.add_argument(
        "--action",
        choices=["init", "drop", "reset"],
        default="init",
        help="Action to perform (default: init)"
    )
    
    args = parser.parse_args()
    
    if args.action == "init":
        asyncio.run(init_database())
    elif args.action == "drop":
        asyncio.run(drop_database())
    elif args.action == "reset":
        asyncio.run(reset_database()) 