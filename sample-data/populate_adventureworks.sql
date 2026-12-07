-- Populate AdventureWorks Database with 300-400 records per table
-- This script respects the existing schema structure

-- First, let's check and populate lookup tables
-- =============================================

-- Person Schema - Address Types (if not exists)
INSERT INTO person.addresstype (addresstypeid, name, modifieddate)
SELECT * FROM (VALUES
    (1, 'Billing', CURRENT_TIMESTAMP),
    (2, 'Home', CURRENT_TIMESTAMP),
    (3, 'Main Office', CURRENT_TIMESTAMP),
    (4, 'Primary', CURRENT_TIMESTAMP),
    (5, 'Shipping', CURRENT_TIMESTAMP),
    (6, 'Archive', CURRENT_TIMESTAMP)
) AS v(addresstypeid, name, modifieddate)
WHERE NOT EXISTS (SELECT 1 FROM person.addresstype WHERE addresstypeid = v.addresstypeid);

-- Person Schema - Contact Types
INSERT INTO person.contacttype (contacttypeid, name, modifieddate)
SELECT * FROM (VALUES
    (1, 'Accounting Manager', CURRENT_TIMESTAMP),
    (2, 'Assistant Sales Agent', CURRENT_TIMESTAMP),
    (3, 'Assistant Sales Representative', CURRENT_TIMESTAMP),
    (4, 'Coordinator Foreign Markets', CURRENT_TIMESTAMP),
    (5, 'Export Administrator', CURRENT_TIMESTAMP),
    (6, 'International Marketing Manager', CURRENT_TIMESTAMP),
    (7, 'Marketing Assistant', CURRENT_TIMESTAMP),
    (8, 'Marketing Manager', CURRENT_TIMESTAMP),
    (9, 'Marketing Representative', CURRENT_TIMESTAMP),
    (10, 'Order Administrator', CURRENT_TIMESTAMP),
    (11, 'Owner', CURRENT_TIMESTAMP),
    (12, 'Owner/Marketing Assistant', CURRENT_TIMESTAMP),
    (13, 'Product Manager', CURRENT_TIMESTAMP),
    (14, 'Purchasing Agent', CURRENT_TIMESTAMP),
    (15, 'Purchasing Manager', CURRENT_TIMESTAMP),
    (16, 'Regional Account Representative', CURRENT_TIMESTAMP),
    (17, 'Sales Agent', CURRENT_TIMESTAMP),
    (18, 'Sales Associate', CURRENT_TIMESTAMP),
    (19, 'Sales Manager', CURRENT_TIMESTAMP),
    (20, 'Sales Representative', CURRENT_TIMESTAMP)
) AS v(contacttypeid, name, modifieddate)
WHERE NOT EXISTS (SELECT 1 FROM person.contacttype WHERE contacttypeid = v.contacttypeid);

-- Add State/Province data
INSERT INTO person.stateprovince (stateprovinceid, stateprovincecode, countryregioncode, name, territoryid, modifieddate)
SELECT * FROM (VALUES
    (1, 'CA', 'US', 'California', 1, CURRENT_TIMESTAMP),
    (2, 'TX', 'US', 'Texas', 2, CURRENT_TIMESTAMP),
    (3, 'NY', 'US', 'New York', 3, CURRENT_TIMESTAMP),
    (4, 'FL', 'US', 'Florida', 4, CURRENT_TIMESTAMP),
    (5, 'IL', 'US', 'Illinois', 5, CURRENT_TIMESTAMP),
    (6, 'WA', 'US', 'Washington', 6, CURRENT_TIMESTAMP),
    (7, 'MA', 'US', 'Massachusetts', 7, CURRENT_TIMESTAMP),
    (8, 'GA', 'US', 'Georgia', 8, CURRENT_TIMESTAMP),
    (9, 'OR', 'US', 'Oregon', 9, CURRENT_TIMESTAMP),
    (10, 'AZ', 'US', 'Arizona', 10, CURRENT_TIMESTAMP)
) AS v(stateprovinceid, stateprovincecode, countryregioncode, name, territoryid, modifieddate)
WHERE NOT EXISTS (SELECT 1 FROM person.stateprovince WHERE stateprovinceid = v.stateprovinceid);

