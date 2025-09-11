-- =====================================================
-- Final fixes to complete the database
-- =====================================================

-- First, ensure we have enough employees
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
FROM generate_series(101, 500)
WHERE NOT EXISTS (
    SELECT 1 FROM humanresources.employee WHERE businessentityid = generate_series
)
ON CONFLICT DO NOTHING;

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
)
ON CONFLICT DO NOTHING;

-- Fix salesperson records (make sure they reference existing employees)
DELETE FROM sales.salesperson WHERE businessentityid NOT IN (SELECT businessentityid FROM humanresources.employee);

INSERT INTO sales.salesperson (businessentityid, territoryid, salesquota, bonus, commissionpct, salesytd, saleslastyear)
SELECT 
    e.businessentityid,
    (e.businessentityid % 10) + 1,
    50000 + (e.businessentityid * 1000),
    1000 + (e.businessentityid * 100),
    0.012 + (e.businessentityid % 10) * 0.001,
    10000 + (e.businessentityid * 500),
    8000 + (e.businessentityid * 400)
FROM humanresources.employee e
WHERE e.businessentityid BETWEEN 1 AND 50
AND NOT EXISTS (
    SELECT 1 FROM sales.salesperson sp WHERE sp.businessentityid = e.businessentityid
)
ON CONFLICT DO NOTHING;

-- Now populate purchase orders with valid employee IDs
DELETE FROM purchasing.purchaseorderdetail;
DELETE FROM purchasing.purchaseorderheader;

INSERT INTO purchasing.purchaseorderheader (employeeid, vendorid, orderdate, shipdate, subtotal, taxamt, freight)
SELECT 
    e.businessentityid,
    v.businessentityid,
    CURRENT_DATE - (INTERVAL '1 day' * (ROW_NUMBER() OVER (ORDER BY e.businessentityid, v.businessentityid))),
    CURRENT_DATE - (INTERVAL '1 day' * (ROW_NUMBER() OVER (ORDER BY e.businessentityid, v.businessentityid) - 7)),
    1000 + (e.businessentityid * 10) + (v.businessentityid % 100),
    (1000 + (e.businessentityid * 10) + (v.businessentityid % 100)) * 0.08,
    50 + (v.businessentityid % 100)
FROM (SELECT businessentityid FROM humanresources.employee WHERE businessentityid <= 20) e
CROSS JOIN (SELECT businessentityid FROM purchasing.vendor LIMIT 10) v
LIMIT 200;

-- Populate purchase order details
INSERT INTO purchasing.purchaseorderdetail (purchaseorderid, duedate, orderqty, productid, unitprice, receivedqty, rejectedqty)
SELECT 
    po.purchaseorderid,
    po.orderdate + INTERVAL '30 days',
    (po.purchaseorderid % 20) + 1,
    p.productid,
    p.listprice * 0.6,
    (po.purchaseorderid % 20) + 1,
    0
FROM purchasing.purchaseorderheader po
CROSS JOIN LATERAL (
    SELECT productid, listprice 
    FROM production.product 
    WHERE productid <= 100
    ORDER BY RANDOM() 
    LIMIT 3
) p;

-- Update employee department history with all employees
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

-- Add employee pay history for all employees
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

-- Add stores with valid salesperson IDs
DELETE FROM sales.store;

INSERT INTO sales.store (businessentityid, name, salespersonid)
SELECT 
    3000 + generate_series,
    CASE 
        WHEN generate_series % 5 = 0 THEN 'Bike World'
        WHEN generate_series % 5 = 1 THEN 'Cycling Goods'
        WHEN generate_series % 5 = 2 THEN 'Adventure Cycles'
        WHEN generate_series % 5 = 3 THEN 'Sports Store'
        ELSE 'Outdoor Equipment'
    END || ' #' || generate_series,
    (SELECT businessentityid FROM sales.salesperson ORDER BY RANDOM() LIMIT 1)
FROM generate_series(1, 50);

-- Update sales orders with valid salesperson IDs
UPDATE sales.salesorderheader soh
SET salespersonid = sp.businessentityid
FROM (
    SELECT businessentityid 
    FROM sales.salesperson 
    ORDER BY businessentityid
    LIMIT 1
) sp
WHERE soh.salespersonid IS NULL 
   OR soh.salespersonid NOT IN (SELECT businessentityid FROM sales.salesperson);

-- Create more realistic product vendor relationships
DELETE FROM purchasing.productvendor;

