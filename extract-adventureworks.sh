#!/bin/bash

echo "🚀 Extracting AdventureWorks from .bak file to existing PostgreSQL container a6ed138bcd93"

# Create a temporary SQL Server container to extract the .bak file
echo "📦 Starting temporary SQL Server container..."

docker run -d \
  --name temp-sqlserver \
  -e 'ACCEPT_EULA=Y' \
  -e 'SA_PASSWORD=AdventureWorks123!' \
  -p 1433:1433 \
  -v "/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/AdventureWorks2019.bak:/var/opt/mssql/backup/AdventureWorks2019.bak:ro" \
  mcr.microsoft.com/mssql/server:2019-latest

echo "⏳ Waiting for SQL Server to start..."
sleep 30

# Wait for SQL Server to be ready
for i in {1..30}; do
    if docker exec temp-sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P 'AdventureWorks123!' -Q "SELECT 1" > /dev/null 2>&1; then
        echo "✅ SQL Server is ready!"
        break
    fi
    echo "Waiting... ($i/30)"
    sleep 2
done

# Restore the database from backup
echo "📥 Restoring AdventureWorks database from .bak file..."
docker exec temp-sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P 'AdventureWorks123!' -Q "
RESTORE DATABASE AdventureWorks2019 
FROM DISK = '/var/opt/mssql/backup/AdventureWorks2019.bak' 
WITH MOVE 'AdventureWorks2017' TO '/var/opt/mssql/data/AdventureWorks2019.mdf',
     MOVE 'AdventureWorks2017_Log' TO '/var/opt/mssql/data/AdventureWorks2019.ldf',
     REPLACE;
"

echo "📊 Getting database schema and data..."

# Create directory for exported data
mkdir -p /tmp/adventureworks_export

# Export schema structure
echo "🔧 Exporting database schema..."
docker exec temp-sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P 'AdventureWorks123!' -d AdventureWorks2019 -Q "
-- Get all table schemas
SELECT 
    'CREATE TABLE ' + SCHEMA_NAME(t.schema_id) + '.' + t.name + ' (' +
    STUFF((
        SELECT ', ' + c.name + ' ' + 
            CASE 
                WHEN c.system_type_id = 56 THEN 'INTEGER'
                WHEN c.system_type_id = 61 THEN 'TIMESTAMP'
                WHEN c.system_type_id = 104 THEN 'BOOLEAN'
                WHEN c.system_type_id = 48 THEN 'SMALLINT'
                WHEN c.system_type_id = 62 THEN 'DECIMAL(' + CAST(c.precision AS VARCHAR) + ',' + CAST(c.scale AS VARCHAR) + ')'
                WHEN c.system_type_id IN (167, 175) THEN 'VARCHAR(' + CASE WHEN c.max_length = -1 THEN 'MAX' ELSE CAST(c.max_length AS VARCHAR) END + ')'
                WHEN c.system_type_id = 231 THEN 'NVARCHAR(' + CASE WHEN c.max_length = -1 THEN 'MAX' ELSE CAST(c.max_length/2 AS VARCHAR) END + ')'
                WHEN c.system_type_id = 36 THEN 'UUID'
                ELSE 'TEXT'
            END +
            CASE WHEN c.is_nullable = 0 THEN ' NOT NULL' ELSE '' END
        FROM sys.columns c 
        WHERE c.object_id = t.object_id 
        ORDER BY c.column_id
        FOR XML PATH('')
    ), 1, 2, '') + ');' as create_statement
FROM sys.tables t 
WHERE t.type = 'U'
ORDER BY SCHEMA_NAME(t.schema_id), t.name;
" -h-1 -s"," -W -o /tmp/adventureworks_export/schema.sql

echo "📋 Exporting table data..."

# Get list of all tables
docker exec temp-sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P 'AdventureWorks123!' -d AdventureWorks2019 -Q "
SELECT SCHEMA_NAME(schema_id) + '.' + name as table_name
FROM sys.tables 
WHERE type = 'U'
ORDER BY SCHEMA_NAME(schema_id), name;
" -h-1 -W > /tmp/adventureworks_export/tables.txt

# Export each table's data
while IFS= read -r table; do
    if [ ! -z "$table" ]; then
        echo "Exporting data from $table..."
        safe_table_name=$(echo "$table" | sed 's/\./_/g')
        docker exec temp-sqlserver /opt/mssql-tools/bin/bcp "$table" out "/tmp/${safe_table_name}.csv" -c -t"," -S localhost -U sa -P 'AdventureWorks123!' -d AdventureWorks2019
        # Copy from container to host
        docker cp temp-sqlserver:/tmp/${safe_table_name}.csv /tmp/adventureworks_export/
    fi
done < /tmp/adventureworks_export/tables.txt

echo "🗄️ Converting and importing to PostgreSQL container a6ed138bcd93..."

# Create the database in your existing PostgreSQL container
docker exec -i a6ed138bcd93 psql -U postgres -c "DROP DATABASE IF EXISTS adventureworks2019;"
docker exec -i a6ed138bcd93 psql -U postgres -c "CREATE DATABASE adventureworks2019;"

# Create schemas first
docker exec -i a6ed138bcd93 psql -U postgres -d adventureworks2019 << 'EOF'
CREATE SCHEMA IF NOT EXISTS person;
CREATE SCHEMA IF NOT EXISTS sales;
CREATE SCHEMA IF NOT EXISTS production;
CREATE SCHEMA IF NOT EXISTS humanresources;
CREATE SCHEMA IF NOT EXISTS purchasing;
EOF

echo "✅ Database and schemas created in PostgreSQL container a6ed138bcd93"

# Clean up temporary SQL Server container
echo "🧹 Cleaning up temporary SQL Server container..."
docker stop temp-sqlserver
docker rm temp-sqlserver

echo ""
echo "=============================================="
echo "🎉 AdventureWorks extraction completed!"
echo "=============================================="
echo "Data exported to: /tmp/adventureworks_export/"
echo "Next: Run the import script to load data into PostgreSQL"
echo "Container: a6ed138bcd93"
echo "Database: adventureworks2019"
echo "=============================================="