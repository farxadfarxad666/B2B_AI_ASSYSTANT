-- =====================================================
-- Complete AdventureWorks Database Schema
-- Creates a fully functional business database
-- =====================================================

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =====================================================
-- PURCHASING SCHEMA - Missing tables
-- =====================================================

-- Create Vendor table
CREATE TABLE IF NOT EXISTS purchasing.vendor (
    businessentityid INTEGER PRIMARY KEY,
    accountnumber VARCHAR(15) NOT NULL,
    name VARCHAR(50) NOT NULL,
    creditrating SMALLINT NOT NULL CHECK (creditrating >= 1 AND creditrating <= 5),
    preferredvendorstatus BOOLEAN NOT NULL DEFAULT false,
    activeflag BOOLEAN NOT NULL DEFAULT true,
    purchasingwebserviceurl VARCHAR(1024),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create ProductVendor junction table
CREATE TABLE IF NOT EXISTS purchasing.productvendor (
    productid INTEGER NOT NULL,
    businessentityid INTEGER NOT NULL,
    averageleadtime INTEGER NOT NULL CHECK (averageleadtime >= 1),
    standardprice DECIMAL(19,4) NOT NULL CHECK (standardprice > 0),
    lastreceiptcost DECIMAL(19,4),
    lastreceiptdate DATE,
    minorderqty INTEGER NOT NULL CHECK (minorderqty >= 1),
    maxorderqty INTEGER NOT NULL CHECK (maxorderqty >= 1),
    onorderqty INTEGER,
    unitmeasurecode CHAR(3) NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (productid, businessentityid),
    FOREIGN KEY (productid) REFERENCES production.product(productid),
    FOREIGN KEY (businessentityid) REFERENCES purchasing.vendor(businessentityid)
);

-- Create PurchaseOrderHeader table
CREATE TABLE IF NOT EXISTS purchasing.purchaseorderheader (
    purchaseorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT NOT NULL DEFAULT 0,
    status SMALLINT NOT NULL DEFAULT 1 CHECK (status BETWEEN 1 AND 4), -- 1=Pending, 2=Approved, 3=Rejected, 4=Complete
    employeeid INTEGER NOT NULL,
    vendorid INTEGER NOT NULL,
    shipmethodid INTEGER NOT NULL DEFAULT 1,
    orderdate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    shipdate TIMESTAMP,
    subtotal DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    taxamt DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    freight DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    totaldue AS (subtotal + taxamt + freight) STORED,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employeeid) REFERENCES humanresources.employee(businessentityid),
    FOREIGN KEY (vendorid) REFERENCES purchasing.vendor(businessentityid)
);

-- Create PurchaseOrderDetail table
CREATE TABLE IF NOT EXISTS purchasing.purchaseorderdetail (
    purchaseorderid INTEGER NOT NULL,
    purchaseorderdetailid SERIAL,
    duedate TIMESTAMP NOT NULL,
    orderqty SMALLINT NOT NULL CHECK (orderqty > 0),
    productid INTEGER NOT NULL,
    unitprice DECIMAL(19,4) NOT NULL CHECK (unitprice >= 0),
    linetotal AS (orderqty * unitprice) STORED,
    receivedqty DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    rejectedqty DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    stockedqty AS (receivedqty - rejectedqty) STORED,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (purchaseorderid, purchaseorderdetailid),
    FOREIGN KEY (purchaseorderid) REFERENCES purchasing.purchaseorderheader(purchaseorderid),
    FOREIGN KEY (productid) REFERENCES production.product(productid)
);

-- =====================================================
-- HUMANRESOURCES SCHEMA - Additional tables
-- =====================================================

