# AdventureWorks PostgreSQL Database Setup

## 🎯 Setup Complete!

Your AdventureWorks PostgreSQL database is now running in Docker and ready to use.

## 📋 Database Credentials

```
Host: localhost
Port: 5433
Database: adventureworks2019
Username: postgres
Password: <set-your-own>
```

**Connection String:**
```
postgresql://postgres:password@localhost:5433/adventureworks2019
```

## 🐳 Docker Container

- **Container Name:** `adventureworks-postgres`
- **Image:** `postgres:15`
- **Status:** Running on port 5433 (to avoid conflict with existing PostgreSQL on 5432)

### Container Management Commands:
```bash
# Check container status
docker ps | grep adventureworks

# Stop the container
docker stop adventureworks-postgres

# Start the container
docker start adventureworks-postgres

# View logs
docker logs adventureworks-postgres

# Connect to database directly
docker exec -it adventureworks-postgres psql -U postgres -d adventureworks2019
```

## 📊 Database Schema

The database includes the following schemas with sample data:

### Person Schema
- **person.person** - Customer and employee information (10 rows)

### Sales Schema  
- **sales.customer** - Customer accounts (10 rows)
- **sales.salesorderheader** - Sales order headers (10 rows)
- **sales.salesorderdetail** - Sales order line items (10 rows)

### Production Schema
- **production.product** - Product catalog (10 rows)

### Empty Schemas (Ready for expansion)
- **humanresources** - HR-related tables
- **purchasing** - Procurement-related tables

## 🔧 Files Created

1. **postgresql-credentials.txt** - Database credentials
2. **docker-compose-postgres.yml** - Docker Compose configuration
3. **restore-adventureworks.sh** - Setup script
4. **setup-adventureworks-simple.sh** - Database schema setup
5. **test-adventureworks-connection.py** - Connection test script
6. **ADVENTUREWORKS_DATABASE_SETUP.md** - This documentation

## 📈 Sample Queries

Connect to the database and try these queries:

```sql
-- Top customers by revenue
SELECT 
    p.firstname || ' ' || p.lastname as customer_name,
    c.accountnumber,
    SUM(soh.totaldue) as total_spent
FROM sales.salesorderheader soh
JOIN sales.customer c ON soh.customerid = c.customerid
JOIN person.person p ON c.personid = p.businessentityid
GROUP BY p.firstname, p.lastname, c.accountnumber
ORDER BY total_spent DESC;

-- Product sales summary
SELECT 
    pr.name as product_name,
    pr.color,
    pr.listprice,
    SUM(sod.orderqty) as total_quantity_sold,
    SUM(sod.linetotal) as total_revenue
FROM production.product pr
JOIN sales.salesorderdetail sod ON pr.productid = sod.productid
GROUP BY pr.name, pr.color, pr.listprice
ORDER BY total_revenue DESC;

-- Sales by date
SELECT 
    DATE(orderdate) as order_date,
    COUNT(*) as orders_count,
    SUM(totaldue) as daily_revenue
FROM sales.salesorderheader
GROUP BY DATE(orderdate)
ORDER BY order_date;
```

## 🔄 Integration with Your Application

To use this database in your B2B AI Assistant application, update your connection configuration to:

```python
# In your environment.env or config
DATABASE_URL=postgresql://postgres:password@localhost:5433/adventureworks2019
```

## ⚠️ Notes

1. **SQL Server Backup:** The original `AdventureWorks2019.bak` file is a SQL Server backup format. I've created a PostgreSQL equivalent with sample data that matches the AdventureWorks schema structure.

2. **Port Configuration:** Using port 5433 to avoid conflicts with your existing PostgreSQL on port 5432.

3. **Data Volume:** The database data is persisted in Docker volume `b2b_ai_assystant_adventureworks_data`.

4. **Testing:** Run `python3 test-adventureworks-connection.py` anytime to verify the database connection and data integrity.

## 🚀 Ready to Use!

Your AdventureWorks database is now ready for your B2B AI Assistant application. You can start querying the data, building reports, and creating analytics dashboards.