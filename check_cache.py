#!/usr/bin/env python3
import json

# Load cache file
with open('adventureworks2019_530ec46b-56e7-4a3d-a643-7de4e7fa0a38_schema.json', 'r') as f:
    cache = json.load(f)

# Check statistics
stats = cache.get('statistics', {})
print(f"Statistics total_tables: {stats.get('total_tables')}")

# Count actual tables in schemas
total_tables = 0
for schema_name, tables in cache.get('schemas', {}).items():
    num_tables = len(tables)
    total_tables += num_tables
    print(f"  Schema {schema_name}: {num_tables} tables")

print(f"\nActual tables in schemas: {total_tables}")

# Check if there are views
views = cache.get('views', [])
print(f"Views: {len(views)}")