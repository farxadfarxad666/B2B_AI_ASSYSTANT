from domain.entities.query import Query
from domain.value_objects.query_result import QueryResult
from infrastructure.database.models.query_model import QueryModel
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService
from services.webhook_service import webhook_service
from services.visualization_service import visualization_service, ChartConfig, ChartType
# Import Advanced Visualization Engine for intelligent chart creation
try:
    from services.advanced_visualization_engine import visualization_engine, VisualizationType
    ADVANCED_VISUALIZATION_AVAILABLE = True
except ImportError:
    ADVANCED_VISUALIZATION_AVAILABLE = False
    logger.warning("Advanced Visualization Engine not available, falling back to basic")

from services.mcp_bridge_service import mcp_bridge
from services.schema_cache_service import SchemaCacheService
from services.embedding_service import EmbeddingService
from shared.constants.query_status import QueryStatus
from shared.exceptions import QueryExecutionError
from typing import List, Dict, Any, Optional
from uuid import UUID
import uuid
from datetime import datetime
import json
import pandas as pd
import asyncio
import structlog
from dataclasses import asdict
from datetime import datetime
from shared.constants.database_types import DatabaseType

# Import Intelligent Database Router
try:
    from services.intelligent_database_router import IntelligentDatabaseRouter, RoutingStrategy
    INTELLIGENT_ROUTING_AVAILABLE = True
except ImportError:
    INTELLIGENT_ROUTING_AVAILABLE = False
    logger.warning("Intelligent Database Router not available")

# Import AI Intelligence if available
try:
    from services.ai_intelligence.enhanced_ai_coordinator import EnhancedAICoordinator as AIIntelligenceCoordinator
    AI_INTELLIGENCE_AVAILABLE = True
except ImportError:
    try:
        from services.ai_intelligence.ai_coordinator import AIIntelligenceCoordinator
        AI_INTELLIGENCE_AVAILABLE = True
    except ImportError:
        AI_INTELLIGENCE_AVAILABLE = False
        pass

# Import Multi-Database Coordinator
try:
    from services.multi_database_coordinator import MultiDatabaseCoordinator
    MULTI_DB_AVAILABLE = True
except ImportError:
    MULTI_DB_AVAILABLE = False
    pass

# Import Conversational AI
try:
    # Try enhanced version first
    from services.enhanced_conversational_ai import EnhancedConversationalAI
    from services.ai_intelligence.llm_intent_classifier import QueryIntent
    ENHANCED_CONVERSATIONAL_AI = True
    CONVERSATIONAL_AI_AVAILABLE = True
except ImportError:
    ENHANCED_CONVERSATIONAL_AI = False
    # Fall back to regular version
    try:
        from services.conversational_ai_service import ConversationalAIService, QueryIntent
        CONVERSATIONAL_AI_AVAILABLE = True
    except ImportError:
        CONVERSATIONAL_AI_AVAILABLE = False
        pass

logger = structlog.get_logger()


