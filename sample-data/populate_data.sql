-- Populate AdventureWorks Database with Test Data
-- This script will create approximately 1000+ records per major table

-- Clear existing data
TRUNCATE TABLE salesorderdetail CASCADE;
TRUNCATE TABLE salesorderheader CASCADE;
TRUNCATE TABLE customer CASCADE;
TRUNCATE TABLE employeedepartmenthistory CASCADE;
TRUNCATE TABLE employee CASCADE;
TRUNCATE TABLE person CASCADE;
TRUNCATE TABLE product CASCADE;
TRUNCATE TABLE productsubcategory CASCADE;
TRUNCATE TABLE productcategory CASCADE;
TRUNCATE TABLE department CASCADE;
TRUNCATE TABLE countryregion CASCADE;
TRUNCATE TABLE stateprovince CASCADE;

-- Reset sequences
ALTER SEQUENCE person_businessentityid_seq RESTART WITH 1;
ALTER SEQUENCE customer_customerid_seq RESTART WITH 1;
ALTER SEQUENCE product_productid_seq RESTART WITH 1;
ALTER SEQUENCE productcategory_productcategoryid_seq RESTART WITH 1;
ALTER SEQUENCE productsubcategory_productsubcategoryid_seq RESTART WITH 1;
ALTER SEQUENCE salesorderheader_salesorderid_seq RESTART WITH 1;
ALTER SEQUENCE salesorderdetail_salesorderdetailid_seq RESTART WITH 1;
ALTER SEQUENCE department_departmentid_seq RESTART WITH 1;
ALTER SEQUENCE stateprovince_stateprovinceid_seq RESTART WITH 1;

-- Insert Country Regions
INSERT INTO countryregion (countryregioncode, name) VALUES
('US', 'United States'),
('CA', 'Canada'),
('MX', 'Mexico'),
('GB', 'United Kingdom'),
('FR', 'France'),
('DE', 'Germany'),
('IT', 'Italy'),
('ES', 'Spain'),
('JP', 'Japan'),
('CN', 'China'),
('AU', 'Australia'),
('BR', 'Brazil'),
('IN', 'India'),
('RU', 'Russia'),
('KR', 'South Korea');

-- Insert State Provinces (multiple per country)
INSERT INTO stateprovince (stateprovincecode, countryregioncode, name, territoryid)
SELECT 
    CASE 
        WHEN cr.countryregioncode = 'US' THEN 
            CASE (ROW_NUMBER() OVER (PARTITION BY cr.countryregioncode) % 10)
                WHEN 1 THEN 'CA' WHEN 2 THEN 'TX' WHEN 3 THEN 'NY' WHEN 4 THEN 'FL'
                WHEN 5 THEN 'IL' WHEN 6 THEN 'WA' WHEN 7 THEN 'MA' WHEN 8 THEN 'GA'
                WHEN 9 THEN 'OR' ELSE 'AZ'
            END
        ELSE LEFT(cr.countryregioncode, 2) || (ROW_NUMBER() OVER (PARTITION BY cr.countryregioncode))::text
    END,
    cr.countryregioncode,
    CASE 
        WHEN cr.countryregioncode = 'US' THEN 
            CASE (ROW_NUMBER() OVER (PARTITION BY cr.countryregioncode) % 10)
                WHEN 1 THEN 'California' WHEN 2 THEN 'Texas' WHEN 3 THEN 'New York' WHEN 4 THEN 'Florida'
                WHEN 5 THEN 'Illinois' WHEN 6 THEN 'Washington' WHEN 7 THEN 'Massachusetts' WHEN 8 THEN 'Georgia'
                WHEN 9 THEN 'Oregon' ELSE 'Arizona'
            END
        ELSE cr.name || ' State ' || (ROW_NUMBER() OVER (PARTITION BY cr.countryregioncode))::text
    END,
    (RANDOM() * 10 + 1)::INTEGER
FROM countryregion cr
CROSS JOIN generate_series(1, 5) AS s(i);

-- Insert Departments (20 departments)
INSERT INTO department (name, groupname) VALUES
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
('Executive', 'Executive General and Administration'),
('Customer Service', 'Sales and Marketing'),
('Product Development', 'Research and Development'),
('Legal', 'Executive General and Administration'),
('Operations', 'Manufacturing');

