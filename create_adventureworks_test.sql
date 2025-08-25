-- AdventureWorks-Style Test Database for MCP Server
-- Based on AdventureWorks sample data structure

CREATE DATABASE adventureworks_test;
\c adventureworks_test;

-- Create schemas
CREATE SCHEMA sales;
CREATE SCHEMA production;
CREATE SCHEMA purchasing;
CREATE SCHEMA humanresources;

-- Sales Schema Tables
CREATE TABLE sales.customer (
    customer_id SERIAL PRIMARY KEY,
    person_type VARCHAR(2) NOT NULL DEFAULT 'IN',
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20),
    address_line1 VARCHAR(100),
    city VARCHAR(50),
    state_province VARCHAR(50),
    postal_code VARCHAR(15),
    country VARCHAR(50) DEFAULT 'USA',
    territory_id INTEGER,
    customer_type VARCHAR(10) DEFAULT 'Individual',
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales.sales_territory (
    territory_id SERIAL PRIMARY KEY,
    territory_name VARCHAR(50) NOT NULL,
    country_region VARCHAR(50),
    sales_ytd DECIMAL(15,2) DEFAULT 0,
    sales_last_year DECIMAL(15,2) DEFAULT 0,
    cost_ytd DECIMAL(15,2) DEFAULT 0,
    cost_last_year DECIMAL(15,2) DEFAULT 0
);

