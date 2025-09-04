-- Clean up public schema tables that we created
DROP TABLE IF EXISTS public.salesorderdetail CASCADE;
DROP TABLE IF EXISTS public.salesorderheader CASCADE;
DROP TABLE IF EXISTS public.customer CASCADE;
DROP TABLE IF EXISTS public.employeedepartmenthistory CASCADE;
DROP TABLE IF EXISTS public.employee CASCADE;
DROP TABLE IF EXISTS public.person CASCADE;
DROP TABLE IF EXISTS public.product CASCADE;
DROP TABLE IF EXISTS public.productsubcategory CASCADE;
DROP TABLE IF EXISTS public.productcategory CASCADE;
DROP TABLE IF EXISTS public.department CASCADE;
DROP TABLE IF EXISTS public.address CASCADE;
DROP TABLE IF EXISTS public.stateprovince CASCADE;
DROP TABLE IF EXISTS public.countryregion CASCADE;

-- Check what schemas and tables exist
\dn

-- List all tables in each schema
\dt person.*
\dt humanresources.*
\dt sales.*
\dt production.*
\dt purchasing.*

-- Check row counts in existing tables
SELECT 
    n.nspname as schema_name,
    c.relname as table_name,
    c.reltuples::bigint as row_count
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname IN ('person', 'humanresources', 'sales', 'production', 'purchasing')
    AND c.relkind = 'r'
ORDER BY n.nspname, c.relname;