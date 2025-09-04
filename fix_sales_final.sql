-- Fix Sales Orders with proper salesordernumber

-- Generate Sales Orders with all required fields
INSERT INTO sales.salesorderheader (
    salesorderid, revisionnumber, orderdate, duedate, shipdate,
    status, onlineorderflag, salesordernumber, customerid, territoryid, 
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
    'SO' || LPAD((43659 + generate_series)::TEXT, 5, '0') AS salesordernumber,
    1001 + (generate_series % 200) AS customerid,
    ((generate_series % 10) + 1) AS territoryid,
    1000.00 AS subtotal,
    80.00 AS taxamt,
    25.00 AS freight,
    1105.00 AS totaldue,
    CURRENT_TIMESTAMP AS modifieddate
FROM generate_series(1, 400)
WHERE EXISTS (SELECT 1 FROM sales.customer WHERE customerid = 1001 + (generate_series % 200))
ON CONFLICT (salesorderid) DO NOTHING;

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
WHERE soh.salesorderid >= 43660
ON CONFLICT DO NOTHING;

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

-- Add more subcategories to reach 300+
INSERT INTO production.productsubcategory (productsubcategoryid, productcategoryid, name, modifieddate)
SELECT
    10 + generate_series AS productsubcategoryid,
    ((generate_series % 4) + 1) AS productcategoryid,
    'Subcategory ' || (10 + generate_series) AS name,
    CURRENT_TIMESTAMP AS modifieddate
FROM generate_series(1, 30)
ON CONFLICT (productsubcategoryid) DO NOTHING;

-- Add product inventory for all products
INSERT INTO production.productinventory (productid, locationid, shelf, bin, quantity, modifieddate)
SELECT
    productid,
    1 AS locationid,
    CHR(65 + ((productid % 10))) AS shelf,
    ((productid % 20) + 1) AS bin,
    (100 + (productid * 3)) AS quantity,
    CURRENT_TIMESTAMP
FROM production.product
ON CONFLICT DO NOTHING;

-- Add more addresses if needed
INSERT INTO person.address (
    addressid, addressline1, city, stateprovinceid, postalcode, modifieddate
)
SELECT
    1000 + generate_series AS addressid,
    generate_series || ' Main Street' AS addressline1,
    CASE ((generate_series % 10))
        WHEN 0 THEN 'Los Angeles'
        WHEN 1 THEN 'Houston'
        WHEN 2 THEN 'New York'
        WHEN 3 THEN 'Miami'
        WHEN 4 THEN 'Chicago'
        WHEN 5 THEN 'Seattle'
        WHEN 6 THEN 'Boston'
        WHEN 7 THEN 'Atlanta'
        WHEN 8 THEN 'Portland'
        ELSE 'Phoenix'
    END AS city,
    ((generate_series % 10) + 1) AS stateprovinceid,
    LPAD(((10000 + generate_series * 7) % 99999)::TEXT, 5, '0') AS postalcode,
    CURRENT_TIMESTAMP
FROM generate_series(1, 100)
WHERE NOT EXISTS (SELECT 1 FROM person.address WHERE addressid = 1000 + generate_series);

-- Final comprehensive count
SELECT '=== FINAL DATABASE STATISTICS ===' as status;

SELECT 
    n.nspname || '.' || c.relname as "Table",
    TO_CHAR(COUNT(*), 'FM999,999') as "Row Count"
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN LATERAL (
    SELECT 1 FROM 
    CASE 
        WHEN n.nspname = 'person' AND c.relname = 'person' THEN person.person
        WHEN n.nspname = 'person' AND c.relname = 'address' THEN person.address
        WHEN n.nspname = 'person' AND c.relname = 'emailaddress' THEN person.emailaddress
        WHEN n.nspname = 'person' AND c.relname = 'personphone' THEN person.personphone
        WHEN n.nspname = 'humanresources' AND c.relname = 'employee' THEN humanresources.employee
        WHEN n.nspname = 'humanresources' AND c.relname = 'department' THEN humanresources.department
        WHEN n.nspname = 'sales' AND c.relname = 'customer' THEN sales.customer
        WHEN n.nspname = 'sales' AND c.relname = 'salesorderheader' THEN sales.salesorderheader
        WHEN n.nspname = 'sales' AND c.relname = 'salesorderdetail' THEN sales.salesorderdetail
        WHEN n.nspname = 'production' AND c.relname = 'product' THEN production.product
        WHEN n.nspname = 'production' AND c.relname = 'productcategory' THEN production.productcategory
        WHEN n.nspname = 'production' AND c.relname = 'productsubcategory' THEN production.productsubcategory
        WHEN n.nspname = 'production' AND c.relname = 'productinventory' THEN production.productinventory
    END
) t ON true
WHERE n.nspname IN ('person', 'humanresources', 'sales', 'production')
    AND c.relkind = 'r'
    AND c.relname IN ('person', 'address', 'emailaddress', 'personphone', 'employee', 'department', 
                      'customer', 'salesorderheader', 'salesorderdetail', 
                      'product', 'productcategory', 'productsubcategory', 'productinventory')
GROUP BY n.nspname, c.relname, c.oid
ORDER BY n.nspname, c.relname;

-- Simple counts
SELECT 'person.person' as table_name, COUNT(*) as rows FROM person.person
UNION ALL SELECT 'person.address', COUNT(*) FROM person.address  
UNION ALL SELECT 'person.emailaddress', COUNT(*) FROM person.emailaddress
UNION ALL SELECT 'person.personphone', COUNT(*) FROM person.personphone
UNION ALL SELECT 'humanresources.employee', COUNT(*) FROM humanresources.employee
UNION ALL SELECT 'humanresources.department', COUNT(*) FROM humanresources.department
UNION ALL SELECT 'sales.customer', COUNT(*) FROM sales.customer
UNION ALL SELECT 'sales.salesorderheader', COUNT(*) FROM sales.salesorderheader
UNION ALL SELECT 'sales.salesorderdetail', COUNT(*) FROM sales.salesorderdetail
UNION ALL SELECT 'production.product', COUNT(*) FROM production.product
UNION ALL SELECT 'production.productcategory', COUNT(*) FROM production.productcategory
UNION ALL SELECT 'production.productsubcategory', COUNT(*) FROM production.productsubcategory
UNION ALL SELECT 'production.productinventory', COUNT(*) FROM production.productinventory
ORDER BY table_name;