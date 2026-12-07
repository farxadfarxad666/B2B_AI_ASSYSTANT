-- Create a sample AdventureWorks-style dataset for testing
-- This creates the main business entities with realistic relationships

BEGIN;

-- Create schemas
CREATE SCHEMA IF NOT EXISTS production;
CREATE SCHEMA IF NOT EXISTS sales;
CREATE SCHEMA IF NOT EXISTS person;

-- Product Categories
CREATE TABLE production.productcategory (
    productcategoryid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product Subcategories
CREATE TABLE production.productsubcategory (
    productsubcategoryid SERIAL PRIMARY KEY,
    productcategoryid INTEGER NOT NULL,
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (productcategoryid) REFERENCES production.productcategory(productcategoryid)
);

-- Products
CREATE TABLE production.product (
    productid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    productnumber VARCHAR(25) NOT NULL UNIQUE,
    makeflag BOOLEAN DEFAULT FALSE,
    finishedgoodsflag BOOLEAN DEFAULT TRUE,
    color VARCHAR(15),
    safetystocklevel SMALLINT NOT NULL,
    reorderpoint SMALLINT NOT NULL,
    standardcost DECIMAL(19,4) NOT NULL,
    listprice DECIMAL(19,4) NOT NULL,
    size VARCHAR(5),
    weight DECIMAL(8,2),
    productsubcategoryid INTEGER,
    productmodelid INTEGER,
    sellstartdate TIMESTAMP NOT NULL,
    sellenddate TIMESTAMP,
    discontinueddate TIMESTAMP,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (productsubcategoryid) REFERENCES production.productsubcategory(productsubcategoryid)
);

-- Customers
CREATE TABLE sales.customer (
    customerid SERIAL PRIMARY KEY,
    personid INTEGER,
    storeid INTEGER,
    territoryid INTEGER,
    accountnumber VARCHAR(10) NOT NULL UNIQUE,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sales Territory
CREATE TABLE sales.salesterritory (
    territoryid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    countryregioncode VARCHAR(3) NOT NULL,
    group_name VARCHAR(50) NOT NULL,
    salesytd DECIMAL(19,4) DEFAULT 0.00,
    saleslastyear DECIMAL(19,4) DEFAULT 0.00,
    costytd DECIMAL(19,4) DEFAULT 0.00,
    costlastyear DECIMAL(19,4) DEFAULT 0.00,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sales Order Header
CREATE TABLE sales.salesorderheader (
    salesorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT DEFAULT 0,
    orderdate TIMESTAMP NOT NULL,
    duedate TIMESTAMP NOT NULL,
    shipdate TIMESTAMP,
    status SMALLINT NOT NULL DEFAULT 1,
    onlineorderflag BOOLEAN DEFAULT TRUE,
    salesordernumber VARCHAR(25) NOT NULL UNIQUE,
    purchaseordernumber VARCHAR(25),
    accountnumber VARCHAR(15),
    customerid INTEGER NOT NULL,
    salespersonid INTEGER,
    territoryid INTEGER,
    billtoaddressid INTEGER NOT NULL,
    shiptoaddressid INTEGER NOT NULL,
    shipmethodid INTEGER NOT NULL,
    creditcardid INTEGER,
    subtotal DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    taxamt DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    freight DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    totaldue DECIMAL(19,4) NOT NULL,
    comment VARCHAR(128),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customerid) REFERENCES sales.customer(customerid),
    FOREIGN KEY (territoryid) REFERENCES sales.salesterritory(territoryid)
);

-- Sales Order Detail
CREATE TABLE sales.salesorderdetail (
    salesorderid INTEGER NOT NULL,
    salesorderdetailid SERIAL,
    carriertrackingnumber VARCHAR(25),
    orderqty SMALLINT NOT NULL,
    productid INTEGER NOT NULL,
    specialofferid INTEGER NOT NULL DEFAULT 1,
    unitprice DECIMAL(19,4) NOT NULL,
    unitpricediscount DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    linetotal DECIMAL(38,6) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (salesorderid, salesorderdetailid),
    FOREIGN KEY (salesorderid) REFERENCES sales.salesorderheader(salesorderid),
    FOREIGN KEY (productid) REFERENCES production.product(productid)
);

-- Person
CREATE TABLE person.person (
    businessentityid SERIAL PRIMARY KEY,
    persontype CHAR(2) NOT NULL,
    namestyle BOOLEAN DEFAULT FALSE,
    title VARCHAR(8),
    firstname VARCHAR(50) NOT NULL,
    middlename VARCHAR(50),
    lastname VARCHAR(50) NOT NULL,
    suffix VARCHAR(10),
    emailpromotion INTEGER DEFAULT 0,
    additionalcontactinfo XML,
    demographics XML,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Email Address
CREATE TABLE person.emailaddress (
    businessentityid INTEGER NOT NULL,
    emailaddressid SERIAL,
    emailaddress VARCHAR(50),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, emailaddressid),
    FOREIGN KEY (businessentityid) REFERENCES person.person(businessentityid)
);

-- Insert sample data

-- Product Categories
INSERT INTO production.productcategory (name) VALUES 
('Bikes'), ('Components'), ('Clothing'), ('Accessories');

-- Product Subcategories
INSERT INTO production.productsubcategory (productcategoryid, name) VALUES 
(1, 'Mountain Bikes'), (1, 'Road Bikes'), (1, 'Touring Bikes'),
(2, 'Handlebars'), (2, 'Bottom Brackets'), (2, 'Brakes'),
(3, 'Bib-Shorts'), (3, 'Caps'), (3, 'Gloves'),
(4, 'Bike Racks'), (4, 'Bike Stands'), (4, 'Bottles and Cages');

-- Sales Territories
INSERT INTO sales.salesterritory (name, countryregioncode, group_name, salesytd, saleslastyear) VALUES 
('Northwest', 'US', 'North America', 7887186.7882, 3298694.4938),
('Northeast', 'US', 'North America', 2402176.8476, 3607148.9371),
('Central', 'US', 'North America', 3072175.118, 3205014.0767),
('Southwest', 'US', 'North America', 10510853.8739, 5366575.7098),
('Southeast', 'US', 'North America', 2538667.2515, 3925071.4318),
('Canada', 'CA', 'North America', 6771829.1376, 5693988.86),
('France', 'FR', 'Europe', 4772398.3078, 2396539.7601),
('Germany', 'DE', 'Europe', 3805202.3478, 1307949.7917),
('Australia', 'AU', 'Pacific', 5977814.9154, 2278548.9776),
('United Kingdom', 'GB', 'Europe', 5012905.3656, 1635823.3967);

-- Sample Products
INSERT INTO production.product (name, productnumber, standardcost, listprice, sellstartdate, productsubcategoryid) VALUES 
('Mountain-100 Black, 38', 'BK-M82B-38', 1059.31, 3374.99, '2008-04-30', 1),
('Mountain-100 Black, 42', 'BK-M82B-42', 1059.31, 3374.99, '2008-04-30', 1),
('Mountain-100 Black, 44', 'BK-M82B-44', 1059.31, 3374.99, '2008-04-30', 1),
('Mountain-100 Silver, 38', 'BK-M82S-38', 1059.31, 3374.99, '2008-04-30', 1),
('Mountain-100 Silver, 42', 'BK-M82S-42', 1059.31, 3374.99, '2008-04-30', 1),
('Road-150 Red, 62', 'BK-R93R-62', 2171.2942, 3578.27, '2008-04-30', 2),
('Road-150 Red, 44', 'BK-R93R-44', 2171.2942, 3578.27, '2008-04-30', 2),
('Road-150 Red, 48', 'BK-R93R-48', 2171.2942, 3578.27, '2008-04-30', 2),
('Road-150 Red, 52', 'BK-R93R-52', 2171.2942, 3578.27, '2008-04-30', 2),
('Road-150 Red, 56', 'BK-R93R-56', 2171.2942, 3578.27, '2008-04-30', 2);

-- Sample People
INSERT INTO person.person (persontype, firstname, lastname) VALUES 
('SC', 'Catherine', 'Abel'),
('SC', 'Kim', 'Abercrombie'),
('SC', 'Humberto', 'Acevedo'),
('SC', 'Pilar', 'Ackerman'),
('SC', 'Frances', 'Adams'),
('IN', 'Margaret', 'Smith'),
('IN', 'Isaac', 'Zvagelsky'),
('EM', 'John', 'Evans'),
('EM', 'Mary', 'Gibson'),
('EM', 'Jill', 'Williams');

-- Email Addresses
INSERT INTO person.emailaddress (businessentityid, emailaddress) VALUES 
(1, 'catherine.abel@adventure-works.com'),
(2, 'kim.abercrombie@adventure-works.com'),
(3, 'humberto.acevedo@adventure-works.com'),
(4, 'pilar.ackerman@adventure-works.com'),
(5, 'frances.adams@adventure-works.com'),
(6, 'margaret.smith@adventure-works.com'),
(7, 'isaac.zvagelsky@adventure-works.com'),
(8, 'john.evans@adventure-works.com'),
(9, 'mary.gibson@adventure-works.com'),
(10, 'jill.williams@adventure-works.com');

-- Sample Customers
INSERT INTO sales.customer (personid, territoryid, accountnumber) VALUES 
(1, 1, 'AW00000001'),
(2, 1, 'AW00000002'),
(3, 1, 'AW00000003'),
(4, 1, 'AW00000004'),
(5, 1, 'AW00000005'),
(6, 2, 'AW00000006'),
(7, 2, 'AW00000007'),
(8, 3, 'AW00000008'),
(9, 3, 'AW00000009'),
(10, 4, 'AW00000010');

-- Sample Sales Orders
INSERT INTO sales.salesorderheader (orderdate, duedate, customerid, territoryid, billtoaddressid, shiptoaddressid, shipmethodid, subtotal, taxamt, freight, totaldue, salesordernumber) VALUES 
('2011-05-31', '2011-06-12', 1, 1, 1, 1, 5, 20565.6206, 1971.5149, 616.0984, 23153.2339, 'SO43659'),
('2011-05-31', '2011-06-12', 2, 1, 2, 2, 5, 1294.2529, 124.2483, 38.8276, 1457.3288, 'SO43660'),
('2011-05-31', '2011-06-12', 3, 1, 3, 3, 5, 32726.4786, 3153.7696, 985.553, 36865.8012, 'SO43661'),
('2011-05-31', '2011-06-12', 4, 1, 4, 4, 5, 28832.5289, 2775.1646, 867.2389, 32474.9324, 'SO43662'),
('2011-05-31', '2011-06-12', 5, 1, 5, 5, 5, 16158.6961, 1552.2681, 485.0133, 18196.9775, 'SO43663'),
('2011-06-01', '2011-06-13', 6, 2, 6, 6, 5, 5694.8564, 547.4462, 171.0769, 6413.3795, 'SO43664'),
('2011-06-01', '2011-06-13', 7, 2, 7, 7, 5, 25667.9409, 2467.1585, 771.238, 28906.3374, 'SO43665'),
('2011-06-01', '2011-06-13', 8, 3, 8, 8, 5, 63686.2708, 6128.3822, 1914.5073, 71729.1603, 'SO43666'),
('2011-06-01', '2011-06-13', 9, 3, 9, 9, 5, 4825.7644, 463.6478, 144.9229, 5434.3351, 'SO43667'),
('2011-06-01', '2011-06-13', 10, 4, 10, 10, 5, 9843.6195, 946.4267, 295.7544, 11085.8006, 'SO43668');

-- Sample Order Details
INSERT INTO sales.salesorderdetail (salesorderid, orderqty, productid, unitprice, linetotal) VALUES 
(1, 1, 1, 3374.99, 3374.99),
(1, 4, 2, 3374.99, 13499.96),
(1, 2, 3, 3374.99, 6749.98),
(2, 1, 4, 3374.99, 3374.99),
(3, 3, 5, 3374.99, 10124.97),
(3, 2, 6, 3578.27, 7156.54),
(4, 1, 7, 3578.27, 3578.27),
(4, 3, 8, 3578.27, 10734.81),
(5, 2, 9, 3578.27, 7156.54),
(5, 1, 10, 3578.27, 3578.27);

COMMIT;

-- Create some useful views for business intelligence
CREATE VIEW sales.v_salesummary AS
SELECT 
    t.name as territory_name,
    t.group_name,
    COUNT(soh.salesorderid) as order_count,
    SUM(soh.totaldue) as total_sales,
    AVG(soh.totaldue) as avg_order_value,
    COUNT(DISTINCT soh.customerid) as unique_customers
FROM sales.salesterritory t
LEFT JOIN sales.salesorderheader soh ON t.territoryid = soh.territoryid
GROUP BY t.territoryid, t.name, t.group_name
ORDER BY total_sales DESC;

CREATE VIEW sales.v_productperformance AS
SELECT 
    p.productid,
    p.name as product_name,
    p.productnumber,
    pc.name as category,
    ps.name as subcategory,
    COUNT(sod.salesorderdetailid) as times_ordered,
    SUM(sod.orderqty) as total_quantity,
    SUM(sod.linetotal) as total_revenue,
    AVG(sod.unitprice) as avg_unit_price
FROM production.product p
JOIN production.productsubcategory ps ON p.productsubcategoryid = ps.productsubcategoryid
JOIN production.productcategory pc ON ps.productcategoryid = pc.productcategoryid
LEFT JOIN sales.salesorderdetail sod ON p.productid = sod.productid
GROUP BY p.productid, p.name, p.productnumber, pc.name, ps.name
ORDER BY total_revenue DESC;

-- Create indexes for better performance
CREATE INDEX idx_salesorderheader_customerid ON sales.salesorderheader(customerid);
CREATE INDEX idx_salesorderheader_orderdate ON sales.salesorderheader(orderdate);
CREATE INDEX idx_salesorderdetail_productid ON sales.salesorderdetail(productid);
CREATE INDEX idx_person_lastname_firstname ON person.person(lastname, firstname);

-- Grant permissions
GRANT USAGE ON SCHEMA production TO adventureworks;
GRANT USAGE ON SCHEMA sales TO adventureworks;
GRANT USAGE ON SCHEMA person TO adventureworks;
GRANT SELECT ON ALL TABLES IN SCHEMA production TO adventureworks;
GRANT SELECT ON ALL TABLES IN SCHEMA sales TO adventureworks;
GRANT SELECT ON ALL TABLES IN SCHEMA person TO adventureworks;