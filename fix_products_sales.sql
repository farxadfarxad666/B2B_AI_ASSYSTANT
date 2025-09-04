-- Fix Products and Sales Orders
-- Check what's missing and add the data

-- First, let's check if we have departments
SELECT COUNT(*) as dept_count FROM humanresources.department;

-- Add departments if missing
INSERT INTO humanresources.department (departmentid, name, groupname, modifieddate)
VALUES
    (1, 'Engineering', 'Research and Development', CURRENT_TIMESTAMP),
    (2, 'Tool Design', 'Research and Development', CURRENT_TIMESTAMP),
    (3, 'Sales', 'Sales and Marketing', CURRENT_TIMESTAMP),
    (4, 'Marketing', 'Sales and Marketing', CURRENT_TIMESTAMP),
    (5, 'Purchasing', 'Inventory Management', CURRENT_TIMESTAMP),
    (6, 'Research and Development', 'Research and Development', CURRENT_TIMESTAMP),
    (7, 'Production', 'Manufacturing', CURRENT_TIMESTAMP),
    (8, 'Production Control', 'Manufacturing', CURRENT_TIMESTAMP),
    (9, 'Human Resources', 'Executive General and Administration', CURRENT_TIMESTAMP),
    (10, 'Finance', 'Executive General and Administration', CURRENT_TIMESTAMP),
    (11, 'Information Services', 'Executive General and Administration', CURRENT_TIMESTAMP),
    (12, 'Document Control', 'Quality Assurance', CURRENT_TIMESTAMP),
    (13, 'Quality Assurance', 'Quality Assurance', CURRENT_TIMESTAMP),
    (14, 'Facilities', 'Executive General and Administration', CURRENT_TIMESTAMP),
    (15, 'Shipping and Receiving', 'Inventory Management', CURRENT_TIMESTAMP),
    (16, 'Executive', 'Executive General and Administration', CURRENT_TIMESTAMP)
ON CONFLICT (departmentid) DO NOTHING;

-- Check products
SELECT COUNT(*) as product_count FROM production.product;

-- Add product categories if missing
INSERT INTO production.productcategory (productcategoryid, name, modifieddate)
VALUES
    (1, 'Bikes', CURRENT_TIMESTAMP),
    (2, 'Components', CURRENT_TIMESTAMP),
    (3, 'Clothing', CURRENT_TIMESTAMP),
    (4, 'Accessories', CURRENT_TIMESTAMP)
ON CONFLICT (productcategoryid) DO NOTHING;

-- Add product subcategories
INSERT INTO production.productsubcategory (productsubcategoryid, productcategoryid, name, modifieddate)
VALUES
    (1, 1, 'Mountain Bikes', CURRENT_TIMESTAMP),
    (2, 1, 'Road Bikes', CURRENT_TIMESTAMP),
    (3, 1, 'Touring Bikes', CURRENT_TIMESTAMP),
    (4, 2, 'Handlebars', CURRENT_TIMESTAMP),
    (5, 2, 'Bottom Brackets', CURRENT_TIMESTAMP),
    (6, 2, 'Brakes', CURRENT_TIMESTAMP),
    (7, 2, 'Chains', CURRENT_TIMESTAMP),
    (8, 2, 'Cranksets', CURRENT_TIMESTAMP),
    (9, 2, 'Derailleurs', CURRENT_TIMESTAMP),
    (10, 2, 'Forks', CURRENT_TIMESTAMP)
ON CONFLICT (productsubcategoryid) DO NOTHING;

-- Generate 400 Products using a simpler approach
INSERT INTO production.product (
    productid, name, productnumber, makeflag, finishedgoodsflag, color,
    safetystocklevel, reorderpoint, standardcost, listprice,
    daystomanufacture, productsubcategoryid, sellstartdate, modifieddate
)
SELECT
    generate_series AS productid,
    'Product ' || generate_series AS name,
    'PR-' || LPAD(generate_series::TEXT, 4, '0') AS productnumber,
    true AS makeflag,
    true AS finishedgoodsflag,
    CASE (generate_series % 6)
        WHEN 0 THEN 'Black'
        WHEN 1 THEN 'Blue'
        WHEN 2 THEN 'Red'
        WHEN 3 THEN 'Silver'
        WHEN 4 THEN 'White'
        ELSE NULL
    END AS color,
    100 AS safetystocklevel,
    50 AS reorderpoint,
    (50 + (generate_series * 2.5))::DECIMAL(19,4) AS standardcost,
    (100 + (generate_series * 5))::DECIMAL(19,4) AS listprice,
    3 AS daystomanufacture,
    CASE 
        WHEN generate_series <= 100 THEN 1
        WHEN generate_series <= 200 THEN 2
        WHEN generate_series <= 300 THEN 3
        ELSE ((generate_series % 10) + 1)
    END AS productsubcategoryid,
    DATE '2020-01-01' AS sellstartdate,
    CURRENT_TIMESTAMP AS modifieddate
