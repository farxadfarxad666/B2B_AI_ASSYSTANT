# 🎯 Setting Up AdventureWorks Database for MCP Testing

## What is AdventureWorks?

AdventureWorks is Microsoft's famous sample database containing:
- **19,000+ Products** (Bikes, Components, Clothing)
- **20,000+ Customers** with demographics
- **31,000+ Sales Orders** with complete transaction history
- **Employee data** with HR information
- **Manufacturing data** with product costs
- **Geography data** with sales territories

Perfect for testing our B2B AI Assistant's capabilities! 🚀

## Setup Options

### Option 1: Docker SQL Server (Recommended)

#### Step 1: Create SQL Server Container
```bash
# Create SQL Server container with AdventureWorks
docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=YourStrong123!" \
   -p 1433:1433 --name adventureworks-db \
   -d mcr.microsoft.com/mssql/server:2022-latest
```

#### Step 2: Restore Database
```bash
# Copy backup file to container
docker cp /home/riadsultanov/Downloads/AdventureWorks2022.bak adventureworks-db:/var/opt/mssql/data/

# Connect to SQL Server and restore
docker exec -it adventureworks-db /opt/mssql-tools/bin/sqlcmd -S localhost -U SA -P 'YourStrong123!'

# In sqlcmd, run:
RESTORE DATABASE AdventureWorks2022 
FROM DISK = '/var/opt/mssql/data/AdventureWorks2022.bak'
WITH MOVE 'AdventureWorks2022' TO '/var/opt/mssql/data/AdventureWorks2022.mdf',
     MOVE 'AdventureWorks2022_log' TO '/var/opt/mssql/data/AdventureWorks2022.ldf'
GO
```

### Option 2: Convert to PostgreSQL (Better for MCP)

Since our MCP server has excellent PostgreSQL support, let's convert it:

#### Step 1: Use pgloader to convert
```bash
# Install pgloader
sudo apt-get update && sudo apt-get install pgloader

# Create PostgreSQL container for AdventureWorks
docker run --name adventureworks-postgres \
  -e POSTGRES_DB=adventureworks \
  -e POSTGRES_USER=adventureworks \
  -e POSTGRES_PASSWORD=adventureworks123 \
  -p 5433:5432 -d postgres:15
```

#### Step 2: Convert using available SQL scripts
Since the .bak file is SQL Server specific, we'll use the SQL scripts instead.
```bash
# Download PostgreSQL-compatible AdventureWorks scripts
wget https://github.com/Microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorks-oltp-install-script.zip
unzip AdventureWorks-oltp-install-script.zip
```

### Option 3: Use Pre-converted PostgreSQL Version (Fastest)

Let me create a simplified AdventureWorks-style database for immediate testing: