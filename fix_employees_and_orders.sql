-- =====================================================
-- Fix missing employees and complete database setup
-- =====================================================

-- Add missing employees (IDs 101-500 don't work, we need IDs 2-100)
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
FROM generate_series(2, 500) -- Start from 2 since 1 already exists
WHERE NOT EXISTS (
    SELECT 1 FROM humanresources.employee WHERE businessentityid = generate_series
);

-- Ensure all employees have person records
INSERT INTO person.person (businessentityid, persontype, firstname, lastname, modifieddate)
SELECT 
    e.businessentityid,
    'EM',
    CASE 
        WHEN e.gender = 'M' THEN 
            (ARRAY['James', 'John', 'Robert', 'Michael', 'William', 'David', 'Richard', 'Joseph', 'Thomas', 'Charles'])[((e.businessentityid % 10) + 1)]
        ELSE 
            (ARRAY['Mary', 'Patricia', 'Jennifer', 'Linda', 'Elizabeth', 'Barbara', 'Susan', 'Jessica', 'Sarah', 'Karen'])[((e.businessentityid % 10) + 1)]
    END,
    (ARRAY['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez'])[((e.businessentityid % 10) + 1)] || e.businessentityid,
    CURRENT_TIMESTAMP
FROM humanresources.employee e
WHERE NOT EXISTS (
    SELECT 1 FROM person.person p WHERE p.businessentityid = e.businessentityid
);

-- Update salesperson table with valid employees
TRUNCATE TABLE sales.salesperson CASCADE;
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
WHERE businessentityid <= 30;  -- Create 30 salespersons

-- Now populate purchase orders with valid employee IDs
TRUNCATE TABLE purchasing.purchaseorderdetail CASCADE;
TRUNCATE TABLE purchasing.purchaseorderheader CASCADE;

INSERT INTO purchasing.purchaseorderheader (employeeid, vendorid, orderdate, shipdate, subtotal, taxamt, freight)
SELECT 
    e.businessentityid,
    v.businessentityid,
    CURRENT_DATE - ((ROW_NUMBER() OVER (ORDER BY e.businessentityid, v.businessentityid)) || ' days')::INTERVAL,
    CURRENT_DATE - ((ROW_NUMBER() OVER (ORDER BY e.businessentityid, v.businessentityid) - 7) || ' days')::INTERVAL,
    500 + (ROW_NUMBER() OVER () * 50),
    (500 + (ROW_NUMBER() OVER () * 50)) * 0.08,
    25 + (ROW_NUMBER() OVER () % 75)
FROM (SELECT businessentityid FROM humanresources.employee WHERE businessentityid <= 10) e
CROSS JOIN (SELECT businessentityid FROM purchasing.vendor ORDER BY businessentityid LIMIT 20) v
LIMIT 200;

-- Add purchase order details
INSERT INTO purchasing.purchaseorderdetail (purchaseorderid, duedate, orderqty, productid, unitprice, receivedqty, rejectedqty)
SELECT 
    po.purchaseorderid,
    po.orderdate + INTERVAL '30 days',
    5 + (po.purchaseorderid % 15),
    ((po.purchaseorderid * 7) % 400) + 1,  -- Ensure valid product IDs
    25.00 + (po.purchaseorderid % 75),
    5 + (po.purchaseorderid % 15),
    CASE WHEN po.purchaseorderid % 10 = 0 THEN 1 ELSE 0 END  -- Some rejected items
FROM purchasing.purchaseorderheader po;

-- Recreate sales orders with proper data
TRUNCATE TABLE sales.salesorderdetail CASCADE;
TRUNCATE TABLE sales.salesorderheader CASCADE;

-- Insert sales order headers
INSERT INTO sales.salesorderheader (
    orderdate, duedate, shipdate, status, onlineorderflag, 
    customerid, salespersonid, territoryid, 
    subtotal, taxamt, freight
)
SELECT 
    CURRENT_DATE - ((ROW_NUMBER() OVER ()) || ' days')::INTERVAL as orderdate,
    CURRENT_DATE - ((ROW_NUMBER() OVER () - 10) || ' days')::INTERVAL as duedate,
    CURRENT_DATE - ((ROW_NUMBER() OVER () - 5) || ' days')::INTERVAL as shipdate,
    CASE 
        WHEN ROW_NUMBER() OVER () % 4 = 0 THEN 1  -- Pending
        WHEN ROW_NUMBER() OVER () % 4 = 1 THEN 2  -- Approved
        WHEN ROW_NUMBER() OVER () % 4 = 2 THEN 3  -- Backordered
        ELSE 5  -- Shipped
    END as status,
    CASE WHEN ROW_NUMBER() OVER () % 2 = 0 THEN true ELSE false END as onlineorderflag,
    c.customerid,
    sp.businessentityid as salespersonid,
    sp.territoryid,
    1000 + (ROW_NUMBER() OVER () * 100) as subtotal,
    (1000 + (ROW_NUMBER() OVER () * 100)) * 0.08 as taxamt,
    50 + (ROW_NUMBER() OVER () % 100) as freight
FROM (SELECT customerid FROM sales.customer ORDER BY customerid LIMIT 200) c
CROSS JOIN (SELECT businessentityid, territoryid FROM sales.salesperson ORDER BY businessentityid LIMIT 2) sp
LIMIT 400;

-- Add sales order details
INSERT INTO sales.salesorderdetail (
    salesorderid, orderqty, productid, specialofferid, 
    unitprice, unitpricediscount
)
SELECT 
    soh.salesorderid,
    (soh.salesorderid % 10) + 1 as orderqty,
    p.productid,
    COALESCE(so.specialofferid, 1) as specialofferid,
    p.listprice as unitprice,
    COALESCE(so.discountpct, 0) as unitpricediscount
FROM sales.salesorderheader soh
CROSS JOIN LATERAL (
    SELECT productid, listprice 
    FROM production.product 
    WHERE productid <= 200
    ORDER BY RANDOM() 
    LIMIT 3
) p
LEFT JOIN LATERAL (
    SELECT specialofferid, discountpct
    FROM sales.specialoffer
    WHERE startdate <= soh.orderdate 
      AND enddate >= soh.orderdate
    ORDER BY RANDOM()
    LIMIT 1
) so ON true;

-- Update totals in sales order header
UPDATE sales.salesorderheader soh
SET subtotal = COALESCE((
    SELECT SUM(orderqty * unitprice * (1 - unitpricediscount))
    FROM sales.salesorderdetail sod
    WHERE sod.salesorderid = soh.salesorderid
), 0),
totaldue = subtotal + taxamt + freight;

-- Add employee department history for new employees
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
);

