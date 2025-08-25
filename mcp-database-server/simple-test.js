#!/usr/bin/env node

// Simple MCP Database Server test with AdventureWorks
import { DatabaseManager } from './dist/database/manager.js';

async function testAdventureWorks() {
    console.log('🚀 Simple MCP Server Test with AdventureWorks...\n');
    
    const dbManager = new DatabaseManager();
    
    try {
        // Connect to AdventureWorks PostgreSQL database
        console.log('📊 Connecting to AdventureWorks database...');
        const result = await dbManager.connect('adventureworks', {
            type: 'postgresql',
            host: 'localhost',
            port: 5433,
            database: 'adventureworks_test',
            username: 'adventureworks',
            password: 'adventureworks123'
        });
        
        console.log('✅ Connection result:', result);
        
        if (result.success) {
            const connection = dbManager.getConnection('adventureworks');
            
            // 1. Get basic table information
            console.log('\n🔍 Discovering AdventureWorks tables...');
            const tablesQuery = `
                SELECT table_name, table_schema
                FROM information_schema.tables 
                WHERE table_schema NOT IN ('information_schema', 'pg_catalog', 'pg_toast')
                AND table_type = 'BASE TABLE'
                ORDER BY table_schema, table_name;
            `;
            
            const tablesResult = await dbManager.executeQuery(connection, tablesQuery);
            console.log(`✅ Found ${tablesResult.rows.length} business tables:`);
            
            const schemaGroups = {};
            tablesResult.rows.forEach(table => {
                if (!schemaGroups[table.table_schema]) {
                    schemaGroups[table.table_schema] = [];
                }
                schemaGroups[table.table_schema].push(table.table_name);
            });
            
            for (const [schema, tables] of Object.entries(schemaGroups)) {
                console.log(`   📁 ${schema}: ${tables.join(', ')}`);
            }
            
            // 2. Get sample data from key tables
            console.log('\n📊 Sample data from key tables:');
            
            const sampleQueries = [
                { name: 'Products', query: 'SELECT name, product_number, list_price FROM production.product LIMIT 3' },
                { name: 'Customers', query: 'SELECT customer_id, account_number FROM sales.customer LIMIT 3' },
                { name: 'Sales Orders', query: 'SELECT sales_order_id, order_date, total_due FROM sales.sales_order_header LIMIT 3' }
            ];
            
            for (const sample of sampleQueries) {
                try {
                    const sampleResult = await dbManager.executeQuery(connection, sample.query);
                    console.log(`   ✅ ${sample.name}: ${sampleResult.rows.length} samples`);
                    if (sampleResult.rows.length > 0) {
                        console.log(`      First row:`, sampleResult.rows[0]);
                    }
                } catch (sampleError) {
                    console.log(`   ❌ ${sample.name}: ${sampleError.message}`);
                }
            }
            
            // 3. Business intelligence queries
            console.log('\n🧠 Business Intelligence Queries:');
            
            const biQueries = [
                {
                    name: 'Total Revenue',
                    query: 'SELECT SUM(total_due) as total_revenue FROM sales.sales_order_header'
                },
                {
                    name: 'Product Categories',
                    query: 'SELECT name, COUNT(*) as product_count FROM production.product_category GROUP BY name'
                },
                {
                    name: 'Order Volume by Date',
                    query: 'SELECT DATE(order_date) as order_date, COUNT(*) as orders FROM sales.sales_order_header GROUP BY DATE(order_date) ORDER BY order_date DESC LIMIT 5'
                }
            ];
            
            for (const biQuery of biQueries) {
                try {
                    const biResult = await dbManager.executeQuery(connection, biQuery.query);
                    console.log(`   ✅ ${biQuery.name}:`);
                    biResult.rows.forEach((row, idx) => {
                        if (idx < 3) { // Show first 3 results
                            console.log(`      ${JSON.stringify(row)}`);
                        }
                    });
                } catch (biError) {
                    console.log(`   ❌ ${biQuery.name}: ${biError.message}`);
                }
            }
            
            // 4. Test relationship queries
            console.log('\n🔗 Testing table relationships:');
            
            try {
                const relationshipQuery = `
                    SELECT 
                        p.name as product_name,
                        pc.name as category_name,
                        p.list_price
                    FROM production.product p
                    JOIN production.product_subcategory ps ON p.product_subcategory_id = ps.product_subcategory_id
                    JOIN production.product_category pc ON ps.product_category_id = pc.product_category_id
                    LIMIT 5
                `;
                
                const relationshipResult = await dbManager.executeQuery(connection, relationshipQuery);
                console.log(`   ✅ Product-Category relationships: ${relationshipResult.rows.length} results`);
                relationshipResult.rows.forEach(row => {
                    console.log(`      ${row.product_name} (${row.category_name}) - $${row.list_price}`);
                });
                
            } catch (relationshipError) {
                console.log(`   ❌ Relationship query failed: ${relationshipError.message}`);
            }
            
            await dbManager.disconnectAll();
            
            console.log('\n🎉 AdventureWorks MCP Server test completed successfully!');
            console.log('\n📋 Summary:');
            console.log(`   • Database: ${tablesResult.rows.length} tables across ${Object.keys(schemaGroups).length} schemas`);
            console.log(`   • Schemas: ${Object.keys(schemaGroups).join(', ')}`);
            console.log('   • Ready for AI assistant integration! 🤖');
        }
        
    } catch (error) {
        console.error('❌ Test failed:', error.message);
        process.exit(1);
    }
}

testAdventureWorks().catch(console.error);