#!/bin/bash

echo "🚀 Populating AdventureWorks database with comprehensive sample data..."

docker exec -i a6ed138bcd93 psql -U postgres -d adventureworks2019 << 'EOF'
-- Start transaction
BEGIN;

-- ==========================================
-- INSERT REFERENCE DATA
-- ==========================================

-- Address Types
INSERT INTO person.addresstype (name) VALUES
('Archive'),
('Billing'),
('Home'),
('Main Office'),
('Primary'),
('Shipping');

-- Contact Types  
INSERT INTO person.contacttype (name) VALUES
('Accounting Manager'),
('Assistant Sales Agent'),
('Assistant Sales Representative'),
('Coordinator Foreign Markets'),
('Export Administrator'),
('International Marketing Manager'),
('Marketing Assistant'),
('Marketing Manager'),
('Marketing Representative'),
('Order Administrator'),
('Owner'),
('Owner/Marketing Assistant'),
('Product Manager'),
('Purchasing Agent'),
('Purchasing Manager'),
('Regional Account Representative'),
('Sales Agent'),
('Sales Associate'),
('Sales Manager'),
('Sales Representative');

-- Sales Territories
INSERT INTO sales.salesterritory (name, countryregioncode, group_name, salesytd, saleslastyear) VALUES
('Northwest', 'US', 'North America', 7887186.7882, 3298694.4938),
('Northeast', 'US', 'North America', 2402176.8476, 3607148.9371),
('Central', 'US', 'North America', 3072175.118, 3205014.0767),
('Southwest', 'US', 'North America', 10510853.8739, 8814866.5142),
('Southeast', 'US', 'North America', 2538667.2515, 3925071.4318),
('Canada', 'CA', 'North America', 6771829.1376, 5693988.86),
('France', 'FR', 'Europe', 4772398.3078, 2396539.7601),
('Germany', 'DE', 'Europe', 3805202.3478, 1307949.7917),
('Australia', 'AU', 'Pacific', 5977814.9154, 2278548.9776),
('United Kingdom', 'GB', 'Europe', 5012905.3656, 1635823.3967);

-- State Provinces (sample)
INSERT INTO person.stateprovince (stateprovincecode, countryregioncode, isonlystateprovinceflag, name, territoryid) VALUES
('AB', 'CA', true, 'Alberta', 6),
('BC', 'BC', true, 'British Columbia', 6),
('ON', 'CA', true, 'Ontario', 6),
('WA', 'US', true, 'Washington', 1),
('OR', 'US', true, 'Oregon', 1),
('CA', 'US', true, 'California', 4),
('TX', 'US', true, 'Texas', 4),
('NY', 'US', true, 'New York', 2),
('FL', 'US', true, 'Florida', 5),
('IL', 'US', true, 'Illinois', 3);

-- Addresses
INSERT INTO person.address (addressline1, addressline2, city, stateprovinceid, postalcode) VALUES
('1970 Napa Ct.', NULL, 'Bothell', 4, '98011'),
('9833 Mt. Dias Blv.', NULL, 'Bothell', 4, '98011'),
('7484 Roundtree Drive', NULL, 'Bothell', 4, '98011'),
('9539 Glenside Dr', NULL, 'Bothell', 4, '98011'),
('1226 Shoe St.', NULL, 'Bothell', 4, '98011'),
('1399 Firestone Drive', NULL, 'Bothell', 4, '98011'),
('5672 Hale Dr.', NULL, 'Bothell', 4, '98011'),
('6387 Scenic Avenue', NULL, 'Bothell', 4, '98011'),
('8713 Yosemite Ct.', NULL, 'Bothell', 4, '98011'),
('250 Race Court', NULL, 'Bothell', 4, '98011'),
('1318 Lasalle Street', NULL, 'Bothell', 4, '98011'),
('5415 San Gabriel Dr.', NULL, 'Bothell', 4, '98011'),
('9265 La Paz', NULL, 'Bothell', 4, '98011'),
('8157 W. Book', NULL, 'Bothell', 4, '98011'),
('4912 La Vuelta', NULL, 'Bothell', 4, '98011');

