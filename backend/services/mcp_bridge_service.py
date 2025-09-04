"""
MCP Bridge Service - HTTP bridge to communicate with MCP Database Server
"""
import asyncio
import json
import subprocess
import tempfile
import os
from typing import Dict, List, Any, Optional
from uuid import UUID
import uuid
from dataclasses import dataclass
from config import settings
import structlog

logger = structlog.get_logger()


@dataclass
class MCPQueryResult:
    """Query result from MCP server"""
    data: List[Dict[str, Any]]
    columns: List[str]
    row_count: int
    execution_time_ms: float
    success: bool
    error_message: Optional[str] = None


class MCPBridgeService:
    """Service for communicating with MCP Database Server via stdio"""
    
    def __init__(self):
        self.mcp_server_path = "/mcp-database-server"
        self.connection_cache = {}
        self.process = None
    
    async def start_mcp_server(self) -> bool:
        """Start the MCP server process"""
        try:
            # Change to MCP server directory and start the server
            self.process = await asyncio.create_subprocess_exec(
                'node', 'dist/index.js',
                cwd=self.mcp_server_path,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            logger.info("MCP server started", pid=self.process.pid)
            return True
            
        except Exception as e:
            logger.error("Failed to start MCP server", error=str(e))
            return False
    
    async def stop_mcp_server(self):
        """Stop the MCP server process"""
        if self.process:
            self.process.terminate()
            await self.process.wait()
            self.process = None
            logger.info("MCP server stopped")
    
    async def send_mcp_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Send request to MCP server via JSON-RPC over stdio"""
        # Check if process is still alive
        if not self.process or self.process.returncode is not None:
            logger.info("MCP server process not running, starting...")
            if not await self.start_mcp_server():
                raise Exception("Failed to start MCP server")
        
        try:
            # Create JSON-RPC request
            request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": method,
                "params": params
            }
            
            # Send request
            request_json = json.dumps(request) + "\n"
            self.process.stdin.write(request_json.encode())
            await self.process.stdin.drain()
            
            # Read response with timeout
            response_line = await asyncio.wait_for(self.process.stdout.readline(), timeout=30.0)
            if not response_line:
                raise Exception("No response from MCP server")
            
            response_text = response_line.decode().strip()
            
            if not response_text:
                raise Exception("Empty response from MCP server")
                
            response = json.loads(response_text)
            
            if "error" in response:
                raise Exception(f"MCP server error: {response['error']}")
            
            return response.get("result", {})
            
        except Exception as e:
            logger.error("MCP communication failed", error=str(e))
            raise
    
    async def connect_to_database(self, connection_id: str, db_config: Dict[str, Any]) -> bool:
        """Connect to database via MCP server"""
        try:
            # Always cache the config so we can reconnect later if needed
            self.connection_cache[connection_id] = db_config
            
            result = await self.send_mcp_request("tools/call", {
                "name": "connect_database",
                "arguments": {
                    "connectionId": connection_id,
                    "config": {
                        "type": db_config['database_type'],
                        "host": db_config['host'],
                        "port": db_config['port'],
                        "database": db_config['database'],
                        "username": db_config['username'],
                        "password": db_config['password']
                    }
                }
            })
            
            # Parse the response content
            if result.get("content") and len(result["content"]) > 0:
                content = json.loads(result["content"][0]["text"])
                if content.get("success"):
                    logger.info("MCP database connection successful", connection_id=connection_id)
                    return True
            
            logger.error("MCP database connection failed", connection_id=connection_id)
            return False
            
        except Exception as e:
            logger.error("MCP connection error", connection_id=connection_id, error=str(e))
            return False
    
    async def get_schema_context(self, connection_id: str) -> List[Dict[str, Any]]:
        """Get database schema context via MCP"""
        try:
            result = await self.send_mcp_request("tools/call", {
                "name": "inspect_schema",
                "arguments": {
                    "connectionId": connection_id
                }
            })
            
            if result.get("content") and len(result["content"]) > 0:
                content = json.loads(result["content"][0]["text"])
                schema = content.get("schema", {})
                
                # Format for LLM context
                tables = []
                for table in schema.get("tables", []):
                    tables.append({
                        "table_name": f"{table.get('schema', 'public')}.{table['name']}",
                        "columns": [
                            {
                                "name": col["name"],
                                "type": col["type"],
                                "nullable": col.get("nullable", True),
                                "is_pk": col.get("primaryKey", False),
                                "foreign_key": col.get("foreignKey")
                            }
                            for col in table.get("columns", [])
                        ],
                        "row_count": table.get("rowCount", 0),
                        "description": f"Table with {len(table.get('columns', []))} columns and {table.get('rowCount', 0)} rows"
                    })
                
                logger.info("Schema context retrieved via MCP", 
                          connection_id=connection_id,
                          table_count=len(tables))
                return tables
            
            logger.warning("No schema content received from MCP", connection_id=connection_id)
            return []
            
        except Exception as e:
            logger.error("MCP schema retrieval failed", connection_id=connection_id, error=str(e))
            return []
    
    async def execute_query(self, connection_id: str, sql: str, limit: int = 1000) -> MCPQueryResult:
        """Execute SQL query via MCP server"""
        logger.error(f"DEBUG: MCP execute_query called", 
                    connection_id=connection_id,
                    sql_preview=sql[:100] if sql else "None",
                    limit=limit)
        try:
            # If connection not in cache but we have the config, try to reconnect
            if connection_id not in self.connection_cache:
                logger.error("Connection not found in cache for query execution", connection_id=connection_id)
                return MCPQueryResult(
                    data=[],
                    columns=[],
                    row_count=0,
                    execution_time_ms=0,
                    success=False,
                    error_message="Database connection not established"
                )
            
            # Try to reconnect to database if MCP process was restarted
            db_config = self.connection_cache[connection_id]
            reconnect_result = await self.send_mcp_request("tools/call", {
                "name": "connect_database",
                "arguments": {
                    "connectionId": connection_id,
                    "config": {
                        "type": db_config['database_type'],
                        "host": db_config['host'],
                        "port": db_config['port'],
                        "database": db_config['database'],
                        "username": db_config['username'],
                        "password": db_config['password']
                    }
                }
            })
            
            # Now execute the query
            result = await self.send_mcp_request("tools/call", {
                "name": "execute_query",
                "arguments": {
                    "connectionId": connection_id,
                    "query": sql,
                    "limit": limit
                }
            })
            
            if result.get("content") and len(result["content"]) > 0:
                content = json.loads(result["content"][0]["text"])
                query_result = content.get("result", {})
                
                return MCPQueryResult(
                    data=query_result.get("rows", []),
                    columns=[field.get("name", str(i)) for i, field in enumerate(query_result.get("fields", []))],
                    row_count=query_result.get("rowCount", 0),
                    execution_time_ms=query_result.get("executionTimeMs", 0),
                    success=True,
                    error_message=None
                )
            
            return MCPQueryResult(
                data=[],
                columns=[],
                row_count=0,
                execution_time_ms=0,
                success=False,
                error_message="No result content received"
            )
            
        except Exception as e:
            logger.error("MCP query execution failed", 
                       connection_id=connection_id,
                       sql=sql[:200] if sql else "None", 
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
            # Note: Current MCP server doesn't have explicit disconnect tool
            # Connection cleanup is handled when process stops
            self.connection_cache.pop(connection_id, None)
            logger.info("MCP database disconnected", connection_id=connection_id)
            return True
            
        except Exception as e:
            logger.error("MCP disconnect error", connection_id=connection_id, error=str(e))
            return False
    
    async def send_learning_feedback(self, connection_id: str, learning_data: dict) -> dict:
        """Send learning feedback to MCP interactive teacher"""
        try:
            # For now, we'll simulate the learning process since MCP integration needs more setup
            # In production, this would communicate with the MCP server's interactive learning tool
            
            error_type = learning_data.get("error_type", "unknown")
            failed_query = learning_data.get("failed_query", "")
            user_intent = learning_data.get("user_intent", "")
            
            corrected_query = None
            
            # Apply automatic corrections based on error patterns
            if error_type == "postgresql_syntax" and "MATERIALIZED" in failed_query:
                corrected_query = failed_query.replace("WITH MATERIALIZED", "WITH")
                logger.info("Auto-corrected PostgreSQL MATERIALIZED syntax")
            
            elif error_type == "table_not_found" and "database_type" in failed_query.lower():
                # Fix placeholder table names
                if "sales" in user_intent.lower() or "revenue" in user_intent.lower():
                    corrected_query = failed_query.replace("database_type", "sales.salesorderheader")
                    corrected_query = corrected_query.replace("SUM(revenue)", "SUM(totaldue)")
                    corrected_query = corrected_query.replace("GROUP BY customer", "GROUP BY customerid")
                    logger.info("Auto-corrected table and column names for sales query")
            
            elif error_type == "index_hint_error" and "/*+ INDEX */" in failed_query:
                corrected_query = failed_query.replace("/*+ INDEX */", "")
                logger.info("Removed unsupported PostgreSQL index hints")
            
            if corrected_query:
                return {
                    "corrected_query": corrected_query,
                    "error_type": error_type,
                    "session_id": str(uuid.uuid4()),
                    "learning_applied": True
                }
            
            return {}
            
        except Exception as e:
            logger.error("Failed to send learning feedback to MCP", 
                       connection_id=connection_id,
                       error=str(e))
            return {}
    
    async def __aenter__(self):
        await self.start_mcp_server()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop_mcp_server()


# Global instance
mcp_bridge = MCPBridgeService()