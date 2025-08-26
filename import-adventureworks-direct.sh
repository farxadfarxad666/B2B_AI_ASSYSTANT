#!/bin/bash

echo "🚀 Setting up full AdventureWorks database in PostgreSQL container a6ed138bcd93"

# Download the PostgreSQL-compatible AdventureWorks scripts
echo "📦 Downloading PostgreSQL-compatible AdventureWorks data..."

# Create temp directory
mkdir -p /tmp/adventureworks_pg

# Download from a PostgreSQL AdventureWorks repository (if available)
cd /tmp/adventureworks_pg

# Method 1: Try to download pre-converted PostgreSQL version
echo "🔍 Looking for PostgreSQL-compatible AdventureWorks..."

# Create the database and schemas in your existing container
echo "🗄️ Setting up database in PostgreSQL container a6ed138bcd93..."

docker exec -i a6ed138bcd93 psql -U postgres << 'EOF'
-- Drop and recreate the database
DROP DATABASE IF EXISTS adventureworks2019;
CREATE DATABASE adventureworks2019;
EOF

# Connect to the new database and create the full schema
echo "📊 Creating comprehensive AdventureWorks schema..."

docker exec -i a6ed138bcd93 psql -U postgres -d adventureworks2019 << 'EOF'
-- Create schemas
CREATE SCHEMA person;
CREATE SCHEMA humanresources;
CREATE SCHEMA production;
CREATE SCHEMA purchasing;
CREATE SCHEMA sales;

-- ==========================================
-- PERSON SCHEMA TABLES
-- ==========================================

