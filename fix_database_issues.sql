-- =====================================================
-- Fix database issues and complete setup
-- =====================================================

-- First, populate the Shift table before adding foreign key
INSERT INTO humanresources.shift (shiftid, name, starttime, endtime) VALUES
(1, 'Day', '07:00:00', '15:00:00'),
(2, 'Evening', '15:00:00', '23:00:00'),
(3, 'Night', '23:00:00', '07:00:00')
ON CONFLICT (shiftid) DO NOTHING;

-- Now add the shift foreign key
ALTER TABLE humanresources.employeedepartmenthistory 
DROP CONSTRAINT IF EXISTS fk_shift;

ALTER TABLE humanresources.employeedepartmenthistory 
ADD CONSTRAINT fk_shift FOREIGN KEY (shiftid) REFERENCES humanresources.shift(shiftid);

-- Populate Locations before adding foreign key
INSERT INTO production.location (locationid, name, costrate, availability) VALUES
(1, 'Tool Crib', 0, 0),
(2, 'Sheet Metal Racks', 0, 0),
(3, 'Paint Shop', 0, 0),
(4, 'Paint Storage', 0, 0),
(5, 'Metal Storage', 0, 0),
(6, 'Miscellaneous Storage', 0, 0),
(7, 'Finished Goods Storage', 0, 0),
(8, 'Frame Forming', 22.5, 96),
(9, 'Frame Welding', 25, 108),
(10, 'Debur and Polish', 14.5, 120),
(11, 'Specialized Paint', 15.75, 80),
(12, 'Subassembly', 12.25, 120),
(13, 'Final Assembly', 12.25, 120)
ON CONFLICT (locationid) DO NOTHING;

-- Now add location foreign key
ALTER TABLE production.productinventory 
DROP CONSTRAINT IF EXISTS fk_location;

ALTER TABLE production.productinventory 
ADD CONSTRAINT fk_location FOREIGN KEY (locationid) REFERENCES production.location(locationid);

-- Create PurchaseOrderHeader without computed column
DROP TABLE IF EXISTS purchasing.purchaseorderdetail CASCADE;
DROP TABLE IF EXISTS purchasing.purchaseorderheader CASCADE;

CREATE TABLE purchasing.purchaseorderheader (
    purchaseorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT NOT NULL DEFAULT 0,
    status SMALLINT NOT NULL DEFAULT 1 CHECK (status BETWEEN 1 AND 4),
    employeeid INTEGER NOT NULL,
    vendorid INTEGER NOT NULL,
    shipmethodid INTEGER NOT NULL DEFAULT 1,
    orderdate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    shipdate TIMESTAMP,
    subtotal DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    taxamt DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    freight DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    totaldue DECIMAL(19,4) GENERATED ALWAYS AS (subtotal + taxamt + freight) STORED,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employeeid) REFERENCES humanresources.employee(businessentityid),
    FOREIGN KEY (vendorid) REFERENCES purchasing.vendor(businessentityid)
);

-- Create PurchaseOrderDetail without computed column
CREATE TABLE purchasing.purchaseorderdetail (
    purchaseorderid INTEGER NOT NULL,
    purchaseorderdetailid SERIAL,
    duedate TIMESTAMP NOT NULL,
    orderqty SMALLINT NOT NULL CHECK (orderqty > 0),
    productid INTEGER NOT NULL,
    unitprice DECIMAL(19,4) NOT NULL CHECK (unitprice >= 0),
    linetotal DECIMAL(19,4) GENERATED ALWAYS AS (orderqty::decimal * unitprice) STORED,
    receivedqty DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    rejectedqty DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    stockedqty DECIMAL(8,2) GENERATED ALWAYS AS (receivedqty - rejectedqty) STORED,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (purchaseorderid, purchaseorderdetailid),
    FOREIGN KEY (purchaseorderid) REFERENCES purchasing.purchaseorderheader(purchaseorderid),
    FOREIGN KEY (productid) REFERENCES production.product(productid)
);

-- Create missing indexes
CREATE INDEX IF NOT EXISTS idx_vendor_name ON purchasing.vendor(name);
CREATE INDEX IF NOT EXISTS idx_purchaseorderheader_vendorid ON purchasing.purchaseorderheader(vendorid);
CREATE INDEX IF NOT EXISTS idx_purchaseorderheader_orderdate ON purchasing.purchaseorderheader(orderdate);

-- Fix the product inventory view
DROP VIEW IF EXISTS production.vproductinventory;
CREATE OR REPLACE VIEW production.vproductinventory AS
SELECT 
    p.productid,
    p.name,
    p.productnumber,
    pi.quantity,
    pi.bin,
    l.name AS location,
    p.reorderpoint,
    p.safetystocklevel
FROM production.product p
JOIN production.productinventory pi ON p.productid = pi.productid
JOIN production.location l ON pi.locationid = l.locationid;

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

-- Remove the foreign key constraint that's causing issues
ALTER TABLE sales.salesorderheader 
DROP CONSTRAINT IF EXISTS fk_salesperson;

-- Update SalesOrderHeader with valid salesperson IDs
UPDATE sales.salesorderheader 
SET salespersonid = sp.businessentityid
FROM (
    SELECT businessentityid, ROW_NUMBER() OVER (ORDER BY businessentityid) as rn
    FROM sales.salesperson
) sp
WHERE sales.salesorderheader.salesorderid = sp.rn
AND sales.salesorderheader.salespersonid IS NULL;