-- Add pay history for new employees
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
);

-- Final comprehensive summary
SELECT 
    'DATABASE COMPLETE' as status,
    (SELECT COUNT(*) FROM humanresources.employee) as employees,
    (SELECT COUNT(*) FROM sales.salesorderheader) as sales_orders,
    (SELECT COUNT(*) FROM sales.salesorderdetail) as order_lines,
    (SELECT COUNT(*) FROM purchasing.purchaseorderheader) as purchase_orders,
    (SELECT COUNT(*) FROM purchasing.purchaseorderdetail) as po_lines,
    (SELECT COUNT(*) FROM sales.salesperson) as salespersons,
    (SELECT COUNT(*) FROM production.product) as products,
    (SELECT COUNT(*) FROM purchasing.vendor) as vendors;

-- Show sample data relationships
SELECT 
    'Sample Employee-Department-Sales Relationship' as description,
    e.businessentityid,
    p.firstname || ' ' || p.lastname as employee_name,
    e.jobtitle,
    d.name as department,
    sp.salesquota,
    COUNT(DISTINCT soh.salesorderid) as orders_handled
FROM humanresources.employee e
JOIN person.person p ON e.businessentityid = p.businessentityid
JOIN humanresources.employeedepartmenthistory edh ON e.businessentityid = edh.businessentityid
JOIN humanresources.department d ON edh.departmentid = d.departmentid
LEFT JOIN sales.salesperson sp ON e.businessentityid = sp.businessentityid
LEFT JOIN sales.salesorderheader soh ON sp.businessentityid = soh.salespersonid
WHERE edh.enddate IS NULL
  AND e.businessentityid <= 10
GROUP BY e.businessentityid, p.firstname, p.lastname, e.jobtitle, d.name, sp.salesquota
ORDER BY e.businessentityid;