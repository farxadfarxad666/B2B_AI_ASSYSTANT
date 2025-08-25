"""
MCP Client Service for integrating with MCP Database Server
"""
import asyncio
import json
import subprocess
from typing import Dict, List, Any, Optional
from uuid import UUID
from dataclasses import dataclass
from config import settings
import structlog

logger = structlog.get_logger()


@dataclass 
class MCPSchemaTable:
    """Represents a table schema from MCP server"""
    name: str
    schema: str
    columns: List[Dict[str, Any]]
    row_count: int
    relationships: List[Dict[str, Any]] = None


@dataclass
class MCPQueryResult:
    """Query result from MCP server"""
    data: List[Dict[str, Any]]
    columns: List[str]
    row_count: int
    execution_time_ms: float
    success: bool
    error_message: Optional[str] = None


class MCPClientService:
    """Service for interacting with MCP Database Server via Node.js subprocess"""
    
    def __init__(self):
        self.mcp_server_path = "/home/riadsultanov/Documents/B2BProject/B2B_AI_ASSYSTANT/mcp-database-server"
        self.connection_cache = {}
    
    async def connect_to_database(self, connection_id: str, db_config: Dict[str, Any]) -> bool:
        """Connect to database via MCP server"""
        try:
            # Create Node.js script to connect to database
            connect_script = f"""
import {{ DatabaseManager }} from './dist/database/manager.js';

async function connectDatabase() {{
    const dbManager = new DatabaseManager();
    
    try {{
        const result = await dbManager.connect('{connection_id}', {{
            type: '{db_config['database_type']}',
            host: '{db_config['host']}',
            port: {db_config['port']},
            database: '{db_config['database']}',
            username: '{db_config['username']}',
            password: '{db_config['password']}'
        }});
        
        console.log(JSON.stringify(result));
        
        if (result.success) {{
            // Keep connection alive for future queries
            // In production, this would be managed differently
        }}
        
    }} catch (error) {{
        console.log(JSON.stringify({{
            success: false,
            message: error.message
        }}));
    }}
}}

connectDatabase();
"""
            
            # Write and execute the script
            script_path = f"{self.mcp_server_path}/temp_connect.mjs"
            with open(script_path, 'w') as f:
                f.write(connect_script)
            
            # Execute the script
            result = await asyncio.create_subprocess_exec(
                'node', script_path,
                cwd=self.mcp_server_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                response = json.loads(stdout.decode())
                if response['success']:
                    self.connection_cache[connection_id] = db_config
                    logger.info("MCP database connection successful", connection_id=connection_id)
                    return True
                else:
                    logger.error("MCP database connection failed", 
                               connection_id=connection_id, 
                               error=response.get('message'))
                    return False
            else:
                logger.error("MCP connection script failed", 
                           connection_id=connection_id,
                           stderr=stderr.decode())
                return False
                
        except Exception as e:
            logger.error("MCP connection error", connection_id=connection_id, error=str(e))
            return False
    
    async def get_schema_context(self, connection_id: str) -> List[Dict[str, Any]]:
        """Get database schema context for LLM"""
        try:
            # Create Node.js script to inspect schema
            schema_script = r"""
import { DatabaseManager } from './dist/database/manager.js';
import { SchemaInspector } from './dist/database/schema.js';

async function getSchema() {
    const dbManager = new DatabaseManager();
    const schemaInspector = new SchemaInspector();
    
    try {
        // Get existing connection or reconnect
        const connection = dbManager.getConnection('{connection_id}');
        if (!connection) {
            throw new Error('Connection not found for {connection_id}');
        }
        
        const schema = await schemaInspector.inspectSchema(connection);
        
        // Format for LLM context
        const context = schema.tables.map(table => ({
            table_name: table.schema ? `${table.schema}.${table.name}` : table.name,
            columns: table.columns.map(col => ({
                name: col.name,
                type: col.type,
                nullable: col.nullable,
                is_pk: col.primaryKey,
                foreign_key: col.foreignKey
            })),
            row_count: table.rowCount || 0,
            description: `Table with ${table.columns.length} columns and ${table.rowCount || 0} rows`
        }));
        
        console.log(JSON.stringify({
            success: true,
            schema_context: context,
            relationships: schema.relationships || []
        }));
        
    } catch (error) {
        console.log(JSON.stringify({
            success: false,
            error: error.message
        }));
    }
}}

getSchema();
"""
            
            # Write and execute schema script
            script_path = f"{self.mcp_server_path}/temp_schema.mjs"
            with open(script_path, 'w') as f:
                f.write(schema_script)
            
            result = await asyncio.create_subprocess_exec(
                'node', script_path,
                cwd=self.mcp_server_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                response = json.loads(stdout.decode())
                if response['success']:
                    logger.info("Schema context retrieved", 
                              connection_id=connection_id,
                              table_count=len(response['schema_context']))
                    return response['schema_context']
                else:
                    logger.error("Schema inspection failed", 
                               connection_id=connection_id,
                               error=response.get('error'))
                    return []
            else:
                logger.error("Schema script failed", 
                           connection_id=connection_id,
                           stderr=stderr.decode())
                return []
                
        except Exception as e:
            logger.error("Schema context error", connection_id=connection_id, error=str(e))
            return []
    
    async def execute_query(self, connection_id: str, sql: str, limit: int = 1000) -> MCPQueryResult:
        """Execute SQL query via MCP server"""
        try:
            # Create Node.js script to execute query
            escaped_sql = sql.replace("`", "\\`")
            query_script = f"""
import {{ DatabaseManager }} from './dist/database/manager.js';

async function executeQuery() {{
    const dbManager = new DatabaseManager();
    
    try {{
        const connection = dbManager.getConnection('{connection_id}');
        if (!connection) {{
            throw new Error('Connection not found for {connection_id}');
        }}
        
        const startTime = Date.now();
        const result = await dbManager.executeQuery(connection, `{escaped_sql}`, {limit});
        const executionTime = Date.now() - startTime;
        
        console.log(JSON.stringify({{
            success: true,
            data: result.rows || [],
            columns: result.fields ? result.fields.map(f => f.name) : Object.keys(result.rows[0] || {{}}),
            row_count: result.rowCount || result.rows.length,
            execution_time_ms: executionTime
        }}));
        
    }} catch (error) {{
        console.log(JSON.stringify({{
            success: false,
            error: error.message,
            data: [],
            columns: [],
            row_count: 0,
            execution_time_ms: 0
        }}));
    }}
}}

executeQuery();
"""
            
            # Write and execute query script
            script_path = f"{self.mcp_server_path}/temp_query.mjs"
            with open(script_path, 'w') as f:
                f.write(query_script)
            
            result = await asyncio.create_subprocess_exec(
                'node', script_path,
                cwd=self.mcp_server_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                response = json.loads(stdout.decode())
                
                return MCPQueryResult(
                    data=response.get('data', []),
                    columns=response.get('columns', []),
                    row_count=response.get('row_count', 0),
                    execution_time_ms=response.get('execution_time_ms', 0),
                    success=response.get('success', False),
                    error_message=response.get('error')
                )
            else:
                logger.error("Query script failed", 
                           connection_id=connection_id,
                           sql=sql,
                           stderr=stderr.decode())
                return MCPQueryResult(
                    data=[],
                    columns=[],
                    row_count=0,
                    execution_time_ms=0,
                    success=False,
                    error_message=f"Script execution failed: {stderr.decode()}"
                )
                
        except Exception as e:
            logger.error("Query execution error", 
                       connection_id=connection_id,
                       sql=sql, 
                       error=str(e))
            return MCPQueryResult(
                data=[],
                columns=[],
                row_count=0,
                execution_time_ms=0,
                success=False,
                error_message=str(e)
            )
    
    async def disconnect_database(self, connection_id: str) -> bool:
        """Disconnect from database"""
        try:
            # Create Node.js script to disconnect
            disconnect_script = f"""
import {{ DatabaseManager }} from './dist/database/manager.js';

async function disconnect() {{
    const dbManager = new DatabaseManager();
    
    try {{
        await dbManager.disconnect('{connection_id}');
        console.log(JSON.stringify({{ success: true }}));
    }} catch (error) {{
        console.log(JSON.stringify({{ 
            success: false, 
            error: error.message 
        }}));
    }}
}}

disconnect();
"""
            
            script_path = f"{self.mcp_server_path}/temp_disconnect.mjs"
            with open(script_path, 'w') as f:
                f.write(disconnect_script)
            
            result = await asyncio.create_subprocess_exec(
                'node', script_path,
                cwd=self.mcp_server_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                response = json.loads(stdout.decode())
                if response['success']:
                    self.connection_cache.pop(connection_id, None)
                    logger.info("MCP database disconnected", connection_id=connection_id)
                    return True
                    
            return False
            
        except Exception as e:
            logger.error("Disconnect error", connection_id=connection_id, error=str(e))
            return False

# Global instance
mcp_client = MCPClientService()