-- Sales Territory
INSERT INTO sales.salesterritory (territoryid, name, countryregioncode, "group", salesytd, saleslastyear, modifieddate)
SELECT * FROM (VALUES
    (1, 'Northwest', 'US', 'North America', 0, 0, CURRENT_TIMESTAMP),
    (2, 'Northeast', 'US', 'North America', 0, 0, CURRENT_TIMESTAMP),
    (3, 'Central', 'US', 'North America', 0, 0, CURRENT_TIMESTAMP),
    (4, 'Southwest', 'US', 'North America', 0, 0, CURRENT_TIMESTAMP),
    (5, 'Southeast', 'US', 'North America', 0, 0, CURRENT_TIMESTAMP),
    (6, 'Canada', 'CA', 'North America', 0, 0, CURRENT_TIMESTAMP),
    (7, 'France', 'FR', 'Europe', 0, 0, CURRENT_TIMESTAMP),
    (8, 'Germany', 'DE', 'Europe', 0, 0, CURRENT_TIMESTAMP),
    (9, 'Australia', 'AU', 'Pacific', 0, 0, CURRENT_TIMESTAMP),
    (10, 'United Kingdom', 'GB', 'Europe', 0, 0, CURRENT_TIMESTAMP)
) AS v(territoryid, name, countryregioncode, "group", salesytd, saleslastyear, modifieddate)
WHERE NOT EXISTS (SELECT 1 FROM sales.salesterritory WHERE territoryid = v.territoryid);

-- Clear existing data to avoid conflicts
TRUNCATE TABLE sales.salesorderdetail CASCADE;
TRUNCATE TABLE sales.salesorderheader CASCADE;
TRUNCATE TABLE sales.customer CASCADE;
TRUNCATE TABLE humanresources.employee CASCADE;
TRUNCATE TABLE person.emailaddress CASCADE;
TRUNCATE TABLE person.personphone CASCADE;
TRUNCATE TABLE person.businessentityaddress CASCADE;
TRUNCATE TABLE person.address CASCADE;
TRUNCATE TABLE person.person CASCADE;
TRUNCATE TABLE production.productinventory CASCADE;
TRUNCATE TABLE production.product CASCADE;
TRUNCATE TABLE production.productsubcategory CASCADE;
TRUNCATE TABLE production.productcategory CASCADE;
TRUNCATE TABLE production.productmodel CASCADE;
TRUNCATE TABLE humanresources.department CASCADE;

-- Generate 400 Person records
DO $$
DECLARE
    first_names TEXT[] := ARRAY['James', 'John', 'Robert', 'Michael', 'William', 'David', 'Richard', 'Joseph', 'Thomas', 'Charles',
                                'Mary', 'Patricia', 'Jennifer', 'Linda', 'Elizabeth', 'Barbara', 'Susan', 'Jessica', 'Sarah', 'Karen',
                                'Christopher', 'Daniel', 'Matthew', 'Anthony', 'Donald', 'Mark', 'Steven', 'Kenneth', 'Andrew', 'Kevin',
                                'Lisa', 'Nancy', 'Betty', 'Helen', 'Sandra', 'Donna', 'Carol', 'Ruth', 'Sharon', 'Michelle',
                                'Emma', 'Olivia', 'Sophia', 'Ava', 'Isabella', 'Charlotte', 'Amelia', 'Mia', 'Harper', 'Evelyn'];
    
    last_names TEXT[] := ARRAY['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
                               'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
                               'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson'];
    
    i INTEGER;
    person_id INTEGER;
    fname TEXT;
    lname TEXT;
    mname TEXT;
    person_type TEXT;
