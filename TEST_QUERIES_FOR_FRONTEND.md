# 📊 Test Queries for Frontend Testing

## 🎯 Testing Intelligent Database Routing

These queries are designed to test the intelligent routing system without providing a connection_id.
The system should automatically route each query to the correct database based on content.

---

## 📦 SUPABASE DATABASE QUERIES (E-Commerce Data)
**Database**: MySupabase (postgres)  
**Tables**: customers, products, orders, inventory, categories, reviews

### Query 1: Customer Analytics
```
Show me the top 5 customers by total spent amount with their loyalty points
```
**Expected**: Routes to Supabase, returns customer data with total_spent and loyalty_points

### Query 2: Product Inventory
```
List all products with their current inventory levels and show which ones have less than 50 items in stock
```
**Expected**: Routes to Supabase, joins products and inventory tables

### Query 3: Recent Orders
```
Display the 10 most recent orders with customer names, order status, and total amounts
```
**Expected**: Routes to Supabase, joins orders with customers

### Query 4: Product Reviews
```
Show me products with the highest average ratings including review counts and product prices
```
**Expected**: Routes to Supabase, aggregates review data with products

---

## 🏢 ADVENTUREWORKS DATABASE QUERIES (Business Data)
**Database**: My Database (adventureworks2019)  
**Schemas**: humanresources, production, sales, purchasing

### Query 1: Employee Information
```
List all employees from humanresources.employee table with their job titles and login IDs
```
**Expected**: Routes to AdventureWorks, queries humanresources.employee

### Query 2: Department History
```
Show employee department history from humanresources including department changes and dates
```
**Expected**: Routes to AdventureWorks, queries humanresources.employeedepartmenthistory

### Query 3: Sales Data
```
Display sales order details from the sales schema with order headers and amounts
```
**Expected**: Routes to AdventureWorks, queries sales.salesorderheader and salesorderdetail

### Query 4: Vendor Information
```
List all vendors from the purchasing schema with their credit ratings
```
**Expected**: Routes to AdventureWorks, queries purchasing.vendor

---

## 🧪 MIXED/AMBIGUOUS QUERIES (Test Routing Intelligence)

### Query 5: Generic Products Query
```
Show me all products
```
**Expected**: Should route to Supabase (has products table with 300 rows)

### Query 6: Generic Employee Query
```
Show employee information
```
**Expected**: Should route to AdventureWorks (has humanresources.employee)

### Query 7: Multi-word Table Reference
```
Get data from employee department history
```
**Expected**: Should route to AdventureWorks (matches humanresources.employeedepartmenthistory)

### Query 8: Schema-specific Query
```
Show data from humanresources schema
```
**Expected**: Should route to AdventureWorks (schema name match)

---

## ✅ How to Test in Frontend

1. **Login** with your credentials
2. **Navigate** to the query interface
3. **DO NOT** select a database connection
4. **Enter** each query exactly as shown above
5. **Observe**:
   - Which database is selected (shown in UI or logs)
   - If correct data is returned
   - Response time
   - Any routing errors

## 📊 Expected Results Summary

| Query Type | Expected Database | Confidence |
|------------|------------------|------------|
| "customers" | Supabase | High (1.0) |
| "products" | Supabase | High (1.0) |
| "orders" | Supabase | High (1.0) |
| "humanresources" | AdventureWorks | High (1.0) |
| "employee" | AdventureWorks | High (0.8+) |
| "sales schema" | AdventureWorks | High (1.0) |

## 🔍 What to Look For

✅ **Success Indicators:**
- Query routes to correct database without connection_id
- Appropriate data returned
- High confidence scores (>0.7)
- Fast routing decisions (<2 seconds)

❌ **Issues to Report:**
- Wrong database selected
- Low confidence despite clear table names
- Routing errors or timeouts
- "No connection_id" errors

---

## 📝 Notes

- All Supabase tables have exactly 300 rows (except order_items: 600)
- AdventureWorks has 599 employees in humanresources
- Both databases are PostgreSQL
- Supabase uses 'public' schema
- AdventureWorks uses multiple schemas (humanresources, sales, production, etc.)

**Test Date**: 2025-09-11  
**Token Valid Until**: ~30 minutes from generation  
**Intelligent Routing**: ENABLED ✅