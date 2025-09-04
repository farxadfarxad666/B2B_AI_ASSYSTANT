-- Fix and populate sales orders
-- First check the actual customer IDs
DO $$
DECLARE
    min_cust_id INTEGER;
    max_cust_id INTEGER;
BEGIN
    SELECT MIN(customerid), MAX(customerid) INTO min_cust_id, max_cust_id FROM customer;
    RAISE NOTICE 'Customer ID range: % to %', min_cust_id, max_cust_id;
END $$;

-- Generate 2000 Sales Orders
DO $$
DECLARE
    i INTEGER;
    cust_id INTEGER;
    order_date DATE;
    ship_date DATE;
    min_cust_id INTEGER;
    max_cust_id INTEGER;
BEGIN
    SELECT MIN(customerid), MAX(customerid) INTO min_cust_id, max_cust_id FROM customer;
    
    FOR i IN 1..2000 LOOP
        cust_id := min_cust_id + (RANDOM() * (max_cust_id - min_cust_id))::INTEGER;
        order_date := DATE '2022-01-01' + (RANDOM() * 730)::INTEGER;
        ship_date := order_date + (1 + (RANDOM() * 7)::INTEGER);
        
        INSERT INTO salesorderheader (
            orderdate, duedate, shipdate, status, onlineorderflag,
            salesordernumber, customerid, territoryid, subtotal, modifieddate
        )
        VALUES (
            order_date,
            order_date + 10,
            ship_date,
            5,
            RANDOM() < 0.6,
            'SO' || LPAD((70000 + i)::TEXT, 5, '0'),
            cust_id,
            1 + (RANDOM() * 10)::INTEGER,
            0,
            order_date
        );
    END LOOP;
    
    RAISE NOTICE 'Created % sales orders', i-1;
END $$;

-- Generate order details (3-10 items per order)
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
    min_prod_id INTEGER;
    max_prod_id INTEGER;
    total_details INTEGER := 0;
BEGIN
    SELECT MIN(productid), MAX(productid) INTO min_prod_id, max_prod_id FROM product;
    
    FOR order_rec IN SELECT salesorderid FROM salesorderheader LOOP
        num_items := 3 + (RANDOM() * 7)::INTEGER;
        order_subtotal := 0;
        
        FOR j IN 1..num_items LOOP
            prod_id := min_prod_id + (RANDOM() * (max_prod_id - min_prod_id))::INTEGER;
            qty := 1 + (RANDOM() * 9)::INTEGER;
            
            SELECT listprice INTO unit_price FROM product WHERE productid = prod_id;
            
            IF unit_price IS NULL THEN
                unit_price := 50 + (RANDOM() * 500);
            END IF;
            
            IF RANDOM() < 0.2 THEN
                unit_price := unit_price * (0.8 + RANDOM() * 0.15);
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
            
            total_details := total_details + 1;
        END LOOP;
        
        UPDATE salesorderheader 
        SET subtotal = order_subtotal,
            taxamt = order_subtotal * 0.08,
            freight = order_subtotal * 0.025,
            totaldue = order_subtotal * 1.105
        WHERE salesorderid = order_rec.salesorderid;
    END LOOP;
    
    RAISE NOTICE 'Created % order detail lines', total_details;
END $$;

-- Add more customers to reach 1000
INSERT INTO customer (personid, territoryid, accountnumber)
SELECT 
    businessentityid,
    1 + (RANDOM() * 10)::INTEGER,
    'AW' || LPAD((1000 + ROW_NUMBER() OVER (ORDER BY businessentityid))::TEXT, 8, '0')
FROM person
WHERE persontype = 'IN' 
AND businessentityid NOT IN (SELECT personid FROM customer WHERE personid IS NOT NULL)
LIMIT 400;

-- Final statistics
DO $$
DECLARE
    person_count INTEGER;
    employee_count INTEGER;
    customer_count INTEGER;
    product_count INTEGER;
    order_count INTEGER;
    order_detail_count INTEGER;
    dept_count INTEGER;
    total_revenue DECIMAL;
BEGIN
    SELECT COUNT(*) INTO person_count FROM person;
    SELECT COUNT(*) INTO employee_count FROM employee;
    SELECT COUNT(*) INTO customer_count FROM customer;
    SELECT COUNT(*) INTO product_count FROM product;
    SELECT COUNT(*) INTO order_count FROM salesorderheader;
    SELECT COUNT(*) INTO order_detail_count FROM salesorderdetail;
    SELECT COUNT(*) INTO dept_count FROM department;
    SELECT COALESCE(SUM(totaldue), 0) INTO total_revenue FROM salesorderheader;
    
    RAISE NOTICE '';
    RAISE NOTICE '=================================';
    RAISE NOTICE 'DATABASE POPULATION COMPLETE';
    RAISE NOTICE '=================================';
    RAISE NOTICE 'People Records: %', person_count;
    RAISE NOTICE 'Employees: %', employee_count;
    RAISE NOTICE 'Customers: %', customer_count;
    RAISE NOTICE 'Products: %', product_count;
    RAISE NOTICE 'Departments: %', dept_count;
    RAISE NOTICE 'Sales Orders: %', order_count;
    RAISE NOTICE 'Order Line Items: %', order_detail_count;
    RAISE NOTICE 'Total Revenue: $%', TO_CHAR(total_revenue, 'FM999,999,999.00');
    RAISE NOTICE '=================================';
END $$;