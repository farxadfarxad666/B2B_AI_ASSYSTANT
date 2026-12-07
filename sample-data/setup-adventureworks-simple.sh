#!/bin/bash

echo "Setting up simple AdventureWorks database..."

# Connect and create basic AdventureWorks schema
docker exec -i adventureworks-postgres psql -U postgres -d adventureworks2019 << 'EOF'
-- Drop existing schemas if they exist
DROP SCHEMA IF EXISTS person CASCADE;
DROP SCHEMA IF EXISTS sales CASCADE;
DROP SCHEMA IF EXISTS production CASCADE;
DROP SCHEMA IF EXISTS humanresources CASCADE;
DROP SCHEMA IF EXISTS purchasing CASCADE;

-- Create schemas
CREATE SCHEMA person;
CREATE SCHEMA sales;
CREATE SCHEMA production;
CREATE SCHEMA humanresources;
CREATE SCHEMA purchasing;

-- Create Person.Person table
CREATE TABLE person.person (
    businessentityid SERIAL PRIMARY KEY,
    persontype VARCHAR(2) NOT NULL DEFAULT 'IN',
    namestyle BOOLEAN DEFAULT FALSE,
    title VARCHAR(8),
    firstname VARCHAR(50) NOT NULL,
    middlename VARCHAR(50),
    lastname VARCHAR(50) NOT NULL,
    suffix VARCHAR(10),
    emailpromotion INTEGER DEFAULT 0,
    additionalcontactinfo TEXT,
    demographics TEXT,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Sales.SalesOrderHeader table
CREATE TABLE sales.salesorderheader (
    salesorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT DEFAULT 0,
    orderdate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duedate TIMESTAMP,
    shipdate TIMESTAMP,
    status SMALLINT DEFAULT 1,
    onlineorderflag BOOLEAN DEFAULT TRUE,
    salesordernumber VARCHAR(25) UNIQUE,
    customerid INTEGER,
    salespersonid INTEGER,
    territoryid INTEGER,
    billtoaddressid INTEGER,
    shiptoaddressid INTEGER,
    shipmethodid INTEGER,
    subtotal DECIMAL(19,4) DEFAULT 0.00,
    taxamt DECIMAL(19,4) DEFAULT 0.00,
    freight DECIMAL(19,4) DEFAULT 0.00,
    totaldue DECIMAL(19,4) DEFAULT 0.00,
    comment TEXT,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Sales.SalesOrderDetail table
CREATE TABLE sales.salesorderdetail (
    salesorderid INTEGER NOT NULL,
    salesorderdetailid SERIAL PRIMARY KEY,
    carriertrackingnumber VARCHAR(25),
    orderqty SMALLINT NOT NULL,
    productid INTEGER NOT NULL,
    specialofferid INTEGER NOT NULL DEFAULT 1,
    unitprice DECIMAL(19,4) NOT NULL,
    unitpricediscount DECIMAL(19,4) DEFAULT 0.00,
    linetotal DECIMAL(38,6),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Production.Product table
CREATE TABLE production.product (
    productid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    productnumber VARCHAR(25) NOT NULL UNIQUE,
    makeflag BOOLEAN DEFAULT TRUE,
    finishedgoodsflag BOOLEAN DEFAULT TRUE,
    color VARCHAR(15),
    safetystocklevel SMALLINT NOT NULL DEFAULT 100,
    reorderpoint SMALLINT NOT NULL DEFAULT 200,
    standardcost DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    listprice DECIMAL(19,4) NOT NULL DEFAULT 0.00,
    size VARCHAR(5),
    sizeunitmeasurecode VARCHAR(3),
    weightunitmeasurecode VARCHAR(3),
    weight DECIMAL(8,2),
    daystomanufacture INTEGER NOT NULL DEFAULT 0,
    productline VARCHAR(2),
    class VARCHAR(2),
    style VARCHAR(2),
    productsubcategoryid INTEGER,
    productmodelid INTEGER,
    sellstartdate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    sellenddate TIMESTAMP,
    discontinueddate TIMESTAMP,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Sales.Customer table
CREATE TABLE sales.customer (
    customerid SERIAL PRIMARY KEY,
    personid INTEGER,
    storeid INTEGER,
    territoryid INTEGER,
    accountnumber VARCHAR(10) UNIQUE,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT INTO person.person (persontype, firstname, middlename, lastname, title) VALUES
('IN', 'John', 'A', 'Doe', 'Mr.'),
('IN', 'Jane', 'B', 'Smith', 'Ms.'),
('EM', 'Robert', 'C', 'Johnson', 'Mr.'),
('SC', 'Alice', 'D', 'Williams', 'Mrs.'),
('IN', 'Charlie', 'E', 'Brown', 'Mr.'),
('IN', 'Diana', 'F', 'Davis', 'Ms.'),
('EM', 'Edward', 'G', 'Miller', 'Mr.'),
('SC', 'Fiona', 'H', 'Wilson', 'Mrs.'),
('IN', 'George', 'I', 'Moore', 'Mr.'),
('IN', 'Helen', 'J', 'Taylor', 'Ms.');

INSERT INTO production.product (name, productnumber, color, safetystocklevel, reorderpoint, standardcost, listprice) VALUES
('Mountain-100 Black, 38', 'BK-M82B-38', 'Black', 100, 200, 1059.31, 3374.99),
('Mountain-100 Silver, 38', 'BK-M82S-38', 'Silver', 100, 200, 1059.31, 3374.99),
('Road-150 Red, 62', 'BK-R93R-62', 'Red', 75, 150, 2171.29, 3578.27),
('Road-150 Red, 44', 'BK-R93R-44', 'Red', 75, 150, 2171.29, 3578.27),
('Touring-1000 Blue, 60', 'BK-T79U-60', 'Blue', 50, 100, 1481.92, 2384.07),
('Mountain-200 Black, 38', 'BK-M68B-38', 'Black', 100, 200, 1251.98, 2294.99),
('Road-250 Red, 44', 'BK-R50R-44', 'Red', 75, 150, 1518.79, 2443.35),
('Touring-2000 Blue, 60', 'BK-T44U-60', 'Blue', 50, 100, 755.11, 1214.85),
('Mountain-300 Black, 38', 'BK-M47B-38', 'Black', 100, 200, 598.44, 1079.99),
('Road-350-W Yellow, 48', 'BK-R68Y-48', 'Yellow', 75, 150, 1082.51, 1700.99);

INSERT INTO sales.customer (personid, territoryid, accountnumber) VALUES
(1, 1, 'AW00000001'),
(2, 2, 'AW00000002'),
(3, 3, 'AW00000003'),
(4, 4, 'AW00000004'),
(5, 5, 'AW00000005'),
(6, 1, 'AW00000006'),
(7, 2, 'AW00000007'),
(8, 3, 'AW00000008'),
(9, 4, 'AW00000009'),
(10, 5, 'AW00000010');

INSERT INTO sales.salesorderheader (salesordernumber, customerid, subtotal, taxamt, freight, totaldue, orderdate) VALUES
('SO43659', 1, 20565.62, 1971.50, 616.50, 23153.62, '2024-07-01'),
('SO43660', 2, 1294.25, 124.24, 38.90, 1457.39, '2024-07-02'),
('SO43661', 3, 32726.48, 3153.74, 985.58, 36865.80, '2024-07-03'),
('SO43662', 4, 28832.52, 2775.15, 867.22, 32474.89, '2024-07-04'),
('SO43663', 5, 472.43, 45.42, 14.20, 532.05, '2024-07-05'),
('SO43664', 6, 15432.10, 1482.89, 463.45, 17378.44, '2024-07-06'),
('SO43665', 7, 8934.56, 858.92, 268.54, 10062.02, '2024-07-07'),
('SO43666', 8, 5647.23, 542.85, 169.67, 6359.75, '2024-07-08'),
('SO43667', 9, 12890.34, 1239.43, 387.41, 14517.18, '2024-07-09'),
('SO43668', 10, 3456.78, 332.15, 103.82, 3892.75, '2024-07-10');

INSERT INTO sales.salesorderdetail (salesorderid, orderqty, productid, unitprice, linetotal) VALUES
(1, 1, 1, 3374.99, 3374.99),
(1, 2, 2, 3374.99, 6749.98),
(1, 1, 3, 3578.27, 3578.27),
(2, 3, 4, 3578.27, 10734.81),
(2, 1, 5, 2384.07, 2384.07),
(3, 2, 6, 2294.99, 4589.98),
(3, 1, 7, 2443.35, 2443.35),
(4, 4, 8, 1214.85, 4859.40),
(4, 2, 9, 1079.99, 2159.98),
(5, 1, 10, 1700.99, 1700.99);

-- Create indexes for better performance
CREATE INDEX idx_person_lastname ON person.person(lastname);
CREATE INDEX idx_salesorderheader_customerid ON sales.salesorderheader(customerid);
CREATE INDEX idx_salesorderheader_orderdate ON sales.salesorderheader(orderdate);
CREATE INDEX idx_salesorderdetail_productid ON sales.salesorderdetail(productid);
CREATE INDEX idx_product_name ON production.product(name);

-- Create some useful views
CREATE VIEW sales.vw_salesorder_summary AS
SELECT 
    soh.salesorderid,
    soh.salesordernumber,
    soh.orderdate,
    soh.subtotal,
    soh.taxamt,
    soh.freight,
    soh.totaldue,
    c.accountnumber,
    p.firstname + ' ' + p.lastname as customer_name
FROM sales.salesorderheader soh
LEFT JOIN sales.customer c ON soh.customerid = c.customerid
LEFT JOIN person.person p ON c.personid = p.businessentityid;

-- Grant permissions
GRANT USAGE ON SCHEMA person TO postgres;
GRANT USAGE ON SCHEMA sales TO postgres;
GRANT USAGE ON SCHEMA production TO postgres;
GRANT USAGE ON SCHEMA humanresources TO postgres;
GRANT USAGE ON SCHEMA purchasing TO postgres;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA person TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA sales TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA production TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA person TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA sales TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA production TO postgres;

COMMIT;
EOF

echo "AdventureWorks database setup completed!"
echo "Testing connection..."

# Test the setup
docker exec -i adventureworks-postgres psql -U postgres -d adventureworks2019 -c "
SELECT 'Person count: ' || COUNT(*) FROM person.person;
SELECT 'Product count: ' || COUNT(*) FROM production.product;
SELECT 'Sales order count: ' || COUNT(*) FROM sales.salesorderheader;
SELECT 'Customer count: ' || COUNT(*) FROM sales.customer;
"