-- Create Shift table
CREATE TABLE IF NOT EXISTS humanresources.shift (
    shiftid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    starttime TIME NOT NULL,
    endtime TIME NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Update employeedepartmenthistory with shift foreign key
ALTER TABLE humanresources.employeedepartmenthistory 
ADD CONSTRAINT fk_shift FOREIGN KEY (shiftid) REFERENCES humanresources.shift(shiftid);

-- Create EmployeePayHistory table
CREATE TABLE IF NOT EXISTS humanresources.employeepayhistory (
    businessentityid INTEGER NOT NULL,
    ratechangedate TIMESTAMP NOT NULL,
    rate DECIMAL(19,4) NOT NULL CHECK (rate > 0),
    payfrequency SMALLINT NOT NULL CHECK (payfrequency IN (1, 2)), -- 1=Monthly, 2=Biweekly
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, ratechangedate),
    FOREIGN KEY (businessentityid) REFERENCES humanresources.employee(businessentityid)
);

-- =====================================================
-- PRODUCTION SCHEMA - Additional tables
-- =====================================================

-- Create WorkOrder table
CREATE TABLE IF NOT EXISTS production.workorder (
    workorderid SERIAL PRIMARY KEY,
    productid INTEGER NOT NULL,
    orderqty INTEGER NOT NULL CHECK (orderqty > 0),
    stockedqty INTEGER NOT NULL DEFAULT 0,
    scrappedqty SMALLINT NOT NULL DEFAULT 0,
    startdate TIMESTAMP NOT NULL,
    enddate TIMESTAMP,
    duedate TIMESTAMP NOT NULL,
    scrapreasonid SMALLINT,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (productid) REFERENCES production.product(productid)
);

-- Create BillOfMaterials table
CREATE TABLE IF NOT EXISTS production.billofmaterials (
    billofmaterialsid SERIAL PRIMARY KEY,
    productassemblyid INTEGER,
    componentid INTEGER NOT NULL,
    startdate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    enddate TIMESTAMP,
    unitmeasurecode CHAR(3) NOT NULL,
    bomlevel SMALLINT NOT NULL,
    perassemblyqty DECIMAL(8,2) NOT NULL DEFAULT 1.00,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (productassemblyid) REFERENCES production.product(productid),
    FOREIGN KEY (componentid) REFERENCES production.product(productid)
);