BEGIN
    FOR i IN 1..400 LOOP
        person_id := 1000 + i;
        fname := first_names[1 + (RANDOM() * (array_length(first_names, 1) - 1))::INTEGER];
        lname := last_names[1 + (RANDOM() * (array_length(last_names, 1) - 1))::INTEGER];
        mname := CHR(65 + (RANDOM() * 25)::INTEGER) || '.';
        
        -- Person types: IN=Individual, EM=Employee, SC=Store Contact, SP=Sales Person
        IF i <= 200 THEN
            person_type := 'IN';  -- Individual customers
        ELSIF i <= 300 THEN
            person_type := 'EM';  -- Employees
        ELSIF i <= 350 THEN
            person_type := 'SC';  -- Store contacts
        ELSE
            person_type := 'SP';  -- Sales persons
        END IF;
        
        INSERT INTO person.person (
            businessentityid, persontype, namestyle, title, firstname, middlename, 
            lastname, suffix, emailpromotion, additionalcontactinfo, demographics, modifieddate
        ) VALUES (
            person_id,
            person_type,
            false,
            CASE WHEN RANDOM() < 0.1 THEN 'Mr.' WHEN RANDOM() < 0.2 THEN 'Ms.' WHEN RANDOM() < 0.3 THEN 'Mrs.' ELSE NULL END,
            fname,
            mname,
            lname,
            NULL,
            (RANDOM() * 2)::INTEGER,
            NULL,
            NULL,
            CURRENT_TIMESTAMP
        );
        
        -- Add email address for each person
        INSERT INTO person.emailaddress (businessentityid, emailaddressid, emailaddress, modifieddate)
        VALUES (
            person_id,
            person_id,
            LOWER(fname) || '.' || LOWER(lname) || person_id::TEXT || '@adventure-works.com',
            CURRENT_TIMESTAMP
        );
        
        -- Add phone number for most people
        IF RANDOM() < 0.8 THEN
            INSERT INTO person.personphone (businessentityid, phonenumber, phonenumbertypeid, modifieddate)
            VALUES (
                person_id,
                '555-' || LPAD(((RANDOM() * 899) + 100)::INTEGER::TEXT, 3, '0') || '-' || LPAD(((RANDOM() * 8999) + 1000)::INTEGER::TEXT, 4, '0'),
                1,  -- Cell phone
                CURRENT_TIMESTAMP
            );
        END IF;
        
        -- Add address for each person
        INSERT INTO person.address (
            addressid, addressline1, addressline2, city, stateprovinceid, postalcode, modifieddate
        ) VALUES (
            person_id,
            (100 + (RANDOM() * 9900)::INTEGER)::TEXT || ' ' || 
            CASE (RANDOM() * 10)::INTEGER
                WHEN 0 THEN 'Main St'
                WHEN 1 THEN 'Oak Ave'
                WHEN 2 THEN 'Elm St'
                WHEN 3 THEN 'First Ave'
                WHEN 4 THEN 'Second Ave'
                WHEN 5 THEN 'Park Blvd'
                WHEN 6 THEN 'Washington St'
                WHEN 7 THEN 'Jefferson Ave'
                WHEN 8 THEN 'Madison Dr'
                ELSE 'Lincoln Way'
            END,
            CASE WHEN RANDOM() < 0.3 THEN 'Suite ' || (100 + (RANDOM() * 400)::INTEGER)::TEXT ELSE NULL END,
            CASE (RANDOM() * 10)::INTEGER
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
            END,
            1 + (RANDOM() * 9)::INTEGER,  -- Random state
            LPAD(((RANDOM() * 89999) + 10000)::INTEGER::TEXT, 5, '0'),
            CURRENT_TIMESTAMP
        );
        
        -- Link person to address
        INSERT INTO person.businessentityaddress (
            businessentityid, addressid, addresstypeid, modifieddate
        ) VALUES (
            person_id,
            person_id,
            2,  -- Home address
            CURRENT_TIMESTAMP
        );
    END LOOP;
END $$;

-- Add Departments
INSERT INTO humanresources.department (departmentid, name, groupname, modifieddate)
SELECT * FROM (VALUES
    (1, 'Engineering', 'Research and Development'),
    (2, 'Tool Design', 'Research and Development'),
    (3, 'Sales', 'Sales and Marketing'),
    (4, 'Marketing', 'Sales and Marketing'),
    (5, 'Purchasing', 'Inventory Management'),
    (6, 'Research and Development', 'Research and Development'),
    (7, 'Production', 'Manufacturing'),
    (8, 'Production Control', 'Manufacturing'),
    (9, 'Human Resources', 'Executive General and Administration'),
    (10, 'Finance', 'Executive General and Administration'),
    (11, 'Information Services', 'Executive General and Administration'),
    (12, 'Document Control', 'Quality Assurance'),
    (13, 'Quality Assurance', 'Quality Assurance'),
    (14, 'Facilities', 'Executive General and Administration'),
    (15, 'Shipping and Receiving', 'Inventory Management'),
    (16, 'Executive', 'Executive General and Administration')
) AS v(departmentid, name, groupname)
WHERE NOT EXISTS (SELECT 1 FROM humanresources.department WHERE departmentid = v.departmentid);

