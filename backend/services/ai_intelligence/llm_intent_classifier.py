"""LLM-Based Intent Classification System"""

from typing import Dict, Tuple, Optional, Any, List
from enum import Enum
import json
import structlog

logger = structlog.get_logger()


class QueryIntent(Enum):
    """Types of user query intents"""
    DATA_QUERY = "data_query"
    GREETING = "greeting"
    FAREWELL = "farewell"
    HELP_REQUEST = "help_request"
    CLARIFICATION = "clarification"
    GENERAL_QUESTION = "general_question"
    SYSTEM_COMMAND = "system_command"


class LLMIntentClassifier:
    """Uses LLM to intelligently classify query intents"""
    
    def __init__(self, llm_service):
        self.llm_service = llm_service
        
        self.classification_prompt = """You are an intent classification specialist for a data analytics system.
        
Your task is to classify user queries into one of these categories:

1. DATA_QUERY - User wants data from database (SQL query, reports, analytics, charts, metrics)
   Examples: "Show me sales", "Employee distribution", "Top products", "Revenue by month"
   
2. GREETING - Social greeting or hello
   Examples: "Hello", "Hi there", "Good morning"
   
3. FAREWELL - Saying goodbye
   Examples: "Goodbye", "See you later", "Thanks, bye"
   
4. HELP_REQUEST - Asking for help or capabilities
   Examples: "How do I?", "What can you do?", "Help me with"
   
5. CLARIFICATION - User is confused or needs clarification
   Examples: "What do you mean?", "I don't understand", "Can you explain?"
   
6. GENERAL_QUESTION - General conversation not about data
   Examples: "How are you?", "What's the weather?", "Tell me a joke"
   
7. SYSTEM_COMMAND - System operations
   Examples: "Clear chat", "Reset", "Settings"

Analyze the query for:
- Action words (show, get, display, list)
- Data entities (sales, employees, products, customers)
- Database schemas (humanresources, production, sales)
- Analytical terms (distribution, trend, breakdown, comparison)
- Visualization requests (chart, graph, visualization)

IMPORTANT: If the query mentions ANY data entities, metrics, or analytical terms, classify as DATA_QUERY with high confidence.

Return ONLY a JSON object with this exact format:
{
  "intent": "DATA_QUERY",
  "confidence": 0.95,
  "reasoning": "Query requests employee distribution data from humanresources schema",
  "data_indicators": ["employee", "distribution", "department", "humanresources"],
  "requires_sql": true
}"""
        
    async def classify_intent(
        self, 
        query: str, 
        context: Optional[Dict] = None
    ) -> Tuple[QueryIntent, float, Dict[str, Any]]:
        """Use LLM to classify the intent of a query"""
        
        context_info = ""
        if context:
            if 'previous_queries' in context:
                context_info = f"\nPrevious queries: {context['previous_queries'][-3:]}"
            if 'database_connected' in context:
                context_info += f"\nDatabase connected: {context['database_connected']}"
                
        user_prompt = f"""Classify this user query:

Query: "{query}"
{context_info}

Remember: Look for ANY data-related terms, entities, metrics, or analytical requests."""
        
        try:
            response = await self.llm_service.generate(
                system_prompt=self.classification_prompt,
                user_prompt=user_prompt
            )
            
            if isinstance(response, dict):
                result = response
            else:
                import re
                json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    result = self._parse_text_response(response)
                    
            intent_str = result.get('intent', 'GENERAL_QUESTION')
            confidence = float(result.get('confidence', 0.5))
            
            try:
                intent = QueryIntent[intent_str]
            except KeyError:
                intent = self._map_intent_string(intent_str)
                
            metadata = {
                'reasoning': result.get('reasoning', ''),
                'data_indicators': result.get('data_indicators', []),
                'requires_sql': result.get('requires_sql', False),
                'llm_used': True
            }
            
            logger.info(
                "LLM Intent Classification",
                query_preview=query[:50],
                intent=intent.value,
                confidence=confidence,
                reasoning=metadata['reasoning'][:100]
            )
            
            return intent, confidence, metadata
            
        except Exception as e:
            logger.error(f"LLM intent classification failed: {e}")
            return self._fallback_classification(query)
            
    def _parse_text_response(self, response: str) -> Dict:
        """Parse non-JSON LLM response"""
        result = {
            'intent': 'GENERAL_QUESTION',
            'confidence': 0.5,
            'reasoning': response[:200],
            'requires_sql': False
        }
        
        response_lower = response.lower()
        
        if 'data_query' in response_lower or 'data query' in response_lower:
            result['intent'] = 'DATA_QUERY'
            result['confidence'] = 0.8
            result['requires_sql'] = True
        elif 'greeting' in response_lower:
            result['intent'] = 'GREETING'
            result['confidence'] = 0.9
        elif 'farewell' in response_lower or 'goodbye' in response_lower:
            result['intent'] = 'FAREWELL'
            result['confidence'] = 0.9
        elif 'help' in response_lower:
            result['intent'] = 'HELP_REQUEST'
            result['confidence'] = 0.7
            
        return result
        
    def _map_intent_string(self, intent_str: str) -> QueryIntent:
        """Map various intent strings to enum"""
        intent_str = intent_str.upper().replace(' ', '_')
        
        mapping = {
            'DATA': QueryIntent.DATA_QUERY,
            'SQL': QueryIntent.DATA_QUERY,
            'QUERY': QueryIntent.DATA_QUERY,
            'ANALYTICS': QueryIntent.DATA_QUERY,
            'HELLO': QueryIntent.GREETING,
            'HI': QueryIntent.GREETING,
            'BYE': QueryIntent.FAREWELL,
            'GOODBYE': QueryIntent.FAREWELL,
            'HELP': QueryIntent.HELP_REQUEST,
            'CONFUSED': QueryIntent.CLARIFICATION,
            'GENERAL': QueryIntent.GENERAL_QUESTION,
            'CHAT': QueryIntent.GENERAL_QUESTION,
            'COMMAND': QueryIntent.SYSTEM_COMMAND,
        }
        
        for key, value in mapping.items():
            if key in intent_str:
                return value
                
        return QueryIntent.GENERAL_QUESTION
        
    def _fallback_classification(self, query: str) -> Tuple[QueryIntent, float, Dict]:
        """Simple fallback classification without LLM"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['hello', 'hi', 'hey']):
            return QueryIntent.GREETING, 0.8, {'llm_used': False}
        elif any(word in query_lower for word in ['bye', 'goodbye', 'see you']):
            return QueryIntent.FAREWELL, 0.8, {'llm_used': False}
        elif any(word in query_lower for word in ['help', 'how do i', 'what can']):
            return QueryIntent.HELP_REQUEST, 0.7, {'llm_used': False}
        elif any(word in query_lower for word in ['show', 'get', 'find', 'list', 'employee', 'product', 'sales', 'department']):
            return QueryIntent.DATA_QUERY, 0.6, {'llm_used': False, 'requires_sql': True}
        else:
            return QueryIntent.GENERAL_QUESTION, 0.4, {'llm_used': False}
            
    async def classify_with_context(
        self,
        query: str,
        schema_info: Dict,
        available_tables: List[str],
        recent_queries: List[str] = None
    ) -> Tuple[QueryIntent, float, Dict[str, Any]]:
        """Enhanced classification with database context"""
        
        context = {
            'database_connected': len(available_tables) > 0,
            'tables_available': available_tables[:10],
            'has_schema': bool(schema_info),
            'previous_queries': recent_queries or []
        }
        
        enhanced_prompt = f"""Additional context:
- Available tables: {', '.join(available_tables[:10])}
- Database schemas: {', '.join(schema_info.keys()) if schema_info else 'None'}
- User has made {len(recent_queries or [])} recent queries

This context helps determine if the user is asking for data that exists in the database."""
        
        original_prompt = self.classification_prompt
        self.classification_prompt += "\n\n" + enhanced_prompt
        
        try:
            result = await self.classify_intent(query, context)
        finally:
            self.classification_prompt = original_prompt
            
        return result