-- Product Categories
INSERT INTO production.productcategory (name) VALUES
('Bikes'),
('Components'),
('Clothing'),
('Accessories');

-- Product Subcategories
INSERT INTO production.productsubcategory (productcategoryid, name) VALUES
(1, 'Mountain Bikes'),
(1, 'Road Bikes'),
(1, 'Touring Bikes'),
(2, 'Handlebars'),
(2, 'Bottom Brackets'),
(2, 'Brakes'),
(2, 'Chains'),
(2, 'Cranksets'),
(2, 'Derailleurs'),
(2, 'Forks'),
(2, 'Headsets'),
(2, 'Mountain Frames'),
(2, 'Pedals'),
(2, 'Road Frames'),
(2, 'Saddles'),
(2, 'Touring Frames'),
(2, 'Wheels'),
(3, 'Bib-Shorts'),
(3, 'Caps'),
(3, 'Gloves'),
(3, 'Jerseys'),
(3, 'Shorts'),
(3, 'Socks'),
(3, 'Tights'),
(3, 'Vests'),
(4, 'Bike Racks'),
(4, 'Bike Stands'),
(4, 'Bottles and Cages'),
(4, 'Cleaners'),
(4, 'Fenders'),
(4, 'Helmets'),
(4, 'Hydration Packs'),
(4, 'Lights'),
(4, 'Locks'),
(4, 'Panniers'),
(4, 'Pumps'),
(4, 'Tires and Tubes');

-- Product Models
INSERT INTO production.productmodel (name) VALUES
('Classic Vest'),
('Cycling Cap'),
('Half-Finger Gloves'),
('Hitch Rack - 4-Bike'),
('HL Mountain Frame'),
('Long-Sleeve Logo Jersey'),
('Men''s Bib-Shorts'),
('Mountain Bike Socks'),
('Mountain-100'),
('Mountain-200'),
('Mountain-300'),
('Mountain-400-W'),
('Mountain-500'),
('Racing Socks'),
('Road-150'),
('Road-250'),
('Road-350-W'),
('Road-450'),
('Road-550-W'),
('Road-650'),
('Short-Sleeve Classic Jersey'),
('Sport-100'),
('Touring-1000'),
('Touring-2000'),
('Touring-3000'),
('Women''s Tights');

-- ==========================================
-- INSERT PERSON DATA
-- ==========================================

-- People (Customers and Employees)
INSERT INTO person.person (persontype, namestyle, title, firstname, middlename, lastname, suffix, emailpromotion) VALUES
('IN', false, 'Ms.', 'Catherine', 'R.', 'Abel', NULL, 0),
('IN', false, 'Mr.', 'Kim', 'S.', 'Abercrombie', NULL, 0),
('IN', false, 'Ms.', 'Humberto', NULL, 'Acevedo', NULL, 0),
('IN', false, 'Ms.', 'Pilar', NULL, 'Ackerman', NULL, 0),
('IN', false, 'Mr.', 'Frances', 'A.', 'Adams', NULL, 0),
('EM', false, 'Mr.', 'Ken', 'J', 'Sanchez', NULL, 0),
('EM', false, 'Ms.', 'Terri', 'Lee', 'Duffy', NULL, 0),
('EM', false, 'Mr.', 'Roberto', NULL, 'Tamburello', NULL, 0),
('EM', false, 'Ms.', 'Rob', NULL, 'Walters', NULL, 0),
('EM', false, 'Ms.', 'Gail', 'A', 'Erickson', NULL, 0),
('IN', false, 'Mr.', 'Jossef', 'H', 'Goldberg', NULL, 0),
('IN', false, 'Ms.', 'Dylan', 'A', 'Miller', NULL, 0),
('IN', false, 'Ms.', 'Diane', 'L', 'Margheim', NULL, 0),
('IN', false, 'Mr.', 'Gigi', 'N', 'Matthew', NULL, 0),
('IN', false, 'Mr.', 'Jian Shuo', NULL, 'Wang', NULL, 0),
('SC', false, 'Mr.', 'Gustavo', NULL, 'Achong', NULL, 0),
('SC', false, 'Ms.', 'Catherine', 'R.', 'Abel', NULL, 0),
('SC', false, 'Mr.', 'Kim', 'S.', 'Abercrombie', NULL, 0),
('SC', false, 'Ms.', 'Humberto', NULL, 'Acevedo', NULL, 0),
('SC', false, 'Ms.', 'Pilar', NULL, 'Ackerman', NULL, 0);