-- Create Employees from person type 'EM' (100 employees)
INSERT INTO humanresources.employee (
    businessentityid, nationalidnumber, loginid, jobtitle, birthdate, 
    maritalstatus, gender, hiredate, salariedflag, vacationhours, 
    sickleavehours, currentflag, modifieddate
)
SELECT 
    businessentityid,
    'NID' || LPAD((ROW_NUMBER() OVER (ORDER BY businessentityid))::TEXT, 9, '0'),
    'adventure-works\' || LOWER(firstname) || LOWER(SUBSTRING(lastname, 1, 1)),
    CASE (ROW_NUMBER() OVER (ORDER BY businessentityid) % 15)
        WHEN 0 THEN 'Chief Executive Officer'
        WHEN 1 THEN 'Vice President of Engineering'
        WHEN 2 THEN 'Engineering Manager'
        WHEN 3 THEN 'Senior Tool Designer'
        WHEN 4 THEN 'Design Engineer'
        WHEN 5 THEN 'Research and Development Manager'
        WHEN 6 THEN 'Research and Development Engineer'
        WHEN 7 THEN 'Senior Design Engineer'
        WHEN 8 THEN 'Tool Designer'
        WHEN 9 THEN 'Marketing Manager'
        WHEN 10 THEN 'Marketing Assistant'
        WHEN 11 THEN 'Marketing Specialist'
        WHEN 12 THEN 'Sales Representative'
        WHEN 13 THEN 'Sales Manager'
        ELSE 'Production Technician'
    END,
    DATE '1960-01-01' + (RANDOM() * 365 * 30)::INTEGER,
    CASE WHEN RANDOM() < 0.5 THEN 'S' ELSE 'M' END,
    CASE WHEN RANDOM() < 0.5 THEN 'M' ELSE 'F' END,
    DATE '2010-01-01' + (RANDOM() * 365 * 10)::INTEGER,
    true,
    (RANDOM() * 80)::SMALLINT,
    (RANDOM() * 40)::SMALLINT,
    true,
    CURRENT_TIMESTAMP
FROM person.person
WHERE persontype = 'EM'
LIMIT 100;

-- Create Customers from person type 'IN'
INSERT INTO sales.customer (customerid, personid, storeid, territoryid, modifieddate)
SELECT 
    1000 + ROW_NUMBER() OVER (ORDER BY businessentityid),
    businessentityid,
    NULL,
    1 + (RANDOM() * 9)::INTEGER,
    CURRENT_TIMESTAMP
FROM person.person
WHERE persontype = 'IN'
LIMIT 200;

-- Product Categories
INSERT INTO production.productcategory (productcategoryid, name, modifieddate)
SELECT * FROM (VALUES
    (1, 'Bikes'),
    (2, 'Components'),
    (3, 'Clothing'),
    (4, 'Accessories')
) AS v(productcategoryid, name)
WHERE NOT EXISTS (SELECT 1 FROM production.productcategory WHERE productcategoryid = v.productcategoryid);

-- Product Subcategories
INSERT INTO production.productsubcategory (productsubcategoryid, productcategoryid, name, modifieddate)
SELECT * FROM (VALUES
    (1, 1, 'Mountain Bikes'),
    (2, 1, 'Road Bikes'),
    (3, 1, 'Touring Bikes'),
    (4, 2, 'Handlebars'),
    (5, 2, 'Bottom Brackets'),
    (6, 2, 'Brakes'),
    (7, 2, 'Chains'),
    (8, 2, 'Cranksets'),
    (9, 2, 'Derailleurs'),
    (10, 2, 'Forks'),
    (11, 2, 'Headsets'),
    (12, 2, 'Mountain Frames'),
    (13, 2, 'Pedals'),
    (14, 2, 'Road Frames'),
    (15, 2, 'Saddles'),
    (16, 2, 'Touring Frames'),
    (17, 2, 'Wheels'),
    (18, 3, 'Bib-Shorts'),
    (19, 3, 'Caps'),
    (20, 3, 'Gloves'),
    (21, 3, 'Jerseys'),
    (22, 3, 'Shorts'),
    (23, 3, 'Socks'),
    (24, 3, 'Tights'),
    (25, 3, 'Vests'),
    (26, 4, 'Bike Racks'),
    (27, 4, 'Bike Stands'),
    (28, 4, 'Bottles and Cages'),
    (29, 4, 'Cleaners'),
    (30, 4, 'Fenders'),
    (31, 4, 'Helmets'),
    (32, 4, 'Hydration Packs'),
    (33, 4, 'Lights'),
    (34, 4, 'Locks'),
    (35, 4, 'Panniers'),
    (36, 4, 'Pumps'),
    (37, 4, 'Tires and Tubes')
) AS v(productsubcategoryid, productcategoryid, name)
WHERE NOT EXISTS (SELECT 1 FROM production.productsubcategory WHERE productsubcategoryid = v.productsubcategoryid);

