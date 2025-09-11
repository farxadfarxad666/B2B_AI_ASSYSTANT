-- =====================================================
-- Complete Database Setup - Final Version
-- Creates all missing records in correct order
-- =====================================================

-- Step 1: Create person records first (they are the parent)
INSERT INTO person.person (businessentityid, persontype, firstname, lastname, modifieddate)
SELECT 
    generate_series,
    'EM',  -- Employee type
    CASE 
        WHEN generate_series % 2 = 0 THEN 
            (ARRAY['James', 'John', 'Robert', 'Michael', 'William', 'David', 'Richard', 'Joseph', 'Thomas', 'Charles'])[((generate_series % 10) + 1)]
        ELSE 
            (ARRAY['Mary', 'Patricia', 'Jennifer', 'Linda', 'Elizabeth', 'Barbara', 'Susan', 'Jessica', 'Sarah', 'Karen'])[((generate_series % 10) + 1)]
    END as firstname,
    (ARRAY['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez'])[((generate_series % 10) + 1)] || generate_series as lastname,
    CURRENT_TIMESTAMP
FROM generate_series(2, 500)
WHERE NOT EXISTS (
    SELECT 1 FROM person.person WHERE businessentityid = generate_series
);

-- Step 2: Now create employee records
INSERT INTO humanresources.employee (businessentityid, nationalidnumber, loginid, jobtitle, birthdate, maritalstatus, gender, hiredate)
SELECT 
    generate_series,
    'NID' || LPAD(generate_series::text, 9, '0'),
    'adventure-works\employee' || generate_series,
    CASE 
        WHEN generate_series % 10 = 0 THEN 'Chief Executive Officer'
        WHEN generate_series % 10 = 1 THEN 'Vice President'
        WHEN generate_series % 10 = 2 THEN 'Engineering Manager'
        WHEN generate_series % 10 = 3 THEN 'Senior Tool Designer'
        WHEN generate_series % 10 = 4 THEN 'Design Engineer'
        WHEN generate_series % 10 = 5 THEN 'Research and Development Manager'
        WHEN generate_series % 10 = 6 THEN 'Marketing Manager'
        WHEN generate_series % 10 = 7 THEN 'Production Supervisor'
        WHEN generate_series % 10 = 8 THEN 'Marketing Assistant'
        ELSE 'Production Technician'
    END,
    DATE '1960-01-01' + (generate_series * INTERVAL '100 days'),
    CASE WHEN generate_series % 2 = 0 THEN 'M' ELSE 'S' END,
    CASE WHEN generate_series % 2 = 0 THEN 'M' ELSE 'F' END,
    DATE '2000-01-01' + (generate_series * INTERVAL '10 days')
FROM generate_series(2, 500)
WHERE NOT EXISTS (
    SELECT 1 FROM humanresources.employee WHERE businessentityid = generate_series
);

-- Step 3: Create salespersons
DELETE FROM sales.salesperson;
INSERT INTO sales.salesperson (businessentityid, territoryid, salesquota, bonus, commissionpct, salesytd, saleslastyear)
SELECT 
    businessentityid,
    (businessentityid % 10) + 1,
    75000 + (businessentityid * 500),
    2000 + (businessentityid * 50),
    0.015 + (businessentityid % 5) * 0.002,
    15000 + (businessentityid * 1000),
    12000 + (businessentityid * 800)
FROM humanresources.employee
WHERE businessentityid <= 30;

-- Step 4: Purchase Orders with valid employees
DELETE FROM purchasing.purchaseorderdetail;
DELETE FROM purchasing.purchaseorderheader;

INSERT INTO purchasing.purchaseorderheader (employeeid, vendorid, orderdate, shipdate, subtotal, taxamt, freight)
SELECT 
    e.businessentityid,
    v.businessentityid,
    CURRENT_DATE - ((row_num) || ' days')::INTERVAL,
    CURRENT_DATE - ((row_num - 7) || ' days')::INTERVAL,
    500 + (row_num * 50),
    (500 + (row_num * 50)) * 0.08,
    25 + (row_num % 75)