-- Email Addresses
INSERT INTO person.emailaddress (businessentityid, emailaddress) VALUES
(1, 'catherine0@adventure-works.com'),
(2, 'kim2@adventure-works.com'),
(3, 'humberto0@adventure-works.com'),
(4, 'pilar1@adventure-works.com'),
(5, 'frances0@adventure-works.com'),
(6, 'ken0@adventure-works.com'),
(7, 'terri0@adventure-works.com'),
(8, 'roberto0@adventure-works.com'),
(9, 'rob0@adventure-works.com'),
(10, 'gail0@adventure-works.com'),
(11, 'jossef0@adventure-works.com'),
(12, 'dylan0@adventure-works.com'),
(13, 'diane1@adventure-works.com'),
(14, 'gigi0@adventure-works.com'),
(15, 'jianshuo0@adventure-works.com');

-- Business Entity Addresses
INSERT INTO person.businessentityaddress (businessentityid, addressid, addresstypeid) VALUES
(1, 1, 3), -- Catherine Abel - Home
(2, 2, 3), -- Kim Abercrombie - Home  
(3, 3, 3), -- Humberto Acevedo - Home
(4, 4, 3), -- Pilar Ackerman - Home
(5, 5, 3), -- Frances Adams - Home
(6, 6, 3), -- Ken Sanchez - Home
(7, 7, 3), -- Terri Duffy - Home
(8, 8, 3), -- Roberto Tamburello - Home
(9, 9, 3), -- Rob Walters - Home
(10, 10, 3); -- Gail Erickson - Home

-- ==========================================
-- INSERT PRODUCTION DATA
-- ==========================================

-- Products
INSERT INTO production.product (name, productnumber, makeflag, finishedgoodsflag, color, safetystocklevel, reorderpoint, standardcost, listprice, size, sizeunitmeasurecode, weightunitmeasurecode, weight, daystomanufacture, productline, class, style, productsubcategoryid, productmodelid, sellstartdate, sellenddate) VALUES
-- Mountain Bikes
('Mountain-100 Silver, 38', 'BK-M82S-38', true, true, 'Silver', 100, 200, 1912.1544, 3399.99, '38', 'CM', 'LB', 20.77, 4, 'M', 'H', 'U', 1, 9, '2008-04-30', NULL),
('Mountain-100 Silver, 42', 'BK-M82S-42', true, true, 'Silver', 100, 200, 1912.1544, 3399.99, '42', 'CM', 'LB', 21.13, 4, 'M', 'H', 'U', 1, 9, '2008-04-30', NULL),
('Mountain-100 Black, 38', 'BK-M82B-38', true, true, 'Black', 100, 200, 1898.0944, 3374.99, '38', 'CM', 'LB', 20.77, 4, 'M', 'H', 'U', 1, 9, '2008-04-30', NULL),
('Mountain-100 Black, 42', 'BK-M82B-42', true, true, 'Black', 100, 200, 1898.0944, 3374.99, '42', 'CM', 'LB', 21.13, 4, 'M', 'H', 'U', 1, 9, '2008-04-30', NULL),

