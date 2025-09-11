"""
Conversational AI Service

This service handles non-SQL conversational interactions, including:
- Greetings and social interactions
- Clarification questions
- Guidance on data queries
- General help and information
"""

import re
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
import structlog
import json
from enum import Enum

logger = structlog.get_logger()


class QueryIntent(Enum):
    """Types of user query intents"""
    GREETING = "greeting"
    DATA_QUERY = "data_query"
    CLARIFICATION = "clarification"
    HELP_REQUEST = "help_request"
    SYSTEM_COMMAND = "system_command"
    GENERAL_QUESTION = "general_question"
    FAREWELL = "farewell"
    FEEDBACK = "feedback"
    

class ConversationalAIService:
    """
    Handles conversational interactions and determines query intent.
    Provides human-like responses for non-data queries.
    """
    
    def __init__(self, llm_service=None):
        self.llm_service = llm_service
        
        # Greeting patterns
        self.greeting_patterns = [
            r'\bhello\b', r'\bhi\b', r'\bhey\b', r'\bgood morning\b', 
            r'\bgood afternoon\b', r'\bgood evening\b', r'\bhow are you\b',
            r'\bwhat\'s up\b', r'\bwhats up\b', r'\bhowdy\b'
        ]
        
        # Farewell patterns
        self.farewell_patterns = [
            r'\bgoodbye\b', r'\bbye\b', r'\bsee you\b', r'\btake care\b',
            r'\bgood night\b', r'\bthanks\b', r'\bthank you\b'
        ]
        
        # Help request patterns
        self.help_patterns = [
            r'\bhelp\b', r'\bhow to\b', r'\bcan you\b', r'\bwhat can\b',
            r'\bshow me how\b', r'\bexplain\b', r'\btell me about\b'
        ]
        
        # Data query indicators
        self.data_query_keywords = [
            'select', 'show', 'display', 'get', 'find', 'list', 'count',
            'average', 'sum', 'total', 'maximum', 'minimum', 'group',
            'sales', 'revenue', 'customers', 'products', 'orders',
            'table', 'database', 'data', 'records', 'rows', 'analysis',
            'report', 'dashboard', 'metrics', 'kpi', 'statistics',
            'top', 'bottom', 'best', 'worst', 'highest', 'lowest',
            'spent', 'money', 'amount', 'price', 'cost', 'value',
            'most', 'least', 'more', 'less', 'greater', 'fewer',
            # Add employee and department related keywords
            'employee', 'employees', 'staff', 'workers', 'personnel',
            'department', 'departments', 'team', 'teams', 'division',
            'distribution', 'breakdown', 'spread', 'allocation',
            # Add schema-related keywords
            'humanresources', 'production', 'purchasing', 'person',
            # Add visualization keywords
            'chart', 'graph', 'visualization', 'plot', 'diagram',
            'bar', 'pie', 'line', 'trend', 'pattern'
        ]
        
        # Clarification indicators (be careful with 'which' - it's often used in data queries)
        self.clarification_keywords = [
            'what do you mean', 'what kind', 'can you clarify',
            'i don\'t understand', 'confused', 'not sure'
        ]
        
    async def determine_intent(self, query: str) -> Tuple[QueryIntent, float]:
        """
        Determine the intent of a user query.
        Returns (intent, confidence_score)
        """
        query_lower = query.lower().strip()
        
        # Check for greetings
        if self._matches_pattern(query_lower, self.greeting_patterns):
            return QueryIntent.GREETING, 0.95
            
        # Check for farewells
        if self._matches_pattern(query_lower, self.farewell_patterns):
            return QueryIntent.FAREWELL, 0.95
            
        # Check specifically for database availability questions
        if any(phrase in query_lower for phrase in ['what database', 'which database', 'database available', 'database i have', 'database are available',
                                                     'what databases', 'which databases', 'databases available', 'databases i have', 'databases are available']):
            return QueryIntent.HELP_REQUEST, 0.95
            
        # Check for help requests
        if self._matches_pattern(query_lower, self.help_patterns) and len(query_lower.split()) < 10:
            return QueryIntent.HELP_REQUEST, 0.85
            
        # Check for clarification (but not if it's a data query)
        # First check if it's likely a data query
        data_query_score = self._calculate_data_query_score(query_lower)
        
        # Only classify as clarification if it's not clearly a data query
        if any(keyword in query_lower for keyword in self.clarification_keywords) and data_query_score < 0.4:
            return QueryIntent.CLARIFICATION, 0.80
            
        # Check for data queries (already calculated above)
        if data_query_score > 0.5:
            return QueryIntent.DATA_QUERY, data_query_score
            
        # Check if it's a question
        if query_lower.endswith('?') or query_lower.startswith(('what', 'how', 'why', 'when', 'where', 'who')):
            # Could be a general question or data query
            if data_query_score > 0.3:
                return QueryIntent.DATA_QUERY, data_query_score
            else:
                return QueryIntent.GENERAL_QUESTION, 0.6
                
        # Default to general question
        return QueryIntent.GENERAL_QUESTION, 0.4
        
    def _matches_pattern(self, text: str, patterns: List[str]) -> bool:
        """Check if text matches any of the patterns."""
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
        
    def _calculate_data_query_score(self, query: str) -> float:
        """Calculate likelihood that query is asking for data."""
        score = 0.0
        word_count = len(query.split())
        
        # Check for data keywords - more matches = higher confidence
        keyword_matches = sum(1 for keyword in self.data_query_keywords if keyword in query)
        if keyword_matches >= 3:
            score += 0.7  # Strong indicator with 3+ keywords
        elif keyword_matches >= 2:
            score += 0.5  # Good indicator with 2 keywords
        else:
            score += min(keyword_matches * 0.25, 0.4)
        
        # Boost score for specific patterns
        if re.search(r'\b(show|get|find|list|display)\s+\w+\s+(data|records|from|in|by|distribution|breakdown)\b', query):
            score += 0.3
            
        # Pattern for "show me X by Y" (common analytical query)
        if re.search(r'\b(show|display|get)\s+(me\s+)?\w+\s+(by|per|for|in)\s+\w+', query):
            score += 0.3
            
        # Pattern for "show me the top/bottom X"
        if re.search(r'\b(show|get|find|list)\s+(me\s+)?(the\s+)?(top|bottom|best|worst|highest|lowest)\s+\d+', query):
            score += 0.4
            
        if re.search(r'\b(how many|how much|what is the|what are the)\b', query):
            score += 0.2
            
        # Check for schema/table references (strong indicator)
        if re.search(r'\b(humanresources|production|sales|purchasing|person)\b', query):
            score += 0.4
            
        if re.search(r'\b(employee|department|product|customer|sales|order)\b', query):
            score += 0.2
            
        # Check for visualization requests
        if re.search(r'\b(chart|graph|visualization|plot|visual|diagram)\b', query):
            score += 0.3
            
        # Pattern for aggregation queries
        if re.search(r'\b(who|which|what)\s+\w+\s+(most|least|highest|lowest|best|worst)', query):
            score += 0.3
            
        # Penalize very short queries
        if word_count < 3:
            score *= 0.5
            
        return min(score, 1.0)
        
    async def generate_conversational_response(
        self, 
        query: str, 
        intent: QueryIntent,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate appropriate conversational response based on intent.
        """
        
        try:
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
                # Should not reach here for conversational intents
                return {
                    'response': "I understand you're looking for data. Let me help you with that query.",
                    'suggestions': self._get_query_suggestions(context),
                    'requires_sql': True
                }
                
        except Exception as e:
            logger.error("Failed to generate conversational response", error=str(e))
            return {
                'response': "I'm here to help! Could you please rephrase your question?",
                'suggestions': self._get_default_suggestions(),
                'requires_sql': False
            }
            
    async def _handle_greeting(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle greeting interactions."""
        
        user_name = context.get('user_name', 'there') if context else 'there'
        current_hour = datetime.now().hour
        
        if current_hour < 12:
            time_greeting = "Good morning"
        elif current_hour < 17:
            time_greeting = "Good afternoon"
        else:
            time_greeting = "Good evening"
            
        responses = [
            f"{time_greeting}, {user_name}! I'm your AI Data Analyst assistant. I can help you analyze your data, create visualizations, and answer questions about your databases. What would you like to explore today?",
            f"Hello {user_name}! Welcome back. I'm here to help you understand your data better. You can ask me questions like 'Show me sales for this month' or 'What are my top performing products?'",
            f"Hi {user_name}! Ready to dive into your data? I can help you with analysis, reports, and insights from your connected databases."
        ]
        
        # Get database context if available
        suggestions = []
        if context and context.get('databases'):
            db_count = len(context['databases'])
            suggestions = [
                f"Show me data from {context['databases'][0]['name']}" if context['databases'] else None,
                "What databases are available?",
                "Show me sales data for this month",
                "Create a dashboard for KPIs",
                "Analyze customer behavior trends"
            ]
            suggestions = [s for s in suggestions if s]  # Remove None values
        else:
            suggestions = self._get_default_suggestions()
            
        return {
            'response': responses[0],
            'suggestions': suggestions[:4],
            'requires_sql': False,
            'intent': 'greeting'
        }
        
    async def _handle_farewell(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle farewell interactions."""
        
        responses = [
            "Goodbye! Feel free to come back anytime you need data insights.",
            "Take care! I'll be here whenever you need help with your data analysis.",
            "Thanks for using the AI Data Analyst. Have a great day!",
            "See you later! Your data and insights will be waiting for you."
        ]
        
        return {
            'response': responses[0],
            'suggestions': [],
            'requires_sql': False,
            'intent': 'farewell'
        }
        
    async def _handle_help_request(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle help requests."""
        
        # Check if asking about available databases
        query_lower = query.lower()
        if any(word in query_lower for word in ['database', 'available', 'connected', 'what data']):
            if context and 'databases' in context:
                databases = context['databases']
                if databases:
                    db_list = []
                    for db in databases:
                        db_info = f"• **{db['name']}** ({db['type'].upper()})"
                        if 'database_name' in db:
                            db_info += f" - Database: {db['database_name']}"
                        if 'host' in db:
                            db_info += f" - Host: {db['host']}"
                        db_list.append(db_info)
                    
                    response = f"You have {len(databases)} database{'s' if len(databases) > 1 else ''} connected:\n\n" + "\n".join(db_list)
                    
                    suggestions = [
                        f"Show me tables in {databases[0]['name']}" if databases else "",
                        "Show me sales data for this month",
                        "What are my top performing products?",
                        "Analyze customer behavior trends"
                    ]
                else:
                    response = "You don't have any databases connected yet. Please go to Data Sources to add a database connection."
                    suggestions = [
                        "How do I connect a database?",
                        "What database types are supported?",
                        "Can you help me set up a connection?"
                    ]
                
                return {
                    'response': response,
                    'suggestions': [s for s in suggestions if s],  # Filter empty strings
                    'requires_sql': False,
                    'intent': 'help'
                }
        
        help_text = """I'm here to help you analyze and understand your data! Here's what I can do:

📊 **Data Analysis**
• Query your databases using natural language
• Show sales, revenue, and business metrics
• Analyze trends and patterns

📈 **Visualizations**
• Create charts and graphs from your data
• Build interactive dashboards
• Generate reports

🔍 **Examples of questions you can ask:**
• "Show me sales for this month"
• "What are my top 10 customers?"
• "Compare revenue between last month and this month"
• "Which products are selling the most?"
• "Create a dashboard for monthly KPIs"

💡 **Tips:**
• Be specific about the time period you're interested in
• Mention the specific metrics or data you want to see
• Ask follow-up questions to dive deeper into your data"""

        suggestions = [
            "Show me an example query",
            "What databases are connected?",
            "How do I create a dashboard?",
            "Show me sales data"
        ]
        
        return {
            'response': help_text,
            'suggestions': suggestions,
            'requires_sql': False,
            'intent': 'help'
        }
        
    async def _handle_clarification(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle clarification requests."""
        
        response = """I'd be happy to clarify! Could you tell me more about what you're looking for? 

For example:
• Are you looking for specific data or metrics?
• Do you want to see a report or visualization?
• Are you asking about a particular time period?
• Which aspect of your business are you interested in?"""

        suggestions = [
            "Show me sales data",
            "Explain what data is available",
            "Help me create a report",
            "What can you do?"
        ]
        
        return {
            'response': response,
            'suggestions': suggestions,
            'requires_sql': False,
            'intent': 'clarification'
        }
        
    async def _handle_general_question(self, query: str, context: Optional[Dict]) -> Dict[str, Any]:
        """Handle general questions that aren't clearly data queries."""
        
        # Use LLM to generate a contextual response if available
        if self.llm_service:
            try:
                llm_response = await self._get_llm_conversational_response(query, context)
                if llm_response:
                    return llm_response
            except Exception as e:
                logger.warning("LLM conversational response failed", error=str(e))
        
        # Fallback response
        response = """I understand you have a question. Let me help you get the information you need.

If you're looking for data from your databases, try being more specific about:
• What type of data (sales, customers, products, etc.)
• The time period you're interested in
• Any specific metrics or calculations

Or I can help you explore what's available in your connected databases."""

        suggestions = [
            "What data is available?",
            "Show me recent sales",
            "Help me analyze my data",
            "Create a report"
        ]
        
        return {
            'response': response,
            'suggestions': suggestions,
            'requires_sql': False,
            'intent': 'general_question'
        }
        
    async def _get_llm_conversational_response(self, query: str, context: Optional[Dict]) -> Optional[Dict]:
        """Use LLM to generate a conversational response."""
        
        if not self.llm_service:
            return None
            
        try:
            system_prompt = """You are a friendly AI Data Analyst assistant. 
            Respond conversationally to the user's question or greeting.
            Keep responses brief, helpful, and focused on data analysis capabilities.
            If the user seems to want data, guide them to ask a more specific data question.
            Always maintain a professional but friendly tone."""
            
            user_prompt = f"User says: {query}"
            
            if context and context.get('databases'):
                user_prompt += f"\n\nContext: User has {len(context['databases'])} databases connected."
                
            # This would need to be implemented in your LLM service
            # For now, return None to use fallback
            return None
            
        except Exception as e:
            logger.error("LLM conversational response failed", error=str(e))
            return None
            
    def _get_query_suggestions(self, context: Optional[Dict]) -> List[str]:
        """Get relevant query suggestions based on context."""
        
        suggestions = []
        
        if context and context.get('databases'):
            # Add database-specific suggestions
            for db in context['databases'][:2]:
                if 'sales' in db['name'].lower() or db['type'] == 'postgresql':
                    suggestions.append("Show me sales data for this month")
                if 'customer' in db['name'].lower():
                    suggestions.append("List my top customers")
                    
        # Add general suggestions
        suggestions.extend([
            "What are my top performing products?",
            "Create a revenue dashboard",
            "Analyze customer behavior trends",
            "Show me this week's metrics"
        ])
        
        return suggestions[:4]
        
    def _get_default_suggestions(self) -> List[str]:
        """Get default suggestions when no context is available."""
        
        return [
            "Show me sales data for this month",
            "What are the top performing products?",
            "Analyze customer behavior trends",
            "Create a dashboard for KPIs"
        ]
        
    def should_generate_sql(self, intent: QueryIntent, confidence: float) -> bool:
        """Determine if the query should be processed as SQL."""
        
        if intent == QueryIntent.DATA_QUERY and confidence > 0.5:
            return True
        return False
        
    def format_error_response(self, error: str, query: str) -> Dict[str, Any]:
        """Format a user-friendly error response."""
        
        if "no tables" in error.lower() or "schema" in error.lower():
            response = """It looks like I'm having trouble accessing your database information. 

This might be because:
• No databases are connected yet
• The database connection needs to be refreshed
• I need more specific information about what you're looking for

Could you try rephrasing your question or check your database connections?"""
            
        elif "sql" in error.lower() or "syntax" in error.lower():
            response = """I had trouble understanding that request. Let me help you rephrase it.

Try asking questions like:
• "Show me sales for last month"
• "What are my top 10 products?"
• "How many customers do I have?"

The more specific you are about what data you want, the better I can help!"""
            
        else:
            response = f"""I encountered an issue while processing your request. 

Let me help you get the information you need. Could you try:
• Being more specific about the data you want
• Mentioning the time period you're interested in
• Telling me which metrics you'd like to see

Or ask me "What data is available?" to explore your options."""

        return {
            'response': response,
            'suggestions': self._get_default_suggestions(),
            'requires_sql': False,
            'intent': 'error',
            'error_details': error
        }