-- Create Location table for inventory
CREATE TABLE IF NOT EXISTS production.location (
    locationid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    costrate DECIMAL(10,4) NOT NULL DEFAULT 0.00,
    availability DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add location foreign key to ProductInventory
ALTER TABLE production.productinventory 
ADD COLUMN IF NOT EXISTS locationid INTEGER DEFAULT 1,
ADD CONSTRAINT fk_location FOREIGN KEY (locationid) REFERENCES production.location(locationid);

-- =====================================================
-- SALES SCHEMA - Additional tables
-- =====================================================

-- Create SalesPerson table
CREATE TABLE IF NOT EXISTS sales.salesperson (
    businessentityid INTEGER PRIMARY KEY,
    territoryid INTEGER,
    salesquota DECIMAL(19,4),
    bonus DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    commissionpct DECIMAL(10,4) NOT NULL DEFAULT 0.00,
    salesytd DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    saleslastyear DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (businessentityid) REFERENCES humanresources.employee(businessentityid),
    FOREIGN KEY (territoryid) REFERENCES sales.salesterritory(territoryid)
);

-- Create Store table
CREATE TABLE IF NOT EXISTS sales.store (
    businessentityid INTEGER PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    salespersonid INTEGER,
    demographics XML,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (salespersonid) REFERENCES sales.salesperson(businessentityid)
);

-- Create CreditCard table
CREATE TABLE IF NOT EXISTS sales.creditcard (
    creditcardid SERIAL PRIMARY KEY,
    cardtype VARCHAR(50) NOT NULL,
    cardnumber VARCHAR(25) NOT NULL,
    expmonth SMALLINT NOT NULL CHECK (expmonth BETWEEN 1 AND 12),
    expyear SMALLINT NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create SalesOrderHeaderSalesReason junction table
CREATE TABLE IF NOT EXISTS sales.salesorderheadersalesreason (
    salesorderid INTEGER NOT NULL,
    salesreasonid INTEGER NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (salesorderid, salesreasonid),
    FOREIGN KEY (salesorderid) REFERENCES sales.salesorderheader(salesorderid)
);

-- Create SalesReason table
CREATE TABLE IF NOT EXISTS sales.salesreason (
    salesreasonid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    reasontype VARCHAR(50) NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add foreign key for salesreason
ALTER TABLE sales.salesorderheadersalesreason
ADD CONSTRAINT fk_salesreason FOREIGN KEY (salesreasonid) REFERENCES sales.salesreason(salesreasonid);

-- =====================================================
-- Add missing columns to existing tables
-- =====================================================

-- Add missing columns to SalesOrderHeader
ALTER TABLE sales.salesorderheader 
ADD COLUMN IF NOT EXISTS salespersonid INTEGER,
ADD COLUMN IF NOT EXISTS creditcardid INTEGER,
ADD COLUMN IF NOT EXISTS currencyrateid INTEGER,
ADD COLUMN IF NOT EXISTS comment VARCHAR(128);

-- Add foreign keys for new columns
ALTER TABLE sales.salesorderheader
ADD CONSTRAINT fk_salesperson FOREIGN KEY (salespersonid) REFERENCES sales.salesperson(businessentityid),
ADD CONSTRAINT fk_creditcard FOREIGN KEY (creditcardid) REFERENCES sales.creditcard(creditcardid);

-- Add missing column to SalesOrderDetail
ALTER TABLE sales.salesorderdetail
ADD COLUMN IF NOT EXISTS specialofferid INTEGER DEFAULT 1;

-- =====================================================
-- Create indexes for better performance
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_product_name ON production.product(name);
CREATE INDEX IF NOT EXISTS idx_product_productnumber ON production.product(productnumber);
CREATE INDEX IF NOT EXISTS idx_customer_territoryid ON sales.customer(territoryid);
CREATE INDEX IF NOT EXISTS idx_salesorderheader_orderdate ON sales.salesorderheader(orderdate);
CREATE INDEX IF NOT EXISTS idx_salesorderheader_customerid ON sales.salesorderheader(customerid);
CREATE INDEX IF NOT EXISTS idx_salesorderdetail_productid ON sales.salesorderdetail(productid);
CREATE INDEX IF NOT EXISTS idx_person_lastname ON person.person(lastname);
CREATE INDEX IF NOT EXISTS idx_person_firstname ON person.person(firstname);
CREATE INDEX IF NOT EXISTS idx_employee_loginid ON humanresources.employee(loginid);
CREATE INDEX IF NOT EXISTS idx_vendor_name ON purchasing.vendor(name);
CREATE INDEX IF NOT EXISTS idx_purchaseorderheader_vendorid ON purchasing.purchaseorderheader(vendorid);
CREATE INDEX IF NOT EXISTS idx_purchaseorderheader_orderdate ON purchasing.purchaseorderheader(orderdate);

-- =====================================================
-- Create views for common queries
-- =====================================================

-- Employee details view
CREATE OR REPLACE VIEW humanresources.vemployeedepartment AS
SELECT 
    e.businessentityid,
    p.firstname,
    p.lastname,
    e.jobtitle,
    d.name AS department,
    d.groupname AS departmentgroup,
    edh.startdate
FROM humanresources.employee e
JOIN person.person p ON e.businessentityid = p.businessentityid
JOIN humanresources.employeedepartmenthistory edh ON e.businessentityid = edh.businessentityid
JOIN humanresources.department d ON edh.departmentid = d.departmentid
WHERE edh.enddate IS NULL;

-- Sales summary view
CREATE OR REPLACE VIEW sales.vsalespersonsalesbyfiscalyears AS
SELECT 
    sp.businessentityid,
    p.firstname,
    p.lastname,
    sp.salesytd,
    sp.saleslastyear,
    sp.salesquota,
    st.name AS territory
FROM sales.salesperson sp
JOIN person.person p ON sp.businessentityid = p.businessentityid
LEFT JOIN sales.salesterritory st ON sp.territoryid = st.territoryid;

-- Product inventory view
CREATE OR REPLACE VIEW production.vproductinventory AS
SELECT 
    p.productid,
    p.name,
    p.productnumber,
    pi.quantity,
    pi.bin,
    l.name AS location,
    pi.reorderpoint,
    pi.safetystocklevel
FROM production.product p
JOIN production.productinventory pi ON p.productid = pi.productid
JOIN production.location l ON pi.locationid = l.locationid;

-- =====================================================
-- Populate new tables with sample data
-- =====================================================

-- Populate Shifts
INSERT INTO humanresources.shift (name, starttime, endtime) VALUES
('Day', '07:00:00', '15:00:00'),
('Evening', '15:00:00', '23:00:00'),
('Night', '23:00:00', '07:00:00')
ON CONFLICT DO NOTHING;

-- Populate Locations
INSERT INTO production.location (name, costrate, availability) VALUES
('Tool Crib', 0, 0),
('Sheet Metal Racks', 0, 0),
('Paint Shop', 0, 0),
('Paint Storage', 0, 0),
('Metal Storage', 0, 0),
('Miscellaneous Storage', 0, 0),
('Finished Goods Storage', 0, 0),
('Frame Forming', 22.5, 96),
('Frame Welding', 25, 108),
('Debur and Polish', 14.5, 120),
('Specialized Paint', 15.75, 80),
('Subassembly', 12.25, 120),
('Final Assembly', 12.25, 120)
ON CONFLICT DO NOTHING;

-- Populate Vendors
INSERT INTO purchasing.vendor (businessentityid, accountnumber, name, creditrating, preferredvendorstatus) 
SELECT 
    1500 + generate_series,
    'VENDOR' || LPAD(generate_series::text, 4, '0'),
    'Vendor ' || generate_series,
    (generate_series % 5) + 1,
    (generate_series % 3 = 0)
FROM generate_series(1, 50)
ON CONFLICT DO NOTHING;

-- Populate Sales Reasons
INSERT INTO sales.salesreason (name, reasontype) VALUES
('Price', 'Other'),
('On Promotion', 'Promotion'),
('Magazine Advertisement', 'Marketing'),
('Television Advertisement', 'Marketing'),
('Manufacturer', 'Other'),
('Review', 'Other'),
('Demo Event', 'Marketing'),
('Sponsorship', 'Marketing'),
('Quality', 'Other'),
('Other', 'Other')
ON CONFLICT DO NOTHING;

-- Populate Credit Cards
INSERT INTO sales.creditcard (cardtype, cardnumber, expmonth, expyear) 
SELECT 
    CASE (generate_series % 4)
        WHEN 0 THEN 'Vista'
        WHEN 1 THEN 'Distinguish'
        WHEN 2 THEN 'SuperiorCard'
        ELSE 'ColonialVoice'
    END,
    '****-****-****-' || LPAD((1000 + generate_series)::text, 4, '0'),
    (generate_series % 12) + 1,
    2025 + (generate_series % 3)
FROM generate_series(1, 100)
ON CONFLICT DO NOTHING;

-- Populate SalesPerson (assign some employees as salespeople)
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
WHERE e.businessentityid <= 20
ON CONFLICT DO NOTHING;

-- Populate EmployeePayHistory
INSERT INTO humanresources.employeepayhistory (businessentityid, ratechangedate, rate, payfrequency)
SELECT 
    e.businessentityid,
    e.hiredate,
    25 + (e.businessentityid % 100) * 0.75,
    CASE WHEN e.businessentityid % 2 = 0 THEN 1 ELSE 2 END
FROM humanresources.employee e
ON CONFLICT DO NOTHING;

-- Populate ProductVendor relationships
INSERT INTO purchasing.productvendor (productid, businessentityid, averageleadtime, standardprice, minorderqty, maxorderqty, unitmeasurecode)
SELECT 
    p.productid,
    1500 + ((p.productid * 7) % 50) + 1,
    (p.productid % 30) + 5,
    p.listprice * 0.6,
    GREATEST(1, (p.productid % 10)),
    GREATEST(100, (p.productid % 100) * 10),
    'EA '
FROM production.product p
WHERE p.productid <= 100
ON CONFLICT DO NOTHING;

-- Populate Purchase Orders
INSERT INTO purchasing.purchaseorderheader (employeeid, vendorid, orderdate, shipdate, subtotal, taxamt, freight)
SELECT 
    (generate_series % 20) + 1,
    1500 + (generate_series % 50) + 1,
    CURRENT_DATE - INTERVAL '1 day' * generate_series,
    CURRENT_DATE - INTERVAL '1 day' * (generate_series - 7),
    1000 + (generate_series * 100),
    (1000 + (generate_series * 100)) * 0.08,
    50 + (generate_series % 100)
FROM generate_series(1, 200) 
ON CONFLICT DO NOTHING;

-- Populate Purchase Order Details
INSERT INTO purchasing.purchaseorderdetail (purchaseorderid, duedate, orderqty, productid, unitprice, receivedqty, rejectedqty)
SELECT 
    po.purchaseorderid,
    po.orderdate + INTERVAL '30 days',
    (po.purchaseorderid % 20) + 1,
    (po.purchaseorderid % 100) + 1,
    50 + (po.purchaseorderid % 100),
    (po.purchaseorderid % 20) + 1,
    0
FROM purchasing.purchaseorderheader po
WHERE po.purchaseorderid <= 200
ON CONFLICT DO NOTHING;

-- Populate Work Orders
INSERT INTO production.workorder (productid, orderqty, stockedqty, startdate, enddate, duedate)
SELECT 
    (generate_series % 100) + 1,
    10 + (generate_series % 50),
    10 + (generate_series % 50),
    CURRENT_DATE - INTERVAL '1 day' * generate_series,
    CURRENT_DATE - INTERVAL '1 day' * (generate_series - 5),
    CURRENT_DATE - INTERVAL '1 day' * (generate_series - 10)
FROM generate_series(1, 300)
ON CONFLICT DO NOTHING;

-- Populate Bill of Materials (product assemblies)
INSERT INTO production.billofmaterials (productassemblyid, componentid, startdate, unitmeasurecode, bomlevel, perassemblyqty)
SELECT 
    CASE WHEN p1.productid % 5 = 0 THEN p1.productid ELSE NULL END,
    p2.productid,
    CURRENT_DATE - INTERVAL '100 days',
    'EA ',
    CASE WHEN p1.productid % 5 = 0 THEN 1 ELSE 0 END,
    (p1.productid % 10) + 1
FROM production.product p1
CROSS JOIN production.product p2
WHERE p1.productid < 20 
AND p2.productid BETWEEN 21 AND 40
AND p1.productid % 5 = 0
ON CONFLICT DO NOTHING;

-- Update SalesOrderHeader with salesperson and credit card
UPDATE sales.salesorderheader 
SET salespersonid = (salesorderid % 20) + 1,
    creditcardid = (salesorderid % 100) + 1
WHERE salespersonid IS NULL;

-- Create sales reason relationships
INSERT INTO sales.salesorderheadersalesreason (salesorderid, salesreasonid)
SELECT 
    salesorderid,
    (salesorderid % 10) + 1
FROM sales.salesorderheader
WHERE salesorderid <= 100
ON CONFLICT DO NOTHING;

-- =====================================================
-- Verify the complete database structure
-- =====================================================

-- Count tables per schema
SELECT 
    table_schema,
    COUNT(*) as table_count
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
GROUP BY table_schema
ORDER BY table_schema;

-- Count foreign key relationships
SELECT COUNT(*) as total_foreign_keys
FROM information_schema.table_constraints
WHERE constraint_type = 'FOREIGN KEY';

-- Verify data population
SELECT 
    'Database Setup Complete' as status,
    (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')) as total_tables,
    (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY') as total_foreign_keys,
    (SELECT COUNT(*) FROM humanresources.employee) as total_employees,
    (SELECT COUNT(*) FROM sales.salesorderheader) as total_orders,
    (SELECT COUNT(*) FROM purchasing.purchaseorderheader) as total_purchase_orders;