-- Road Bikes
('Road-150 Red, 62', 'BK-R93R-62', true, true, 'Red', 100, 200, 2171.2942, 3578.27, '62', 'CM', 'LB', 15, 4, 'R', 'H', 'U', 2, 15, '2008-04-30', NULL),
('Road-150 Red, 44', 'BK-R93R-44', true, true, 'Red', 100, 200, 2171.2942, 3578.27, '44', 'CM', 'LB', 13.77, 4, 'R', 'H', 'U', 2, 15, '2008-04-30', NULL),
('Road-250 Red, 44', 'BK-R50R-44', true, true, 'Red', 100, 200, 1518.7864, 2443.35, '44', 'CM', 'LB', 17.48, 4, 'R', 'H', 'U', 2, 16, '2008-04-30', NULL),
('Road-250 Black, 44', 'BK-R50B-44', true, true, 'Black', 100, 200, 1518.7864, 2443.35, '44', 'CM', 'LB', 17.48, 4, 'R', 'H', 'U', 2, 16, '2008-04-30', NULL),

-- Touring Bikes
('Touring-1000 Blue, 60', 'BK-T79U-60', true, true, 'Blue', 100, 200, 1481.9379, 2384.07, '60', 'CM', 'LB', 25.42, 4, 'T', 'H', 'U', 3, 23, '2008-04-30', NULL),
('Touring-2000 Blue, 60', 'BK-T44U-60', true, true, 'Blue', 100, 200, 755.1508, 1214.85, '60', 'CM', 'LB', 25.13, 4, 'T', 'M', 'U', 3, 24, '2008-04-30', NULL),

-- Components
('HL Mountain Frame - Black, 38', 'FR-M94B-38', true, false, 'Black', 500, 375, 739.041, 1349.6, '38', 'CM', 'LB', 2.72, 1, 'M', 'H', 'U', 12, 5, '2008-04-30', NULL),
('HL Mountain Frame - Silver, 38', 'FR-M94S-38', true, false, 'Silver', 500, 375, 747.2002, 1364.5, '38', 'CM', 'LB', 2.72, 1, 'M', 'H', 'U', 12, 5, '2008-04-30', NULL),

-- Accessories  
('Water Bottle - 30 oz.', 'WB-H098', false, true, NULL, 4, 3, 1.8663, 4.99, NULL, NULL, NULL, NULL, 0, NULL, NULL, NULL, 29, NULL, '2008-04-30', NULL),
('Mountain Bottle Cage', 'BC-M005', false, true, NULL, 4, 3, 8.1408, 9.99, NULL, NULL, NULL, NULL, 0, NULL, NULL, NULL, 29, NULL, '2008-04-30', NULL),
('Road Bottle Cage', 'BC-R205', false, true, NULL, 4, 3, 8.1408, 9.99, NULL, NULL, NULL, NULL, 0, NULL, NULL, NULL, 29, NULL, '2008-04-30', NULL);

-- ==========================================
-- INSERT SALES DATA
-- ==========================================

-- Customers
INSERT INTO sales.customer (personid, storeid, territoryid, accountnumber) VALUES
(1, NULL, 1, 'AW00000001'),
(2, NULL, 1, 'AW00000002'),
(3, NULL, 1, 'AW00000003'),
(4, NULL, 1, 'AW00000004'),
(5, NULL, 1, 'AW00000005'),
(11, NULL, 2, 'AW00000006'),
(12, NULL, 2, 'AW00000007'),
(13, NULL, 2, 'AW00000008'),
(14, NULL, 3, 'AW00000009'),
(15, NULL, 3, 'AW00000010');