FROM generate_series(1, 400)
ON CONFLICT (productid) DO NOTHING;

-- Check customers
SELECT COUNT(*) as customer_count FROM sales.customer;

-- Generate Sales Orders
INSERT INTO sales.salesorderheader (
    salesorderid, revisionnumber, orderdate, duedate, shipdate,
    status, onlineorderflag, customerid, territoryid, 
    subtotal, taxamt, freight, totaldue, modifieddate
)
SELECT
    43659 + generate_series AS salesorderid,
    1 AS revisionnumber,
    DATE '2022-01-01' + ((generate_series * 2) % 730) AS orderdate,
    DATE '2022-01-01' + ((generate_series * 2) % 730) + 7 AS duedate,
    DATE '2022-01-01' + ((generate_series * 2) % 730) + 3 AS shipdate,
    5 AS status,
    true AS onlineorderflag,
    1001 + (generate_series % 200) AS customerid,
    ((generate_series % 10) + 1) AS territoryid,
    1000.00 AS subtotal,
    80.00 AS taxamt,
    25.00 AS freight,
    1105.00 AS totaldue,
    CURRENT_TIMESTAMP AS modifieddate
FROM generate_series(1, 400)
WHERE EXISTS (SELECT 1 FROM sales.customer WHERE customerid = 1001 + (generate_series % 200));

-- Generate Sales Order Details
INSERT INTO sales.salesorderdetail (
    salesorderid, salesorderdetailid, orderqty, productid, 
    specialofferid, unitprice, unitpricediscount, modifieddate
)
SELECT
    soh.salesorderid,
    ROW_NUMBER() OVER (PARTITION BY soh.salesorderid) AS salesorderdetailid,
    (1 + (RANDOM() * 5)::INTEGER) AS orderqty,
    p.productid,
    1 AS specialofferid,
    p.listprice AS unitprice,
    0.00 AS unitpricediscount,
    CURRENT_TIMESTAMP AS modifieddate
FROM sales.salesorderheader soh
CROSS JOIN LATERAL (
    SELECT productid, listprice
    FROM production.product
    WHERE productid > 0
    ORDER BY RANDOM()
    LIMIT 3 + (RANDOM() * 4)::INTEGER
) p
WHERE soh.salesorderid >= 43660;

-- Update sales order totals based on details
UPDATE sales.salesorderheader soh
SET 
    subtotal = COALESCE(d.subtotal, 0),
    taxamt = COALESCE(d.subtotal * 0.08, 0),
    freight = COALESCE(d.subtotal * 0.025, 0),
    totaldue = COALESCE(d.subtotal * 1.105, 0)
FROM (
    SELECT 
        salesorderid,
        SUM(orderqty * unitprice) AS subtotal
    FROM sales.salesorderdetail
    GROUP BY salesorderid
) d
WHERE soh.salesorderid = d.salesorderid;

-- Final count check
SELECT 'Final Table Counts:' as status;
SELECT 
    n.nspname || '.' || c.relname as table_name,
    c.reltuples::bigint as estimated_rows
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname IN ('person', 'humanresources', 'sales', 'production')
    AND c.relkind = 'r'
    AND c.relname IN ('person', 'employee', 'department', 'customer', 'salesorderheader', 'salesorderdetail', 'product', 'productcategory', 'productsubcategory')
ORDER BY n.nspname, c.relname;

-- Actual counts
SELECT 'person.person' as table_name, COUNT(*) as actual_count FROM person.person
UNION ALL
SELECT 'humanresources.employee', COUNT(*) FROM humanresources.employee
UNION ALL
SELECT 'humanresources.department', COUNT(*) FROM humanresources.department
UNION ALL
SELECT 'sales.customer', COUNT(*) FROM sales.customer
UNION ALL
SELECT 'sales.salesorderheader', COUNT(*) FROM sales.salesorderheader
UNION ALL
SELECT 'sales.salesorderdetail', COUNT(*) FROM sales.salesorderdetail
UNION ALL
SELECT 'production.product', COUNT(*) FROM production.product
UNION ALL
SELECT 'production.productcategory', COUNT(*) FROM production.productcategory
UNION ALL
SELECT 'production.productsubcategory', COUNT(*) FROM production.productsubcategory;