-- Product Models
INSERT INTO production.productmodel (productmodelid, name, modifieddate)
SELECT 
    generate_series,
    'Model ' || generate_series,
    CURRENT_TIMESTAMP
FROM generate_series(1, 50)
WHERE NOT EXISTS (SELECT 1 FROM production.productmodel WHERE productmodelid = generate_series);

-- Generate 400 Products
DO $$
DECLARE
    i INTEGER;
    prod_name TEXT;
    prod_number TEXT;
    subcat_id INTEGER;
    model_id INTEGER;
    list_price DECIMAL;
    standard_cost DECIMAL;
    colors TEXT[] := ARRAY['Black', 'Blue', 'Red', 'Yellow', 'Silver', 'White', 'Green', NULL];
    sizes TEXT[] := ARRAY['S', 'M', 'L', 'XL', '38', '40', '42', '44', '46', '48', '50', '52', '54', '56', '58', '60', '62', NULL];
BEGIN
    FOR i IN 1..400 LOOP
        subcat_id := 1 + (RANDOM() * 36)::INTEGER;
        model_id := 1 + (RANDOM() * 49)::INTEGER;
        standard_cost := 10 + (RANDOM() * 990);
        list_price := standard_cost * (1.2 + RANDOM() * 0.8);
        
        prod_number := 'PR-' || LPAD(i::TEXT, 4, '0');
        
        -- Generate product name based on subcategory
        prod_name := 
            CASE 
                WHEN subcat_id <= 3 THEN 'Bike'
                WHEN subcat_id <= 17 THEN 'Component'
                WHEN subcat_id <= 25 THEN 'Clothing'
                ELSE 'Accessory'
            END || ' ' || prod_number;
        
        INSERT INTO production.product (
            productid, name, productnumber, makeflag, finishedgoodsflag, color,
            safetystocklevel, reorderpoint, standardcost, listprice, size,
            sizeunitmeasurecode, weightunitmeasurecode, weight, daystomanufacture,
            productline, class, style, productsubcategoryid, productmodelid,
            sellstartdate, sellenddate, discontinueddate, modifieddate
        ) VALUES (
            i,
            prod_name,
            prod_number,
            true,
            true,
            colors[1 + (RANDOM() * (array_length(colors, 1) - 1))::INTEGER],
            10 + (RANDOM() * 490)::INTEGER,
            5 + (RANDOM() * 245)::INTEGER,
            standard_cost,
            list_price,
            sizes[1 + (RANDOM() * (array_length(sizes, 1) - 1))::INTEGER],
            CASE WHEN RANDOM() < 0.5 THEN 'CM' ELSE 'IN' END,
            CASE WHEN RANDOM() < 0.5 THEN 'LB' ELSE 'KG' END,
            CASE WHEN RANDOM() < 0.7 THEN (RANDOM() * 50)::DECIMAL(8,2) ELSE NULL END,
            1 + (RANDOM() * 6)::INTEGER,
            CASE WHEN RANDOM() < 0.3 THEN 'R' WHEN RANDOM() < 0.6 THEN 'M' ELSE 'T' END,
            CASE WHEN RANDOM() < 0.3 THEN 'H' WHEN RANDOM() < 0.6 THEN 'L' ELSE 'M' END,
            CASE WHEN RANDOM() < 0.3 THEN 'U' WHEN RANDOM() < 0.6 THEN 'W' ELSE 'M' END,
            subcat_id,
            model_id,
            DATE '2020-01-01' + (RANDOM() * 365)::INTEGER,
            NULL,
            NULL,
            CURRENT_TIMESTAMP
        );
        
        -- Add product inventory
        INSERT INTO production.productinventory (
            productid, locationid, shelf, bin, quantity, modifieddate
        ) VALUES (
            i,
            1,  -- Location 1
            CHR(65 + (RANDOM() * 10)::INTEGER),  -- Shelf A-J
            1 + (RANDOM() * 20)::INTEGER,  -- Bin 1-20
            10 + (RANDOM() * 990)::INTEGER,  -- Quantity 10-1000
            CURRENT_TIMESTAMP
        );
    END LOOP;
END $$;

-- Generate 400 Sales Orders
DO $$
DECLARE
    i INTEGER;
    cust_id INTEGER;
    order_date DATE;
    due_date DATE;
    ship_date DATE;
