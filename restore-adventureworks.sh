#!/bin/bash

echo "Starting AdventureWorks PostgreSQL Docker Setup..."

# Stop and remove existing container if it exists
docker stop adventureworks-postgres 2>/dev/null || true
docker rm adventureworks-postgres 2>/dev/null || true

# Remove existing volume if it exists
docker volume rm b2b_ai_assystant_adventureworks_data 2>/dev/null || true

echo "Starting PostgreSQL container..."
docker-compose -f docker-compose-postgres.yml up -d

echo "Waiting for PostgreSQL to be ready..."
sleep 10

# Check if container is running
if ! docker ps | grep -q adventureworks-postgres; then
    echo "Error: PostgreSQL container is not running"
    exit 1
fi

# Wait for PostgreSQL to accept connections
echo "Waiting for PostgreSQL to accept connections..."
for i in {1..30}; do
    if docker exec adventureworks-postgres pg_isready -U postgres > /dev/null 2>&1; then
        echo "PostgreSQL is ready!"
        break
    fi
    echo "Waiting... ($i/30)"
    sleep 2
done

# Check if we have a converted SQL file or need to use the sample data
if [ -f "adventureworks_postgres.sql" ]; then
    echo "Using existing PostgreSQL conversion file..."
    docker exec -i adventureworks-postgres psql -U postgres -d adventureworks2019 < adventureworks_postgres.sql
elif [ -f "create_adventureworks_sample.sql" ]; then
    echo "Using sample AdventureWorks data..."
    docker exec -i adventureworks-postgres psql -U postgres -d adventureworks2019 < create_adventureworks_sample.sql
else
    echo "Note: AdventureWorks2019.bak is a SQL Server backup file."
    echo "To restore it to PostgreSQL, you need to:"
    echo "1. Convert it using a tool like SqlServerToPgsql or"
    echo "2. Extract the data and convert SQL Server syntax to PostgreSQL"
    echo ""
    echo "For now, creating a basic schema with sample tables..."
    
    # Create a basic schema as placeholder
    docker exec -i adventureworks-postgres psql -U postgres -d adventureworks2019 << 'EOF'
-- Create sample schema for AdventureWorks
CREATE SCHEMA IF NOT EXISTS person;
CREATE SCHEMA IF NOT EXISTS sales;
CREATE SCHEMA IF NOT EXISTS production;
CREATE SCHEMA IF NOT EXISTS humanresources;
CREATE SCHEMA IF NOT EXISTS purchasing;

-- Create a sample person table
CREATE TABLE person.person (
    businessentityid SERIAL PRIMARY KEY,
    persontype VARCHAR(2) NOT NULL,
    namestyle BOOLEAN DEFAULT FALSE,
    title VARCHAR(8),
    firstname VARCHAR(50) NOT NULL,
    middlename VARCHAR(50),
    lastname VARCHAR(50) NOT NULL,
    suffix VARCHAR(10),
    emailpromotion INTEGER DEFAULT 0,
    additionalcontactinfo TEXT,
    demographics TEXT,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create a sample sales table
CREATE TABLE sales.salesorderheader (
    salesorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT DEFAULT 0,
    orderdate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duedate TIMESTAMP,
    shipdate TIMESTAMP,
    status SMALLINT DEFAULT 1,
    onlineorderflag BOOLEAN DEFAULT TRUE,
    salesordernumber VARCHAR(25),
    customerid INTEGER,
    salespersonid INTEGER,
    territoryid INTEGER,
    billtoaddressid INTEGER,
    shiptoaddressid INTEGER,
    shipmethodid INTEGER,
    subtotal DECIMAL(19,4) DEFAULT 0.00,
    taxamt DECIMAL(19,4) DEFAULT 0.00,
    freight DECIMAL(19,4) DEFAULT 0.00,
    totaldue DECIMAL(19,4) DEFAULT 0.00,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT INTO person.person (persontype, firstname, lastname) 
VALUES 
('IN', 'John', 'Doe'),
('IN', 'Jane', 'Smith'),
('EM', 'Bob', 'Johnson'),
('SC', 'Alice', 'Williams'),
('IN', 'Charlie', 'Brown');

INSERT INTO sales.salesorderheader (salesordernumber, customerid, subtotal, taxamt, freight, totaldue)
VALUES 
('SO43659', 1, 20565.62, 1971.50, 616.50, 23153.62),
('SO43660', 2, 1294.25, 124.24, 38.90, 1457.39),
('SO43661', 3, 32726.48, 3153.74, 985.58, 36865.80),
('SO43662', 4, 28832.52, 2775.15, 867.22, 32474.89),
('SO43663', 5, 472.43, 45.42, 14.20, 532.05);

COMMIT;
EOF

fi

echo ""
echo "=============================================="
echo "PostgreSQL AdventureWorks Setup Complete!"
echo "=============================================="
echo "Host: localhost"
echo "Port: 5433"
echo "Database: adventureworks2019"
echo "Username: postgres"
echo "Password: <set-your-own>
echo ""
echo "Connection URL: postgresql://postgres:password@localhost:5433/adventureworks2019"
echo ""
echo "To connect: docker exec -it adventureworks-postgres psql -U postgres -d adventureworks2019"
echo "=============================================="