CREATE TABLE production.product_category (
    product_category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE production.product_subcategory (
    product_subcategory_id SERIAL PRIMARY KEY,
    subcategory_name VARCHAR(50) NOT NULL,
    product_category_id INTEGER REFERENCES production.product_category(product_category_id),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE production.product (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    product_number VARCHAR(25) UNIQUE NOT NULL,
    make_flag BOOLEAN DEFAULT TRUE,
    finished_goods_flag BOOLEAN DEFAULT TRUE,
    color VARCHAR(15),
    safety_stock_level INTEGER DEFAULT 1000,
    reorder_point INTEGER DEFAULT 750,
    standard_cost DECIMAL(10,4) DEFAULT 0,
    list_price DECIMAL(10,4) NOT NULL,
    size VARCHAR(5),
    size_unit_measure_code CHAR(3),
    weight DECIMAL(8,2),
    weight_unit_measure_code CHAR(3),
    days_to_manufacture INTEGER DEFAULT 0,
    product_line CHAR(2),
    class CHAR(2),
    style CHAR(2),
    product_subcategory_id INTEGER REFERENCES production.product_subcategory(product_subcategory_id),
    sell_start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sell_end_date TIMESTAMP,
    discontinued_date TIMESTAMP,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales.sales_order_header (
    sales_order_id SERIAL PRIMARY KEY,
    order_number VARCHAR(25) UNIQUE NOT NULL,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    due_date TIMESTAMP,
    ship_date TIMESTAMP,
    status INTEGER DEFAULT 1, -- 1=Pending, 2=Approved, 3=Shipped, 4=Completed, 5=Cancelled
    online_order_flag BOOLEAN DEFAULT FALSE,
    customer_id INTEGER REFERENCES sales.customer(customer_id),
    territory_id INTEGER REFERENCES sales.sales_territory(territory_id),
    bill_to_address_line1 VARCHAR(100),
    bill_to_city VARCHAR(50),
    ship_to_address_line1 VARCHAR(100),
    ship_to_city VARCHAR(50),
    ship_method VARCHAR(50) DEFAULT 'Standard Ground',
    freight DECIMAL(10,4) DEFAULT 0,
    tax_amt DECIMAL(10,4) DEFAULT 0,
    subtotal DECIMAL(15,2) NOT NULL DEFAULT 0,
    total_due DECIMAL(15,2) NOT NULL DEFAULT 0,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales.sales_order_detail (
    sales_order_detail_id SERIAL PRIMARY KEY,
    sales_order_id INTEGER REFERENCES sales.sales_order_header(sales_order_id),
    order_qty INTEGER NOT NULL,
    product_id INTEGER REFERENCES production.product(product_id),
    unit_price DECIMAL(10,4) NOT NULL,
    unit_price_discount DECIMAL(4,4) DEFAULT 0,
    line_total AS (order_qty * unit_price * (1 - unit_price_discount)),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE humanresources.employee (
    employee_id SERIAL PRIMARY KEY,
    employee_number VARCHAR(15) UNIQUE NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    job_title VARCHAR(100),
    hire_date DATE NOT NULL,
    birth_date DATE,
    gender CHAR(1),
    marital_status CHAR(1),
    salary DECIMAL(10,2),
    department VARCHAR(50),
    territory_id INTEGER REFERENCES sales.sales_territory(territory_id),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchasing.vendor (
    vendor_id SERIAL PRIMARY KEY,
    vendor_name VARCHAR(100) NOT NULL,
    credit_rating INTEGER CHECK (credit_rating BETWEEN 1 AND 5),
    preferred_vendor_status BOOLEAN DEFAULT FALSE,
    active_flag BOOLEAN DEFAULT TRUE,
    website VARCHAR(200),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Sample Data
INSERT INTO sales.sales_territory (territory_name, country_region, sales_ytd, sales_last_year) VALUES
('Northwest', 'United States', 7887186.7882, 3298694.4938),
('Northeast', 'United States', 2402176.8876, 3607148.9371),
('Central', 'United States', 3072175.118, 3205014.0767),
('Southwest', 'United States', 10510057.876, 8814866.5397),
('Southeast', 'United States', 2538667.2515, 1458686.6427),
('Canada', 'Canada', 6771829.1376, 5693988.86),
('France', 'France', 4772398.3078, 2396539.7601),
('Germany', 'Germany', 3805202.3478, 1307949.7917),
('Australia', 'Australia', 5977814.9154, 2278548.9776),
('United Kingdom', 'United Kingdom', 5012905.3656, 1635823.3967);

INSERT INTO production.product_category (category_name) VALUES
('Bikes'), 
('Components'), 
('Clothing'), 
('Accessories');

INSERT INTO production.product_subcategory (subcategory_name, product_category_id) VALUES
('Mountain Bikes', 1),
('Road Bikes', 1),
('Touring Bikes', 1),
('Wheels', 2),
('Brakes', 2),
('Chains', 2),
('Jerseys', 3),
('Shorts', 3),
('Gloves', 4),
('Helmets', 4);

INSERT INTO production.product (product_name, product_number, color, standard_cost, list_price, product_subcategory_id) VALUES
('Mountain-100 Black, 38', 'BK-M82B-38', 'Black', 1912.1544, 3374.99, 1),
('Mountain-100 Black, 42', 'BK-M82B-42', 'Black', 1912.1544, 3374.99, 1),
('Mountain-100 Black, 44', 'BK-M82B-44', 'Black', 1912.1544, 3374.99, 1),
('Road-150 Red, 62', 'BK-R93R-62', 'Red', 2171.2942, 3578.27, 2),
('Road-150 Red, 44', 'BK-R93R-44', 'Red', 2171.2942, 3578.27, 2),
('Touring-1000 Blue, 54', 'BK-T79U-54', 'Blue', 1481.9379, 2384.07, 3),
('Mountain Bike Socks, M', 'SO-B909-M', 'White', 3.3963, 9.50, NULL),
('HL Mountain Frame - Black, 42', 'FR-M21B-42', 'Black', 739.041, 1349.60, NULL),
('Sport-100 Helmet, Red', 'HL-U509-R', 'Red', 13.0863, 34.99, 10),
('Water Bottle - 30 oz.', 'WB-H098', 'Blue', 1.8663, 4.99, NULL);

-- Generate realistic customer data
INSERT INTO sales.customer (first_name, last_name, email, phone, address_line1, city, state_province, postal_code, territory_id, customer_type)
SELECT 
    CASE (random() * 10)::INTEGER
        WHEN 0 THEN 'John' WHEN 1 THEN 'Jane' WHEN 2 THEN 'Michael' 
        WHEN 3 THEN 'Sarah' WHEN 4 THEN 'David' WHEN 5 THEN 'Emily'
        WHEN 6 THEN 'Robert' WHEN 7 THEN 'Lisa' WHEN 8 THEN 'James'
        ELSE 'Maria'
    END,
    CASE (random() * 10)::INTEGER
        WHEN 0 THEN 'Smith' WHEN 1 THEN 'Johnson' WHEN 2 THEN 'Williams'
        WHEN 3 THEN 'Brown' WHEN 4 THEN 'Jones' WHEN 5 THEN 'Garcia'
        WHEN 6 THEN 'Miller' WHEN 7 THEN 'Davis' WHEN 8 THEN 'Rodriguez'
        ELSE 'Wilson'
    END,
    'customer' || gs || '@email.com',
    '555-' || LPAD((random() * 999)::TEXT, 3, '0') || '-' || LPAD((random() * 9999)::TEXT, 4, '0'),
    (random() * 9999)::INTEGER || ' Main St',
    CASE (random() * 5)::INTEGER
        WHEN 0 THEN 'Seattle' WHEN 1 THEN 'Portland' WHEN 2 THEN 'San Francisco'
        WHEN 3 THEN 'Los Angeles' WHEN 4 THEN 'Denver' ELSE 'Chicago'
    END,
    CASE (random() * 5)::INTEGER
        WHEN 0 THEN 'WA' WHEN 1 THEN 'OR' WHEN 2 THEN 'CA'
        WHEN 3 THEN 'CA' WHEN 4 THEN 'CO' ELSE 'IL'
    END,
    LPAD((random() * 99999)::TEXT, 5, '0'),
    (random() * 10 + 1)::INTEGER,
    CASE WHEN random() > 0.7 THEN 'Business' ELSE 'Individual' END
FROM generate_series(1, 1000) gs;

-- Generate sales orders with realistic patterns
INSERT INTO sales.sales_order_header (order_number, order_date, customer_id, territory_id, subtotal, total_due, status)
SELECT 
    'AW' || LPAD(gs::TEXT, 8, '0'),
    CURRENT_DATE - (random() * 365)::INTEGER,
    (random() * 1000 + 1)::INTEGER,
    (random() * 10 + 1)::INTEGER,
    (random() * 5000 + 100)::DECIMAL(15,2),
    (random() * 5000 + 100)::DECIMAL(15,2) * 1.08, -- Add tax
    CASE 
        WHEN random() > 0.9 THEN 5 -- 10% cancelled
        WHEN random() > 0.8 THEN 1 -- 10% pending
        WHEN random() > 0.3 THEN 4 -- 50% completed
        ELSE 3 -- 30% shipped
    END
FROM generate_series(1, 2000) gs;

-- Generate order details
INSERT INTO sales.sales_order_detail (sales_order_id, product_id, order_qty, unit_price)
SELECT 
    soh.sales_order_id,
    (random() * 10 + 1)::INTEGER,
    (random() * 5 + 1)::INTEGER,
    p.list_price * (0.8 + random() * 0.4) -- Random discount/markup
FROM sales.sales_order_header soh
CROSS JOIN LATERAL (
    SELECT * FROM generate_series(1, (random() * 3 + 1)::INTEGER)
) gs(line_num)
JOIN production.product p ON p.product_id = (random() * 10 + 1)::INTEGER;

-- Generate employee data
INSERT INTO humanresources.employee (employee_number, first_name, last_name, email, job_title, hire_date, salary, department, territory_id)
SELECT 
    'EMP' || LPAD(gs::TEXT, 5, '0'),
    CASE (random() * 8)::INTEGER
        WHEN 0 THEN 'Alex' WHEN 1 THEN 'Chris' WHEN 2 THEN 'Jordan'
        WHEN 3 THEN 'Taylor' WHEN 4 THEN 'Morgan' WHEN 5 THEN 'Casey'
        WHEN 6 THEN 'Jamie' WHEN 7 THEN 'Quinn' ELSE 'Drew'
    END,
    CASE (random() * 8)::INTEGER
        WHEN 0 THEN 'Anderson' WHEN 1 THEN 'Thompson' WHEN 2 THEN 'White'
        WHEN 3 THEN 'Harris' WHEN 4 THEN 'Martin' WHEN 5 THEN 'Jackson'
        WHEN 6 THEN 'Clark' WHEN 7 THEN 'Lewis' ELSE 'Walker'
    END,
    'emp' || gs || '@adventureworks.com',
    CASE (random() * 6)::INTEGER
        WHEN 0 THEN 'Sales Representative' WHEN 1 THEN 'Sales Manager'
        WHEN 2 THEN 'Product Manager' WHEN 3 THEN 'Marketing Specialist'
        WHEN 4 THEN 'Customer Service Rep' ELSE 'Data Analyst'
    END,
    CURRENT_DATE - (random() * 2000 + 365)::INTEGER,
    (random() * 80000 + 40000)::INTEGER,
    CASE (random() * 4)::INTEGER
        WHEN 0 THEN 'Sales' WHEN 1 THEN 'Marketing'
        WHEN 2 THEN 'Customer Service' ELSE 'Operations'
    END,
    (random() * 10 + 1)::INTEGER
FROM generate_series(1, 100) gs;

-- Add vendor data
INSERT INTO purchasing.vendor (vendor_name, credit_rating, preferred_vendor_status, website) VALUES
('Bike Components Inc', 4, true, 'www.bikecomponents.com'),
('Mountain Gear Supply', 3, false, 'www.mountaingear.com'),
('Road Racing Parts', 5, true, 'www.roadracingparts.com'),
('Cycling Apparel Co', 4, true, 'www.cyclingapparel.com'),
('Adventure Accessories', 3, false, 'www.adventureaccessories.com');

-- Create indexes for better performance
CREATE INDEX idx_customer_territory ON sales.customer(territory_id);
CREATE INDEX idx_order_customer ON sales.sales_order_header(customer_id);
CREATE INDEX idx_order_date ON sales.sales_order_header(order_date);
CREATE INDEX idx_order_status ON sales.sales_order_header(status);
CREATE INDEX idx_order_detail_order ON sales.sales_order_detail(sales_order_id);
CREATE INDEX idx_order_detail_product ON sales.sales_order_detail(product_id);
CREATE INDEX idx_product_subcategory ON production.product(product_subcategory_id);

-- Create views for common business queries
CREATE VIEW sales.sales_summary AS
SELECT 
    t.territory_name,
    COUNT(DISTINCT c.customer_id) as customer_count,
    COUNT(DISTINCT soh.sales_order_id) as order_count,
    SUM(soh.total_due) as total_sales,
    AVG(soh.total_due) as avg_order_value
FROM sales.sales_territory t
LEFT JOIN sales.customer c ON t.territory_id = c.territory_id
LEFT JOIN sales.sales_order_header soh ON c.customer_id = soh.customer_id
GROUP BY t.territory_id, t.territory_name;

CREATE VIEW production.product_sales AS
SELECT 
    p.product_name,
    pc.category_name,
    psc.subcategory_name,
    COUNT(sod.sales_order_detail_id) as times_sold,
    SUM(sod.order_qty) as total_quantity_sold,
    SUM(sod.line_total) as total_revenue,
    AVG(sod.unit_price) as avg_selling_price
FROM production.product p
LEFT JOIN production.product_subcategory psc ON p.product_subcategory_id = psc.product_subcategory_id
LEFT JOIN production.product_category pc ON psc.product_category_id = pc.product_category_id
LEFT JOIN sales.sales_order_detail sod ON p.product_id = sod.product_id
GROUP BY p.product_id, p.product_name, pc.category_name, psc.subcategory_name;

-- Show database summary
SELECT 'customers' as table_name, COUNT(*) as record_count FROM sales.customer
UNION ALL
SELECT 'orders' as table_name, COUNT(*) as record_count FROM sales.sales_order_header
UNION ALL
SELECT 'order_details' as table_name, COUNT(*) as record_count FROM sales.sales_order_detail
UNION ALL
SELECT 'products' as table_name, COUNT(*) as record_count FROM production.product
UNION ALL
SELECT 'employees' as table_name, COUNT(*) as record_count FROM humanresources.employee;

COMMIT;