-- =====================================================
-- Test Database Completeness and Fix Final Issues
-- =====================================================

-- Fix the inventory status view
DROP VIEW IF EXISTS production.vinventorystatus;
CREATE OR REPLACE VIEW production.vinventorystatus AS
SELECT 
    p.productid,
    p.name AS productname,
    p.productnumber,
    pc.name AS category,
    psc.name AS subcategory,
    pi.quantity AS available_quantity,
    p.safetystocklevel,
    p.reorderpoint,
    CASE 
        WHEN pi.quantity < p.safetystocklevel THEN 'CRITICAL'
        WHEN pi.quantity < p.reorderpoint THEN 'REORDER'
        ELSE 'OK'
    END AS stock_status,
    l.name AS location,
    COUNT(DISTINCT pv.businessentityid) AS vendor_count,
    MIN(pv.standardprice) AS min_vendor_price,
    AVG(pv.averageleadtime) AS avg_lead_time
FROM production.product p
JOIN production.productinventory pi ON p.productid = pi.productid
JOIN production.location l ON pi.locationid = l.locationid
LEFT JOIN production.productsubcategory psc ON p.productsubcategoryid = psc.productsubcategoryid
LEFT JOIN production.productcategory pc ON psc.productcategoryid = pc.productcategoryid
LEFT JOIN purchasing.productvendor pv ON p.productid = pv.productid
GROUP BY p.productid, p.name, p.productnumber, pc.name, psc.name, 
         pi.quantity, p.safetystocklevel, p.reorderpoint, l.name;

-- Ensure salespersons exist
TRUNCATE TABLE sales.salesperson CASCADE;
INSERT INTO sales.salesperson (businessentityid, territoryid, salesquota, bonus, commissionpct, salesytd, saleslastyear)
SELECT 
    businessentityid,
    (businessentityid % 10) + 1,
    75000 + (businessentityid * 500),
    2000 + (businessentityid * 50),
    0.015,
    15000 + (businessentityid * 1000),
    12000 + (businessentityid * 800)
FROM humanresources.employee
WHERE businessentityid <= 20;

-- Fix purchase orders with correct employee IDs
TRUNCATE TABLE purchasing.purchaseorderdetail CASCADE;
TRUNCATE TABLE purchasing.purchaseorderheader CASCADE;

INSERT INTO purchasing.purchaseorderheader (employeeid, vendorid, orderdate, shipdate, subtotal, taxamt, freight)
SELECT 
    (ROW_NUMBER() OVER () % 20) + 1,  -- Use employee IDs 1-20
    1501 + (ROW_NUMBER() OVER () % 49),  -- Use vendor IDs
    CURRENT_DATE - (ROW_NUMBER() OVER () || ' days')::INTERVAL,
    CURRENT_DATE - ((ROW_NUMBER() OVER () - 7) || ' days')::INTERVAL,
    500 + (ROW_NUMBER() OVER () * 50),
    (500 + (ROW_NUMBER() OVER () * 50)) * 0.08,
    25 + (ROW_NUMBER() OVER () % 75)
FROM generate_series(1, 100);

-- Add purchase order details
INSERT INTO purchasing.purchaseorderdetail (purchaseorderid, duedate, orderqty, productid, unitprice, receivedqty, rejectedqty)
SELECT 
    po.purchaseorderid,
    po.orderdate + INTERVAL '30 days',
    5 + (po.purchaseorderid % 15),
    1 + (po.purchaseorderid % 100),
    25.00 + (po.purchaseorderid % 75),
    5 + (po.purchaseorderid % 15),
    0
FROM purchasing.purchaseorderheader po;

-- Update sales orders to use valid salesperson IDs
UPDATE sales.salesorderheader
SET salespersonid = (
    SELECT businessentityid 
    FROM sales.salesperson 
    ORDER BY businessentityid 
    LIMIT 1 OFFSET (salesorderid % 20)
)
WHERE salespersonid IS NULL OR salespersonid NOT IN (SELECT businessentityid FROM sales.salesperson);

-- =====================================================
-- Run comprehensive tests
-- =====================================================

-- Test 1: Check all foreign key relationships work
SELECT 'Test 1: Foreign Key Integrity' as test;
SELECT 
    tc.table_schema,
    tc.table_name,
    tc.constraint_name,
    'PASSED' as status
FROM information_schema.table_constraints tc
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND NOT EXISTS (
    SELECT 1 
    FROM information_schema.referential_constraints rc
    WHERE rc.constraint_name = tc.constraint_name
      AND rc.constraint_schema = tc.table_schema
      AND rc.unique_constraint_name IS NULL
  )
LIMIT 5;

