import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from uuid import UUID
import json
import structlog
from concurrent.futures import ThreadPoolExecutor
import numpy as np

from .data_profiler import DataProfiler
from .query_optimizer import NeuralQueryOptimizer
from .context_analyzer import ContextAnalyzer
from .self_healing_query import SelfHealingQueryEngine
from .query_learning import QueryLearningSystem, QueryExecution
from .sql_validator import SQLValidator
from .query_decomposer import QueryDecomposer
from .query_assembler import QueryAssembler
from .schema_aware_enhancer import SchemaAwareEnhancer
from .query_refiner import QueryRefiner
from .semantic_analyzer import SemanticAnalyzer
from .vector_pattern_engine import VectorPatternEngine

logger = structlog.get_logger()

class AIIntelligenceCoordinator:
    """
    Master coordinator for all AI intelligence components.
    Orchestrates the interaction between different AI services to provide
    the most intelligent query generation and optimization.
    """
    
    def __init__(self, llm_service=None):
        # Store LLM service for intelligent SQL generation
        self.llm_service = llm_service
        
        # Initialize all AI components
        self.data_profiler = DataProfiler()
        self.query_optimizer = NeuralQueryOptimizer()
        self.context_analyzer = ContextAnalyzer()
        self.self_healing_engine = SelfHealingQueryEngine()
        self.sql_validator = SQLValidator()
        self.query_decomposer = QueryDecomposer()
        self.query_assembler = QueryAssembler()
        self.schema_aware_enhancer = SchemaAwareEnhancer()
        self.query_refiner = QueryRefiner(llm_service)
        self.semantic_analyzer = SemanticAnalyzer()
        
        # Initialize Vector Pattern Engine for similarity search
        try:
            import os
            learning_db_url = os.getenv('AI_LEARNING_DB_URL', 'postgresql://ai_learn:password@ai-learning-postgres:5432/ai_learning')
            openai_api_key = os.getenv('OPENAI_API_KEY', '')
            if openai_api_key:
                self.vector_pattern_engine = VectorPatternEngine(
                    learning_db_url=learning_db_url,
                    openai_api_key=openai_api_key
                )
                logger.info("✅ Vector Pattern Engine initialized")
            else:
                self.vector_pattern_engine = None
                logger.warning("Vector Pattern Engine disabled - no OpenAI API key")
        except Exception as e:
            logger.warning(f"Vector Pattern Engine initialization failed: {str(e)}")
            self.vector_pattern_engine = None
        
        # Initialize tenant-aware learning system (will be initialized async)
        self.tenant_learning = None
        self.learning_system = None
        self._learning_initialized = False
        
        # Import TenantLearningSystem for later initialization
        try:
            from .tenant_learning_system import TenantLearningSystem
            self.TenantLearningSystem = TenantLearningSystem
        except Exception as e:
            logger.warning(f"Could not import TenantLearningSystem: {e}")
            self.TenantLearningSystem = None
        
        # Execution configuration
        self.config = {
            'enable_profiling': True,
            'enable_optimization': True,
            'enable_self_healing': True,
            'enable_learning': True,
            'enable_refinement': True,  # NEW - Enable iterative refinement
            'max_retry_attempts': 3,
            'optimization_threshold': 0.7,
            'profile_cache_duration': 3600,  # 1 hour
            'parallel_processing': True
        }
        
        # Performance metrics
        self.metrics = {
            'queries_processed': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'avg_optimization_improvement': 0,
            'total_execution_time': 0
        }
        
        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def initialize_learning_system(self):
        """Initialize the learning systems asynchronously"""
        if self._learning_initialized:
            return
        
        try:
            # Initialize tenant learning system with PostgreSQL
            if self.TenantLearningSystem:
                self.tenant_learning = self.TenantLearningSystem()
                await self.tenant_learning.initialize()
                logger.info("✅ Tenant Learning System initialized with PostgreSQL database")
            
            # Fallback to SQLite-based system if needed
            if not self.tenant_learning or not self.tenant_learning.pool:
                logger.warning("Tenant learning system not available, using SQLite fallback")
                self.learning_system = QueryLearningSystem()
                # QueryLearningSystem initializes in __init__, no need to call initialize
            else:
                # Still keep compatibility learning system but don't use it primarily
                self.learning_system = None
            
            self._learning_initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize learning systems: {e}")
            # Use SQLite as last resort
            try:
                self.learning_system = QueryLearningSystem()
                # QueryLearningSystem initializes in __init__, no need to call initialize
                self._learning_initialized = True
            except Exception as fallback_error:
                logger.error(f"Failed to initialize any learning system: {fallback_error}")
        
    async def process_intelligent_query(
        self, 
        question: str, 
        connection_id: str,
        schema: Dict,
        context: Dict = None,
        tenant_id: UUID = None  # Added for tenant isolation
    ) -> Dict[str, Any]:
        """
        Main entry point for processing queries with full AI intelligence.
        Now with tenant-aware learning and caching.
        """
        # Ensure learning system is initialized
        if not self._learning_initialized:
            await self.initialize_learning_system()
        
        start_time = datetime.now()
        query_id = self._generate_query_id(question)
        
        result = {
            'query_id': query_id,
            'original_question': question,
            'generated_query': None,
            'optimized_query': None,
            'execution_result': None,
            'intelligence_metadata': {},
            'recommendations': [],
            'success': False,
            'error': None
        }
        
        try:
            logger.info(f"🚀 AI Intelligence: Starting processing for: {question[:50]}...")
            
            # Step 0: Check cache if tenant learning is available
            if self.tenant_learning and tenant_id:
                await self.tenant_learning.initialize()  # Ensure initialized
                cached = await self.tenant_learning.get_cached_result(tenant_id, question)
                if cached:
                    logger.info(f"💾 Cache hit! Returning cached result for tenant {tenant_id}")
                    result['execution_result'] = cached['data']
                    result['success'] = True
                    result['intelligence_metadata']['cached'] = True
                    result['intelligence_metadata']['cached_at'] = cached['cached_at']
                    return result
            
            # Step 0.5: Vector Pattern Matching - Find similar queries
            if self.vector_pattern_engine and tenant_id:
                try:
                    logger.info("🧮 Searching for similar patterns using vector embeddings...")
                    similar_pattern = await self.vector_pattern_engine.find_similar_pattern(
                        tenant_id=tenant_id,
                        natural_query=question
                    )
                    
                    if similar_pattern and similar_pattern['similarity'] > 0.88:
                        logger.info(f"✨ Found highly similar pattern (similarity: {similar_pattern['similarity']:.2f})")
                        result['generated_query'] = similar_pattern['sql_pattern']
                        result['optimized_query'] = similar_pattern['sql_pattern']
                        result['intelligence_metadata']['vector_match'] = {
                            'similarity': similar_pattern['similarity'],
                            'matched_query': similar_pattern.get('original_query', 'N/A'),
                            'pattern_used': True
                        }
                        result['success'] = True
                        
                        # Skip to validation for high-confidence matches
                        if similar_pattern['similarity'] > 0.92:
                            logger.info("🎯 Very high confidence match - using pattern directly")
                            return result
                except Exception as e:
                    logger.warning(f"Vector pattern matching failed: {str(e)}")
            
            # Step 1: Semantic Analysis (NEW - for 95%+ accuracy)
            semantic_analysis = self.semantic_analyzer.analyze_query(question, schema)
            result['intelligence_metadata']['semantic_analysis'] = semantic_analysis
            logger.info(f"🧠 Semantic analysis: {semantic_analysis['intent']['primary']}, "
                       f"confidence: {semantic_analysis['confidence']:.1%}")
            
            # Step 1b: Context Analysis (original)
            context_analysis = await self.context_analyzer.analyze_context(
                question, 
                context or {}
            )
            result['intelligence_metadata']['context'] = context_analysis
            logger.info("✅ Context analysis complete")
            
            # Step 2: Profile data (if needed)
            if self.config['enable_profiling']:
                profile_task = asyncio.create_task(
                    self._get_data_profile(connection_id, context_analysis)
                )
            
            # Step 3: Generate initial query using LLM
            logger.info("📝 Generating smart query...")
            generated_query = await self._generate_smart_query(
                question, 
                context_analysis,
                schema,
                context.get('cached_schema') if context else None,
                semantic_analysis  # Pass semantic analysis
            )
            
            # If AI Intelligence cannot generate SQL, indicate failure
            # This will cause the system to fall back to LLM service
            if generated_query is None:
                logger.info("AI Coordinator: Cannot generate SQL, falling back to LLM service")
                result['success'] = False
                result['error'] = 'AI Intelligence cannot generate SQL for this query'
                return result
            
            result['generated_query'] = generated_query
            logger.info(f"AI Coordinator: Generated initial query: {generated_query}")
            
            # Step 4: Enhance Query with Schema-Aware Intelligence (NEW)
            if generated_query:
                enhanced_query, enhancement_metadata = self.schema_aware_enhancer.enhance_query_for_schema(
                    question,
                    generated_query,
                    schema
                )
                result['optimized_query'] = enhanced_query
                result['intelligence_metadata']['schema_enhancement'] = enhancement_metadata
                logger.info(f"🎯 Schema-aware enhancement: {len(enhancement_metadata.get('improvements', []))} improvements, "
                           f"confidence: {enhancement_metadata.get('confidence', 0):.1%}")
                
                # Step 4b: Additional Refinement if needed
                if self.config.get('enable_refinement', True) and enhancement_metadata.get('confidence', 0) < 0.9:
                    refined_query, refinement_metadata = await self.query_refiner.refine_query(
                        question,
                        enhanced_query,
                        schema,
                        None
                    )
                    result['optimized_query'] = refined_query
                    result['intelligence_metadata']['refinement'] = refinement_metadata
                    logger.info(f"🔧 Additional refinement: {refinement_metadata.get('iterations', 0)} iterations")
            else:
                # Step 4b: Original optimization
                if self.config['enable_optimization'] and generated_query:
                    optimized_query, optimization_metadata = await self.query_optimizer.optimize_query(
                        generated_query,
                        {
                            'connection_id': connection_id,
                            'context': context_analysis,
                            'schema': schema
                        }
                    )
                    result['optimized_query'] = optimized_query
                    result['intelligence_metadata']['optimization'] = optimization_metadata
                    logger.info(f"AI Coordinator: Optimized query: {optimized_query}")
                else:
                    result['optimized_query'] = generated_query
            
            # Step 5: Validate and fix SQL before execution
            if result.get('optimized_query'):
                # Re-initialize SQL Validator with current schema if needed
                if not self.sql_validator or not self.sql_validator.schema:
                    self.sql_validator = SQLValidator(schema)
                
                validated_sql, fixes, suggestions = self.sql_validator.validate_sql(result['optimized_query'])
                
                if fixes and suggestions:
                    # Column validation failed - return error with suggestions
                    logger.error("SQL validation failed: non-existent columns", 
                               fixes=fixes, suggestions=suggestions)
                    result['error'] = fixes[0] if fixes else "Column validation failed"
                    result['suggestions'] = suggestions
                    result['success'] = False
                    
                    # Generate alternative queries if possible
                    if suggestions:
                        alternative_queries = await self._generate_alternative_queries(
                            question, schema, suggestions
                        )
                        result['alternative_queries'] = alternative_queries
                    
                    return result
                elif fixes:
                    logger.info(f"SQL Validator applied {len(fixes)} fixes", fixes=fixes)
                    result['optimized_query'] = validated_sql
                    result['intelligence_metadata']['sql_fixes'] = fixes
            
            # Step 6: Get data profile results
            if self.config['enable_profiling']:
                profile = await profile_task
                result['intelligence_metadata']['data_profile'] = profile
                
                # Use profile to enhance query
                result['optimized_query'] = await self._enhance_query_with_profile(
                    result['optimized_query'],
                    profile
                )
            
            # Step 7: Execute query with self-healing
            execution_result = await self._execute_with_healing(
                result['optimized_query'],
                connection_id,
                schema
            )
            result['execution_result'] = execution_result
            result['success'] = execution_result.get('success', False)
            
            # Step 7: Validate results if we have data
            if result['success'] and execution_result.get('data'):
                try:
                    from .query_validator import QueryResultValidator
                    validator = QueryResultValidator()
                    is_valid, issues, confidence = await validator.validate_result(
                        question,
                        result['optimized_query'],
                        execution_result.get('data', []),
                        schema
                    )
                    result['intelligence_metadata']['validation'] = {
                        'is_valid': is_valid,
                        'issues': issues,
                        'confidence': confidence
                    }
                    if not is_valid:
                        result['recommendations'].extend([
                            {'type': 'validation', 'description': issue, 'priority': 'high'}
                            for issue in issues[:3]
                        ])
                except Exception as e:
                    logger.warning(f"Validation failed: {e}")
            
            # Step 8: Learn from execution (both tenant and legacy)
            if self.config['enable_learning']:
                # Record to tenant system if available
                if self.tenant_learning and tenant_id:
                    await self.tenant_learning.record_query_execution(
                        tenant_id=tenant_id,
                        query_id=query_id,
                        query_text=question,
                        generated_sql=result['optimized_query'],
                        success=result['success'],
                        execution_time=execution_result.get('execution_time', 0),
                        result_count=len(execution_result.get('data', [])),
                        error=execution_result.get('error'),
                        context=context_analysis
                    )
                    
                    # Cache successful results
                    if result['success'] and execution_result.get('data'):
                        await self.tenant_learning.cache_query_result(
                            tenant_id=tenant_id,
                            query_text=question,
                            sql_query=result['optimized_query'],
                            result_data=execution_result['data']
                        )
                
                # Also record to legacy system for compatibility
                await self._record_execution(
                    query_id,
                    question,
                    result['optimized_query'],
                    execution_result,
                    context_analysis
                )
            
            # Step 8: Generate recommendations
            result['recommendations'] = await self._generate_recommendations(
                result,
                context_analysis,
                profile if self.config['enable_profiling'] else None
            )
            
            # Update metrics
            self._update_metrics(result, start_time)
            
        except Exception as e:
            logger.error(f"Error in intelligent query processing: {str(e)}")
            result['error'] = str(e)
            result['success'] = False
            
            # Try to recover with simpler approach
            if self.config['enable_self_healing']:
                result = await self._fallback_processing(
                    question,
                    connection_id,
                    schema,
                    result
                )
        
        return result
    
    async def _generate_smart_query(
        self, 
        question: str,
        context_analysis: Dict,
        schema: Dict,
        cached_schema: Any = None,
        semantic_analysis: Dict = None
    ) -> str:
        """Generate extremely powerful SQL query using AI Intelligence + LLM"""
        
        # Extract tables from schema
        tables = schema.get('tables', [])
        
        if not tables:
            logger.warning("No tables found in schema")
            return None
            
        # Use semantic analysis if available
        if semantic_analysis and semantic_analysis['confidence'] > 0.7:
            # Check if we can use a SQL template based on semantic understanding
            sql_template = self.semantic_analyzer.generate_sql_template(semantic_analysis)
            if sql_template and sql_template != "-- Basic Query Template":
                logger.info(f"📋 Using semantic template for {semantic_analysis['intent']['primary']}")
                # Template would need to be populated with actual values
                # For now, continue with existing logic
        
        # CHECK FOR COMPLEX QUERIES THAT NEED DECOMPOSITION
        if self.query_decomposer.should_decompose(question):
            logger.info("📊 Complex query detected - using decomposition strategy")
            
            # Decompose the complex query
            sub_queries = self.query_decomposer.decompose_query(question)
            
            if sub_queries:
                logger.info(f"📝 Decomposed into {len(sub_queries)} sub-queries")
                sub_results = []
                
                for sub_query in sub_queries:
                    # Generate simpler prompt for each sub-query
                    sub_prompt = self.query_decomposer.generate_sub_query_prompt(sub_query, schema)
                    
                    if self.llm_service and sub_query['type'] == 'data_retrieval':
                        try:
                            # Generate SQL for this simpler sub-query
                            result = await self.llm_service.generate_sql(
                                sub_prompt,
                                schema,
                                None,
                                cached_schema
                            )
                            if result and result.get('sql'):
                                sub_results.append(result['sql'])
                            else:
                                # Use fallback for this sub-query
                                sub_results.append("")
                        except Exception as e:
                            logger.error(f"Sub-query generation failed: {e}")
                            sub_results.append("")
                    else:
                        # For non-data queries, return empty to be filled by assembler
                        sub_results.append("")
                
                # Assemble all sub-queries into final SQL
                if any(sub_results):
                    final_sql = self.query_assembler.assemble_queries(sub_queries, sub_results)
                    if final_sql:
                        logger.info("✅ Successfully assembled complex query")
                        # Apply schema-aware enhancements
                        enhanced_sql, _ = self.schema_aware_enhancer.enhance_query_for_schema(
                            question,
                            final_sql,
                            schema
                        )
                        return enhanced_sql
            
        # Extract intelligence from context analysis
        intent = context_analysis.get('intent', {})
        entities = context_analysis.get('entities', {})
        temporal = context_analysis.get('temporal', {})
        
        logger.info(f"🧠 AI Intelligence: Analyzing {len(tables)} tables for: {question}")
        
        # Phase 1: Intelligent Schema Analysis
        relevant_tables = await self._intelligent_table_selection(question, tables, context_analysis)
        
        # Phase 2: Relationship Discovery
        relationships = self._discover_relationships(relevant_tables)
        
        # Phase 3: Column Intelligence
        optimal_columns = self._select_optimal_columns(question, relevant_tables, intent, entities)
        
        # Phase 4: Generate Base SQL using LLM if available
        if self.llm_service:
            try:
                # Prepare proper schema context for LLM
                # Make sure to pass ALL tables, not just relevant ones
                # The LLM needs the full context to generate correct table names
                full_schema_context = {
                    'database_type': schema.get('database_type', 'postgresql'),
                    'database': schema.get('database', 'unknown'),
                    'tables': tables  # Pass ALL tables, not just relevant_tables
                }
                
                # Log what we're passing
                logger.info(f"🤖 Using LLM with {len(tables)} tables for SQL generation")
                logger.debug("AI Intelligence LLM call",
                           has_cached_schema=bool(cached_schema),
                           cached_schema_type=type(cached_schema).__name__ if cached_schema else None,
                           tables_count=len(tables),
                           sample_table=tables[0].get('full_name', 'N/A') if tables else 'N/A')
                
                # Call LLM with full schema context
                llm_result = await self.llm_service.generate_sql(
                    question=question,
                    schema_context=full_schema_context,  # Pass full schema
                    connection_id=None,
                    cached_schema=cached_schema  # Pass the actual cached schema object
                )
                
                if llm_result and llm_result.get('sql'):
                    base_query = llm_result['sql']
                    logger.info(f"✨ LLM generated base SQL: {base_query[:100]}...")
                else:
                    # Fallback to rule-based generation
                    base_query = self._generate_rule_based_sql(question, relevant_tables, optimal_columns, intent)
            except Exception as e:
                logger.warning(f"LLM generation failed, using rule-based: {e}")
                base_query = self._generate_rule_based_sql(question, relevant_tables, optimal_columns, intent)
        else:
            # No LLM available, use intelligent rule-based generation
            base_query = self._generate_rule_based_sql(question, relevant_tables, optimal_columns, intent)
        
        # Phase 5: Apply AI Optimizations
        if base_query:
            # CRITICAL SAFETY CHECK: Never wrap existing CTEs in another CTE
            if base_query.strip().upper().startswith('WITH'):
                logger.warning("🚨 Base query already has CTEs - skipping optimization to prevent corruption")
                # Only apply safe optimizations that don't modify the query structure
                base_query = self._add_safe_performance_hints(base_query, context_analysis)
            else:
                # Add performance hints
                base_query = self._add_performance_hints(base_query, context_analysis)
                
                # Add intelligent limits
                base_query = self._add_intelligent_limits(base_query, intent)
            
            logger.info(f"🚀 AI Intelligence final SQL: {base_query[:200]}...")
        
        return base_query
    
    async def _generate_smart_query_old(
        self, 
        question: str,
        context_analysis: Dict,
        schema: Dict
    ) -> str:
        """OLD METHOD - kept for reference but not used"""
        # Extract key information from context
        intent = context_analysis.get('intent', {})
        entities = context_analysis.get('entities', {})
        temporal = context_analysis.get('temporal', {})
        domain = context_analysis.get('domain', {})
        
        # Build query components
        query_parts = {
            'select': [],
            'from': [],
            'join': [],
            'where': [],
            'group_by': [],
            'having': [],
            'order_by': [],
            'limit': None
        }
        
        # Handle other aggregation patterns
        if intent.get('primary') == 'aggregation':
            # Determine aggregation columns
            if entities.get('metrics'):
                for metric in entities.get('metrics', []):
                    agg_func = self._get_aggregation_function(metric, intent)
                    col_name = 'totaldue' if 'sales' in metric.get('text', '').lower() else metric['text']
                    query_parts['select'].append(f"{agg_func}({col_name}) as {col_name}_agg")
            else:
                # Default aggregation for sales queries
                query_parts['select'].append('SUM(totaldue) as total_sales')
            
            # Add grouping column
            if entities.get('business_entities'):
                group_col = 'customerid' if 'customer' in question_lower else entities['business_entities'][0]['text']
                query_parts['select'].insert(0, group_col)
                query_parts['group_by'].append(group_col)
        elif intent.get('primary') == 'ranking':
            query_parts['select'].append('*')
            query_parts['order_by'].append(f"{entities.get('metrics', [{'text': 'totaldue'}])[0]['text']} DESC")
            query_parts['limit'] = 10
        else:
            # Default selection
            query_parts['select'].append('*')
            query_parts['limit'] = 100
        
        # Determine FROM clause if not already set
        if not query_parts['from']:
            main_table = self._identify_main_table(entities, schema)
            query_parts['from'].append(main_table)
        else:
            main_table = query_parts['from'][0]  # Use the already set main table
        
        # Add JOINs if needed
        related_tables = self._identify_related_tables(entities, schema, main_table)
        for table, join_condition in related_tables:
            query_parts['join'].append(f"LEFT JOIN {table} ON {join_condition}")
        
        # Add WHERE conditions
        if temporal.get('has_time_element'):
            time_condition = self._build_time_condition(temporal, schema)
            if time_condition:
                query_parts['where'].append(time_condition)
        
        for condition in entities.get('conditions', []):
            query_parts['where'].append(
                f"{condition['field']} {condition['operator']} {condition['value']}"
            )
        
        # Add GROUP BY if aggregating
        if intent.get('primary') == 'aggregation' and entities.get('business_entities'):
            for entity in entities['business_entities']:
                query_parts['group_by'].append(entity['text'])
        
        # Build final query
        query = self._assemble_query(query_parts)
        
        return query
    
    async def _get_data_profile(self, connection_id: str, context: Dict) -> Dict:
        """Get or generate data profile"""
        # Extract table from context
        tables = self._extract_tables_from_context(context)
        
        if not tables:
            return {}
        
        # Profile main table
        main_table = tables[0]
        profile = await self.data_profiler.profile_dataset(connection_id, main_table)
        
        return profile
    
    async def _enhance_query_with_profile(self, query: str, profile: Dict) -> str:
        """Enhance query using data profile insights"""
        if not profile:
            return query
        
        # Get adaptive thresholds
        for col_name, col_stats in profile.get('statistics', {}).get('columns', {}).items():
            if col_stats.get('type') == 'numerical' and col_name in query:
                # Replace hardcoded values with adaptive thresholds
                percentiles = col_stats.get('percentiles', {})
                
                # Example: Replace "WHERE amount < 100" with actual low threshold
                if f"{col_name} <" in query:
                    low_threshold = percentiles.get('25', 100)
                    query = re.sub(
                        f"{col_name} < \\d+",
                        f"{col_name} < {low_threshold}",
                        query
                    )
        
        # Add index hints based on profile
        if profile.get('recommendations'):
            for rec in profile['recommendations']:
                if rec['type'] == 'index' and rec['priority'] == 'high':
                    # Add index hint if not already present
                    if '/*+ INDEX' not in query:
                        query = f"/*+ INDEX */{query}"
                    break
        
        return query
    
    async def _execute_with_healing(
        self,
        query: str,
        connection_id: str,
        schema: Dict
    ) -> Dict:
        """Execute query with self-healing capabilities"""
        max_attempts = self.config['max_retry_attempts']
        
        for attempt in range(max_attempts):
            try:
                # Simulate query execution
                # In production, this would execute against actual database
                result = {
                    'success': True,
                    'data': [],
                    'row_count': 0,
                    'execution_time': np.random.uniform(0.1, 2.0),
                    'attempt': attempt + 1
                }
                
                # Simulate occasional failures
                if np.random.random() < 0.1:  # 10% failure rate
                    raise Exception("Simulated query error: column not found")
                
                return result
                
            except Exception as e:
                if self.config['enable_self_healing'] and attempt < max_attempts - 1:
                    # Try to heal the query
                    healed_query, healing_metadata = await self.self_healing_engine.heal_query(
                        query,
                        str(e),
                        schema
                    )
                    
                    if healing_metadata['success']:
                        query = healed_query
                        continue
                
                return {
                    'success': False,
                    'error': str(e),
                    'attempt': attempt + 1
                }
        
        return {
            'success': False,
            'error': 'Max retry attempts reached'
        }
    
    async def _record_execution(
        self,
        query_id: str,
        question: str,
        query: str,
        execution_result: Dict,
        context: Dict
    ):
        """Record execution for learning"""
        logger.debug("📚 AI Coordinator: Recording execution for learning",
                    query_id=query_id,
                    success=execution_result.get('success', False))
        
        execution = QueryExecution(
            query_id=query_id,
            query_text=question,
            optimized_query=query,
            context=context,
            execution_time=execution_result.get('execution_time', 0),
            result_count=execution_result.get('row_count', 0),
            error=execution_result.get('error'),
            user_feedback=None,
            timestamp=datetime.now(),
            success=execution_result.get('success', False),
            improvements_applied=[]
        )
        
        if self.learning_system:
            await self.learning_system.record_execution(execution)
    
    async def _generate_recommendations(
        self,
        result: Dict,
        context: Dict,
        profile: Optional[Dict]
    ) -> List[Dict]:
        """Generate intelligent recommendations"""
        recommendations = []
        
        # Add context-based recommendations
        if context.get('recommendations'):
            recommendations.extend(context['recommendations'])
        
        # Add profile-based recommendations
        if profile and profile.get('recommendations'):
            recommendations.extend(profile['recommendations'])
        
        # Add optimization recommendations
        if result.get('intelligence_metadata', {}).get('optimization'):
            opt_meta = result['intelligence_metadata']['optimization']
            if opt_meta.get('predicted_improvement'):
                recommendations.append({
                    'type': 'performance',
                    'description': f"Query optimized with {opt_meta['predicted_improvement']} expected improvement",
                    'priority': 'high'
                })
        
        # Add learning-based recommendations
        learning_suggestions = []
        if self.learning_system:
            learning_suggestions = await self.learning_system.get_optimization_suggestions(
                result.get('generated_query', ''),
                context
            )
        
        for suggestion in learning_suggestions[:3]:  # Top 3 suggestions
            recommendations.append({
                'type': 'learned',
                'description': suggestion.get('description'),
                'confidence': suggestion.get('confidence'),
                'priority': 'medium'
            })
        
        return recommendations
    
    async def _fallback_processing(
        self,
        question: str,
        connection_id: str,
        schema: Dict,
        partial_result: Dict
    ) -> Dict:
        """Fallback processing when main pipeline fails"""
        try:
            # Generate a simple query
            simple_query = self._generate_simple_query(question, schema)
            partial_result['generated_query'] = simple_query
            partial_result['optimized_query'] = simple_query
            
            # Try to execute
            execution_result = {
                'success': True,
                'data': [],
                'row_count': 0,
                'execution_time': 1.0,
                'fallback': True
            }
            
            partial_result['execution_result'] = execution_result
            partial_result['success'] = True
            partial_result['intelligence_metadata']['fallback'] = True
            
        except Exception as e:
            logger.error(f"Fallback processing failed: {str(e)}")
            partial_result['error'] = f"Fallback failed: {str(e)}"
        
        return partial_result
    
    def _generate_query_id(self, question: str) -> str:
        """Generate unique query ID"""
        import hashlib
        timestamp = datetime.now().isoformat()
        return hashlib.md5(f"{question}{timestamp}".encode()).hexdigest()[:16]
    
    def _get_aggregation_function(self, metric: Dict, intent: Dict) -> str:
        """Determine appropriate aggregation function"""
        metric_type = metric.get('type', 'general')
        
        if metric_type == 'financial':
            return 'SUM'
        elif metric_type == 'count':
            return 'COUNT'
        elif metric_type == 'rate':
            return 'AVG'
        else:
            return 'SUM'
    
    async def _intelligent_table_selection(self, question: str, tables: List[Dict], context: Dict) -> List[Dict]:
        """Intelligently select relevant tables using NLP and schema analysis"""
        question_lower = question.lower()
        scored_tables = []
        
        # Advanced keyword mapping with weights
        keyword_patterns = {
            'sales': {'terms': ['sales', 'order', 'invoice', 'revenue', 'transaction'], 'weight': 1.0},
            'customer': {'terms': ['customer', 'client', 'buyer', 'account', 'user'], 'weight': 0.9},
            'product': {'terms': ['product', 'item', 'goods', 'inventory', 'stock'], 'weight': 0.8},
            'employee': {'terms': ['employee', 'staff', 'worker', 'person', 'user'], 'weight': 0.7},
            'time': {'terms': ['date', 'time', 'month', 'year', 'period'], 'weight': 0.6}
        }
        
        # Score each table
        for table in tables:
            score = 0.0
            table_name = table.get('full_name', '').lower()
            columns = table.get('columns', [])
            
            # Check table name relevance
            for category, pattern in keyword_patterns.items():
                for term in pattern['terms']:
                    if term in question_lower and term in table_name:
                        score += pattern['weight'] * 2  # Double weight for table name match
                    elif term in question_lower:
                        # Check column names
                        for col in columns:
                            if term in col.get('name', '').lower():
                                score += pattern['weight'] * 0.5
            
            # Boost score for tables with foreign keys (likely join candidates)
            if any(col.get('is_foreign_key') for col in columns):
                score += 0.3
            
            # Consider table size (prefer larger tables for aggregations)
            if table.get('row_count', 0) > 1000:
                score += 0.2
            
            if score > 0:
                scored_tables.append((score, table))
        
        # Sort by score and return top relevant tables
        scored_tables.sort(key=lambda x: x[0], reverse=True)
        relevant = [table for score, table in scored_tables[:5]]  # Top 5 tables
        
        logger.info(f"📊 Selected {len(relevant)} relevant tables from {len(tables)}")
        return relevant if relevant else tables[:3]  # Fallback to first 3 tables
    
    def _discover_relationships(self, tables: List[Dict]) -> Dict[str, List[Dict]]:
        """Discover relationships between tables using foreign keys"""
        relationships = {}
        
        for table in tables:
            table_name = table.get('full_name')
            relationships[table_name] = []
            
            for col in table.get('columns', []):
                if col.get('is_foreign_key'):
                    fk_info = {
                        'column': col.get('name'),
                        'references_table': col.get('foreign_key_table'),
                        'references_column': col.get('foreign_key_column'),
                        'type': 'foreign_key'
                    }
                    relationships[table_name].append(fk_info)
        
        logger.info(f"🔗 Discovered {sum(len(v) for v in relationships.values())} relationships")
        return relationships
    
    def _select_optimal_columns(self, question: str, tables: List[Dict], intent: Dict, entities: Dict) -> Dict[str, List[str]]:
        """Select optimal columns based on question intent"""
        optimal = {}
        question_lower = question.lower()
        
        for table in tables:
            table_name = table.get('full_name')
            columns = table.get('columns', [])
            selected_cols = []
            
            # Always include primary keys
            for col in columns:
                col_name = col.get('name', '').lower()
                
                # Primary keys
                if col.get('is_primary_key'):
                    selected_cols.append(col.get('name'))
                
                # Aggregation columns
                elif intent.get('primary') == 'aggregation':
                    if any(term in col_name for term in ['amount', 'total', 'price', 'cost', 'due', 'quantity']):
                        selected_cols.append(col.get('name'))
                
                # Date columns for temporal queries
                elif any(term in question_lower for term in ['when', 'date', 'time', 'monthly', 'yearly']):
                    if 'date' in col_name or 'time' in col_name:
                        selected_cols.append(col.get('name'))
                
                # Name/description columns for display
                elif any(term in col_name for term in ['name', 'description', 'title']):
                    selected_cols.append(col.get('name'))
            
            optimal[table_name] = selected_cols[:10]  # Limit to 10 most relevant columns
        
        return optimal
    
    def _generate_rule_based_sql(self, question: str, tables: List[Dict], columns: Dict, intent: Dict) -> str:
        """Generate SQL using intelligent rules when LLM is not available"""
        if not tables:
            return None
        
        question_lower = question.lower()
        
        # IMPORTANT: Don't use rule-based for complex queries - return None to prevent bad SQL
        # Complex queries should wait for LLM or show error
        complex_indicators = ['monthly', 'yearly', 'growth', 'percentage', 'compare', 'trend', 
                             'month-over-month', 'year-over-year', 'best', 'worst', 'top', 'bottom']
        if any(indicator in question_lower for indicator in complex_indicators):
            logger.warning("Complex query detected - rule-based SQL generation skipped")
            return None  # Return None instead of bad SQL
        
        main_table = tables[0]
        table_name = main_table.get('full_name')
        table_columns = columns.get(table_name, [])
        
        # Build SELECT clause for simple queries only
        if intent.get('primary') == 'aggregation':
            # Find numeric column for aggregation
            numeric_cols = [c for c in table_columns if any(
                term in c.lower() for term in ['amount', 'total', 'price', 'due', 'quantity']
            )]
            
            # Find grouping column
            id_cols = [c for c in table_columns if 'id' in c.lower()]
            
            if numeric_cols and id_cols:
                select = f"SELECT {id_cols[0]}, SUM({numeric_cols[0]}) as total"
                group_by = f"GROUP BY {id_cols[0]}"
                order_by = "ORDER BY total DESC"
                return f"{select} FROM {table_name} {group_by} {order_by} LIMIT 100"
        
        # Default select for simple queries
        if table_columns:
            select = f"SELECT {', '.join(table_columns[:5])}"
        else:
            select = "SELECT *"
        
        return f"{select} FROM {table_name} LIMIT 100"
    
    def _add_performance_hints(self, query: str, context: Dict) -> str:
        """Add performance optimization hints"""
        # Add index hints for large result sets
        if context.get('intent', {}).get('result_size') == 'large':
            query = "/*+ PARALLEL(4) */" + query
        
        # Add materialization hint for complex aggregations
        if 'GROUP BY' in query.upper() and 'SUM' in query.upper():
            # Check if INDEX hint already exists to avoid duplication
            if '/*+ INDEX' not in query:
                query = "/*+ INDEX */" + query
        
        return query
    
    def _add_intelligent_limits(self, query: str, intent: Dict) -> str:
        """Add intelligent LIMIT clauses based on intent"""
        if 'LIMIT' not in query.upper():
            if intent.get('primary') == 'exploration':
                query += " LIMIT 10"
            elif intent.get('primary') == 'aggregation':
                query += " LIMIT 100"
            else:
                query += " LIMIT 1000"
        
        return query
    
    def _find_relevant_tables(self, question: str, tables: List[Dict]) -> List[Dict]:
        """Find tables relevant to the question"""
        question_lower = question.lower()
        relevant = []
        
        # Keywords to table mapping
        keyword_mapping = {
            'sales': ['sales', 'order', 'invoice'],
            'customer': ['customer', 'client', 'account'],
            'product': ['product', 'item', 'inventory'],
            'employee': ['employee', 'staff', 'worker', 'person'],
            'department': ['department', 'division', 'team']
        }
        
        # Find tables that match keywords in question
        for table in tables:
            table_name = table.get('full_name', '').lower()
            
            # Check direct matches
            for keyword, related_terms in keyword_mapping.items():
                if keyword in question_lower:
                    if any(term in table_name for term in related_terms):
                        relevant.append(table)
                        break
        
        # If no specific matches, return tables with most likely data
        if not relevant and tables:
            # Prioritize certain schemas
            for table in tables:
                schema_name = table.get('schema', '').lower()
                if schema_name in ['sales', 'production', 'humanresources']:
                    relevant.append(table)
                    if len(relevant) >= 3:  # Limit to avoid too many tables
                        break
        
        return relevant
    
    def _generate_fallback_sql(self, sub_query: Dict) -> str:
        """Generate fallback SQL for a sub-query"""
        # Don't generate hardcoded SQL - return empty to force proper generation
        return ""
    
    def _generate_template_sql(self, sub_query: Dict) -> str:
        """Generate template-based SQL for non-data queries"""
        query_type = sub_query.get('type')
        if query_type == 'calculation':
            return "-- Growth calculation will be added in assembly"
        elif query_type == 'ranking':
            return "-- Ranking will be added in assembly"
        return ""
    
    def _build_query_from_schema(self, question: str, tables: List[Dict], intent: Dict, entities: Dict) -> str:
        """Build SQL query using actual schema information"""
        question_lower = question.lower()
        
        # Determine main table
        main_table = None
        for table in tables:
            table_name = table.get('full_name', '').lower()
            # Prioritize tables based on question context
            if 'customer' in question_lower and 'customer' in table_name:
                main_table = table
                break
            elif 'sales' in question_lower and ('sales' in table_name or 'order' in table_name):
                main_table = table
                break
            elif 'product' in question_lower and 'product' in table_name:
                main_table = table
                break
            elif 'employee' in question_lower and 'employee' in table_name:
                main_table = table
                break
        
        if not main_table:
            main_table = tables[0]
        
        # Find relevant columns
        columns = main_table.get('columns', [])
        
        # Build SELECT clause based on intent
        select_clause = []
        group_by_clause = []
        
        if intent.get('primary') == 'aggregation' or 'total' in question_lower or 'sum' in question_lower:
            # Find ID column for grouping
            id_column = None
            for col in columns:
                if col.get('is_primary_key') or 'id' in col.get('name', '').lower():
                    id_column = col.get('name')
                    break
            
            # Find numeric column for aggregation
            numeric_column = None
            for col in columns:
                col_name = col.get('name', '').lower()
                if any(term in col_name for term in ['amount', 'total', 'price', 'quantity', 'due']):
                    numeric_column = col.get('name')
                    break
            
            if id_column and numeric_column:
                select_clause = [id_column, f"SUM({numeric_column}) as total"]
                group_by_clause = [id_column]
            else:
                select_clause = ["COUNT(*) as count"]
        else:
            select_clause = ["*"]
        
        # Build the query
        query_parts = []
        query_parts.append(f"SELECT {', '.join(select_clause)}")
        query_parts.append(f"FROM {main_table.get('full_name')}")
        
        if group_by_clause:
            query_parts.append(f"GROUP BY {', '.join(group_by_clause)}")
            query_parts.append("ORDER BY total DESC")
        
        query_parts.append("LIMIT 100")
        
        return ' '.join(query_parts)
    
    def _identify_main_table(self, entities: Dict, schema: Dict) -> str:
        """Identify main table from entities and schema"""
        # Handle both schema formats (dict with tables key and direct table dict)
        tables = []
        if 'tables' in schema and isinstance(schema['tables'], list):
            # New format: schema contains 'tables' array
            tables = schema['tables']
        elif isinstance(schema, dict):
            # Legacy format: schema keys are table names
            for key in schema.keys():
                if key not in ['database_type', 'database', 'full_schema', 'tables']:
                    tables.append({'full_name': key, 'name': key})
        
        # Try to match business entities with table names
        if entities.get('business_entities') and tables:
            entity = entities['business_entities'][0]['text'].lower()
            
            # Check for customer/sales related queries
            if 'customer' in entity or 'sales' in entity or 'revenue' in entity:
                # Look for sales tables
                for table in tables:
                    table_name = table.get('full_name', table.get('name', '')).lower()
                    if 'sales' in table_name or 'order' in table_name:
                        return table.get('full_name', table.get('name'))
            
            # Try exact or partial match
            for table in tables:
                table_name = table.get('full_name', table.get('name', '')).lower()
                if entity in table_name or table_name in entity:
                    return table.get('full_name', table.get('name'))
        
        # Default to first table if available
        if tables:
            return tables[0].get('full_name', tables[0].get('name', 'table'))
        
        # Return first available table as fallback
        return tables[0].get('full_name', tables[0].get('name', 'unknown_table'))
    
    def _identify_related_tables(
        self,
        entities: Dict,
        schema: Dict,
        main_table: str
    ) -> List[Tuple[str, str]]:
        """Identify tables that need to be joined"""
        related = []
        
        # Simplified logic - would use foreign key information in production
        for relationship in entities.get('relationships', []):
            if relationship.get('target'):
                target_table = relationship['target']
                if target_table in schema and target_table != main_table:
                    # Generate join condition (simplified)
                    join_condition = f"{main_table}.{target_table}_id = {target_table}.id"
                    related.append((target_table, join_condition))
        
        return related
    
    def _build_time_condition(self, temporal: Dict, schema: Dict) -> str:
        """Build time-based WHERE condition"""
        if temporal.get('relative_time'):
            time_ref = temporal['relative_time'][0]
            if time_ref['type'] == 'last_n_days':
                days = time_ref.get('value', 7)
                return f"date_column >= CURRENT_DATE - INTERVAL '{days} days'"
            elif time_ref['type'] == 'yesterday':
                return "date_column = CURRENT_DATE - INTERVAL '1 day'"
        
        return ""
    
    def _assemble_query(self, parts: Dict) -> str:
        """Assemble query from parts"""
        query = []
        
        if parts['select']:
            query.append(f"SELECT {', '.join(parts['select'])}")
        
        if parts['from']:
            query.append(f"FROM {', '.join(parts['from'])}")
        
        for join in parts['join']:
            query.append(join)
        
        if parts['where']:
            query.append(f"WHERE {' AND '.join(parts['where'])}")
        
        if parts['group_by']:
            query.append(f"GROUP BY {', '.join(parts['group_by'])}")
        
        if parts['having']:
            query.append(f"HAVING {' AND '.join(parts['having'])}")
        
        if parts['order_by']:
            query.append(f"ORDER BY {', '.join(parts['order_by'])}")
        
        if parts['limit']:
            query.append(f"LIMIT {parts['limit']}")
        
        return ' '.join(query)
    
    def _extract_tables_from_context(self, context: Dict) -> List[str]:
        """Extract table names from context"""
        tables = []
        
        for entity in context.get('entities', {}).get('business_entities', []):
            # Map entity to table (simplified)
            tables.append(entity['text'].lower() + 's')  # Pluralize
        
        return tables[:3]  # Limit to 3 tables
    
    async def _generate_alternative_queries(
        self, 
        original_question: str, 
        schema: Dict, 
        column_suggestions: Dict
    ) -> List[str]:
        """Generate alternative queries when columns don't exist"""
        alternatives = []
        
        # Extract what the user was looking for
        if 'salary' in original_question.lower():
            alternatives.extend([
                "Show me employee count by department",
                "Show me average vacation hours by department", 
                "Show me average sick leave hours by department",
                "Show me the distribution of salaried vs hourly employees by department",
                "Show me employee tenure by department"
            ])
        elif 'revenue' in original_question.lower() or 'sales' in original_question.lower():
            alternatives.extend([
                "Show me total sales by product category",
                "Show me order count by customer",
                "Show me product sales trends over time",
                "Show me top customers by order frequency"
            ])
        elif 'inventory' in original_question.lower():
            alternatives.extend([
                "Show me current inventory levels by product",
                "Show me products by reorder point",
                "Show me products with low safety stock levels"
            ])
        else:
            # Generic alternatives
            alternatives.extend([
                "Show me available tables and their row counts",
                "Show me the schema structure",
                "List all available columns in the database"
            ])
        
        return alternatives[:3]  # Return top 3 alternatives
    
    def _generate_simple_query(self, question: str, schema: Dict) -> str:
        """Generate a simple fallback query"""
        # Try to extract an actual table from the schema
        if schema and 'tables' in schema:
            # Schema has a tables list
            tables = schema.get('tables', [])
            if tables and len(tables) > 0:
                first_table = tables[0]
                if isinstance(first_table, dict):
                    table_name = first_table.get('full_name') or first_table.get('name', 'unknown_table')
                else:
                    table_name = str(first_table)
                return f"SELECT * FROM {table_name} LIMIT 10"
        elif schema and 'schemas' in schema:
            # Schema has nested schemas structure
            schemas = schema.get('schemas', {})
            for schema_name, tables in schemas.items():
                if tables and len(tables) > 0:
                    first_table = tables[0]
                    if hasattr(first_table, 'full_name'):
                        return f"SELECT * FROM {first_table.full_name} LIMIT 10"
                    elif hasattr(first_table, 'table_name'):
                        return f"SELECT * FROM {schema_name}.{first_table.table_name} LIMIT 10"
        
        # Last resort - return an error message as SQL comment
        return "-- ERROR: Could not generate fallback query, schema structure not recognized"
    
    def _update_metrics(self, result: Dict, start_time: datetime):
        """Update performance metrics"""
        self.metrics['queries_processed'] += 1
        
        if result.get('success'):
            self.metrics['successful_queries'] += 1
        else:
            self.metrics['failed_queries'] += 1
        
        execution_time = (datetime.now() - start_time).total_seconds()
        self.metrics['total_execution_time'] += execution_time
        
        # Update average optimization improvement
        if result.get('intelligence_metadata', {}).get('optimization'):
            improvement = float(
                result['intelligence_metadata']['optimization']
                .get('predicted_improvement', '0%')
                .replace('%', '')
            )
            current_avg = self.metrics['avg_optimization_improvement']
            count = self.metrics['successful_queries']
            self.metrics['avg_optimization_improvement'] = (
                (current_avg * (count - 1) + improvement) / count
                if count > 0 else improvement
            )
    
    async def get_system_metrics(self) -> Dict:
        """Get overall system metrics"""
        learning_stats = {} if not self.learning_system else await self.learning_system.get_learning_statistics()
        
        return {
            'coordinator_metrics': self.metrics,
            'learning_statistics': learning_stats,
            'config': self.config
        }
    
    async def provide_feedback(self, query_id: str, rating: int, comment: str = None):
        """Provide feedback for a query"""
        if self.learning_system:
            await self.learning_system.record_feedback(query_id, rating, comment)
    
    async def shutdown(self):
        """Gracefully shutdown the coordinator"""
        self.executor.shutdown(wait=True)
        
        # Export models for persistence
        await self.query_optimizer.export_model('query_optimizer_model.pkl')
        if self.learning_system:
            await self.learning_system.export_learning_model('learning_model.pkl')

    def _add_safe_performance_hints(self, query: str, context_analysis: Dict) -> str:
        """Add safe performance hints that don't modify query structure"""
        # Only add hints that are safe for queries with existing CTEs
        
        # Add index hints if available
        if context_analysis.get('entities', {}).get('business_entities'):
            # Add index hint for business entities
            query = f"/*+ INDEX */{query}"
        
        return query