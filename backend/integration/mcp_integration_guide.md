# MCP Database Server Integration Guide

## Overview

The MCP Database Server gives LLM clients direct access to external customer databases, enabling:
- Real-time schema inspection
- Intelligent SQL query generation  
- Business context understanding
- Enhanced data visualization recommendations

## Integration Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────────┐
│   Frontend      │    │   B2B AI Backend │    │  MCP Database       │
│   (React)       │◄──►│   (FastAPI)      │◄──►│  Server             │
└─────────────────┘    └──────────────────┘    └─────────────────────┘
                                │                          │
                                ▼                          ▼
                        ┌──────────────────┐    ┌─────────────────────┐
                        │   Internal       │    │   Customer          │
                        │   Database       │    │   Database          │
                        └──────────────────┘    └─────────────────────┘
```

## Step 1: Update Backend Dependencies

Add MCP client support to your backend:

```python
# requirements.txt
mcp-client>=1.0.0
anthropic>=0.7.8
```

## Step 2: Create MCP Client Service

Create `/backend/services/mcp_client_service.py`:

```python
import asyncio
import json
from typing import Dict, Any, List, Optional
from uuid import UUID
import structlog
from mcp import ClientSession
from anthropic import Anthropic

logger = structlog.get_logger()

class MCPDatabaseService:
    """Service for interacting with MCP Database Server."""
    
    def __init__(self):
        self.sessions: Dict[str, ClientSession] = {}
        self.anthropic = Anthropic()
        
    async def initialize_connection(
        self, 
        tenant_id: UUID, 
        connection_config: Dict[str, Any]
    ) -> bool:
        """Initialize database connection for a tenant."""
        try:
            connection_id = f"tenant_{tenant_id}"
            
            # Start MCP session if not exists
            if connection_id not in self.sessions:
                session = await self._create_mcp_session()
                self.sessions[connection_id] = session
            
            # Connect to database
            result = await self._call_mcp_tool('connect_database', {
                'connectionId': connection_id,
                'config': connection_config
            })
            
            if result.get('success'):
                logger.info("MCP database connection established", 
                           tenant_id=tenant_id, connection_id=connection_id)
                return True
            else:
                logger.error("Failed to connect to database", 
                           tenant_id=tenant_id, error=result.get('message'))
                return False
                
        except Exception as e:
            logger.error("MCP connection initialization failed", 
                        tenant_id=tenant_id, error=str(e))
            return False
    
    async def inspect_customer_schema(self, tenant_id: UUID) -> Dict[str, Any]:
        """Inspect customer database schema."""
        connection_id = f"tenant_{tenant_id}"
        
        try:
            schema = await self._call_mcp_tool('inspect_schema', {
                'connectionId': connection_id
            })
            
            # Generate business context
            business_context = await self._call_mcp_tool('generate_business_context', {
                'connectionId': connection_id  
            })
            
            return {
                'schema': schema,
                'business_context': business_context,
                'analyzed_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error("Schema inspection failed", tenant_id=tenant_id, error=str(e))
            raise
    
    async def generate_contextual_queries(
        self, 
        tenant_id: UUID, 
        question: str,
        complexity: str = 'medium'
    ) -> List[Dict[str, Any]]:
        """Generate SQL queries from natural language using MCP."""
        connection_id = f"tenant_{tenant_id}"
        
        try:
            result = await self._call_mcp_tool('suggest_queries', {
                'connectionId': connection_id,
                'description': question,
                'complexity': complexity
            })
            
            return result.get('queries', [])
            
        except Exception as e:
            logger.error("Query generation failed", tenant_id=tenant_id, error=str(e))
            raise
    
    async def execute_customer_query(
        self, 
        tenant_id: UUID, 
        sql_query: str,
        limit: int = 1000
    ) -> Dict[str, Any]:
        """Execute query on customer database."""
        connection_id = f"tenant_{tenant_id}"
        
        try:
            result = await self._call_mcp_tool('execute_query', {
                'connectionId': connection_id,
                'query': sql_query,
                'limit': limit
            })
            
            return result.get('result', {})
            
        except Exception as e:
            logger.error("Query execution failed", tenant_id=tenant_id, error=str(e))
            raise
    
    async def analyze_table_data(
        self, 
        tenant_id: UUID, 
        table_name: str, 
        sample_size: int = 100
    ) -> Dict[str, Any]:
        """Analyze sample data from customer table."""
        connection_id = f"tenant_{tenant_id}"
        
        try:
            analysis = await self._call_mcp_tool('analyze_sample_data', {
                'connectionId': connection_id,
                'tableName': table_name,
                'sampleSize': sample_size
            })
            
            return analysis.get('analysis', {})
            
        except Exception as e:
            logger.error("Data analysis failed", tenant_id=tenant_id, error=str(e))
            raise
    
    async def _create_mcp_session(self) -> ClientSession:
        """Create new MCP session."""
        # This would connect to your MCP server
        # Implementation depends on your MCP server setup
        pass
    
    async def _call_mcp_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Call MCP tool and return result."""
        # Implementation for calling MCP tools
        # This would use the MCP client to call tools on the database server
        pass

# Global instance
mcp_database_service = MCPDatabaseService()
```

## Step 3: Enhanced Query Service Integration

Update your existing `QueryService` to use MCP:

```python
# services/query_service.py - Enhanced version

class EnhancedQueryService(QueryService):
    """Enhanced query service with MCP database integration."""
    
    def __init__(self, query_repository: QueryRepository, llm_service: LLMService):
        super().__init__(query_repository, llm_service)
        self.mcp_service = mcp_database_service
    
    async def process_question_with_mcp(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: UUID,
        question: str
    ) -> UUID:
        """Process question using MCP for better context."""
        
        # Create query entity
        query = Query(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=connection_id,
            question=question
        )
        
        # Save initial query
        await self.query_repository.create(
            tenant_id=query.tenant_id,
            user_id=query.user_id,
            connection_id=query.connection_id,
            question=query.question,
            status=query.status.value
        )
        
        try:
            # Use MCP to generate contextual queries
            suggested_queries = await self.mcp_service.generate_contextual_queries(
                tenant_id=tenant_id,
                question=question,
                complexity='medium'
            )
            
            if suggested_queries:
                best_query = suggested_queries[0]  # Take the best suggestion
                query.generated_sql = best_query['sql']
                
                # Execute using MCP
                result = await self.mcp_service.execute_customer_query(
                    tenant_id=tenant_id,
                    sql_query=best_query['sql']
                )
                
                # Process result
                query.complete_successfully(
                    result_preview=json.dumps(result.get('rows', [])[:100]),
                    result_storage_url=f"mcp://tenant_{tenant_id}/query_{query.id}",
                    row_count=result.get('rowCount', 0),
                    execution_time_ms=result.get('executionTimeMs', 0)
                )
                
                # Update in database
                await self.query_repository.update(
                    query.id,
                    generated_sql=query.generated_sql,
                    status=query.status.value,
                    result_preview=query.result_preview,
                    result_storage_url=query.result_storage_url,
                    row_count=query.row_count,
                    execution_time_ms=query.execution_time_ms,
                    completed_at=query.completed_at
                )
                
                logger.info("MCP query completed successfully", 
                           query_id=query.id, tenant_id=tenant_id)
            
            else:
                # Fallback to original LLM-based approach
                await self._process_query_async(query)
        
        except Exception as e:
            logger.error("MCP query processing failed", query_id=query.id, error=str(e))
            query.fail(str(e))
            await self.query_repository.update(query.id, 
                                             status=query.status.value,
                                             error_message=query.error_message)
        
        return query.id
```

## Step 4: Add Database Connection Management

Create `/backend/services/connection_management_service.py`:

```python
from typing import Dict, Any, List
from uuid import UUID
from domain.entities.database_connection import DatabaseConnection
from infrastructure.repositories.connection_repository import ConnectionRepository
from services.mcp_client_service import mcp_database_service

class DatabaseConnectionService:
    """Manages external database connections for tenants."""
    
    def __init__(self, connection_repository: ConnectionRepository):
        self.connection_repository = connection_repository
        self.mcp_service = mcp_database_service
    
    async def add_customer_database(
        self, 
        tenant_id: UUID,
        connection_config: Dict[str, Any],
        connection_name: str = "Primary Database"
    ) -> UUID:
        """Add and test customer database connection."""
        
        # Create connection entity
        connection = DatabaseConnection(
            tenant_id=tenant_id,
            name=connection_name,
            database_type=connection_config['type'],
            host=connection_config.get('host'),
            port=connection_config.get('port'),
            database_name=connection_config['database'],
            username=connection_config.get('username'),
            encrypted_password=self._encrypt_password(connection_config.get('password', ''))
        )
        
        # Test connection via MCP
        connection_success = await self.mcp_service.initialize_connection(
            tenant_id=tenant_id,
            connection_config=connection_config
        )
        
        if connection_success:
            # Inspect schema for metadata
            schema_info = await self.mcp_service.inspect_customer_schema(tenant_id)
            connection.schema_metadata = schema_info
            connection.mark_active()
            
            # Save to internal database
            connection_id = await self.connection_repository.create(connection)
            
            logger.info("Customer database connection added", 
                       tenant_id=tenant_id, connection_id=connection_id)
            return connection_id
        else:
            connection.mark_failed("Connection test failed")
            raise ConnectionError("Failed to connect to customer database")
    
    async def get_tenant_connections(self, tenant_id: UUID) -> List[DatabaseConnection]:
        """Get all database connections for a tenant."""
        return await self.connection_repository.get_by_tenant(tenant_id)
    
    async def test_connection(self, tenant_id: UUID, connection_id: UUID) -> bool:
        """Test existing database connection."""
        connection = await self.connection_repository.get_by_id(connection_id)
        if not connection or connection.tenant_id != tenant_id:
            return False
        
        # Get connection config and test via MCP
        config = self._build_connection_config(connection)
        return await self.mcp_service.initialize_connection(tenant_id, config)
    
    def _encrypt_password(self, password: str) -> str:
        """Encrypt database password for storage."""
        # Use your existing encryption service
        pass
    
    def _build_connection_config(self, connection: DatabaseConnection) -> Dict[str, Any]:
        """Build connection config from stored connection."""
        return {
            'type': connection.database_type,
            'host': connection.host,
            'port': connection.port,
            'database': connection.database_name,
            'username': connection.username,
            'password': self._decrypt_password(connection.encrypted_password)
        }
```

## Step 5: Add API Endpoints

Update `/backend/presentation/api/connection_controller.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, status
from services.connection_management_service import DatabaseConnectionService
from presentation.schemas.connection_schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse
)

connection_router = APIRouter(prefix="/connections", tags=["connections"])

@connection_router.post("/database", response_model=DatabaseConnectionResponse)
async def add_database_connection(
    request: DatabaseConnectionRequest,
    current_user: dict = Depends(get_current_user),
    connection_service: DatabaseConnectionService = Depends(get_connection_service)
):
    """Add external database connection for tenant."""
    try:
        tenant_id = UUID(current_user["tenant_id"])
        
        connection_id = await connection_service.add_customer_database(
            tenant_id=tenant_id,
            connection_config=request.config,
            connection_name=request.name
        )
        
        return DatabaseConnectionResponse(
            id=connection_id,
            name=request.name,
            status="active",
            connected_at=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error("Database connection failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Connection failed: {str(e)}"
        )

@connection_router.get("/", response_model=List[DatabaseConnectionResponse])
async def list_database_connections(
    current_user: dict = Depends(get_current_user),
    connection_service: DatabaseConnectionService = Depends(get_connection_service)
):
    """List all database connections for tenant."""
    tenant_id = UUID(current_user["tenant_id"])
    connections = await connection_service.get_tenant_connections(tenant_id)
    
    return [
        DatabaseConnectionResponse(
            id=conn.id,
            name=conn.name,
            status=conn.status,
            database_type=conn.database_type,
            connected_at=conn.created_at
        )
        for conn in connections
    ]
```

## Step 6: Enhanced Query Controller

Update query controller to use MCP:

```python
# presentation/api/query_controller.py - Add MCP endpoint

@query_router.post("/ask-mcp", response_model=QueryResponse)
async def ask_question_with_mcp(
    request: QueryRequest,
    current_user: dict = Depends(get_current_user),
    query_service: EnhancedQueryService = Depends(get_enhanced_query_service)
):
    """Submit question using MCP database integration."""
    try:
        user_id = UUID(current_user["user_id"])
        tenant_id = UUID(current_user["tenant_id"])
        
        query_id = await query_service.process_question_with_mcp(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=request.connection_id,
            question=request.question
        )
        
        return QueryResponse(
            id=query_id,
            question=request.question,
            status=QueryStatus.PROCESSING.value,
            created_at=datetime.now(),
            message="Query being processed with enhanced database context"
        )
        
    except Exception as e:
        logger.error("MCP query submission failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process question: {str(e)}"
        )
```

## Benefits of This Integration

🚀 **Enhanced Query Generation**
- Queries are generated based on actual database schema
- Better understanding of table relationships
- More accurate column mappings

📊 **Improved Visualizations**  
- Charts generated with knowledge of data relationships
- Better aggregation suggestions
- Context-aware chart type recommendations

🎯 **Business Context Awareness**
- Automatic domain detection (E-commerce, CRM, etc.)
- Business entity recognition
- KPI suggestions based on data structure

⚡ **Real-time Schema Updates**
- Always works with current database structure
- Automatic adaptation to schema changes
- Dynamic query optimization

🔒 **Enterprise Security**
- Read-only database access
- Query safety checks
- Tenant isolation

This MCP integration transforms your B2B AI Assistant from a generic query tool into an intelligent, context-aware analytics platform that truly understands your customers' data and business domain.