FROM (
    SELECT businessentityid, ROW_NUMBER() OVER (ORDER BY businessentityid) as emp_row
    FROM humanresources.employee 
    WHERE businessentityid <= 20
) e
CROSS JOIN (
    SELECT businessentityid, ROW_NUMBER() OVER (ORDER BY businessentityid) as vendor_row
    FROM purchasing.vendor 
    ORDER BY businessentityid 
    LIMIT 10
) v
CROSS JOIN LATERAL (
    SELECT (emp_row - 1) * 10 + vendor_row as row_num
) rn
WHERE row_num <= 200;

-- Step 5: Purchase Order Details
INSERT INTO purchasing.purchaseorderdetail (purchaseorderid, duedate, orderqty, productid, unitprice, receivedqty, rejectedqty)
SELECT 
    po.purchaseorderid,
    po.orderdate + INTERVAL '30 days',
    5 + (po.purchaseorderid % 15),
    ((po.purchaseorderid * 7) % 400) + 1,
    25.00 + (po.purchaseorderid % 75),
    5 + (po.purchaseorderid % 15),
    CASE WHEN po.purchaseorderid % 10 = 0 THEN 1 ELSE 0 END
FROM purchasing.purchaseorderheader po;

-- Step 6: Sales Orders
DELETE FROM sales.salesorderdetail;
DELETE FROM sales.salesorderheader;

INSERT INTO sales.salesorderheader (
    orderdate, duedate, shipdate, status, onlineorderflag, 
    customerid, salespersonid, territoryid, 
    subtotal, taxamt, freight
)
SELECT 
    CURRENT_DATE - ((row_num) || ' days')::INTERVAL as orderdate,
    CURRENT_DATE - ((row_num - 10) || ' days')::INTERVAL as duedate,
    CURRENT_DATE - ((row_num - 5) || ' days')::INTERVAL as shipdate,
    CASE 
        WHEN row_num % 4 = 0 THEN 1
        WHEN row_num % 4 = 1 THEN 2
        WHEN row_num % 4 = 2 THEN 3
        ELSE 5
    END as status,
    CASE WHEN row_num % 2 = 0 THEN true ELSE false END as onlineorderflag,
    c.customerid,
    sp.businessentityid as salespersonid,
    sp.territoryid,
    1000 + (row_num * 100) as subtotal,
    (1000 + (row_num * 100)) * 0.08 as taxamt,
    50 + (row_num % 100) as freight
FROM (
    SELECT customerid, ROW_NUMBER() OVER (ORDER BY customerid) as cust_row
    FROM sales.customer 
    ORDER BY customerid 
    LIMIT 100
) c
CROSS JOIN (
    SELECT businessentityid, territoryid, ROW_NUMBER() OVER (ORDER BY businessentityid) as sp_row
    FROM sales.salesperson 
    ORDER BY businessentityid 
    LIMIT 4
) sp
CROSS JOIN LATERAL (
    SELECT (cust_row - 1) * 4 + sp_row as row_num
) rn
WHERE row_num <= 400;

-- Step 7: Sales Order Details
INSERT INTO sales.salesorderdetail (
    salesorderid, orderqty, productid, specialofferid, 
    unitprice, unitpricediscount
)
SELECT 
    soh.salesorderid,
    (soh.salesorderid % 10) + 1 as orderqty,
    p.productid,
    1 as specialofferid,  -- Default special offer
    p.listprice as unitprice,
    0 as unitpricediscount
FROM sales.salesorderheader soh
CROSS JOIN LATERAL (
    SELECT productid, listprice 
    FROM production.product 
    WHERE productid <= 200
      AND listprice > 0
    ORDER BY (soh.salesorderid * 7 + productid) % 1000  -- Pseudo-random but consistent
    LIMIT 3
) p;

-- Step 8: Update totals
UPDATE sales.salesorderheader soh
SET subtotal = COALESCE((
    SELECT SUM(orderqty * unitprice * (1 - unitpricediscount))
    FROM sales.salesorderdetail sod
    WHERE sod.salesorderid = soh.salesorderid
), 0);