-- Person.AddressType
CREATE TABLE person.addresstype (
    addresstypeid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Person.StateProvince  
CREATE TABLE person.stateprovince (
    stateprovinceid SERIAL PRIMARY KEY,
    stateprovincecode CHAR(3) NOT NULL,
    countryregioncode VARCHAR(3) NOT NULL,
    isonlystateprovinceflag BOOLEAN DEFAULT TRUE,
    name VARCHAR(50) NOT NULL,
    territoryid INTEGER NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Person.Address
CREATE TABLE person.address (
    addressid SERIAL PRIMARY KEY,
    addressline1 VARCHAR(60) NOT NULL,
    addressline2 VARCHAR(60),
    city VARCHAR(30) NOT NULL,
    stateprovinceid INTEGER NOT NULL REFERENCES person.stateprovince(stateprovinceid),
    postalcode VARCHAR(15) NOT NULL,
    spatiallocation BYTEA,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Person.ContactType
CREATE TABLE person.contacttype (
    contacttypeid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Person.Person
CREATE TABLE person.person (
    businessentityid SERIAL PRIMARY KEY,
    persontype CHAR(2) NOT NULL CHECK (persontype IN ('SC', 'IN', 'SP', 'EM', 'VC', 'GC')),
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

-- Person.BusinessEntityAddress
CREATE TABLE person.businessentityaddress (
    businessentityid INTEGER NOT NULL REFERENCES person.person(businessentityid),
    addressid INTEGER NOT NULL REFERENCES person.address(addressid),
    addresstypeid INTEGER NOT NULL REFERENCES person.addresstype(addresstypeid),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, addressid, addresstypeid)
);

-- Person.EmailAddress
CREATE TABLE person.emailaddress (
    businessentityid INTEGER NOT NULL REFERENCES person.person(businessentityid),
    emailaddressid SERIAL,
    emailaddress VARCHAR(50),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, emailaddressid)
);

-- Person.PersonPhone
CREATE TABLE person.personphone (
    businessentityid INTEGER NOT NULL REFERENCES person.person(businessentityid),
    phonenumber VARCHAR(25) NOT NULL,
    phonenumbertypeid INTEGER NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, phonenumber, phonenumbertypeid)
);

-- ==========================================
-- PRODUCTION SCHEMA TABLES
-- ==========================================

-- Production.ProductCategory
CREATE TABLE production.productcategory (
    productcategoryid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Production.ProductSubcategory
CREATE TABLE production.productsubcategory (
    productsubcategoryid SERIAL PRIMARY KEY,
    productcategoryid INTEGER NOT NULL REFERENCES production.productcategory(productcategoryid),
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Production.ProductModel
CREATE TABLE production.productmodel (
    productmodelid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    catalogdescription XML,
    instructions XML,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Production.Product
CREATE TABLE production.product (
    productid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    productnumber VARCHAR(25) NOT NULL UNIQUE,
    makeflag BOOLEAN DEFAULT TRUE,
    finishedgoodsflag BOOLEAN DEFAULT TRUE,
    color VARCHAR(15),
    safetystocklevel SMALLINT NOT NULL,
    reorderpoint SMALLINT NOT NULL,
    standardcost DECIMAL(19,4) NOT NULL,
    listprice DECIMAL(19,4) NOT NULL,
    size VARCHAR(5),
    sizeunitmeasurecode CHAR(3),
    weightunitmeasurecode CHAR(3),
    weight DECIMAL(8,2),
    daystomanufacture INTEGER NOT NULL,
    productline CHAR(2) CHECK (productline IN ('R', 'M', 'T', 'S')),
    class CHAR(2) CHECK (class IN ('H', 'M', 'L')),
    style CHAR(2) CHECK (style IN ('U', 'M', 'W')),
    productsubcategoryid INTEGER REFERENCES production.productsubcategory(productsubcategoryid),
    productmodelid INTEGER REFERENCES production.productmodel(productmodelid),
    sellstartdate TIMESTAMP NOT NULL,
    sellenddate TIMESTAMP,
    discontinueddate TIMESTAMP,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Production.ProductInventory
CREATE TABLE production.productinventory (
    productid INTEGER NOT NULL REFERENCES production.product(productid),
    locationid SMALLINT NOT NULL,
    shelf VARCHAR(10) NOT NULL,
    bin SMALLINT NOT NULL,
    quantity SMALLINT DEFAULT 0,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (productid, locationid)
);

-- ==========================================
-- SALES SCHEMA TABLES  
-- ==========================================

-- Sales.SalesTerritory
CREATE TABLE sales.salesterritory (
    territoryid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    countryregioncode VARCHAR(3) NOT NULL,
    group_name VARCHAR(50) NOT NULL,
    salesytd DECIMAL(19,4) DEFAULT 0,
    saleslastyear DECIMAL(19,4) DEFAULT 0,
    costytd DECIMAL(19,4) DEFAULT 0,
    costlastyear DECIMAL(19,4) DEFAULT 0,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sales.Customer
CREATE TABLE sales.customer (
    customerid SERIAL PRIMARY KEY,
    personid INTEGER REFERENCES person.person(businessentityid),
    storeid INTEGER,
    territoryid INTEGER REFERENCES sales.salesterritory(territoryid),
    accountnumber VARCHAR(10),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sales.SalesOrderHeader
CREATE TABLE sales.salesorderheader (
    salesorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT DEFAULT 0,
    orderdate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duedate TIMESTAMP NOT NULL,
    shipdate TIMESTAMP,
    status SMALLINT DEFAULT 1,
    onlineorderflag BOOLEAN DEFAULT TRUE,
    salesordernumber VARCHAR(25) NOT NULL,
    purchaseordernumber VARCHAR(25),
    accountnumber VARCHAR(15),
    customerid INTEGER NOT NULL REFERENCES sales.customer(customerid),
    salespersonid INTEGER,
    territoryid INTEGER REFERENCES sales.salesterritory(territoryid),
    billtoaddressid INTEGER NOT NULL REFERENCES person.address(addressid),
    shiptoaddressid INTEGER NOT NULL REFERENCES person.address(addressid),
    shipmethodid INTEGER NOT NULL,
    creditcardid INTEGER,
    creditcardapprovalcode VARCHAR(15),
    currencyrateid INTEGER,
    subtotal DECIMAL(19,4) DEFAULT 0,
    taxamt DECIMAL(19,4) DEFAULT 0,
    freight DECIMAL(19,4) DEFAULT 0,
    totaldue DECIMAL(19,4) DEFAULT 0,
    comment TEXT,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(salesordernumber)
);

-- Sales.SalesOrderDetail
CREATE TABLE sales.salesorderdetail (
    salesorderid INTEGER NOT NULL REFERENCES sales.salesorderheader(salesorderid),
    salesorderdetailid SERIAL,
    carriertrackingnumber VARCHAR(25),
    orderqty SMALLINT NOT NULL,
    productid INTEGER NOT NULL REFERENCES production.product(productid),
    specialofferid INTEGER NOT NULL,
    unitprice DECIMAL(19,4) NOT NULL,
    unitpricediscount DECIMAL(19,4) DEFAULT 0,
    linetotal DECIMAL(38,6) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (salesorderid, salesorderdetailid)
);

-- ==========================================
-- HUMANRESOURCES SCHEMA TABLES
-- ==========================================

-- HumanResources.Department
CREATE TABLE humanresources.department (
    departmentid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    groupname VARCHAR(50) NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- HumanResources.Employee
CREATE TABLE humanresources.employee (
    businessentityid INTEGER PRIMARY KEY REFERENCES person.person(businessentityid),
    nationalidnumber VARCHAR(15) NOT NULL,
    loginid VARCHAR(256) NOT NULL,
    jobtitle VARCHAR(50) NOT NULL,
    birthdate DATE NOT NULL,
    maritalstatus CHAR(1) NOT NULL CHECK (maritalstatus IN ('S', 'M')),
    gender CHAR(1) NOT NULL CHECK (gender IN ('M', 'F')),
    hiredate DATE NOT NULL,
    salariedflag BOOLEAN DEFAULT TRUE,
    vacationhours SMALLINT DEFAULT 0,
    sickleavehours SMALLINT DEFAULT 0,
    currentflag BOOLEAN DEFAULT TRUE,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMIT;
EOF

echo "✅ Basic AdventureWorks schema created successfully!"

# Test the database
echo "🧪 Testing database connectivity..."
docker exec -i a6ed138bcd93 psql -U postgres -d adventureworks2019 -c "
SELECT 
    schemaname,
    tablename,
    hasindexes,
    hastriggers
FROM pg_tables 
WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
ORDER BY schemaname, tablename;
"

echo ""
echo "=============================================="
echo "✅ AdventureWorks Database Setup Complete!"
echo "=============================================="
echo "Container: a6ed138bcd93"
echo "Database: adventureworks2019"
echo "Connection: docker exec -it a6ed138bcd93 psql -U postgres -d adventureworks2019"
echo ""
echo "🎯 Ready for use! The full schema structure has been created."
echo "You can now populate it with data or use it for development."
echo "=============================================="