-- Sales Order Headers
INSERT INTO sales.salesorderheader (revisionnumber, orderdate, duedate, shipdate, status, onlineorderflag, salesordernumber, customerid, territoryid, billtoaddressid, shiptoaddressid, shipmethodid, subtotal, taxamt, freight, totaldue) VALUES
(8, '2011-05-31', '2011-06-12', '2011-06-07', 5, false, 'SO43659', 1, 1, 1, 1, 5, 20565.6206, 1971.5149, 616.0984, 23153.2339),
(8, '2011-05-31', '2011-06-12', '2011-06-07', 5, false, 'SO43660', 2, 1, 2, 2, 5, 1294.2529, 124.2483, 38.8276, 1457.3288),
(2, '2011-05-31', '2011-06-12', '2011-06-07', 5, false, 'SO43661', 3, 1, 3, 3, 5, 32726.4786, 3153.7696, 985.553, 36865.8012),
(2, '2011-05-31', '2011-06-12', '2011-06-07', 5, false, 'SO43662', 4, 1, 4, 4, 5, 28832.5289, 2775.1646, 867.2389, 32474.9324),
(2, '2011-05-31', '2011-06-12', '2011-06-07', 5, false, 'SO43663', 5, 1, 5, 5, 5, 472.4279, 45.4225, 14.1946, 532.045),
(8, '2011-06-01', '2011-06-13', '2011-06-08', 5, false, 'SO43664', 6, 2, 6, 6, 5, 27540.9865, 2651.0554, 828.4593, 30020.5012),
(8, '2011-06-01', '2011-06-13', '2011-06-08', 5, false, 'SO43665', 7, 2, 7, 7, 5, 16158.6961, 1552.3681, 485.2307, 18196.2949),
(2, '2011-06-01', '2011-06-13', '2011-06-08', 5, false, 'SO43666', 8, 2, 8, 8, 5, 5694.8564, 547.2829, 171.0255, 6413.1648),
(2, '2011-06-01', '2011-06-13', '2011-06-08', 5, false, 'SO43667', 9, 3, 9, 9, 5, 846.9940, 81.4742, 25.4627, 953.9309),
(2, '2011-06-01', '2011-06-13', '2011-06-08', 5, false, 'SO43668', 10, 3, 10, 10, 5, 4399.9928, 423.3928, 132.2339, 4955.6195);

-- Sales Order Details
INSERT INTO sales.salesorderdetail (salesorderid, orderqty, productid, specialofferid, unitprice, unitpricediscount, linetotal) VALUES
-- Order 1 details
(1, 1, 1, 1, 3399.99, 0.00, 3399.99),
(1, 3, 2, 1, 3399.99, 0.00, 10199.97),
(1, 1, 5, 1, 3578.27, 0.00, 3578.27),
(1, 1, 6, 1, 3578.27, 0.00, 3578.27),

-- Order 2 details  
(2, 1, 3, 1, 3374.99, 0.00, 3374.99),
(2, 1, 4, 1, 3374.99, 0.00, 3374.99),

-- Order 3 details
(3, 2, 1, 1, 3399.99, 0.00, 6799.98),
(3, 4, 5, 1, 3578.27, 0.00, 14313.08),
(3, 2, 7, 1, 2443.35, 0.00, 4886.70),
(3, 3, 9, 1, 2384.07, 0.00, 7152.21),

-- Order 4 details
(4, 6, 6, 1, 3578.27, 0.00, 21469.62),
(4, 3, 8, 1, 2443.35, 0.00, 7330.05),

-- Order 5 details
(5, 2, 13, 1, 4.99, 0.00, 9.98),
(5, 4, 14, 1, 9.99, 0.00, 39.96),
(5, 6, 15, 1, 9.99, 0.00, 59.94),

-- Order 6 details
(6, 1, 1, 1, 3399.99, 0.00, 3399.99),
(6, 2, 2, 1, 3399.99, 0.00, 6799.98),
(6, 4, 5, 1, 3578.27, 0.00, 14313.08),
(6, 1, 9, 1, 2384.07, 0.00, 2384.07),

