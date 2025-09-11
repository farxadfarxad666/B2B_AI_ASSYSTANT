-- Analyze current database structure
-- Check all schemas and tables

-- List all schemas
SELECT schema_name 
FROM information_schema.schemata 
WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
ORDER BY schema_name;

-- List all tables with their schemas
SELECT 
    table_schema,
    table_name,
    (SELECT COUNT(*) FROM information_schema.columns c 
     WHERE c.table_schema = t.table_schema 
     AND c.table_name = t.table_name) as column_count
FROM information_schema.tables t
WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
ORDER BY table_schema, table_name;

-- Check foreign key relationships
SELECT
    tc.table_schema AS source_schema,
    tc.table_name AS source_table,
    kcu.column_name AS source_column,
    ccu.table_schema AS target_schema,
    ccu.table_name AS target_table,
    ccu.column_name AS target_column
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage AS ccu
    ON ccu.constraint_name = tc.constraint_name
    AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
ORDER BY tc.table_schema, tc.table_name;

-- Check row counts for all tables
DO $$
DECLARE
    r RECORD;
    v_count INTEGER;
BEGIN
    RAISE NOTICE 'Table Row Counts:';
    RAISE NOTICE '=================';
    FOR r IN 
        SELECT schemaname, tablename 
        FROM pg_tables 
        WHERE schemaname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
        ORDER BY schemaname, tablename
    LOOP
        EXECUTE format('SELECT COUNT(*) FROM %I.%I', r.schemaname, r.tablename) INTO v_count;
        RAISE NOTICE '%.%: % rows', r.schemaname, r.tablename, v_count;
    END LOOP;
END $$;