-- Generate 1500 Person records with various types
DO $$
DECLARE
    first_names TEXT[] := ARRAY['James', 'John', 'Robert', 'Michael', 'William', 'David', 'Richard', 'Joseph', 'Thomas', 'Charles',
                                'Mary', 'Patricia', 'Jennifer', 'Linda', 'Elizabeth', 'Barbara', 'Susan', 'Jessica', 'Sarah', 'Karen',
                                'Christopher', 'Daniel', 'Matthew', 'Anthony', 'Donald', 'Mark', 'Steven', 'Kenneth', 'Andrew', 'Kevin',
                                'Lisa', 'Nancy', 'Betty', 'Helen', 'Sandra', 'Donna', 'Carol', 'Ruth', 'Sharon', 'Michelle',
                                'Emma', 'Olivia', 'Sophia', 'Ava', 'Isabella', 'Charlotte', 'Amelia', 'Mia', 'Harper', 'Evelyn',
                                'Alexander', 'Benjamin', 'Mason', 'Ethan', 'Jacob', 'Lucas', 'Logan', 'Jackson', 'Liam', 'Noah'];
    
    last_names TEXT[] := ARRAY['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
                               'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
                               'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson',
                               'Walker', 'Young', 'Allen', 'King', 'Wright', 'Scott', 'Torres', 'Nguyen', 'Hill', 'Flores',
                               'Green', 'Adams', 'Nelson', 'Baker', 'Hall', 'Rivera', 'Campbell', 'Mitchell', 'Carter', 'Roberts'];
    
    middle_names TEXT[] := ARRAY['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'J', 'K', 'L', 'M', 'N', 'P', 'R', 'S', 'T', 'W', 'Ann', 'Marie', 'Lynn', 'Jean', 'Lee', 'Ray'];
    
    titles TEXT[] := ARRAY['Mr.', 'Ms.', 'Mrs.', 'Dr.', NULL, NULL, NULL, NULL]; -- More NULLs for variety
    
    person_types TEXT[] := ARRAY['SC', 'IN', 'SP', 'EM', 'VC', 'GC']; -- Store Contact, Individual, Sales Person, Employee, Vendor Contact, General Contact
    
    i INTEGER;
    fname TEXT;
    lname TEXT;
    mname TEXT;
    ttl TEXT;
    ptype TEXT;
BEGIN
    FOR i IN 1..1500 LOOP
        fname := first_names[1 + (RANDOM() * (array_length(first_names, 1) - 1))::INTEGER];
        lname := last_names[1 + (RANDOM() * (array_length(last_names, 1) - 1))::INTEGER];
        mname := CASE WHEN RANDOM() < 0.7 THEN middle_names[1 + (RANDOM() * (array_length(middle_names, 1) - 1))::INTEGER] ELSE NULL END;
        ttl := titles[1 + (RANDOM() * (array_length(titles, 1) - 1))::INTEGER];
        
        -- Distribution: 40% Individual customers, 20% employees, 15% store contacts, 10% sales persons, 10% vendor contacts, 5% general
        IF i <= 600 THEN
            ptype := 'IN'; -- Individual customers
        ELSIF i <= 900 THEN
            ptype := 'EM'; -- Employees
        ELSIF i <= 1125 THEN
            ptype := 'SC'; -- Store contacts
        ELSIF i <= 1275 THEN
            ptype := 'SP'; -- Sales persons
        ELSIF i <= 1425 THEN
            ptype := 'VC'; -- Vendor contacts
        ELSE
            ptype := 'GC'; -- General contacts
        END IF;
        
        INSERT INTO person (persontype, title, firstname, middlename, lastname, emailpromotion)
        VALUES (
            ptype,
            ttl,
            fname,
            mname,
            lname,
            (RANDOM() * 2)::INTEGER
        );
    END LOOP;
END $$;

-- Create 300 Employees from the EM type persons
INSERT INTO employee (businessentityid, nationalidnumber, loginid, jobtitle, birthdate, maritalstatus, gender, hiredate, vacationhours, sickleavehours)
SELECT 
    businessentityid,
    'NID' || LPAD(businessentityid::TEXT, 9, '0'),
    'adventure-works\' || LOWER(firstname) || '.' || LOWER(lastname) || businessentityid::TEXT,
    CASE (ROW_NUMBER() OVER (ORDER BY businessentityid) % 20)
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
        WHEN 14 THEN 'Purchasing Manager'
        WHEN 15 THEN 'Purchasing Agent'
        WHEN 16 THEN 'Accounts Manager'
        WHEN 17 THEN 'Finance Manager'
        WHEN 18 THEN 'Human Resources Manager'
        ELSE 'Production Technician'
    END,
    DATE '1950-01-01' + (RANDOM() * 365 * 40)::INTEGER, -- Birth dates between 1950-1990
    CASE WHEN RANDOM() < 0.5 THEN 'S' ELSE 'M' END,
    CASE WHEN RANDOM() < 0.5 THEN 'M' ELSE 'F' END,
    DATE '2000-01-01' + (RANDOM() * 365 * 20)::INTEGER, -- Hire dates between 2000-2020
    (RANDOM() * 80)::SMALLINT,
    (RANDOM() * 40)::SMALLINT
FROM person
WHERE persontype = 'EM'
LIMIT 300;

-- Assign employees to departments
INSERT INTO employeedepartmenthistory (businessentityid, departmentid, shiftid, startdate)
SELECT 
    e.businessentityid,
    1 + (RANDOM() * 19)::INTEGER, -- Random department (1-20)
    1 + (RANDOM() * 2)::INTEGER,  -- Shift 1, 2, or 3
    e.hiredate
FROM employee e;

-- Create 1000 Customers from IN (Individual) type persons
INSERT INTO customer (personid, territoryid, accountnumber)
SELECT 
    businessentityid,
    1 + (RANDOM() * 10)::INTEGER,
    'AW' || LPAD((ROW_NUMBER() OVER (ORDER BY businessentityid))::TEXT, 8, '0')
FROM person
WHERE persontype = 'IN'
LIMIT 1000;

-- Product Categories (main categories)
INSERT INTO productcategory (name) VALUES
('Bikes'),
('Components'),
('Clothing'),
('Accessories'),
('Parts'),
('Tools'),
('Electronics'),
('Safety Equipment'),
('Maintenance'),
('Storage');

-- Product Subcategories (10-15 per category for total of ~100)
INSERT INTO productsubcategory (productcategoryid, name)
SELECT 
    pc.productcategoryid,
    pc.name || ' - ' || 
    CASE (ROW_NUMBER() OVER (PARTITION BY pc.productcategoryid))
        WHEN 1 THEN 'Road'
        WHEN 2 THEN 'Mountain'
        WHEN 3 THEN 'Touring'
        WHEN 4 THEN 'Standard'
        WHEN 5 THEN 'Professional'
        WHEN 6 THEN 'Sport'
        WHEN 7 THEN 'Casual'
        WHEN 8 THEN 'Performance'
        WHEN 9 THEN 'Economy'
        WHEN 10 THEN 'Premium'
        WHEN 11 THEN 'Deluxe'
        WHEN 12 THEN 'Basic'
        WHEN 13 THEN 'Advanced'
        WHEN 14 THEN 'Special'
        ELSE 'Custom'
    END
FROM productcategory pc
CROSS JOIN generate_series(1, 10) AS s(i);

-- Generate 1200 Products
DO $$
DECLARE
    product_prefixes TEXT[] := ARRAY['BK', 'FR', 'HL', 'PD', 'CH', 'WH', 'SD', 'HB', 'BR', 'GL', 'HM', 'PN', 'RD', 'FC', 'TL'];
    colors TEXT[] := ARRAY['Black', 'Blue', 'Red', 'Yellow', 'Silver', 'White', 'Green', 'Orange', 'Grey', 'Multi', NULL, NULL];
    sizes TEXT[] := ARRAY['S', 'M', 'L', 'XL', '38', '40', '42', '44', '46', '48', '50', '52', '54', '56', '58', '60', '62', NULL, NULL, NULL];
    i INTEGER;
    subcat_id INTEGER;
    prod_number TEXT;
    prod_color TEXT;
    prod_size TEXT;
    base_cost DECIMAL;
    markup DECIMAL;
BEGIN
    FOR i IN 1..1200 LOOP
        subcat_id := 1 + (RANDOM() * 99)::INTEGER; -- We have 100 subcategories
        prod_number := product_prefixes[1 + (RANDOM() * (array_length(product_prefixes, 1) - 1))::INTEGER] || '-' || LPAD(i::TEXT, 4, '0');
        prod_color := colors[1 + (RANDOM() * (array_length(colors, 1) - 1))::INTEGER];
        prod_size := sizes[1 + (RANDOM() * (array_length(sizes, 1) - 1))::INTEGER];
        base_cost := 10 + (RANDOM() * 990); -- Cost between $10 and $1000
        markup := 1.2 + (RANDOM() * 0.8); -- Markup between 20% and 100%
        
        INSERT INTO product (
            name, productnumber, makeflag, finishedgoodsflag, color, 
            safetystocklevel, reorderpoint, standardcost, listprice, 
            size, daystomanufacture, productsubcategoryid, sellstartdate
        )
        VALUES (
            'Product ' || prod_number || COALESCE(' - ' || prod_color, ''),
            prod_number,
            RANDOM() < 0.7,
            RANDOM() < 0.8,
            prod_color,
            10 + (RANDOM() * 490)::INTEGER,
            5 + (RANDOM() * 245)::INTEGER,
            base_cost,
            base_cost * markup,
            prod_size,
            1 + (RANDOM() * 6)::INTEGER,
            subcat_id,
            DATE '2019-01-01' + (RANDOM() * 365)::INTEGER
        );
    END LOOP;
END $$;

-- Generate 2000 Sales Orders over 2 years
DO $$
DECLARE
    i INTEGER;
    cust_id INTEGER;
    order_date DATE;
    ship_date DATE;
    subtotal DECIMAL;
    tax_rate DECIMAL := 0.08;
    freight_rate DECIMAL := 0.025;
BEGIN
    FOR i IN 1..2000 LOOP
        cust_id := 1 + (RANDOM() * 999)::INTEGER; -- Random customer from 1000 customers
        order_date := DATE '2022-01-01' + (RANDOM() * 730)::INTEGER; -- Orders over 2 years
        ship_date := order_date + (1 + (RANDOM() * 7)::INTEGER); -- Ship 1-7 days after order
        
        INSERT INTO salesorderheader (
            orderdate, duedate, shipdate, status, onlineorderflag,
            salesordernumber, customerid, territoryid, subtotal, modifieddate
        )
        VALUES (
            order_date,
            order_date + 10,
            ship_date,
            5, -- Shipped
            RANDOM() < 0.6, -- 60% online orders
            'SO' || LPAD(i::TEXT, 5, '0'),
            cust_id,
            1 + (RANDOM() * 10)::INTEGER,
            0, -- Will update after inserting details
            order_date
        );
    END LOOP;
END $$;

-- Generate 3-10 line items per order (approximately 10000 total order details)
DO $$
DECLARE
    order_rec RECORD;
    num_items INTEGER;
    j INTEGER;
    prod_id INTEGER;
    qty INTEGER;
    unit_price DECIMAL;
    line_total DECIMAL;
    order_subtotal DECIMAL;
BEGIN
    FOR order_rec IN SELECT salesorderid FROM salesorderheader LOOP
        num_items := 3 + (RANDOM() * 7)::INTEGER; -- 3-10 items per order
        order_subtotal := 0;
        
        FOR j IN 1..num_items LOOP
            prod_id := 1 + (RANDOM() * 1199)::INTEGER; -- Random product from 1200 products
            qty := 1 + (RANDOM() * 9)::INTEGER; -- Quantity 1-10
            
            -- Get the actual list price from the product
            SELECT listprice INTO unit_price FROM product WHERE productid = prod_id;
            
            -- Apply occasional discount
            IF RANDOM() < 0.2 THEN
                unit_price := unit_price * (0.8 + RANDOM() * 0.15); -- 5-20% discount
            END IF;
            
            line_total := unit_price * qty;
            order_subtotal := order_subtotal + line_total;
            
            INSERT INTO salesorderdetail (
                salesorderid, orderqty, productid, unitprice, linetotal
            )
            VALUES (
                order_rec.salesorderid,
                qty,
                prod_id,
                unit_price,
                line_total
            );
        END LOOP;
        
        -- Update the order header with calculated totals
        UPDATE salesorderheader 
        SET subtotal = order_subtotal,
            taxamt = order_subtotal * 0.08,
            freight = order_subtotal * 0.025,
            totaldue = order_subtotal * 1.105 -- subtotal + tax + freight
        WHERE salesorderid = order_rec.salesorderid;
    END LOOP;
END $$;

-- Add some variety to person email addresses (helps with realistic data)
UPDATE person 
SET additionalcontactinfo = '<email>' || LOWER(firstname) || '.' || LOWER(lastname) || '@adventure-works.com</email>'
WHERE persontype = 'EM';

UPDATE person 
SET additionalcontactinfo = '<email>' || LOWER(firstname) || LOWER(SUBSTRING(lastname, 1, 1)) || businessentityid::TEXT || '@email.com</email>'
WHERE persontype = 'IN';

-- Create summary statistics
DO $$
DECLARE
    person_count INTEGER;
    employee_count INTEGER;
    customer_count INTEGER;
    product_count INTEGER;
    order_count INTEGER;
    order_detail_count INTEGER;
    dept_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO person_count FROM person;
    SELECT COUNT(*) INTO employee_count FROM employee;
    SELECT COUNT(*) INTO customer_count FROM customer;
    SELECT COUNT(*) INTO product_count FROM product;
    SELECT COUNT(*) INTO order_count FROM salesorderheader;
    SELECT COUNT(*) INTO order_detail_count FROM salesorderdetail;
    SELECT COUNT(*) INTO dept_count FROM department;
    
    RAISE NOTICE 'Data Population Complete:';
    RAISE NOTICE '========================';
    RAISE NOTICE 'People: %', person_count;
    RAISE NOTICE 'Employees: %', employee_count;
    RAISE NOTICE 'Customers: %', customer_count;
    RAISE NOTICE 'Products: %', product_count;
    RAISE NOTICE 'Departments: %', dept_count;
    RAISE NOTICE 'Sales Orders: %', order_count;
    RAISE NOTICE 'Order Line Items: %', order_detail_count;
    RAISE NOTICE '========================';
END $$;