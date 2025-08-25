# MCP Database Server

A Model Context Protocol (MCP) server that gives LLM clients direct database access, schema inspection, and intelligent query generation capabilities for your B2B AI Assistant.

## Features

🔍 **Schema Inspection**
- Complete database structure analysis
- Table relationships mapping  
- Column metadata and constraints
- Data type analysis and validation

🧠 **Intelligent Query Generation**
- Natural language to SQL conversion
- Context-aware query suggestions
- Business domain understanding
- Multiple complexity levels

📊 **Data Analysis**
- Sample data analysis and insights
- Column statistics and patterns
- Missing data detection
- Value distribution analysis

🚀 **Multi-Database Support**
- PostgreSQL
- MySQL  
- SQLite
- Connection pooling and management

## Installation

```bash
cd mcp-database-server
npm install
npm run build
```

## Configuration

### an MCP client Configuration

Add to your an MCP client `mcp_client_config.json`:

```json
{
  "mcpServers": {
    "database": {
      "command": "node",
      "args": ["/path/to/mcp-database-server/dist/index.js"],
      "env": {
        "NODE_ENV": "production"
      }
    }
  }
}
```

### Environment Variables

Create a `.env` file:

```env
# Optional: Default connection settings
DEFAULT_DB_TYPE=postgresql
DEFAULT_DB_HOST=localhost  
DEFAULT_DB_PORT=5432
```

## Available Tools

### 1. connect_database
Connect to external databases with full configuration support.

**Parameters:**
- `connectionId`: Unique identifier for the connection
- `config`: Database connection configuration

**Example:**
```json
{
  "connectionId": "customer_db", 
  "config": {
    "type": "postgresql",
    "host": "localhost",
    "port": 5432,
    "database": "customer_analytics",
    "username": "analyst",
    "password": "secret"
  }
}
```

### 2. inspect_schema
Get complete database structure and metadata.

**Returns:**
- Table definitions with columns
- Primary and foreign key relationships
- Indexes and constraints
- Row counts and statistics

### 3. analyze_sample_data
Analyze sample data for insights and patterns.

**Parameters:**
- `connectionId`: Database connection
- `tableName`: Target table
- `sampleSize`: Number of rows to analyze (default: 100)

### 4. suggest_queries
Generate SQL queries from natural language descriptions.

**Parameters:**
- `connectionId`: Database connection
- `description`: Natural language query description
- `complexity`: Query complexity level (simple/medium/complex)

**Example descriptions:**
- "Show me all customers from last month"
- "Count orders by status"  
- "What's the average order value by region?"
- "Find top selling products this quarter"

### 5. execute_query
Execute SQL queries with safety checks and limits.

**Safety Features:**
- Prevents destructive operations (DROP, DELETE, etc.)
- Automatic LIMIT injection
- Query timeout protection
- Results size limiting

### 6. get_table_info
Get detailed information about specific tables.

### 7. get_relationships  
Discover foreign key relationships and table connections.

### 8. generate_business_context
Analyze database to understand business domain and suggest KPIs.

**Returns:**
- Business entity identification
- Domain type classification (E-commerce, CRM, HR, etc.)
- KPI suggestions
- Common query patterns

## Integration with B2B AI Assistant

### 1. Connection Management

The MCP server integrates with your existing connection management:

```typescript
// In your connection service
export class DatabaseConnectionService {
  async connectToCustomerDatabase(tenantId: UUID, connectionConfig: any) {
    // Use MCP server to establish connection
    const mcpResult = await mcpClient.useTool('connect_database', {
      connectionId: `tenant_${tenantId}`,
      config: connectionConfig
    });
    
    // Store connection reference in your internal database
    await this.storeConnection(tenantId, connectionConfig, mcpResult);
  }
}
```

### 2. Enhanced Query Service

Update your query service to use MCP for better SQL generation:

```typescript
// Enhanced query processing
export class EnhancedQueryService extends QueryService {
  async processQuestion(tenantId: UUID, question: string): Promise<UUID> {
    // Get connection
    const connectionId = `tenant_${tenantId}`;
    
    // Use MCP to inspect schema and generate contextual queries  
    const schemaInfo = await mcpClient.useTool('inspect_schema', { connectionId });
    const suggestedQueries = await mcpClient.useTool('suggest_queries', {
      connectionId,
      description: question,
      complexity: 'medium'
    });
    
    // Execute best query
    const bestQuery = suggestedQueries.queries[0];
    const result = await mcpClient.useTool('execute_query', {
      connectionId,
      query: bestQuery.sql
    });
    
    // Process and store result
    return await this.storeQueryResult(tenantId, question, bestQuery, result);
  }
}
```

### 3. Business Context Integration

```typescript
// Generate business insights
export class BusinessContextService {
  async analyzeCustomerDatabase(tenantId: UUID): Promise<BusinessContext> {
    const connectionId = `tenant_${tenantId}`;
    
    const businessContext = await mcpClient.useTool('generate_business_context', {
      connectionId
    });
    
    // Store insights for future query optimization
    await this.storeBusinessContext(tenantId, businessContext);
    
    return businessContext;
  }
}
```

## Usage Examples

### Basic Database Connection

```typescript
// Connect to customer database
await mcpClient.useTool('connect_database', {
  connectionId: 'ecommerce_prod',
  config: {
    type: 'postgresql',
    host: 'prod-db.company.com',
    database: 'ecommerce',
    username: 'readonly_user',
    password: process.env.DB_PASSWORD
  }
});
```

### Schema Discovery

```typescript
// Inspect complete database structure
const schema = await mcpClient.useTool('inspect_schema', {
  connectionId: 'ecommerce_prod'
});

console.log(`Found ${schema.tables.length} tables with ${schema.relationships.length} relationships`);
```

### Intelligent Query Generation

```typescript
// Generate queries from natural language
const queries = await mcpClient.useTool('suggest_queries', {
  connectionId: 'ecommerce_prod',
  description: 'Show me the top 10 customers by total purchase amount this year',
  complexity: 'medium'
});

// Execute the best suggestion
const result = await mcpClient.useTool('execute_query', {
  connectionId: 'ecommerce_prod', 
  query: queries.queries[0].sql
});
```

### Data Analysis

```typescript
// Analyze sample data for insights
const analysis = await mcpClient.useTool('analyze_sample_data', {
  connectionId: 'ecommerce_prod',
  tableName: 'orders',
  sampleSize: 500
});

console.log('Data insights:', analysis.insights);
```

## Security Considerations

- **Read-only Access**: Server prevents destructive operations
- **Connection Isolation**: Each tenant has isolated connections
- **Query Limits**: Automatic result size limiting
- **Timeout Protection**: Prevents long-running queries
- **Credential Management**: Secure credential handling

## Benefits for Your AI Assistant

1. **Context-Aware Queries**: Generates SQL based on actual database structure
2. **Business Understanding**: Automatically identifies domain and entities
3. **Better Visualizations**: Understands data relationships for better charts
4. **Real-time Schema**: Always works with current database structure
5. **Multi-tenant Support**: Handles multiple customer databases
6. **Performance Optimized**: Intelligent query optimization

## Development

```bash
# Development mode
npm run dev

# Build
npm run build

# Start production
npm start
```

## Troubleshooting

### Connection Issues
- Verify database credentials and network access
- Check firewall settings for database ports
- Ensure database allows connections from MCP server

### Query Generation Issues  
- Provide more specific natural language descriptions
- Check if table names match expected business terms
- Verify database schema is properly detected

### Performance Issues
- Monitor query execution times
- Adjust sample sizes for large tables
- Consider connection pooling for high-volume usage