-- Order 7 details
(7, 3, 3, 1, 3374.99, 0.00, 10124.97),
(7, 2, 7, 1, 2443.35, 0.00, 4886.70),
(7, 1, 10, 1, 1214.85, 0.00, 1214.85),

-- Order 8 details
(8, 2, 6, 1, 3578.27, 0.00, 7156.54),
(8, 1, 8, 1, 2443.35, 0.00, 2443.35),

-- Order 9 details
(9, 1, 10, 1, 1214.85, 0.00, 1214.85),

-- Order 10 details
(10, 1, 4, 1, 3374.99, 0.00, 3374.99),
(10, 1, 7, 1, 2443.35, 0.00, 2443.35);

-- ==========================================
-- INSERT HR DATA
-- ==========================================

-- Departments
INSERT INTO humanresources.department (name, groupname) VALUES
('Engineering', 'Research and Development'),
('Tool Design', 'Research and Development'),
('Sales', 'Sales and Marketing'),
('Marketing', 'Sales and Marketing'),
('Purchasing', 'Inventory Management'),
('Research and Development', 'Research and Development'),
('Production', 'Manufacturing'),
('Production Control', 'Manufacturing'),
('Human Resources', 'Executive General and Administration'),
('Finance', 'Executive General and Administration'),
('Information Services', 'Executive General and Administration'),
('Document Control', 'Quality Assurance'),
('Quality Assurance', 'Quality Assurance'),
('Facilities and Maintenance', 'Executive General and Administration'),
('Shipping and Receiving', 'Inventory Management'),
('Executive', 'Executive General and Administration');

-- Employees (using existing person records)
INSERT INTO humanresources.employee (businessentityid, nationalidnumber, loginid, jobtitle, birthdate, maritalstatus, gender, hiredate, salariedflag, vacationhours, sickleavehours, currentflag) VALUES
(6, '295847284', 'adventure-works\ken0', 'Chief Executive Officer', '1969-01-29', 'S', 'M', '2009-01-14', true, 99, 69, true),
(7, '245797967', 'adventure-works\terri0', 'Vice President of Engineering', '1971-08-01', 'S', 'F', '2008-01-31', true, 1, 20, true),
(8, '509647174', 'adventure-works\roberto0', 'Engineering Manager', '1974-11-29', 'M', 'M', '2007-11-11', true, 2, 21, true),
(9, '112457891', 'adventure-works\rob0', 'Senior Tool Designer', '1974-12-23', 'S', 'M', '2006-12-05', true, 48, 80, true),
(10, '695256908', 'adventure-works\gail0', 'Design Engineer', '1952-09-27', 'M', 'F', '2008-01-06', true, 5, 22, true);

COMMIT;

-- ==========================================
-- VERIFY DATA
-- ==========================================

-- Show summary of inserted data
SELECT 'person.person' as table_name, COUNT(*) as row_count FROM person.person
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
SELECT 'production.productsubcategory', COUNT(*) FROM production.productsubcategory
UNION ALL
SELECT 'humanresources.employee', COUNT(*) FROM humanresources.employee
UNION ALL
SELECT 'humanresources.department', COUNT(*) FROM humanresources.department;
EOF

echo "✅ AdventureWorks database populated with comprehensive data!"

# Test some queries
echo "🔍 Testing sample queries..."

docker exec -i a6ed138bcd93 psql -U postgres -d adventureworks2019 << 'EOF'
-- Top 5 customers by total purchases
SELECT 
    p.firstname || ' ' || p.lastname as customer_name,
    c.accountnumber,
    SUM(soh.totaldue) as total_spent
FROM sales.salesorderheader soh
JOIN sales.customer c ON soh.customerid = c.customerid
JOIN person.person p ON c.personid = p.businessentityid
GROUP BY p.firstname, p.lastname, c.accountnumber
ORDER BY total_spent DESC
LIMIT 5;
EOF