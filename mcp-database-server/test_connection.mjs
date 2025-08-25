
import { DatabaseManager } from './dist/database/manager.js';

async function testConnection() {
    const dbManager = new DatabaseManager();
    
    try {
        const result = await dbManager.connect('test-connection', {
            type: 'postgresql',
            host: 'localhost',
            port: 5433,
            database: 'adventureworks_test',
            username: 'adventureworks',
            password: 'adventureworks123'
        });
        
        console.log('Connection result:', JSON.stringify(result));
        
        if (result.success) {
            const connection = dbManager.getConnection('test-connection');
            
            // Test simple query
            const queryResult = await dbManager.executeQuery(connection, 'SELECT COUNT(*) as total_customers FROM sales.customer', 10);
            console.log('Query result:', JSON.stringify(queryResult));
        }
        
    } catch (error) {
        console.error('Error:', error.message);
    }
}

testConnection();