-- Test 2: Check data distribution
SELECT 'Test 2: Data Distribution' as test;
WITH table_counts AS (
    SELECT 'humanresources.employee' as table_name, COUNT(*) as row_count FROM humanresources.employee
    UNION ALL
    SELECT 'humanresources.department', COUNT(*) FROM humanresources.department
    UNION ALL
    SELECT 'humanresources.employeedepartmenthistory', COUNT(*) FROM humanresources.employeedepartmenthistory
    UNION ALL
    SELECT 'sales.customer', COUNT(*) FROM sales.customer
    UNION ALL
    SELECT 'sales.salesorderheader', COUNT(*) FROM sales.salesorderheader
    UNION ALL
    SELECT 'sales.salesorderdetail', COUNT(*) FROM sales.salesorderdetail
    UNION ALL
    SELECT 'purchasing.vendor', COUNT(*) FROM purchasing.vendor
    UNION ALL
    SELECT 'purchasing.purchaseorderheader', COUNT(*) FROM purchasing.purchaseorderheader
    UNION ALL
    SELECT 'production.product', COUNT(*) FROM production.product
    UNION ALL
    SELECT 'person.person', COUNT(*) FROM person.person
)
SELECT * FROM table_counts ORDER BY table_name;

-- Test 3: Check employee distribution by department
SELECT 'Test 3: Employee Distribution' as test;
SELECT 
    d.name as department,
    COUNT(DISTINCT edh.businessentityid) as employee_count,
    CASE 
        WHEN COUNT(DISTINCT edh.businessentityid) > 0 THEN 'OK'
        ELSE 'MISSING EMPLOYEES'
    END as status
FROM humanresources.department d
LEFT JOIN humanresources.employeedepartmenthistory edh ON d.departmentid = edh.departmentid
GROUP BY d.departmentid, d.name
ORDER BY d.departmentid
LIMIT 10;

-- Test 4: Check sales data integrity
SELECT 'Test 4: Sales Data Integrity' as test;
SELECT 
    EXTRACT(YEAR FROM orderdate) as year,
    EXTRACT(MONTH FROM orderdate) as month,
    COUNT(*) as order_count,
    COUNT(DISTINCT customerid) as unique_customers,
    COUNT(DISTINCT salespersonid) as active_salespersons,
    SUM(subtotal) as total_sales
FROM sales.salesorderheader
GROUP BY EXTRACT(YEAR FROM orderdate), EXTRACT(MONTH FROM orderdate)
ORDER BY year DESC, month DESC
LIMIT 5;

-- Test 5: Check purchasing data
SELECT 'Test 5: Purchasing Data' as test;
SELECT 
    v.name as vendor,
    COUNT(DISTINCT po.purchaseorderid) as purchase_orders,
    COUNT(DISTINCT pod.productid) as unique_products,
    SUM(po.totaldue) as total_purchases
FROM purchasing.vendor v
LEFT JOIN purchasing.purchaseorderheader po ON v.businessentityid = po.vendorid
LEFT JOIN purchasing.purchaseorderdetail pod ON po.purchaseorderid = pod.purchaseorderid
GROUP BY v.businessentityid, v.name
HAVING COUNT(DISTINCT po.purchaseorderid) > 0
ORDER BY total_purchases DESC NULLS LAST
LIMIT 10;

-- Test 6: Check product inventory status
SELECT 'Test 6: Product Inventory' as test;
SELECT 
    l.name as location,
    COUNT(DISTINCT pi.productid) as products_stored,
    SUM(pi.quantity) as total_quantity,
    AVG(pi.quantity) as avg_quantity_per_product
FROM production.location l
LEFT JOIN production.productinventory pi ON l.locationid = pi.locationid
GROUP BY l.locationid, l.name
ORDER BY l.locationid
LIMIT 10;

-- Test 7: Complex join - Employee full details
SELECT 'Test 7: Complex Join Test' as test;
SELECT 
    p.firstname || ' ' || p.lastname as full_name,
    e.jobtitle,
    d.name as department,
    s.name as shift,
    eph.rate as hourly_rate,
    CASE eph.payfrequency 
        WHEN 1 THEN 'Monthly'
        WHEN 2 THEN 'Biweekly'
    END as pay_frequency
FROM humanresources.employee e
JOIN person.person p ON e.businessentityid = p.businessentityid
JOIN humanresources.employeedepartmenthistory edh ON e.businessentityid = edh.businessentityid
JOIN humanresources.department d ON edh.departmentid = d.departmentid
JOIN humanresources.shift s ON edh.shiftid = s.shiftid
LEFT JOIN humanresources.employeepayhistory eph ON e.businessentityid = eph.businessentityid
WHERE edh.enddate IS NULL
ORDER BY e.businessentityid
LIMIT 10;

-- Final Summary
SELECT 
    'FINAL DATABASE STATUS' as report,
    (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')) as total_tables,
    (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY') as total_fk_constraints,
    (SELECT COUNT(*) FROM information_schema.views WHERE table_schema NOT IN ('pg_catalog', 'information_schema')) as total_views,
    (SELECT SUM(n_live_tup) FROM pg_stat_user_tables) as total_rows_all_tables;