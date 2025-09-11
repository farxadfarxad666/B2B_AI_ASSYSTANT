-- Fix the missing Employee-Department relationship in AdventureWorks database
-- This creates the bridge table that connects employees to departments

-- Create the employeedepartmenthistory table in humanresources schema
CREATE TABLE IF NOT EXISTS humanresources.employeedepartmenthistory (
    businessentityid INTEGER NOT NULL,
    departmentid SMALLINT NOT NULL,
    shiftid SMALLINT DEFAULT 1,
    startdate DATE NOT NULL DEFAULT CURRENT_DATE,
    enddate DATE,
    modifieddate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (businessentityid, departmentid, shiftid, startdate),
    FOREIGN KEY (businessentityid) REFERENCES humanresources.employee(businessentityid),
    FOREIGN KEY (departmentid) REFERENCES humanresources.department(departmentid)
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_edh_businessentityid ON humanresources.employeedepartmenthistory(businessentityid);
CREATE INDEX IF NOT EXISTS idx_edh_departmentid ON humanresources.employeedepartmenthistory(departmentid);

-- Populate the bridge table with sample data
-- Assign employees to departments based on their ID patterns
INSERT INTO humanresources.employeedepartmenthistory (businessentityid, departmentid, shiftid, startdate)
SELECT 
    e.businessentityid,
    -- Distribute employees across departments
    CASE 
        WHEN e.businessentityid % 16 = 0 THEN 1  -- Engineering
        WHEN e.businessentityid % 16 = 1 THEN 2  -- Tool Design
        WHEN e.businessentityid % 16 = 2 THEN 3  -- Sales
        WHEN e.businessentityid % 16 = 3 THEN 4  -- Marketing
        WHEN e.businessentityid % 16 = 4 THEN 5  -- Purchasing
        WHEN e.businessentityid % 16 = 5 THEN 6  -- Research and Development
        WHEN e.businessentityid % 16 = 6 THEN 7  -- Production
        WHEN e.businessentityid % 16 = 7 THEN 8  -- Production Control
        WHEN e.businessentityid % 16 = 8 THEN 9  -- Human Resources
        WHEN e.businessentityid % 16 = 9 THEN 10 -- Finance
        WHEN e.businessentityid % 16 = 10 THEN 11 -- Information Services
        WHEN e.businessentityid % 16 = 11 THEN 12 -- Document Control
        WHEN e.businessentityid % 16 = 12 THEN 13 -- Quality Assurance
        WHEN e.businessentityid % 16 = 13 THEN 14 -- Facilities and Maintenance
        WHEN e.businessentityid % 16 = 14 THEN 15 -- Shipping and Receiving
        ELSE 16 -- Executive
    END as departmentid,
    1 as shiftid,  -- Day shift
    e.hiredate as startdate
FROM humanresources.employee e
WHERE NOT EXISTS (
    SELECT 1 
    FROM humanresources.employeedepartmenthistory edh 
    WHERE edh.businessentityid = e.businessentityid
);

-- Verify the data
SELECT 
    'Employee-Department relationships created' as status,
    COUNT(*) as total_relationships
FROM humanresources.employeedepartmenthistory;

-- Show department employee counts
SELECT 
    d.departmentid,
    d.name as department_name,
    COUNT(DISTINCT edh.businessentityid) as employee_count
FROM humanresources.department d
LEFT JOIN humanresources.employeedepartmenthistory edh ON d.departmentid = edh.departmentid
    AND edh.enddate IS NULL  -- Current assignments only
GROUP BY d.departmentid, d.name
ORDER BY d.departmentid;