BEGIN
    FOR i IN 1..400 LOOP
        SELECT customerid INTO cust_id 
        FROM sales.customer 
        ORDER BY RANDOM() 
        LIMIT 1;
        
        order_date := DATE '2022-01-01' + (RANDOM() * 730)::INTEGER;
        due_date := order_date + 7;
        ship_date := order_date + (1 + (RANDOM() * 5)::INTEGER);
        
        INSERT INTO sales.salesorderheader (
            salesorderid, revisionnumber, orderdate, duedate, shipdate,
            status, onlineorderflag, purchaseordernumber, accountnumber,
            customerid, salespersonid, territoryid, billtoaddressid,
            shiptoaddressid, shipmethodid, creditcardid, creditcardapprovalcode,
            currencyrateid, subtotal, taxamt, freight, totaldue, modifieddate
        ) VALUES (
            43659 + i,  -- Start from AdventureWorks standard ID
            1,
            order_date,
            due_date,
            ship_date,
            5,  -- Shipped
            RANDOM() < 0.6,
            'PO' || LPAD((1000 + i)::TEXT, 8, '0'),
            NULL,
            cust_id,
            NULL,
            1 + (RANDOM() * 9)::INTEGER,
            NULL,
            NULL,
            1,
            NULL,
            NULL,
            NULL,
            0,  -- Will update after adding details
            0,
            0,
            0,
            CURRENT_TIMESTAMP
        );
    END LOOP;
END $$;

-- Generate Order Details (3-7 items per order)
DO $$
DECLARE
    order_rec RECORD;
    num_items INTEGER;
    j INTEGER;
    prod_id INTEGER;
    unit_price DECIMAL;
    qty INTEGER;
    line_total DECIMAL;
    subtotal DECIMAL;
BEGIN
    FOR order_rec IN SELECT salesorderid FROM sales.salesorderheader LOOP
        num_items := 3 + (RANDOM() * 4)::INTEGER;
        subtotal := 0;
        
        FOR j IN 1..num_items LOOP
            SELECT productid, listprice INTO prod_id, unit_price
            FROM production.product
            ORDER BY RANDOM()
            LIMIT 1;
            
            qty := 1 + (RANDOM() * 9)::INTEGER;
            line_total := unit_price * qty;
            subtotal := subtotal + line_total;
            
            INSERT INTO sales.salesorderdetail (
                salesorderid, salesorderdetailid, carriertrackingnumber,
                orderqty, productid, specialofferid, unitprice,
                unitpricediscount, modifieddate
            ) VALUES (
                order_rec.salesorderid,
                j,
                'TRACK-' || order_rec.salesorderid || '-' || j,
                qty,
                prod_id,
                1,
                unit_price,
                0,
                CURRENT_TIMESTAMP
            );
        END LOOP;
        
        -- Update order totals
        UPDATE sales.salesorderheader
        SET subtotal = subtotal,
            taxamt = subtotal * 0.08,
            freight = subtotal * 0.02,
            totaldue = subtotal * 1.10
        WHERE salesorderid = order_rec.salesorderid;
    END LOOP;
END $$;

-- Final Statistics
SELECT 'Database Population Complete!' as status;

SELECT 
    'person.person' as table_name,
    COUNT(*) as row_count
FROM person.person
UNION ALL
SELECT 
    'person.address' as table_name,
    COUNT(*) as row_count
FROM person.address
UNION ALL
SELECT 
    'humanresources.employee' as table_name,
    COUNT(*) as row_count
FROM humanresources.employee
UNION ALL
SELECT 
    'humanresources.department' as table_name,
    COUNT(*) as row_count
FROM humanresources.department
UNION ALL
SELECT 
    'sales.customer' as table_name,
    COUNT(*) as row_count
FROM sales.customer
UNION ALL
SELECT 
    'sales.salesorderheader' as table_name,
    COUNT(*) as row_count
FROM sales.salesorderheader
UNION ALL
SELECT 
    'sales.salesorderdetail' as table_name,
    COUNT(*) as row_count
FROM sales.salesorderdetail
UNION ALL
SELECT 
    'production.product' as table_name,
    COUNT(*) as row_count
FROM production.product
UNION ALL
SELECT 
    'production.productcategory' as table_name,
    COUNT(*) as row_count
FROM production.productcategory
UNION ALL
SELECT 
    'production.productsubcategory' as table_name,
    COUNT(*) as row_count
FROM production.productsubcategory
ORDER BY table_name;