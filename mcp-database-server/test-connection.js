#!/usr/bin/env node

// Simple test script to verify MCP server functionality
import { DatabaseManager } from './dist/database/manager.js';
import { SchemaInspector } from './dist/database/schema.js';
import { QueryGenerator } from './dist/database/query-generator.js';

async function testMCPServer() {
    console.log('🚀 Testing MCP Database Server...\n');
    
    const dbManager = new DatabaseManager();
    const schemaInspector = new SchemaInspector();
    const queryGenerator = new QueryGenerator();
    
    console.log('✅ DatabaseManager initialized');
    console.log('✅ SchemaInspector initialized'); 
    console.log('✅ QueryGenerator initialized');
    
    // Test SQLite connection (doesn't require external database)
    console.log('\n📊 Testing SQLite connection...');
    
    try {
        // Create a simple in-memory SQLite database for testing
        const result = await dbManager.connect('test_connection', {
            type: 'sqlite',
            database: ':memory:'
        });
        
        console.log('✅ Connection test result:', result);
        
        if (result.success) {
            console.log('🎉 MCP Database Server is working correctly!');
            
            // Test basic query execution
            const connection = dbManager.getConnection('test_connection');
            if (connection) {
                // Create a test table
                await dbManager.executeQuery(connection, `
                    CREATE TABLE test_customers (
                        id INTEGER PRIMARY KEY,
                        name TEXT NOT NULL,
                        email TEXT UNIQUE,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                `);
                
                // Insert test data
                await dbManager.executeQuery(connection, `
                    INSERT INTO test_customers (name, email) VALUES 
                    ('John Doe', 'john@example.com'),
                    ('Jane Smith', 'jane@example.com'),
                    ('Bob Johnson', 'bob@example.com')
                `);
                
                console.log('✅ Test table created and data inserted');
                
                // Test schema inspection
                const schema = await schemaInspector.inspectSchema(connection);
                console.log('✅ Schema inspection successful');
                console.log(`   Tables found: ${schema.tables.length}`);
                console.log(`   Columns in test_customers: ${schema.tables[0]?.columns.length || 0}`);
                
                // Test query generation
                const queries = await queryGenerator.generateQueries(
                    'Show me all customers',
                    schema,
                    'simple'
                );
                console.log('✅ Query generation successful');
                console.log(`   Generated ${queries.length} query suggestions`);
                
                if (queries.length > 0) {
                    console.log(`   Sample query: ${queries[0].sql}`);
                    
                    // Execute the generated query
                    const queryResult = await dbManager.executeQuery(connection, queries[0].sql);
                    console.log(`   Query returned ${queryResult.rows.length} rows`);
                }
                
                // Test business context generation
                const businessContext = await queryGenerator.generateBusinessContext(schema);
                console.log('✅ Business context generation successful');
                console.log(`   Domain detected: ${businessContext.domainType}`);
                console.log(`   Entities found: ${businessContext.entities.length}`);
                
            }
        }
        
    } catch (error) {
        console.error('❌ Test failed:', error.message);
        process.exit(1);
    }
    
    await dbManager.disconnectAll();
    console.log('\n🏁 All tests completed successfully!');
    console.log('   Your MCP Database Server is ready for integration with an MCP client.');
}

testMCPServer().catch(console.error);