UPDATE sales.salesorderheader
SET totaldue = subtotal + taxamt + freight;

-- Step 9: Employee Department History for all employees
INSERT INTO humanresources.employeedepartmenthistory (businessentityid, departmentid, shiftid, startdate)
SELECT 
    e.businessentityid,
    (e.businessentityid % 16) + 1,
    (e.businessentityid % 3) + 1,
    e.hiredate
FROM humanresources.employee e
WHERE NOT EXISTS (
    SELECT 1 
    FROM humanresources.employeedepartmenthistory edh 
    WHERE edh.businessentityid = e.businessentityid
)
ON CONFLICT DO NOTHING;

-- Step 10: Employee Pay History
INSERT INTO humanresources.employeepayhistory (businessentityid, ratechangedate, rate, payfrequency)
SELECT 
    e.businessentityid,
    e.hiredate,
    CASE 
        WHEN e.jobtitle LIKE '%Chief%' THEN 150.00 + (e.businessentityid % 50)
        WHEN e.jobtitle LIKE '%Vice President%' THEN 120.00 + (e.businessentityid % 40)
        WHEN e.jobtitle LIKE '%Manager%' THEN 80.00 + (e.businessentityid % 30)
        WHEN e.jobtitle LIKE '%Senior%' THEN 60.00 + (e.businessentityid % 20)
        ELSE 30.00 + (e.businessentityid % 15)
    END,
    CASE WHEN e.businessentityid % 2 = 0 THEN 1 ELSE 2 END
FROM humanresources.employee e
WHERE NOT EXISTS (
    SELECT 1 FROM humanresources.employeepayhistory eph 
    WHERE eph.businessentityid = e.businessentityid
)
ON CONFLICT DO NOTHING;

-- =====================================================
-- Verification Queries
-- =====================================================

-- Summary of all data
SELECT 
    'FINAL DATABASE STATUS' as report,
    (SELECT COUNT(*) FROM humanresources.employee) as employees,
    (SELECT COUNT(*) FROM person.person) as persons,
    (SELECT COUNT(*) FROM sales.salesorderheader) as sales_orders,
    (SELECT COUNT(*) FROM sales.salesorderdetail) as order_lines,
    (SELECT COUNT(*) FROM purchasing.purchaseorderheader) as purchase_orders,
    (SELECT COUNT(*) FROM purchasing.purchaseorderdetail) as po_lines,
    (SELECT COUNT(*) FROM sales.salesperson) as salespersons,
    (SELECT COUNT(*) FROM production.product) as products;

-- Test complex query with all relationships
SELECT 
    'Employee-Department-Sales Test' as test,
    COUNT(DISTINCT e.businessentityid) as total_employees,
    COUNT(DISTINCT d.departmentid) as total_departments,
    COUNT(DISTINCT soh.salesorderid) as total_orders,
    SUM(soh.totaldue) as total_sales_amount
FROM humanresources.employee e
JOIN humanresources.employeedepartmenthistory edh ON e.businessentityid = edh.businessentityid
JOIN humanresources.department d ON edh.departmentid = d.departmentid
LEFT JOIN sales.salesperson sp ON e.businessentityid = sp.businessentityid
LEFT JOIN sales.salesorderheader soh ON sp.businessentityid = soh.salespersonid
WHERE edh.enddate IS NULL;

-- Department employee distribution test
SELECT 
    d.name as department,
    COUNT(DISTINCT edh.businessentityid) as employee_count,
    STRING_AGG(DISTINCT e.jobtitle, ', ' ORDER BY e.jobtitle) as job_titles
FROM humanresources.department d
LEFT JOIN humanresources.employeedepartmenthistory edh ON d.departmentid = edh.departmentid
LEFT JOIN humanresources.employee e ON edh.businessentityid = e.businessentityid
WHERE edh.enddate IS NULL OR edh.enddate IS NULL
GROUP BY d.departmentid, d.name
ORDER BY d.departmentid
LIMIT 5;