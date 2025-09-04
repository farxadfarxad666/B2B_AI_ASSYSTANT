-- Create AdventureWorks Schema
-- Drop existing tables if they exist
DROP TABLE IF EXISTS salesorderdetail CASCADE;
DROP TABLE IF EXISTS salesorderheader CASCADE;
DROP TABLE IF EXISTS customer CASCADE;
DROP TABLE IF EXISTS employee CASCADE;
DROP TABLE IF EXISTS employeedepartmenthistory CASCADE;
DROP TABLE IF EXISTS department CASCADE;
DROP TABLE IF EXISTS product CASCADE;
DROP TABLE IF EXISTS productsubcategory CASCADE;
DROP TABLE IF EXISTS productcategory CASCADE;
DROP TABLE IF EXISTS person CASCADE;
DROP TABLE IF EXISTS address CASCADE;
DROP TABLE IF EXISTS stateprovince CASCADE;
DROP TABLE IF EXISTS countryregion CASCADE;

-- Create tables
CREATE TABLE IF NOT EXISTS countryregion (
    countryregioncode VARCHAR(3) PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stateprovince (
    stateprovinceid SERIAL PRIMARY KEY,
    stateprovincecode VARCHAR(3),
    countryregioncode VARCHAR(3) REFERENCES countryregion(countryregioncode),
    name VARCHAR(50) NOT NULL,
    territoryid INTEGER,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS address (
    addressid SERIAL PRIMARY KEY,
    addressline1 VARCHAR(60) NOT NULL,
    addressline2 VARCHAR(60),
    city VARCHAR(30) NOT NULL,
    stateprovinceid INTEGER REFERENCES stateprovince(stateprovinceid),
    postalcode VARCHAR(15),
    spatiallocation GEOGRAPHY,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS person (
    businessentityid SERIAL PRIMARY KEY,
    persontype VARCHAR(2) NOT NULL CHECK (persontype IN ('SC', 'IN', 'SP', 'EM', 'VC', 'GC')),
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

CREATE TABLE IF NOT EXISTS department (
    departmentid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    groupname VARCHAR(50) NOT NULL,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS employee (
    businessentityid INTEGER PRIMARY KEY REFERENCES person(businessentityid),
    nationalidnumber VARCHAR(15) NOT NULL UNIQUE,
    loginid VARCHAR(256) NOT NULL UNIQUE,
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

CREATE TABLE IF NOT EXISTS employeedepartmenthistory (
    businessentityid INTEGER NOT NULL REFERENCES employee(businessentityid),
    departmentid SMALLINT NOT NULL REFERENCES department(departmentid),
    shiftid SMALLINT NOT NULL,
    startdate DATE NOT NULL,
    enddate DATE,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, departmentid, shiftid, startdate)
);

CREATE TABLE IF NOT EXISTS customer (
    customerid SERIAL PRIMARY KEY,
    personid INTEGER REFERENCES person(businessentityid),
    storeid INTEGER,
    territoryid INTEGER,
    accountnumber VARCHAR(10) NOT NULL UNIQUE,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS productcategory (
    productcategoryid SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS productsubcategory (
    productsubcategoryid SERIAL PRIMARY KEY,
    productcategoryid INTEGER NOT NULL REFERENCES productcategory(productcategoryid),
    name VARCHAR(50) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS product (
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
    sizeunitmeasurecode VARCHAR(3),
    weightunitmeasurecode VARCHAR(3),
    weight DECIMAL(8,2),
    daystomanufacture INTEGER NOT NULL,
    productline VARCHAR(2),
    class VARCHAR(2),
    style VARCHAR(2),
    productsubcategoryid INTEGER REFERENCES productsubcategory(productsubcategoryid),
    productmodelid INTEGER,
    sellstartdate DATE NOT NULL,
    sellenddate DATE,
    discontinueddate DATE,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS salesorderheader (
    salesorderid SERIAL PRIMARY KEY,
    revisionnumber SMALLINT DEFAULT 0,
    orderdate DATE NOT NULL,
    duedate DATE NOT NULL,
    shipdate DATE,
    status SMALLINT DEFAULT 1,
    onlineorderflag BOOLEAN DEFAULT TRUE,
    salesordernumber VARCHAR(25) NOT NULL UNIQUE,
    purchaseordernumber VARCHAR(25),
    accountnumber VARCHAR(15),
    customerid INTEGER NOT NULL REFERENCES customer(customerid),
    salespersonid INTEGER,
    territoryid INTEGER,
    billtoaddressid INTEGER,
    shiptoaddressid INTEGER,
    shipmethodid INTEGER,
    creditcardid INTEGER,
    creditcardapprovalcode VARCHAR(15),
    currencyrateid INTEGER,
    subtotal DECIMAL(19,4) DEFAULT 0,
    taxamt DECIMAL(19,4) DEFAULT 0,
    freight DECIMAL(19,4) DEFAULT 0,
    totaldue DECIMAL(19,4) DEFAULT 0,
    comment VARCHAR(128),
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS salesorderdetail (
    salesorderid INTEGER NOT NULL REFERENCES salesorderheader(salesorderid),
    salesorderdetailid SERIAL,
    carriertrackingnumber VARCHAR(25),
    orderqty SMALLINT NOT NULL,
    productid INTEGER NOT NULL REFERENCES product(productid),
    specialofferid INTEGER NOT NULL DEFAULT 1,
    unitprice DECIMAL(19,4) NOT NULL,
    unitpricediscount DECIMAL(19,4) DEFAULT 0,
    linetotal DECIMAL(38,6) NOT NULL,
    rowguid UUID DEFAULT gen_random_uuid(),
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (salesorderid, salesorderdetailid)
);

-- Create indexes for better performance
CREATE INDEX idx_person_lastname ON person(lastname);
CREATE INDEX idx_person_persontype ON person(persontype);
CREATE INDEX idx_employee_jobtitle ON employee(jobtitle);
CREATE INDEX idx_product_name ON product(name);
CREATE INDEX idx_salesorderheader_orderdate ON salesorderheader(orderdate);
CREATE INDEX idx_salesorderheader_customerid ON salesorderheader(customerid);