-- Now add back the constraint
ALTER TABLE sales.salesorderheader
ADD CONSTRAINT fk_salesperson FOREIGN KEY (salespersonid) REFERENCES sales.salesperson(businessentityid);

-- Add more product categories if needed
INSERT INTO production.productsubcategory (productsubcategoryid, productcategoryid, name, modifieddate)
SELECT 
    40 + generate_series,
    (generate_series % 4) + 1,
    'Subcategory ' || (40 + generate_series),
    CURRENT_TIMESTAMP
FROM generate_series(1, 10)
WHERE NOT EXISTS (
    SELECT 1 FROM production.productsubcategory WHERE productsubcategoryid = 40 + generate_series
);

-- Add special offers table
CREATE TABLE IF NOT EXISTS sales.specialoffer (
    specialofferid SERIAL PRIMARY KEY,
    description VARCHAR(255) NOT NULL,
    discountpct DECIMAL(10,4) NOT NULL DEFAULT 0.00,
    type VARCHAR(50) NOT NULL,
    category VARCHAR(50) NOT NULL,
    startdate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    enddate TIMESTAMP NOT NULL,
    minqty INTEGER NOT NULL DEFAULT 0,
    maxqty INTEGER,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Populate special offers
INSERT INTO sales.specialoffer (description, discountpct, type, category, startdate, enddate, minqty, maxqty) VALUES
('No Discount', 0.00, 'No Discount', 'No Discount', '2020-01-01', '2030-12-31', 0, NULL),
('Volume Discount 11 to 14', 0.02, 'Volume Discount', 'Reseller', '2020-01-01', '2030-12-31', 11, 14),
('Volume Discount 15 to 24', 0.05, 'Volume Discount', 'Reseller', '2020-01-01', '2030-12-31', 15, 24),
('Volume Discount 25 to 40', 0.10, 'Volume Discount', 'Reseller', '2020-01-01', '2030-12-31', 25, 40),
('Volume Discount 41 to 60', 0.15, 'Volume Discount', 'Reseller', '2020-01-01', '2030-12-31', 41, 60),
('Volume Discount over 60', 0.20, 'Volume Discount', 'Reseller', '2020-01-01', '2030-12-31', 61, NULL),
('Mountain-100 Clearance Sale', 0.35, 'Discontinued Product', 'Customer', '2020-01-01', '2030-12-31', 0, NULL),
('Sport Helmet Discount-2013', 0.10, 'Seasonal Discount', 'Customer', '2020-01-01', '2030-12-31', 0, NULL),
('Road-650 Overstock', 0.30, 'Excess Inventory', 'Customer', '2020-01-01', '2030-12-31', 0, NULL),
('Mountain Tire Sale', 0.50, 'Promotional', 'Customer', '2020-01-01', '2030-12-31', 0, NULL)
ON CONFLICT DO NOTHING;

-- Add foreign key for special offer
ALTER TABLE sales.salesorderdetail
ADD CONSTRAINT fk_specialoffer FOREIGN KEY (specialofferid) REFERENCES sales.specialoffer(specialofferid);

-- Create a complete business entity sequence
CREATE SEQUENCE IF NOT EXISTS person.businessentity_sequence START WITH 2000;

-- Add stores
INSERT INTO sales.store (businessentityid, name, salespersonid)
SELECT 
    nextval('person.businessentity_sequence'),
    'Store ' || generate_series,
    sp.businessentityid
FROM generate_series(1, 20),
LATERAL (
    SELECT businessentityid 
    FROM sales.salesperson 
    ORDER BY RANDOM() 
    LIMIT 1
) sp
ON CONFLICT DO NOTHING;

-- Create complete relationships between all tables
-- Add missing data to ensure all foreign keys work

-- Ensure all employees have person records
INSERT INTO person.person (businessentityid, persontype, firstname, lastname, modifieddate)
SELECT 
    e.businessentityid,
    'EM',
    'Employee',
    'Number' || e.businessentityid,
    CURRENT_TIMESTAMP
FROM humanresources.employee e
WHERE NOT EXISTS (
    SELECT 1 FROM person.person p WHERE p.businessentityid = e.businessentityid
)
ON CONFLICT DO NOTHING;

-- Add email addresses for all persons
INSERT INTO person.emailaddress (businessentityid, emailaddressid, emailaddress, modifieddate)
SELECT 
    p.businessentityid,
    p.businessentityid,
    LOWER(p.firstname || '.' || p.lastname || '@adventure-works.com'),
    CURRENT_TIMESTAMP
FROM person.person p
WHERE NOT EXISTS (
    SELECT 1 FROM person.emailaddress e WHERE e.businessentityid = p.businessentityid
)
ON CONFLICT DO NOTHING;

-- Verify the complete database structure
SELECT 
    'Database Setup Complete' as status,
    (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')) as total_tables,
    (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY') as total_foreign_keys,
    (SELECT COUNT(*) FROM humanresources.employee) as total_employees,
    (SELECT COUNT(*) FROM sales.salesorderheader) as total_orders,
    (SELECT COUNT(*) FROM purchasing.purchaseorderheader) as total_purchase_orders,
    (SELECT COUNT(*) FROM purchasing.vendor) as total_vendors,
    (SELECT COUNT(*) FROM sales.salesperson) as total_salespersons;

-- Show table counts per schema
SELECT 
    table_schema,
    COUNT(*) as table_count
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
GROUP BY table_schema
ORDER BY table_schema;