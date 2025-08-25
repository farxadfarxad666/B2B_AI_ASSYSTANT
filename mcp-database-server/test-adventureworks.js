#!/usr/bin/env node

// Test MCP Database Server with AdventureWorks database
import { DatabaseManager } from './dist/database/manager.js';
import { SchemaInspector } from './dist/database/schema.js';
import { QueryGenerator } from './dist/database/query-generator.js';

async function testAdventureWorks() {
    console.log('🚀 Testing MCP Server with AdventureWorks Database...\n');
    
    const dbManager = new DatabaseManager();
    const schemaInspector = new SchemaInspector();
    const queryGenerator = new QueryGenerator();
    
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
            
            // 1. Inspect Schema
            console.log('\n🔍 Inspecting database schema...');
            const schema = await schemaInspector.inspectSchema(connection);
            console.log(`✅ Schema inspection complete:`);
            console.log(`   • Tables found: ${schema.tables.length}`);
            console.log(`   • Relationships: ${schema.relationships.length}`);
            
            schema.tables.forEach(table => {
                console.log(`   • ${table.schema}.${table.name}: ${table.columns.length} columns, ${table.rowCount || 0} rows`);
            });
            
            // 2. Generate Business Context
            console.log('\n🧠 Generating business context...');
            const businessContext = await queryGenerator.generateBusinessContext(schema);
            console.log(`✅ Business analysis complete:`);
            console.log(`   • Domain detected: ${businessContext.domainType}`);
            console.log(`   • Business entities: ${businessContext.entities.length}`);
            console.log(`   • Key insights:`);
            businessContext.insights.forEach(insight => console.log(`     - ${insight}`));
            
            // 3. Test Natural Language Query Generation
            console.log('\n💬 Testing natural language queries...');
            
            const testQuestions = [
                "Show me top 10 customers by total orders",
                "What are the best selling products?", 
                "Show sales by territory",
                "Count orders by status",
                "Which employees are in sales department?"
            ];
            
            for (const question of testQuestions) {
                console.log(`\n❓ Question: "${question}"`);
                const queries = await queryGenerator.generateQueries(question, schema, 'medium');
                
                if (queries.length > 0) {
                    const bestQuery = queries[0];
                    console.log(`   ✅ Generated SQL: ${bestQuery.sql}`);
                    console.log(`   📊 Query type: ${bestQuery.type}, Complexity: ${bestQuery.complexity}`);
                    
                    // Execute the query
                    try {
                        const queryResult = await dbManager.executeQuery(connection, bestQuery.sql, 10);
                        console.log(`   🎯 Result: ${queryResult.rows.length} rows returned in ${queryResult.executionTimeMs}ms`);
                        
                        if (queryResult.rows.length > 0) {
                            console.log(`   📄 Sample data:`, queryResult.rows[0]);
                        }
                    } catch (queryError) {
                        console.log(`   ❌ Query execution failed: ${queryError.message}`);
                    }
                }
            }
            
            // 4. Test Data Analysis
            console.log('\n📈 Testing sample data analysis...');
            const analysis = await schemaInspector.analyzeSampleData(connection, 'customer', 50);
            console.log('✅ Customer data analysis:');
            console.log(`   • Sample rows: ${analysis.sampleRows.length}`);
            console.log(`   • Column insights: ${Object.keys(analysis.columnStats).length} columns analyzed`);
            analysis.insights.forEach(insight => console.log(`   • ${insight}`));
            
        }
        
    } catch (error) {
        console.error('❌ Test failed:', error.message);
        process.exit(1);
    }
    
    await dbManager.disconnectAll();
    console.log('\n🎉 AdventureWorks MCP testing completed successfully!');
    console.log('\n📋 Database Connection Details:');
    console.log('   Host: localhost');
    console.log('   Port: 5433');
    console.log('   Database: adventureworks_test');
    console.log('   Username: adventureworks');
    console.log('   Password: <set-your-own>
}

testAdventureWorks().catch(console.error);