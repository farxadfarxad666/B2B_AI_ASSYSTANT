#!/usr/bin/env python3
"""
Analyze the API response to understand the loginid field issue
"""

import requests
import json

API_URL = "http://localhost:8000"
QUERY_ID = "dbb71139-0b81-4af9-ac92-34e366d43324"
ACCESS_TOKEN = "REDACTED_TOKEN"

headers = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

response = requests.get(f"{API_URL}/api/v1/queries/{QUERY_ID}", headers=headers)
data = response.json()

print("=" * 70)
print("🔍 API RESPONSE ANALYSIS - loginid Field Issue")
print("=" * 70)

# Check all top-level fields
print("\n📋 RESPONSE STRUCTURE:")
for key in data.keys():
    if key != 'data':
        value = data[key]
        if isinstance(value, (dict, list)) and len(str(value)) > 100:
            print(f"  {key}: {type(value).__name__} with {len(value)} items")
        else:
            print(f"  {key}: {value}")

# Check column types if they exist
if 'column_types' in data:
    print("\n📊 COLUMN TYPES DEFINED:")
    for col, dtype in data['column_types'].items():
        print(f"  {col}: {dtype}")
else:
    print("\n⚠️ No column_types field in response")

# Check visualization config
if 'visualization_config' in data:
    print("\n📈 VISUALIZATION CONFIG:")
    print(json.dumps(data['visualization_config'], indent=2))

# Analyze the actual data
print("\n🔬 DATA ANALYSIS:")
if data.get('data'):
    first_row = data['data'][0]
    print(f"First row keys: {list(first_row.keys())}")
    print(f"First row values: {first_row}")
    
    # Check loginid field specifically
    print("\n🔍 loginid FIELD ANALYSIS:")
    for i, row in enumerate(data['data'][:5], 1):
        loginid = row.get('loginid')
        print(f"  Row {i}:")
        print(f"    Value: {repr(loginid)}")
        print(f"    Type: {type(loginid).__name__}")
        print(f"    Is None: {loginid is None}")
        print(f"    Is empty string: {loginid == ''}")
        print(f"    Contains backslash: {chr(92) in str(loginid) if loginid else False}")
    
    # Check for None values
    none_count = sum(1 for row in data['data'] if row.get('loginid') is None)
    empty_count = sum(1 for row in data['data'] if row.get('loginid') == '')
    
    print(f"\n📊 STATISTICS:")
    print(f"  Total rows: {len(data['data'])}")
    print(f"  Rows with None loginid: {none_count}")
    print(f"  Rows with empty loginid: {empty_count}")
    print(f"  Rows with valid loginid: {len(data['data']) - none_count - empty_count}")

print("\n" + "=" * 70)
print("💡 DIAGNOSIS:")
print("=" * 70)

if data.get('data') and data['data'][0].get('loginid'):
    print("✅ Backend is returning loginid values correctly")
    print("❌ Frontend issue: Treating loginid as numeric field (showing NaN)")
    print("\nThe frontend is incorrectly:")
    print("1. Trying to parse loginid as a number")
    print("2. Showing NaN when parsing fails")
    print("3. Calculating numeric statistics (avg) on a text field")
    print("\nSOLUTION: Frontend needs to treat loginid as a STRING field")
else:
    print("❌ Backend might not be returning loginid values")