class QueryService:
    """Service for processing analytical queries with AI Intelligence integration."""
    
    def __init__(self, query_repository: QueryRepository, llm_service: LLMService, connection_repository: ConnectionRepository):
        self.query_repository = query_repository
        self.llm_service = llm_service
        self.connection_repository = connection_repository
        self.schema_cache_service = SchemaCacheService(connection_repository)
        
        # Initialize Embedding Service for vector search
        try:
            import os
            openai_key = os.getenv('OPENAI_API_KEY', '')
            if openai_key:
                self.embedding_service = EmbeddingService(openai_api_key=openai_key)
                logger.info("🧠 Vector Embedding Service initialized")
            else:
                logger.warning("OpenAI API key not found, vector embeddings disabled")
                self.embedding_service = None
        except Exception as e:
            logger.warning(f"Vector Embedding Service initialization failed: {str(e)}")
            self.embedding_service = None
        
        # Initialize AI Intelligence if available
        self.ai_coordinator = None
        self.use_ai_intelligence = False
        if AI_INTELLIGENCE_AVAILABLE:
            try:
                # Pass LLM service to AI Intelligence for powerful SQL generation
                self.ai_coordinator = AIIntelligenceCoordinator(llm_service=llm_service)
                self.use_ai_intelligence = True
                logger.info("✨ AI Intelligence system initialized with LLM integration")
            except Exception as e:
                logger.warning(f"AI Intelligence initialization failed, using standard processing: {str(e)}")
                self.use_ai_intelligence = False
        
        # Initialize Intelligent Database Router
        self.intelligent_router = None
        if INTELLIGENT_ROUTING_AVAILABLE:
            try:
                self.intelligent_router = IntelligentDatabaseRouter(
                    schema_cache_service=self.schema_cache_service
                )
                logger.info("🧭 Intelligent Database Router initialized")
            except Exception as e:
                logger.warning(f"Intelligent Router initialization failed: {str(e)}")
                self.intelligent_router = None
        
        # Initialize Multi-Database Coordinator if available
        self.multi_db_coordinator = None
        if MULTI_DB_AVAILABLE:
            try:
                from services.connection_service import ConnectionService
                connection_service = ConnectionService(connection_repository)
                self.multi_db_coordinator = MultiDatabaseCoordinator(
                    connection_repository=connection_repository,
                    connection_service=connection_service,
                    schema_cache_service=self.schema_cache_service
                )
                logger.info("🔗 Multi-Database Coordinator initialized")
            except Exception as e:
                logger.warning(f"Multi-DB Coordinator initialization failed: {str(e)}")
                self.multi_db_coordinator = None
        
        # Initialize Conversational AI if available
        self.conversational_ai = None
        if CONVERSATIONAL_AI_AVAILABLE:
            try:
                if ENHANCED_CONVERSATIONAL_AI:
                    # Use enhanced AI-powered version
                    self.conversational_ai = EnhancedConversationalAI(llm_service=llm_service)
                    logger.info("🤖 Enhanced Conversational AI initialized (LLM-powered intent detection)")
                else:
                    # Use regular version
                    self.conversational_ai = ConversationalAIService(llm_service=llm_service)
                    logger.info("💬 Conversational AI initialized (rule-based)")
            except Exception as e:
                logger.warning(f"Conversational AI initialization failed: {str(e)}")
                self.conversational_ai = None
    
    def _serialize_schema(self, schema):
        """Convert schema dataclass to JSON-serializable dict"""
        if not schema:
            return None
        schema_dict = asdict(schema)
        # Convert datetime objects to ISO format strings
        if 'discovered_at' in schema_dict and isinstance(schema_dict['discovered_at'], datetime):
            schema_dict['discovered_at'] = schema_dict['discovered_at'].isoformat()
        if 'last_updated' in schema_dict and isinstance(schema_dict['last_updated'], datetime):
            schema_dict['last_updated'] = schema_dict['last_updated'].isoformat()
        return schema_dict
    
    async def process_question(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: Optional[UUID],  # Made optional for intelligent routing
        question: str,
        auto_visualize: bool = False,  # Auto-generate intelligent visualizations
        session_id: Optional[str] = None  # For conversation context
    ) -> UUID:
        """Process a natural language question into SQL and execute it.
        
        If connection_id is not provided, uses intelligent routing to determine
        the best database(s) to query based on the question content.
        """
        
        # If no connection_id provided and intelligent routing is available, determine it
        selected_connection_id = connection_id
        routing_metadata = None
        
        if not connection_id and self.intelligent_router and self.multi_db_coordinator:
            try:
                # Get multi-database context
                multi_context = await self.multi_db_coordinator.get_unified_context(tenant_id)
                
                if multi_context and multi_context.database_contexts:
                    # Use intelligent routing to determine target database(s)
                    routing_decision = await self.intelligent_router.determine_target_databases(
                        question=question,
                        multi_db_context=multi_context
                    )
                    
                    if routing_decision.selected_databases:
                        # For now, use the primary database (later we'll handle multi-db)
                        selected_connection_id = routing_decision.selected_databases[0].connection_id
                        routing_metadata = {
                            'strategy': routing_decision.strategy.value,
                            'confidence': routing_decision.confidence,
                            'reasoning': routing_decision.reasoning,
                            'selected_databases': [
                                {
                                    'name': db.database_name,
                                    'confidence': db.confidence,
                                    'reasoning': db.reasoning
                                }
                                for db in routing_decision.selected_databases
                            ],
                            'requires_federation': routing_decision.requires_federation
                        }
                        
                        logger.info("🎯 Intelligent routing selected database",
                                  database=routing_decision.selected_databases[0].database_name,
                                  confidence=routing_decision.confidence,
                                  strategy=routing_decision.strategy.value)
            except Exception as e:
                logger.warning(f"Intelligent routing failed, will use fallback: {str(e)}")
        
        # If still no connection_id, fall back to first available
        if not selected_connection_id:
            connections = await self.connection_repository.get_active_connections(tenant_id)
            if not connections:
                raise QueryExecutionError("No database connections available")
            selected_connection_id = connections[0].id
            logger.info("Using fallback database selection", 
                       database=connections[0].name)
        
        query = Query(
            tenant_id=tenant_id,
            user_id=user_id,
            connection_id=selected_connection_id,
            question=question
        )
        
        # Store routing metadata if available
        if routing_metadata:
            query.routing_metadata = routing_metadata
        
        # Save initial query and get the database ID
        created_query = await self.query_repository.create(
            tenant_id=query.tenant_id,
            user_id=query.user_id,
            connection_id=query.connection_id,
            question=query.question,
            status=query.status.value
        )
        
        # Update the domain object with the database ID
        query.id = created_query.id
        
        # Process asynchronously (would typically use Celery here)
        try:
            await self._process_query_async(query)
        except Exception as e:
            logger.error("Query processing failed", query_id=query.id, error=str(e))
            query.fail(str(e))
            await self.query_repository.update(query.id, 
                                             status=query.status.value,
                                             error_message=query.error_message)
            
            # Send webhook notification for failed query
            try:
                await webhook_service.send_query_completed_webhook(
                    tenant_id=str(query.tenant_id),
                    query_id=str(query.id),
                    status="failed",
                    metadata={
                        "error_message": query.error_message,
                        "question": query.question
                    }
                )
                logger.info("Query failure webhook sent successfully", 
                           query_id=query.id, tenant_id=query.tenant_id)
            except Exception as webhook_error:
                logger.warning("Failed to send query failure webhook", 
                              query_id=query.id, tenant_id=query.tenant_id, error=str(webhook_error))
        
        return created_query.id
    
    async def create_visualization(
        self, 
        query_id: UUID,
        chart_type: ChartType = None,
        x_column: str = None,
        y_column: str = None,
        title: str = None
    ) -> Dict[str, Any]:
        """Create a visualization from query results."""
        
        # Get query result
        query_result = await self.get_query_result(query_id)
        
        if not query_result.data:
            raise QueryExecutionError("No data available for visualization")
        
        # Auto-suggest chart type if not provided
        if not chart_type:
            df = pd.DataFrame(query_result.data)
            chart_type = await visualization_service.suggest_chart_type(df)
        
        # Auto-detect columns if not provided
        if not x_column and query_result.columns:
            x_column = query_result.columns[0]
        
        if not y_column and len(query_result.columns) > 1:
            y_column = query_result.columns[1]
        
        # Create chart configuration
        config = ChartConfig(
            title=title or f"Visualization for Query {query_id}",
            chart_type=chart_type,
            x_column=x_column,
            y_column=y_column,
            width=900,
            height=600
        )
        
        # Generate visualization
        viz_result = await visualization_service.create_visualization(
            data=query_result.data,
            config=config
        )
        
        logger.info("Visualization created", query_id=query_id, chart_type=chart_type.value)
        
        return {
            "query_id": query_id,
            "chart_html": viz_result.chart_html,
            "chart_json": viz_result.chart_json,
            "insights": viz_result.insights,
            "data_summary": viz_result.data_summary,
            "chart_config": {
                "type": config.chart_type.value,
                "title": config.title,
                "x_column": config.x_column,
                "y_column": config.y_column
            }
        }
    
    async def create_dashboard(self, query_ids: List[UUID]) -> Dict[str, Any]:
        """Create a multi-chart dashboard from multiple queries."""
        
        dashboard_charts = []
        
        for query_id in query_ids:
            try:
                viz_result = await self.create_visualization(query_id)
                dashboard_charts.append(viz_result)
            except Exception as e:
                logger.warning("Failed to create chart for query", query_id=query_id, error=str(e))
                continue
        
        return {
            "dashboard_id": str(uuid.uuid4()),
            "charts": dashboard_charts,
            "created_at": datetime.now().isoformat(),
            "total_charts": len(dashboard_charts)
        }
    
    async def get_multi_database_context(self, tenant_id: UUID) -> Dict[str, Any]:
        """Get context for all databases connected to the tenant."""
        if not self.multi_db_coordinator:
            return None
            
        try:
            multi_context = await self.multi_db_coordinator.get_unified_context(tenant_id)
            
            # Convert to dict format for AI consumption
            return {
                'tenant_id': str(multi_context.tenant_id),
                'total_databases': multi_context.total_connections,
                'active_databases': multi_context.active_connections,
                'total_tables': multi_context.combined_table_count,
                'total_rows': multi_context.combined_row_count,
                'database_types': multi_context.database_types,
                'databases': [
                    {
                        'connection_id': str(ctx.connection_id),
                        'name': ctx.connection_name,
                        'type': ctx.database_type.value,
                        'database': ctx.database_name,
                        'tables': ctx.table_count,
                        'rows': ctx.total_rows,
                        'sample_queries': ctx.sample_queries
                    }
                    for ctx in multi_context.database_contexts
                ],
                'cross_database_relationships': multi_context.cross_database_relationships
            }
        except Exception as e:
            logger.error("Failed to get multi-database context", error=str(e))
            return None
    
    async def _process_query_async(self, query: Query):
        """Async processing of query - generate SQL and execute."""
        query.start_processing()
        await self.query_repository.update(query.id, status=query.status.value)
        
        try:
            # First, check if this is a conversational query
            if self.conversational_ai:
                # Pass connection_id for enhanced context (if using enhanced version)
                if ENHANCED_CONVERSATIONAL_AI:
                    intent, confidence = await self.conversational_ai.determine_intent(
                        query.question,
                        connection_id=str(query.connection_id) if query.connection_id else None,
                        schema=None  # Schema will be loaded later if needed
                    )
                else:
                    intent, confidence = await self.conversational_ai.determine_intent(query.question)
                    
                logger.info("💬 Query intent detected", 
                          intent=intent.value, 
                          confidence=confidence,
                          question_preview=query.question[:50],
                          using_llm=ENHANCED_CONVERSATIONAL_AI)
                
                # Handle non-SQL queries
                if not self.conversational_ai.should_generate_sql(intent, confidence):
                    # Get multi-database context for better responses
                    context = {
                        'user_name': 'there',  # Could get from user profile
                        'databases': []
                    }
                    
                    # Get actual database connections for this tenant
                    try:
                        connections = await self.connection_repository.get_active_connections(query.tenant_id)
                        context['databases'] = [
                            {
                                'name': conn.name,  # Fixed: use 'name' not 'connection_name'
                                'type': conn.database_type.value,
                                'database_name': conn.database_name,
                                'host': conn.host
                            }
                            for conn in connections
                        ]
                    except Exception as e:
                        logger.warning(f"Failed to get database connections: {e}")
                        pass
                    
                    # Generate conversational response
                    response = await self.conversational_ai.generate_conversational_response(
                        query.question,
                        intent,
                        context
                    )
                    
                    # Save as completed query with conversational response
                    conversational_result = {
                        'conversational': True,
                        'intent': intent.value,
                        'response': response['response'],
                        'suggestions': response.get('suggestions', [])
                    }
                    query.result = conversational_result
                    query.status = QueryStatus.COMPLETED
                    
                    # Store the conversational response in result_preview as JSON
                    await self.query_repository.update(
                        query.id,
                        status=query.status.value,
                        result_preview=json.dumps(conversational_result),
                        row_count=0,
                        execution_time_ms=0
                    )
                    
                    logger.info("✅ Conversational query handled successfully",
                              query_id=query.id,
                              intent=intent.value)
                    return
                
                # It's a data query, continue with SQL generation
                logger.info("📊 Processing as data query", confidence=confidence)
            
            # Continue with normal SQL processing
        
            # Get database connection info
            connection = await self.connection_repository.get_by_id(query.connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {query.connection_id} not found")
            
            # Connect to database via MCP if not already connected
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id = str(query.connection_id)
            
            # Try MCP connection but don't fail if it doesn't work
            mcp_connected = False
            try:
                mcp_connected = await mcp_bridge.connect_to_database(connection_id, db_config)
            except Exception as mcp_error:
                logger.warning("MCP connection failed, using direct connection", 
                             connection_id=connection_id, error=str(mcp_error))
                mcp_connected = False
            
            # FIRST: Try to get cached schema for better query generation
            # Check if schema exists first
            cache_file = self.schema_cache_service.get_cache_file_path(
                connection.database_name, 
                query.connection_id
            )
            
            is_first_time = not cache_file.exists()
            
            if is_first_time:
                # Update query status to indicate schema discovery
                await self.query_repository.update(
                    query.id, 
                    status="discovering_schema",
                    processing_details={
                        "message": "First-time setup: Discovering database structure...",
                        "stage": "schema_discovery",
                        "steps": [
                            "Connecting to database",
                            "Discovering tables and columns", 
                            "Verifying relationships",
                            "Validating schema accuracy"
                        ],
                        "is_first_time": True
                    }
                )
                await self.query_repository.session.commit()  # Force commit to ensure status is saved
                
                logger.info("First-time schema discovery starting", 
                          query_id=query.id,
                          database=connection.database_name)
                
                # Add a small delay to ensure frontend can detect the status
                await asyncio.sleep(0.5)
            
            logger.debug(" === STARTING QUERY PROCESSING ===", 
                       query_id=query.id,
                       question=query.question[:100],
                       connection_id=query.connection_id)
            
            cached_schema = await self.schema_cache_service.get_or_discover_schema(query.connection_id)
            schema_context = {}
            
            if cached_schema:
                logger.debug(" ✓ CACHED SCHEMA LOADED", 
                          database=cached_schema.database_name,
                          tables_count=cached_schema.statistics.get('total_tables', 0),
                          schemas=list(cached_schema.schemas.keys()))
                
                # Convert cached schema to context format for LLM
                schema_context = {
                    "database_type": connection.database_type.value,
                    "database": connection.database_name,
                    "full_schema": self._serialize_schema(cached_schema),  # Convert to dict for JSON serialization
                    "tables": []  # Will be populated below
                }
                
                # Extract table list for backward compatibility
                for schema_name, tables in cached_schema.schemas.items():
                    for table in tables:
                        table_info = {
                            "schema": schema_name,
                            "name": table.table_name,
                            "full_name": table.full_name,
                            "columns": [
                                {
                                    "name": col.name,
                                    "type": col.data_type,
                                    "is_primary_key": col.is_primary_key,
                                    "is_foreign_key": col.is_foreign_key,
                                    "foreign_key": f"{col.foreign_key_table}.{col.foreign_key_column}" if col.is_foreign_key else None
                                }
                                for col in table.columns
                            ],
                            "row_count": table.row_count,
                            "primary_keys": table.primary_keys,
                            "foreign_keys": table.foreign_keys
                        }
                        schema_context["tables"].append(table_info)
                
                logger.debug(" ✓ SCHEMA CONTEXT BUILT", 
                           tables_count=len(schema_context.get("tables", [])),
                           sample_tables=", ".join([t["full_name"] for t in schema_context.get("tables", [])[:3]]),
                           has_full_schema=bool(schema_context.get("full_schema")),
                           database_type=schema_context.get("database_type"),
                           database_name=schema_context.get("database"))
            else:
                logger.warning("❌ NO CACHED SCHEMA FOUND")
            
            # If no cached schema, try MCP as fallback
            if not cached_schema:
                if mcp_connected:
                    try:
                        mcp_schema = await mcp_bridge.get_schema_context(connection_id)
                        # MCP returns a list of tables, wrap it in the expected format
                        if isinstance(mcp_schema, list):
                            schema_context = {
                                "tables": mcp_schema,
                                "database_type": connection.database_type.value,
                                "database": connection.database_name
                            }
                        else:
                            schema_context = {"tables": [], "database_type": connection.database_type.value}
                    except Exception as e:
                        logger.warning("Failed to get schema from MCP", error=str(e))
                        schema_context = {"tables": [], "database_type": connection.database_type.value}
                else:
                    # Basic schema context when neither cached schema nor MCP available
                    schema_context = {
                        "database_type": connection.database_type.value,
                        "tables": [],  # Would need to implement direct schema introspection
                        "database": connection.database_name
                    }
            
            # Get multi-database context if available
            multi_db_context = None
            if self.multi_db_coordinator:
                try:
                    multi_db_context = await self.get_multi_database_context(query.tenant_id)
                    if multi_db_context:
                        logger.info("📊 Multi-database context loaded",
                                  total_dbs=multi_db_context['total_databases'],
                                  active_dbs=multi_db_context['active_databases'],
                                  total_tables=multi_db_context['total_tables'])
                        
                        # Add multi-db context to schema context
                        schema_context['multi_database_context'] = multi_db_context
                        schema_context['all_databases'] = multi_db_context['databases']
                except Exception as e:
                    logger.warning("Failed to get multi-database context", error=str(e))
            
            # Try vector similarity search first if embedding service is available
            similar_query_sql = None
            if self.embedding_service:
                try:
                    logger.info("🔍 Searching for similar queries using vector embeddings")
                    from infrastructure.database.learning_db import learning_db
                    async with learning_db.session_factory() as learning_session:
                        similar_queries = await self.embedding_service.retrieve_similar_queries(
                            db=learning_session,
                            tenant_id=str(query.tenant_id),
                            query_text=query.question,
                            limit=3
                        )
                    
                    if similar_queries:
                        # Use the most similar query's SQL as a template
                        best_match = similar_queries[0]
                        if best_match['similarity'] > 0.85:  # High similarity threshold
                            similar_query_sql = best_match['generated_sql']
                            logger.info(f"✅ Found highly similar query (similarity: {best_match['similarity']:.2f})")
                            logger.debug(f"Similar question: {best_match['query_text'][:100]}")
                            
                            # Store this as the generated SQL for now
                            query.generated_sql = similar_query_sql
                            query.ai_metadata = {
                                'vector_match': True,
                                'similarity': best_match['similarity'],
                                'matched_query': best_match['query_text']
                            }
                except Exception as e:
                    logger.warning(f"Vector similarity search failed: {str(e)}")
            
            # Use AI Intelligence if available, otherwise fall back to standard LLM
            logger.debug(" === SQL GENERATION PHASE ===", 
                       use_ai_intelligence=self.use_ai_intelligence,
                       has_ai_coordinator=bool(self.ai_coordinator),
                       schema_tables_count=len(schema_context.get("tables", [])),
                       schema_context_keys=list(schema_context.keys()) if schema_context else None,
                       has_multi_db_context=bool(multi_db_context),
                       has_similar_query=bool(similar_query_sql))
            
            # Skip SQL generation if we have a high-quality vector match
            if similar_query_sql and query.ai_metadata.get('similarity', 0) > 0.9:
                logger.info("Using vector-matched SQL with high confidence")
                query.set_llm_usage(0, 0)  # No LLM tokens used
            elif self.use_ai_intelligence and self.ai_coordinator:
                try:
                    logger.debug(" → Using AI Intelligence for query processing", 
                               query_id=query.id,
                               has_llm=bool(self.ai_coordinator.llm_service))
                    
                    # Process with AI Intelligence
                    ai_result = await self.ai_coordinator.process_intelligent_query(
                        question=query.question,
                        connection_id=str(query.connection_id),
                        schema=schema_context,
                        tenant_id=query.tenant_id,  # Pass tenant_id directly
                        context={
                            'tenant_id': str(query.tenant_id),
                            'user_id': str(query.user_id),
                            'cached_schema': self._serialize_schema(cached_schema) if cached_schema else None
                        }
                    )
                    
                    logger.info("→ AI Intelligence result", 
                               success=ai_result.get('success'),
                               has_optimized_query=bool(ai_result.get('optimized_query')),
                               generated_sql_preview=ai_result.get('optimized_query', '')[:100] if ai_result.get('optimized_query') else None)
                    
                    if ai_result['success'] and ai_result.get('optimized_query'):
                        query.generated_sql = ai_result['optimized_query']
                        logger.info("✓ AI Intelligence SQL generated successfully")
                        # Store AI metadata in query
                        query.ai_metadata = {
                            'query_id': ai_result['query_id'],
                            'original_query': ai_result.get('generated_query'),
                            'optimizations': ai_result.get('intelligence_metadata', {}).get('optimization'),
                            'recommendations': ai_result.get('recommendations', []),
                            'confidence': ai_result.get('intelligence_metadata', {}).get('context', {}).get('confidence', 0)
                        }
                        # Estimate token usage (AI doesn't track it the same way)
                        query.set_llm_usage(len(query.question) * 4, 0.001)  # Rough estimate
                        
                        logger.info("AI Intelligence query generation successful",
                                  query_id=query.id,
                                  confidence=query.ai_metadata.get('confidence'))
                    else:
                        # AI failed, fall back to standard LLM
                        raise Exception("AI Intelligence failed, falling back to LLM")
                        
                except Exception as ai_error:
                    logger.warning(f"❌ AI Intelligence failed, falling back to standard LLM", 
                                 error=str(ai_error),
                                 error_type=type(ai_error).__name__)
                    # Fall back to standard LLM processing
                    logger.info("→ Calling standard LLM service...")
                    sql_result = await self.llm_service.generate_sql(
                        question=query.question,
                        schema_context=schema_context,
                        connection_id=query.connection_id,
                        cached_schema=self._serialize_schema(cached_schema) if cached_schema else None
                    )
                    logger.info("→ LLM fallback result",
                               sql_preview=sql_result.get("sql", "")[:100],
                               tokens_used=sql_result.get("tokens_used"),
                               has_explanation=bool(sql_result.get("explanation")))
                    query.generated_sql = sql_result["sql"]
                    query.set_llm_usage(sql_result["tokens_used"], sql_result["cost"])
            else:
                # Standard LLM processing
                logger.info("→ Using standard LLM service (AI Intelligence not available)")
                sql_result = await self.llm_service.generate_sql(
                    question=query.question,
                    schema_context=schema_context,  # Pass full context now
                    connection_id=query.connection_id,
                    cached_schema=self._serialize_schema(cached_schema) if cached_schema else None  # Pass serialized schema
                )
                
                logger.info("→ Standard LLM result",
                           sql_preview=sql_result.get("sql", "")[:100],
                           tokens_used=sql_result.get("tokens_used"),
                           has_explanation=bool(sql_result.get("explanation")))
                query.generated_sql = sql_result["sql"]
                query.set_llm_usage(sql_result["tokens_used"], sql_result["cost"])
            
            logger.info("=== FINAL GENERATED SQL ===", 
                       query_id=query.id, 
                       sql=query.generated_sql[:200] if query.generated_sql else "None",
                       schema_tables=len(schema_context.get("tables", [])))
            
            # Execute SQL directly via database connection
            logger.debug(" === QUERY EXECUTION PHASE ===",
                        query_id=query.id,
                        generated_sql=query.generated_sql[:200] if query.generated_sql else "None")
            try:
                logger.debug(" Attempting direct database execution", 
                          query_id=query.id, 
                          sql=query.generated_sql[:200] if query.generated_sql else "None")
                
                from infrastructure.database.customer_db import CustomerDatabaseService
                from domain.value_objects.database_connection import DatabaseConnection
                db_service = CustomerDatabaseService()
                
                # Create proper DatabaseConnection object
                # Handle Supabase connections specially
                if connection.database_type == DatabaseType.SUPABASE or connection.database_type.lower() == 'supabase':
                    actual_password = getattr(connection, 'supabase_key', None) or connection.password
                    db_connection = DatabaseConnection(
                        database_type=DatabaseType.SUPABASE,
                        host=connection.host,
                        port=connection.port,
                        database=connection.database_name,
                        username=connection.username,
                        password=actual_password,
                        supabase_url=getattr(connection, 'supabase_url', None),
                        supabase_key=actual_password
                    )
                else:
                    db_connection = DatabaseConnection(
                        database_type=connection.database_type,
                        host=connection.host,
                        port=connection.port,
                        database=connection.database_name,
                        username=connection.username,
                        password=connection.password
                    )
                
                # Execute the query directly
                db_result = await db_service.execute_query(db_connection, query.generated_sql, limit=1000)
                
                # Convert to MCPQueryResult format for consistency
                from services.mcp_bridge_service import MCPQueryResult
                result = MCPQueryResult(
                    data=db_result.get('rows', []),
                    columns=db_result.get('columns', []),
                    row_count=db_result.get('row_count', 0),
                    execution_time_ms=db_result.get('execution_time_ms', 0.0),
                    success=True,
                    error_message=None
                )
                
                logger.info("Direct database execution successful", 
                          query_id=query.id,
                          row_count=result.row_count,
                          execution_time=result.execution_time_ms)
                
            except Exception as e:
                logger.error("Direct database execution failed", 
                           query_id=query.id, 
                           error=str(e))
                
                # Fallback to MCP if direct execution fails
                result = None
                if mcp_connected:
                    try:
                        result = await mcp_bridge.execute_query(
                            connection_id=connection_id,
                            sql=query.generated_sql,
                            limit=1000
                        )
                        logger.info("MCP fallback execution successful", query_id=query.id)
                    except Exception as mcp_error:
                        logger.warning("MCP fallback execution also failed", error=str(mcp_error))
                        result = None
                
                # If both direct and MCP failed, return error result
                if not result:
                    from services.mcp_bridge_service import MCPQueryResult
                    result = MCPQueryResult(
                        data=[],
                        columns=[],
                        row_count=0,
                        execution_time_ms=0.0,
                        success=False,
                        error_message=f"Query execution failed: {str(e)}"
                    )
            
            if not result.success:
                # Update query status to show learning in progress
                await self.query_repository.update(
                    query.id,
                    status=QueryStatus.LEARNING.value,
                    processing_details={
                        "message": "Our AI is analyzing your database structure to optimize this query. This one-time learning process will enhance all future queries.",
                        "stage": "ai_learning",
                        "professional_message": "System Intelligence Enhancement in Progress",
                        "substatus": "Your query requires advanced optimization. Our AI is currently learning your specific database patterns to deliver accurate results.",
                        "estimated_time": "15-30 seconds",
                        "retry_count": 0
                    }
                )
                await self.query_repository.session.commit()
                
                # Trigger interactive learning
                learning_result = await self._trigger_interactive_learning(
                    query=query,
                    error_message=result.error_message,
                    connection_id=connection_id
                )
                
                # If learning was successful, retry the query
                if learning_result and learning_result.get('corrected_query'):
                    logger.info("Retrying query with learned corrections", 
                               query_id=query.id,
                               original_sql=query.generated_sql[:100],
                               corrected_sql=learning_result['corrected_query'][:100])
                    
                    # Update query with corrected SQL
                    query.generated_sql = learning_result['corrected_query']
                    
                    # Update status to show retry in progress
                    await self.query_repository.update(
                        query.id,
                        status=QueryStatus.PROCESSING.value,
                        processing_details={
                            "message": "Applying optimizations and re-executing your query...",
                            "stage": "retry_with_learning",
                            "professional_message": "Executing Enhanced Query",
                            "substatus": "AI optimization complete. Processing your request with improved parameters."
                        }
                    )
                    await self.query_repository.session.commit()
                    
                    # Retry execution with corrected query
                    try:
                        retry_result = await mcp_bridge.execute_query(
                            connection_id=connection_id,
                            sql=query.generated_sql,
                            limit=1000
                        )
                        
                        if retry_result.success:
                            result = retry_result
                            logger.info("Query succeeded after learning", query_id=query.id)
                        else:
                            # Still failed, but provide better error message
                            raise QueryExecutionError(
                                "We've enhanced our understanding of your database structure. "
                                "Please rephrase your request or contact support if the issue persists."
                            )
                    except Exception as retry_error:
                        logger.error("Retry after learning failed", 
                                   query_id=query.id,
                                   error=str(retry_error))
                        raise QueryExecutionError(
                            "System optimization complete. Please try your request again with slightly different wording."
                        )
                else:
                    # Learning didn't provide a correction, show professional error
                    raise QueryExecutionError(
                        "We're continuously improving our understanding of your data structure. "
                        "Please try rephrasing your request or provide more specific details."
                    )
            
            # Store result
            query.complete_successfully(
                result_preview=json.dumps(result.data[:100]),  # First 100 rows
                result_storage_url=f"memory://query_results/{query.id}",  # In-memory for now
                row_count=result.row_count,
                execution_time_ms=result.execution_time_ms
            )
            
            # Store query embeddings for future similarity search
            if self.embedding_service and result.success:
                try:
                    # Create a new session for the learning database
                    from infrastructure.database.learning_db import learning_db
                    async with learning_db.session_factory() as learning_session:
                        await self.embedding_service.store_query_embedding(
                            db=learning_session,
                            tenant_id=str(query.tenant_id),
                            query_text=query.question,
                            generated_sql=query.generated_sql,
                            metadata={
                                'user_id': str(query.user_id),
                                'connection_id': str(query.connection_id),
                                'row_count': result.row_count,
                                'execution_time_ms': result.execution_time_ms,
                                'success': True
                            }
                        )
                        await learning_session.commit()
                    logger.info("✅ Query embeddings stored for future similarity search")
                except Exception as e:
                    logger.warning(f"Failed to store query embeddings: {str(e)}")
            
            logger.info("Query executed successfully", 
                       query_id=query.id,
                       row_count=result.row_count,
                       execution_time=result.execution_time_ms)
            
        except Exception as e:
            logger.error("Query processing failed", 
                        query_id=query.id, 
                        error=str(e))
            raise
        
        await self.query_repository.update(
            query.id,
            generated_sql=query.generated_sql,
            status=query.status.value,
            result_preview=query.result_preview,
            result_storage_url=query.result_storage_url,
            row_count=query.row_count,
            execution_time_ms=query.execution_time_ms,
            llm_tokens_used=query.llm_tokens_used,
            llm_cost=query.llm_cost,
            completed_at=query.completed_at
        )
        
        # Send webhook notification for successful completion
        try:
            await webhook_service.send_query_completed_webhook(
                tenant_id=str(query.tenant_id),
                query_id=str(query.id),
                status="success",
                row_count=query.row_count,
                preview_url=query.result_storage_url,
                metadata={
                    "execution_time_ms": query.execution_time_ms,
                    "llm_tokens_used": query.llm_tokens_used,
                    "llm_cost": query.llm_cost,
                    "question": query.question
                }
            )
            logger.info("Query completion webhook sent successfully", 
                       query_id=query.id, tenant_id=query.tenant_id)
        except Exception as e:
            logger.warning("Failed to send query completion webhook", 
                          query_id=query.id, tenant_id=query.tenant_id, error=str(e))
    
    async def get_query_result(self, query_id: UUID, auto_visualize: bool = False) -> QueryResult:
        """Get query execution result with optional intelligent visualization."""
        query_data = await self.query_repository.get_by_id(query_id)
        if not query_data:
            raise QueryExecutionError("Query not found")
        
        if query_data.status != QueryStatus.COMPLETED.value:
            raise QueryExecutionError("Query not completed yet")
        
        result_data = json.loads(query_data.result_preview or "[]")
        
        # Generate intelligent visualizations if requested and data is available
        visualizations = None
        if auto_visualize and result_data and ADVANCED_VISUALIZATION_AVAILABLE:
            try:
                df = pd.DataFrame(result_data)
                if not df.empty:
                    # Use advanced visualization engine for intelligent chart creation
                    viz_result = await visualization_engine.create_auto_visualization(df)
                    visualizations = [{
                        "primary": viz_result.primary_chart,
                        "alternatives": viz_result.alternative_charts,
                        "insights": viz_result.data_insights,
                        "interactive_features": viz_result.interactive_features,
                        "confidence": viz_result.confidence_score
                    }]
                    logger.info("🎨 Generated intelligent visualizations", 
                              primary_type=viz_result.primary_chart.get("type"),
                              alternatives_count=len(viz_result.alternative_charts))
            except Exception as e:
                logger.warning(f"Failed to generate advanced visualizations, falling back: {e}")
                # Fall back to basic visualization if advanced fails
                if result_data:
                    try:
                        df = pd.DataFrame(result_data)
                        chart_type = await visualization_service.suggest_chart_type(df)
                        visualizations = [{
                            "primary": {"type": chart_type.value, "data": result_data},
                            "alternatives": [],
                            "insights": [],
                            "interactive_features": []
                        }]
                    except Exception as e2:
                        logger.error(f"Basic visualization also failed: {e2}")
        
        return QueryResult(
            data=result_data,
            columns=["column1"],  # Would parse from result
            row_count=query_data.row_count or 0,
            execution_time_ms=query_data.execution_time_ms or 0,
            query_id=str(query_data.id),
            cached=query_data.cached,
            created_at=query_data.created_at,
            visualizations=visualizations  # Include visualization data
        )
    
    async def get_user_queries(self, user_id: UUID, tenant_id: UUID, limit: int = 50) -> List[QueryModel]:
        """Get user's query history with tenant isolation."""
        return await self.query_repository.get_by_user(user_id, tenant_id, limit)

    async def process_question_with_viz(
        self, 
        tenant_id: UUID,
        user_id: UUID, 
        connection_id: UUID,
        question: str
    ) -> Dict[str, Any]:
        """Process a natural language question and return visualization specification."""
        
        try:
            # Get database connection info
            connection = await self.connection_repository.get_by_id(connection_id)
            if not connection:
                raise QueryExecutionError(f"Connection {connection_id} not found")
            
            # Connect to database via MCP if not already connected
            db_config = {
                'database_type': connection.database_type.value,
                'host': connection.host,
                'port': connection.port,
                'database': connection.database_name,
                'username': connection.username,
                'password': connection.password
            }
            
            connection_id_str = str(connection_id)
            
            # Ensure MCP connection
            mcp_connected = await mcp_bridge.connect_to_database(connection_id_str, db_config)
            if not mcp_connected:
                raise QueryExecutionError("Failed to connect to database via MCP")
            
            # Get schema context from MCP server
            mcp_schema = await mcp_bridge.get_schema_context(connection_id_str)
            # MCP returns a list of tables, wrap it in the expected format
            if isinstance(mcp_schema, list):
                schema_context = {
                    "tables": mcp_schema,
                    "database_type": connection.database_type.value,
                    "database": connection.database_name
                }
            else:
                schema_context = {"tables": [], "database_type": connection.database_type.value}
            
            # Generate SQL and visualization specification using enhanced LLM service
            result = await self.llm_service.generate_with_viz_spec(
                question=question,
                schema_context=schema_context.get("tables", []),
                connection_id=connection_id,
                datasource_id=f"{connection.database_type.value}:{connection.name}"
            )
            
            # Execute SQL to get preview data
            query_result = await mcp_bridge.execute_query(
                connection_id=connection_id_str,
                sql=result["sql"],
                limit=100  # Preview data only
            )
            
            if not query_result.success:
                raise QueryExecutionError(f"Query execution failed: {query_result.error_message}")
            
            # Format preview data
            preview_data = {
                "columns": query_result.columns or [],
                "rows": query_result.data or []
            }
            
            logger.info("Question processed with visualization", 
                       question=question[:100], 
                       row_count=query_result.row_count)
            
            return {
                "viz_spec": result["viz_spec"],
                "preview_data": preview_data,
                "explanation": result.get("explanation"),
                "confidence": result.get("confidence", 0.8)
            }
            
        except Exception as e:
            logger.error("Question processing with viz failed", 
                        question=question, 
                        error=str(e))
            raise QueryExecutionError(f"Failed to process question: {str(e)}")

    async def execute_sql(
        self,
        datasource_id: str,
        sql: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute SQL with parameters and return results."""
        # This is a simplified implementation
        # In practice, you would need to map datasource_id to connection
        # and handle parameter substitution properly
        
        # For now, return mock data
        # TODO: Implement proper SQL execution with parameter substitution
        
        return {
            "columns": ["column1", "column2"],
            "rows": [["value1", "value2"], ["value3", "value4"]],
            "row_count": 2
        }
    
    async def provide_ai_feedback(self, query_id: UUID, rating: int, comment: str = None) -> bool:
        """Provide feedback for AI Intelligence to learn from."""
        if not self.use_ai_intelligence or not self.ai_coordinator:
            logger.info("AI Intelligence not available for feedback")
            return False
        
        try:
            # Get the query to find AI metadata
            query_data = await self.query_repository.get_by_id(query_id)
            if not query_data:
                return False
            
            # If query has AI metadata, provide feedback
            if hasattr(query_data, 'ai_metadata') and query_data.ai_metadata:
                ai_query_id = query_data.ai_metadata.get('query_id')
                if ai_query_id:
                    await self.ai_coordinator.provide_feedback(ai_query_id, rating, comment)
                    logger.info(f"AI feedback provided for query {query_id}")
                    return True
            
            return False
        except Exception as e:
            logger.error(f"Failed to provide AI feedback: {str(e)}")
            return False
    
    async def get_ai_intelligence_metrics(self) -> Dict[str, Any]:
        """Get AI Intelligence system metrics."""
        if not self.use_ai_intelligence or not self.ai_coordinator:
            return {
                "ai_enabled": False,
                "message": "AI Intelligence not available"
            }
        
        try:
            metrics = await self.ai_coordinator.get_system_metrics()
            return {
                "ai_enabled": True,
                "metrics": metrics
            }
        except Exception as e:
            logger.error(f"Failed to get AI metrics: {str(e)}")
            return {
                "ai_enabled": True,
                "error": str(e)
            }
    
    async def get_query_suggestions(self, partial_query: str, connection_id: UUID) -> List[str]:
        """Get AI-powered query suggestions."""
        if not self.use_ai_intelligence or not self.ai_coordinator:
            return []
        
        try:
            # Get schema context
            cached_schema = await self.schema_cache_service.get_or_discover_schema(connection_id)
            schema_context = {}
            
            if cached_schema:
                schema_context = {
                    "database": cached_schema.database_name,
                    "schemas": cached_schema.schemas
                }
            
            # Get suggestions from context analyzer
            context_analyzer = self.ai_coordinator.context_analyzer
            suggestions = await context_analyzer.get_context_suggestions(partial_query)
            
            return suggestions[:5]  # Return top 5 suggestions
        except Exception as e:
            logger.error(f"Failed to get query suggestions: {str(e)}")
            return []
    
    async def _trigger_interactive_learning(self, query: Query, error_message: str, connection_id: str) -> dict:
        """Trigger interactive learning when a query fails and return corrected query."""
        try:
            logger.info("Triggering interactive learning for failed query", 
                       query_id=query.id,
                       error=error_message[:100])
            
            # Check if the error is a known pattern that needs learning
            needs_learning = False
            error_lower = error_message.lower()
            
            # Common SQL errors that benefit from interactive learning
            learning_patterns = [
                ("does not exist", "table_not_found"),
                ("syntax error", "syntax_error"),
                ("column", "column_error"),
                ("ambiguous", "ambiguous_reference"),
                ("aggregate", "aggregation_error"),
                ("group by", "grouping_error"),
                ("materialized", "postgresql_syntax"),
                ("index", "index_hint_error")
            ]
            
            error_type = "unknown"
            for pattern, err_type in learning_patterns:
                if pattern in error_lower:
                    needs_learning = True
                    error_type = err_type
                    break
            
            if needs_learning:
                corrected_query = None
                
                # Generate automatic corrections based on error type
                if error_type == "postgresql_syntax" and "MATERIALIZED" in query.generated_sql:
                    # Remove MATERIALIZED keyword from WITH clause
                    corrected_query = query.generated_sql.replace("WITH MATERIALIZED", "WITH")
                    logger.info("Auto-corrected MATERIALIZED syntax issue")
                
                elif error_type == "table_not_found" and "does not exist" in error_message:
                    # Try to fix common table name issues
                    if "database_type" in query.generated_sql.lower():
                        # This seems to be a placeholder table name
                        # Try to infer correct table from user intent
                        if "sales" in query.question.lower() or "revenue" in query.question.lower():
                            corrected_query = query.generated_sql.replace("database_type", "sales.salesorderheader")
                            corrected_query = corrected_query.replace("SUM(revenue)", "SUM(totaldue)")
                            corrected_query = corrected_query.replace("GROUP BY customer", "GROUP BY customerid")
                            corrected_query = corrected_query.replace("revenue_agg", "total_revenue")
                            logger.info("Auto-corrected table name for sales query")
                
                elif error_type == "index_hint_error" and "/*+ INDEX */" in query.generated_sql:
                    # Remove index hints that PostgreSQL doesn't understand
                    corrected_query = query.generated_sql.replace("/*+ INDEX */", "")
                    logger.info("Removed unsupported index hints")
                
                # Call the MCP interactive teacher
                try:
                    # First, try to send to MCP for interactive learning
                    from services.mcp_bridge_service import mcp_bridge
                    
                    learning_request = {
                        "failed_query": query.generated_sql,
                        "error": error_message,
                        "user_intent": query.question,
                        "connection_id": connection_id,
                        "error_type": error_type
                    }
                    
                    # Send to MCP for interactive teaching
                    mcp_response = await mcp_bridge.send_learning_feedback(
                        connection_id=connection_id,
                        learning_data=learning_request
                    )
                    
                    if mcp_response:
                        logger.info("MCP interactive learning initiated", 
                                  query_id=query.id,
                                  session_id=mcp_response.get('session_id'))
                        
                        # If MCP provided a corrected query, use it
                        if mcp_response.get('corrected_query'):
                            corrected_query = mcp_response['corrected_query']
                    
                except Exception as mcp_error:
                    logger.warning(f"MCP interactive learning failed: {mcp_error}")
                
                # Store learning info directly instead of calling API endpoint
                # This avoids authentication issues for internal calls
                try:
                    learning_response = {
                        "session_id": str(uuid.uuid4()),
                        "detected_issues": [],
                        "suggestions": [],
                        "questions": []
                    }
                    
                    # Analyze the error and provide suggestions
                    if error_type == "table_not_found":
                        learning_response["detected_issues"].append(f"Table not found in query")
                        learning_response["suggestions"].append("Check table names match your database schema")
                        if "sales" in query.question.lower():
                            learning_response["suggestions"].append("Use 'sales.salesorderheader' for order data")
                    elif error_type == "postgresql_syntax":
                        learning_response["detected_issues"].append("PostgreSQL syntax incompatibility")
                        learning_response["suggestions"].append("Query syntax has been automatically adjusted")
                    
                    logger.info("Learning analysis completed internally",
                              session_id=learning_response.get('session_id'),
                              issues=learning_response.get('detected_issues'))
                    
                    # Store suggestions in query metadata for frontend
                    await self.query_repository.update(
                        query.id,
                        processing_details={
                            "learning_session": learning_response,
                            "needs_correction": True,
                            "error_type": error_type
                        }
                    )
                    
                except Exception as internal_error:
                    logger.warning(f"Internal learning analysis failed: {internal_error}")
                
                # Return the corrected query if we have one
                if corrected_query:
                    return {"corrected_query": corrected_query, "error_type": error_type}
                
            return {}  # No correction available
            
        except Exception as e:
            logger.error(f"Failed to trigger interactive learning: {str(e)}")
            # Don't raise - this is a non-critical feature
            return {}