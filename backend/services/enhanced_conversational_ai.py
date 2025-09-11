"""
Enhanced Conversational AI Service with LLM-based Intent Classification
No hardcoded patterns - pure AI understanding
"""

from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime
import structlog
from services.ai_intelligence.llm_intent_classifier import LLMIntentClassifier, QueryIntent

logger = structlog.get_logger()


class EnhancedConversationalAI:
    """
    Enhanced conversational AI that uses LLM for intent classification
    instead of hardcoded patterns
    """
    
    def __init__(self, llm_service=None):
        self.llm_service = llm_service
        self.llm_classifier = LLMIntentClassifier(llm_service) if llm_service else None
        
        # Cache for recent classifications (for performance)
        self.classification_cache = {}
        self.cache_ttl_seconds = 300  # 5 minutes
        
        # Session context
        self.session_context = {}
        
    async def determine_intent(
        self, 
        query: str,
        connection_id: Optional[str] = None,
        schema: Optional[Dict] = None
    ) -> Tuple[QueryIntent, float]:
        """
        Determine query intent using AI
        Returns (intent, confidence)
        """
        
        # Check cache first
        cache_key = f"{query[:100]}_{connection_id}"
        if cache_key in self.classification_cache:
            cached = self.classification_cache[cache_key]
            if (datetime.now() - cached['timestamp']).seconds < self.cache_ttl_seconds:
                logger.info("Using cached intent classification")
                return cached['intent'], cached['confidence']
                
        # Use LLM classifier if available
        if self.llm_classifier:
            try:
                # Build context
                context = {
                    'database_connected': connection_id is not None,
                    'has_schema': schema is not None,
                }
                
                # Get schema info if available
                if schema:
                    context['tables_available'] = list(schema.keys()) if isinstance(schema, dict) else []
                    
                # Add session context
                if connection_id in self.session_context:
                    session = self.session_context[connection_id]
                    context['previous_queries'] = session.get('recent_queries', [])[-5:]
                    
                # Classify with LLM
                intent, confidence, metadata = await self.llm_classifier.classify_intent(
                    query, context
                )
                
                # Cache the result
                self.classification_cache[cache_key] = {
                    'intent': intent,
                    'confidence': confidence,
                    'metadata': metadata,
                    'timestamp': datetime.now()
                }
                
                # Update session context
                if connection_id:
                    if connection_id not in self.session_context:
                        self.session_context[connection_id] = {
                            'recent_queries': [],
                            'recent_intents': []
                        }
                    self.session_context[connection_id]['recent_queries'].append(query)
                    self.session_context[connection_id]['recent_intents'].append(intent.value)
                    
                    # Keep only last 10 queries
                    self.session_context[connection_id]['recent_queries'] = \
                        self.session_context[connection_id]['recent_queries'][-10:]
                    self.session_context[connection_id]['recent_intents'] = \
                        self.session_context[connection_id]['recent_intents'][-10:]
                
                return intent, confidence
                
            except Exception as e:
                logger.error(f"LLM intent classification failed: {e}")
                # Fall back to simple heuristics
                return self._simple_intent_detection(query)
        else:
            # No LLM available, use simple detection
            return self._simple_intent_detection(query)
            
    def _simple_intent_detection(self, query: str) -> Tuple[QueryIntent, float]:
        """
        Simple fallback intent detection when LLM is not available
        """
        query_lower = query.lower().strip()
        
        # Very basic checks - minimal hardcoding
        if len(query_lower) < 10 and any(g in query_lower for g in ['hi', 'hello', 'hey']):
            return QueryIntent.GREETING, 0.7
        elif len(query_lower) < 15 and any(f in query_lower for f in ['bye', 'goodbye', 'thanks']):
            return QueryIntent.FAREWELL, 0.7
        elif '?' in query and 'help' in query_lower:
            return QueryIntent.HELP_REQUEST, 0.6
        else:
            # Assume it's likely a data query if it contains common data words
            data_words = ['show', 'get', 'find', 'data', 'report', 'chart']
            if any(word in query_lower for word in data_words):
                return QueryIntent.DATA_QUERY, 0.5
            else:
                return QueryIntent.GENERAL_QUESTION, 0.4
                
    async def generate_conversational_response(
        self,
        query: str,
        intent: QueryIntent,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate appropriate response based on intent
        Uses LLM for natural responses when possible
        """
        
        # For non-data queries, generate appropriate response
        if intent == QueryIntent.GREETING:
            return await self._handle_greeting(query, context)
        elif intent == QueryIntent.FAREWELL:
            return await self._handle_farewell(query, context)
        elif intent == QueryIntent.HELP_REQUEST:
            return await self._handle_help_request(query, context)
        elif intent == QueryIntent.CLARIFICATION:
            return await self._handle_clarification(query, context)
        elif intent == QueryIntent.GENERAL_QUESTION:
            return await self._handle_general_question(query, context)
        else:
            # DATA_QUERY - should be handled by query processing
            return {
                'response': "I'll help you get that data. Processing your query...",
                'requires_sql': True,
                'intent': intent.value
            }
            
    async def _handle_greeting(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Generate greeting response"""
        
        if self.llm_service:
            # Use LLM for natural greeting
            prompt = f"""Generate a friendly, professional greeting response to: "{query}"
            
Keep it brief (1-2 sentences). Mention you're an AI data analyst assistant.
Context: {context.get('user_name', 'User') if context else 'User'}"""
            
            try:
                response = await self.llm_service.generate(
                    system_prompt="You are a friendly AI data analyst assistant.",
                    user_prompt=prompt
                )
                
                return {
                    'response': response.get('response', response) if isinstance(response, dict) else str(response),
                    'suggestions': [
                        "Show me my data",
                        "What databases are available?",
                        "Create a sales report",
                        "Help me analyze trends"
                    ],
                    'requires_sql': False,
                    'intent': 'greeting'
                }
            except:
                pass
                
        # Fallback response
        hour = datetime.now().hour
        greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
        
        return {
            'response': f"{greeting}! I'm your AI Data Analyst. I can help you explore your data, create visualizations, and generate insights. What would you like to analyze?",
            'suggestions': [
                "Show me sales data",
                "What are my top products?",
                "Display customer trends",
                "Generate monthly report"
            ],
            'requires_sql': False,
            'intent': 'greeting'
        }
        
    async def _handle_farewell(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Generate farewell response"""
        
        return {
            'response': "Goodbye! Feel free to return anytime you need data insights or analysis.",
            'suggestions': [],
            'requires_sql': False,
            'intent': 'farewell'
        }
        
    async def _handle_help_request(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Generate help response"""
        
        help_text = """I can help you with:
        
• **Data Analysis**: Query your databases, generate reports, analyze trends
• **Visualizations**: Create charts, graphs, and dashboards
• **Insights**: Find patterns, anomalies, and key metrics
• **Comparisons**: Compare periods, products, departments, etc.

Just describe what data you want to see, and I'll help you get it!"""
        
        return {
            'response': help_text,
            'suggestions': [
                "Show me sales by department",
                "Compare this month to last month",
                "What are my top 10 products?",
                "Create a revenue dashboard"
            ],
            'requires_sql': False,
            'intent': 'help_request'
        }
        
    async def _handle_clarification(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle clarification requests"""
        
        return {
            'response': "I'd be happy to clarify! Could you please provide more details about what you'd like to know? For example, are you looking for specific data, reports, or analysis?",
            'suggestions': [
                "Show me an example query",
                "What data is available?",
                "How do I create a report?",
                "Explain the dashboard features"
            ],
            'requires_sql': False,
            'intent': 'clarification'
        }
        
    async def _handle_general_question(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle general questions"""
        
        if self.llm_service:
            # Use LLM to generate contextual response
            prompt = f"""The user asked: "{query}"
            
This seems to be a general question (not specifically asking for data).
Generate a helpful response that gently guides them toward using the data analysis features.
Keep it brief and professional."""
            
            try:
                response = await self.llm_service.generate(
                    system_prompt="You are an AI data analyst assistant. Guide users toward data analysis tasks.",
                    user_prompt=prompt
                )
                
                return {
                    'response': response.get('response', response) if isinstance(response, dict) else str(response),
                    'suggestions': [
                        "Show me my data",
                        "Analyze recent trends",
                        "Create a report",
                        "View dashboards"
                    ],
                    'requires_sql': False,
                    'intent': 'general_question'
                }
            except:
                pass
                
        # Fallback response
        return {
            'response': "I'm specialized in data analysis and can help you explore your business data. Would you like to see some reports or analyze specific metrics?",
            'suggestions': [
                "Show me sales data",
                "Analyze customer trends",
                "Create performance report",
                "View key metrics"
            ],
            'requires_sql': False,
            'intent': 'general_question'
        }
        
    def clear_cache(self):
        """Clear the classification cache"""
        self.classification_cache.clear()
        logger.info("Intent classification cache cleared")
        
    def clear_session(self, connection_id: str):
        """Clear session context for a connection"""
        if connection_id in self.session_context:
            del self.session_context[connection_id]
            logger.info(f"Session context cleared for connection {connection_id}")
            
    def should_generate_sql(self, intent: QueryIntent, confidence: float) -> bool:
        """
        Determine if SQL should be generated based on intent
        """
        # Data queries should generate SQL
        if intent == QueryIntent.DATA_QUERY:
            return True
            
        # System commands might need SQL
        if intent == QueryIntent.SYSTEM_COMMAND:
            return False  # Usually no SQL needed
            
        # All conversational intents don't need SQL
        if intent in [QueryIntent.GREETING, QueryIntent.FAREWELL, 
                      QueryIntent.HELP_REQUEST, QueryIntent.CLARIFICATION,
                      QueryIntent.GENERAL_QUESTION]:
            return False
            
        # If confidence is very low, might be a data query
        if confidence < 0.3:
            return True  # Try SQL generation as fallback
            
        return False