INSERT INTO purchasing.productvendor (productid, businessentityid, averageleadtime, standardprice, minorderqty, maxorderqty, unitmeasurecode)
SELECT DISTINCT
    p.productid,
    v.businessentityid,
    (p.productid % 30) + 5,
    p.listprice * (0.5 + (v.businessentityid % 5) * 0.1),
    GREATEST(1, p.productid % 10),
    GREATEST(100, (p.productid % 100) * 10),
    'EA '
FROM production.product p
CROSS JOIN purchasing.vendor v
WHERE p.productid <= 50 
  AND v.businessentityid <= 1510
ON CONFLICT DO NOTHING;

-- Add work order routing for production
CREATE TABLE IF NOT EXISTS production.workorderrouting (
    workorderid INTEGER NOT NULL,
    productid INTEGER NOT NULL,
    operationsequence SMALLINT NOT NULL,
    locationid INTEGER NOT NULL,
    scheduledstartdate TIMESTAMP NOT NULL,
    scheduledenddate TIMESTAMP NOT NULL,
    actualstartdate TIMESTAMP,
    actualenddate TIMESTAMP,
    actualresourcehrs DECIMAL(9,4),
    plannedcost DECIMAL(19,4) NOT NULL,
    actualcost DECIMAL(19,4),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (workorderid, productid, operationsequence),
    FOREIGN KEY (workorderid) REFERENCES production.workorder(workorderid),
    FOREIGN KEY (locationid) REFERENCES production.location(locationid)
);

-- Populate work order routing
INSERT INTO production.workorderrouting (workorderid, productid, operationsequence, locationid, scheduledstartdate, scheduledenddate, plannedcost)
SELECT 
    wo.workorderid,
    wo.productid,
    seq.seq,
    (wo.workorderid % 13) + 1,
    wo.startdate + (seq.seq * INTERVAL '1 hour'),
    wo.startdate + ((seq.seq + 1) * INTERVAL '1 hour'),
    25.00 + (wo.workorderid % 100)
FROM production.workorder wo
CROSS JOIN (SELECT generate_series AS seq FROM generate_series(1, 3)) seq
WHERE wo.workorderid <= 100
ON CONFLICT DO NOTHING;

-- Create a comprehensive view for business intelligence
CREATE OR REPLACE VIEW sales.vsalesanalysis AS
SELECT 
    soh.salesorderid,
    soh.orderdate,
    soh.duedate,
    soh.shipdate,
    soh.status,
    soh.subtotal,
    soh.taxamt,
    soh.freight,
    soh.totaldue,
    c.customerid,
    st.name AS territory,
    st.countryregioncode,
    sp.businessentityid AS salespersonid,
    p.firstname || ' ' || p.lastname AS salesperson_name,
    sp.salesquota,
    sp.salesytd
FROM sales.salesorderheader soh
JOIN sales.customer c ON soh.customerid = c.customerid
LEFT JOIN sales.salesterritory st ON soh.territoryid = st.territoryid
LEFT JOIN sales.salesperson sp ON soh.salespersonid = sp.businessentityid
LEFT JOIN person.person p ON sp.businessentityid = p.businessentityid;

-- Create inventory tracking view
CREATE OR REPLACE VIEW production.vinventorystatus AS
SELECT 
    p.productid,
    p.name AS productname,
    p.productnumber,
    pc.name AS category,
    psc.name AS subcategory,
    pi.quantity AS available_quantity,
    pi.safetystocklevel,
    p.reorderpoint,
    CASE 
        WHEN pi.quantity < pi.safetystocklevel THEN 'CRITICAL'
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
         pi.quantity, pi.safetystocklevel, p.reorderpoint, l.name;

-- Final verification
SELECT 
    'Database Fully Configured' as status,
    (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')) as total_tables,
    (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY') as total_foreign_keys,
    (SELECT COUNT(*) FROM information_schema.views WHERE table_schema NOT IN ('pg_catalog', 'information_schema')) as total_views,
    (SELECT COUNT(*) FROM humanresources.employee) as total_employees,
    (SELECT COUNT(*) FROM sales.salesorderheader) as total_orders,
    (SELECT COUNT(*) FROM purchasing.purchaseorderheader) as total_purchase_orders,
    (SELECT COUNT(*) FROM purchasing.vendor) as total_vendors,
    (SELECT COUNT(*) FROM sales.salesperson) as total_salespersons,
    (SELECT COUNT(*) FROM sales.store) as total_stores;

-- Show final schema structure
SELECT 
    table_schema,
    COUNT(*) FILTER (WHERE table_type = 'BASE TABLE') as tables,
    COUNT(*) FILTER (WHERE table_type = 'VIEW') as views
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
GROUP BY table_schema
ORDER BY table_schema;