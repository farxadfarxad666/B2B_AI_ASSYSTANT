"""
Enhanced Smart Query Service with AI Intelligence Integration
This service coordinates between MCP, LLM, and the new AI Intelligence system
for truly intelligent query generation and optimization.
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from services.ai_intelligence.ai_coordinator import AIIntelligenceCoordinator

logger = logging.getLogger(__name__)

class EnhancedSmartQueryService:
    """
    Enhanced service that integrates AI Intelligence with existing MCP and LLM services.
    Provides intelligent query generation, optimization, self-healing, and learning.
    """
    
    def __init__(self, mcp_service=None, llm_service=None):
        self.mcp_service = mcp_service
        self.llm_service = llm_service
        self.ai_coordinator = AIIntelligenceCoordinator()
        
        # Configuration
        self.config = {
            'use_ai_intelligence': True,
            'fallback_to_llm': True,
            'enable_caching': True,
            'cache_ttl': 3600,
            'min_confidence_threshold': 0.7
        }
        
        # Cache for query results
        self.query_cache = {}
        
        # Metrics
        self.metrics = {
            'total_queries': 0,
            'ai_processed': 0,
            'llm_fallback': 0,
            'cache_hits': 0,
            'average_response_time': 0
        }
    
    async def process_query(
        self,
        question: str,
        connection_id: str,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Process a natural language query with full AI intelligence.
        """
        start_time = datetime.now()
        self.metrics['total_queries'] += 1
        
        # Check cache first
        cache_key = self._get_cache_key(question, connection_id)
        if self.config['enable_caching'] and cache_key in self.query_cache:
            cached_result = self.query_cache[cache_key]
            if self._is_cache_valid(cached_result):
                self.metrics['cache_hits'] += 1
                return cached_result['data']
        
        try:
            # Get schema information from MCP
            schema = await self._get_schema(connection_id)
            
            if self.config['use_ai_intelligence']:
                # Process with AI Intelligence
                result = await self._process_with_ai_intelligence(
                    question,
                    connection_id,
                    schema,
                    context
                )
                self.metrics['ai_processed'] += 1
            else:
                # Fallback to traditional processing
                result = await self._process_with_llm(
                    question,
                    connection_id,
                    schema,
                    context
                )
                self.metrics['llm_fallback'] += 1
            
            # Cache successful results
            if result.get('success') and self.config['enable_caching']:
                self.query_cache[cache_key] = {
                    'data': result,
                    'timestamp': datetime.now(),
                    'ttl': self.config['cache_ttl']
                }
            
            # Update metrics
            response_time = (datetime.now() - start_time).total_seconds()
            self._update_average_response_time(response_time)
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'fallback_available': self.config['fallback_to_llm']
            }
    
    async def _process_with_ai_intelligence(
        self,
        question: str,
        connection_id: str,
        schema: Dict,
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Process query using the AI Intelligence system.
        """
        # Use AI Coordinator for intelligent processing
        ai_result = await self.ai_coordinator.process_intelligent_query(
            question=question,
            connection_id=connection_id,
            schema=schema,
            context=context or {}
        )
        
        # Check if we need to fallback to LLM
        if not ai_result['success'] and self.config['fallback_to_llm']:
            logger.info("AI Intelligence failed, falling back to LLM")
            return await self._process_with_llm(question, connection_id, schema, context)
        
        # Execute the optimized query
        if ai_result.get('optimized_query'):
            execution_result = await self._execute_query(
                ai_result['optimized_query'],
                connection_id
            )
            
            # Combine AI intelligence with execution results
            return {
                'success': execution_result.get('success', False),
                'query': ai_result['optimized_query'],
                'results': execution_result.get('data', []),
                'row_count': execution_result.get('row_count', 0),
                'intelligence': {
                    'query_id': ai_result['query_id'],
                    'original_query': ai_result['generated_query'],
                    'optimizations_applied': ai_result.get('intelligence_metadata', {}).get('optimization'),
                    'context_analysis': ai_result.get('intelligence_metadata', {}).get('context'),
                    'recommendations': ai_result.get('recommendations', []),
                    'confidence': ai_result.get('intelligence_metadata', {}).get('context', {}).get('confidence', 0)
                },
                'execution_time': execution_result.get('execution_time', 0)
            }
        
        return ai_result
    
    async def _process_with_llm(
        self,
        question: str,
        connection_id: str,
        schema: Dict,
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Fallback processing using traditional LLM approach.
        """
        if not self.llm_service:
            return {
                'success': False,
                'error': 'LLM service not available'
            }
        
        try:
            # Generate query using LLM
            llm_prompt = self._build_llm_prompt(question, schema, context)
            llm_response = await self.llm_service.generate_query(llm_prompt)
            
            # Parse SQL from LLM response
            sql_query = self._extract_sql_from_llm(llm_response)
            
            # Execute query
            execution_result = await self._execute_query(sql_query, connection_id)
            
            return {
                'success': execution_result.get('success', False),
                'query': sql_query,
                'results': execution_result.get('data', []),
                'row_count': execution_result.get('row_count', 0),
                'source': 'llm',
                'execution_time': execution_result.get('execution_time', 0)
            }
            
        except Exception as e:
            logger.error(f"LLM processing failed: {str(e)}")
            return {
                'success': False,
                'error': f'LLM processing failed: {str(e)}'
            }
    
    async def _get_schema(self, connection_id: str) -> Dict:
        """
        Get schema information from MCP service.
        """
        if not self.mcp_service:
            return {}
        
        try:
            schema_response = await self.mcp_service.get_schema(connection_id)
            return schema_response.get('schema', {})
        except Exception as e:
            logger.error(f"Failed to get schema: {str(e)}")
            return {}
    
    async def _execute_query(self, query: str, connection_id: str) -> Dict:
        """
        Execute query using MCP service.
        """
        if not self.mcp_service:
            # Simulate execution for testing
            return {
                'success': True,
                'data': [],
                'row_count': 0,
                'execution_time': 0.5
            }
        
        try:
            result = await self.mcp_service.execute_query(connection_id, query)
            return {
                'success': True,
                'data': result.get('rows', []),
                'row_count': len(result.get('rows', [])),
                'execution_time': result.get('execution_time', 0)
            }
        except Exception as e:
            logger.error(f"Query execution failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'data': [],
                'row_count': 0
            }
    
    def _build_llm_prompt(self, question: str, schema: Dict, context: Optional[Dict]) -> str:
        """
        Build prompt for LLM query generation.
        """
        prompt = f"""
        Generate a SQL query for the following question:
        Question: {question}
        
        Available tables and columns:
        {json.dumps(schema, indent=2)}
        
        Context: {json.dumps(context or {}, indent=2)}
        
        Return only the SQL query without explanation.
        """
        return prompt
    
    def _extract_sql_from_llm(self, llm_response: str) -> str:
        """
        Extract SQL query from LLM response.
        """
        # Simple extraction - look for SQL patterns
        import re
        
        # Try to find SQL between code blocks
        sql_pattern = r'```sql\n(.*?)\n```'
        match = re.search(sql_pattern, llm_response, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        # Try to find SELECT statement
        select_pattern = r'(SELECT.*?;)'
        match = re.search(select_pattern, llm_response, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        # Return the whole response as last resort
        return llm_response.strip()
    
    def _get_cache_key(self, question: str, connection_id: str) -> str:
        """
        Generate cache key for query.
        """
        import hashlib
        key = f"{connection_id}:{question}"
        return hashlib.md5(key.encode()).hexdigest()
    
    def _is_cache_valid(self, cached_item: Dict) -> bool:
        """
        Check if cached item is still valid.
        """
        if not cached_item:
            return False
        
        timestamp = cached_item.get('timestamp')
        ttl = cached_item.get('ttl', self.config['cache_ttl'])
        
        if not timestamp:
            return False
        
        age = (datetime.now() - timestamp).total_seconds()
        return age < ttl
    
    def _update_average_response_time(self, response_time: float):
        """
        Update average response time metric.
        """
        current_avg = self.metrics['average_response_time']
        total_queries = self.metrics['total_queries']
        
        if total_queries == 1:
            self.metrics['average_response_time'] = response_time
        else:
            self.metrics['average_response_time'] = (
                (current_avg * (total_queries - 1) + response_time) / total_queries
            )
    
    async def provide_feedback(self, query_id: str, rating: int, comment: Optional[str] = None):
        """
        Provide feedback for a query to improve future performance.
        """
        await self.ai_coordinator.provide_feedback(query_id, rating, comment)
    
    async def get_metrics(self) -> Dict:
        """
        Get service metrics including AI intelligence metrics.
        """
        ai_metrics = await self.ai_coordinator.get_system_metrics()
        
        return {
            'service_metrics': self.metrics,
            'ai_intelligence_metrics': ai_metrics,
            'cache_size': len(self.query_cache),
            'config': self.config
        }
    
    async def get_query_suggestions(self, partial_query: str, connection_id: str) -> List[str]:
        """
        Get intelligent query suggestions based on context and history.
        """
        # Get schema for context
        schema = await self._get_schema(connection_id)
        
        # Get suggestions from AI system
        context_analyzer = self.ai_coordinator.context_analyzer
        suggestions = await context_analyzer.get_context_suggestions(partial_query)
        
        # Get suggestions from learning system
        learning_suggestions = await self.ai_coordinator.learning_system.get_query_history(
            similar_to=partial_query,
            limit=5
        )
        
        # Combine and deduplicate suggestions
        all_suggestions = list(set(
            suggestions + 
            [s['query_text'] for s in learning_suggestions]
        ))
        
        return all_suggestions[:10]  # Return top 10 suggestions
    
    async def analyze_query_performance(self, query_id: str) -> Dict:
        """
        Analyze the performance of a specific query.
        """
        # Get query history
        history = await self.ai_coordinator.learning_system.get_query_history(limit=1000)
        
        # Find the specific query
        query_data = None
        for h in history:
            if h['query_id'] == query_id:
                query_data = h
                break
        
        if not query_data:
            return {'error': 'Query not found'}
        
        # Analyze performance
        analysis = {
            'query_id': query_id,
            'execution_time': query_data['execution_time'],
            'result_count': query_data['result_count'],
            'success': query_data['success'],
            'optimizations_applied': query_data.get('improvements', []),
            'performance_percentile': self._calculate_performance_percentile(
                query_data['execution_time'],
                [h['execution_time'] for h in history]
            )
        }
        
        return analysis
    
    def _calculate_performance_percentile(self, value: float, all_values: List[float]) -> float:
        """
        Calculate performance percentile.
        """
        if not all_values:
            return 50.0
        
        sorted_values = sorted(all_values)
        position = sorted_values.index(value) if value in sorted_values else len(sorted_values) // 2
        percentile = (position / len(sorted_values)) * 100
        
        return round(percentile, 2)
    
    async def shutdown(self):
        """
        Gracefully shutdown the service.
        """
        await self.ai_coordinator.shutdown()
        logger.info("Enhanced Smart Query Service shutdown complete")