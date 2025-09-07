"""
Natural Language Enhancer Service for Multi-language Support and Query Intelligence
"""

import asyncio
import json
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import structlog
from collections import Counter, defaultdict
import numpy as np

logger = structlog.get_logger()

# Optional imports - handle gracefully if not installed
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available")

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("Transformers not available - some NLP features will be disabled")

try:
    import langdetect
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False
    logger.warning("Language detection not available - install langdetect")

try:
    from googletrans import Translator
    GOOGLETRANS_AVAILABLE = True
except ImportError:
    GOOGLETRANS_AVAILABLE = False
    Translator = None
    logger.warning("Translation not available - install googletrans")

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None
    logger.warning("Redis not available - caching disabled")

try:
    from fuzzywuzzy import fuzz, process
    FUZZYWUZZY_AVAILABLE = True
except ImportError:
    FUZZYWUZZY_AVAILABLE = False
    fuzz = None
    process = None
    logger.warning("Fuzzy matching not available - install fuzzywuzzy")

try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    logger.warning("spaCy not available - advanced NLP features disabled")

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    TfidfVectorizer = None
    cosine_similarity = None
    logger.warning("scikit-learn not available - some ML features disabled")


class Language(Enum):
    """Supported languages for the system"""
    ENGLISH = "en"
    SPANISH = "es"
    FRENCH = "fr"
    GERMAN = "de"
    CHINESE = "zh"
    JAPANESE = "ja"
    ARABIC = "ar"
    RUSSIAN = "ru"
    PORTUGUESE = "pt"
    ITALIAN = "it"
    KOREAN = "ko"
    DUTCH = "nl"
    TURKISH = "tr"
    POLISH = "pl"
    SWEDISH = "sv"
    AZERBAIJANI = "az"
    UKRAINIAN = "uk"
    KAZAKH = "kk"
    GEORGIAN = "ka"


@dataclass
class QueryContext:
    """Context for maintaining conversation state"""
    session_id: str
    user_id: str
    language: Language
    previous_queries: List[Dict[str, Any]] = field(default_factory=list)
    entities: Dict[str, List[str]] = field(default_factory=dict)
    pronouns_resolved: Dict[str, str] = field(default_factory=dict)
    conversation_start: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    topic_history: List[str] = field(default_factory=list)
    user_preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QuerySuggestion:
    """Suggested query for autocomplete"""
    query: str
    score: float
    category: str
    usage_count: int
    last_used: Optional[datetime]
    related_queries: List[str] = field(default_factory=list)


@dataclass
class TranslationResult:
    """Result of translation operation"""
    original_text: str
    translated_text: str
    source_language: Language
    target_language: Language
    confidence: float


class NaturalLanguageEnhancer:
    """
    Advanced Natural Language Processing service with multi-language support,
    query suggestions, and conversational context management.
    """
    
    def __init__(self, redis_client=None):
        # Initialize Redis client if available
        if REDIS_AVAILABLE:
            self.redis_client = redis_client or redis.Redis(
                host='localhost', port=6379, db=0, decode_responses=True
            )
        else:
            self.redis_client = None
        
        # Initialize translation service if available
        if GOOGLETRANS_AVAILABLE:
            self.translator = Translator()
        else:
            self.translator = None
        
        # Initialize NLP models if spaCy is available
        self.nlp_models = {}
        if SPACY_AVAILABLE:
            try:
                import spacy
                self.nlp_models[Language.ENGLISH] = spacy.load("en_core_web_sm")
            except:
                logger.warning("spaCy English model not available")
        
        # Initialize query suggestion engine if sklearn is available
        if SKLEARN_AVAILABLE:
            self.tfidf_vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 3))
        else:
            self.tfidf_vectorizer = None
        self.query_embeddings = {}
        
        # Popular query templates by category
        self.query_templates = {
            "sales": [
                "Show me sales for {period}",
                "What are the top selling {products}",
                "Compare sales between {period1} and {period2}",
                "Sales trend analysis for {product}",
                "Revenue breakdown by {dimension}",
                "Customer acquisition cost for {period}",
                "Sales forecast for next {period}",
                "Conversion rate analysis",
                "Average deal size by {segment}"
            ],
            "inventory": [
                "Current inventory levels for {product}",
                "Stock turnover rate",
                "Products running low on stock",
                "Inventory aging report",
                "Warehouse capacity utilization",
                "Reorder point analysis",
                "Dead stock analysis",
                "Inventory valuation report"
            ],
            "customers": [
                "Customer segmentation analysis",
                "Customer lifetime value",
                "Churn rate analysis",
                "Customer satisfaction scores",
                "New vs returning customers",
                "Customer demographics breakdown",
                "Top customers by {metric}",
                "Customer behavior patterns"
            ],
            "financial": [
                "Profit and loss statement for {period}",
                "Cash flow analysis",
                "Account receivables aging",
                "Expense breakdown by category",
                "Budget vs actual comparison",
                "Financial KPIs dashboard",
                "ROI analysis for {investment}",
                "Cost center analysis"
            ],
            "operations": [
                "Operational efficiency metrics",
                "Process cycle time analysis",
                "Resource utilization report",
                "Quality metrics dashboard",
                "Production output trends",
                "Downtime analysis",
                "Supply chain performance",
                "Service level agreements status"
            ]
        }
        
        # Context storage
        self.contexts: Dict[str, QueryContext] = {}
        
        # Language detection confidence threshold
        self.language_confidence_threshold = 0.7
        
        # Initialize suggestion cache
        self.suggestion_cache = {}
        self.cache_ttl = 3600  # 1 hour
        
        logger.info("Natural Language Enhancer initialized")
    
    async def detect_language(self, text: str) -> Tuple[Language, float]:
        """
        Detect the language of input text with confidence score.
        """
        if not LANGDETECT_AVAILABLE:
            logger.warning("Language detection not available - defaulting to English")
            return Language.ENGLISH, 1.0
            
        try:
            # Use langdetect for language detection
            detected = langdetect.detect_langs(text)
            if detected:
                lang_code = detected[0].lang
                confidence = detected[0].prob
                
                # Map to our Language enum
                language_map = {
                    'en': Language.ENGLISH,
                    'es': Language.SPANISH,
                    'fr': Language.FRENCH,
                    'de': Language.GERMAN,
                    'zh-cn': Language.CHINESE,
                    'zh-tw': Language.CHINESE,
                    'ja': Language.JAPANESE,
                    'ar': Language.ARABIC,
                    'ru': Language.RUSSIAN,
                    'pt': Language.PORTUGUESE,
                    'it': Language.ITALIAN,
                    'ko': Language.KOREAN,
                    'nl': Language.DUTCH,
                    'tr': Language.TURKISH,
                    'pl': Language.POLISH,
                    'sv': Language.SWEDISH,
                    'az': Language.AZERBAIJANI,
                    'uk': Language.UKRAINIAN,
                    'kk': Language.KAZAKH,
                    'ka': Language.GEORGIAN
                }
                
                language = language_map.get(lang_code, Language.ENGLISH)
                return language, confidence
                
        except Exception as e:
            logger.warning(f"Language detection failed: {e}")
        
        return Language.ENGLISH, 1.0  # Default to English
    
    async def translate_query(
        self, 
        text: str, 
        target_language: Language = Language.ENGLISH,
        source_language: Optional[Language] = None
    ) -> TranslationResult:
        """
        Translate query to target language.
        """
        try:
            # Detect source language if not provided
            if not source_language:
                source_language, confidence = await self.detect_language(text)
            else:
                confidence = 1.0
            
            # Skip translation if already in target language
            if source_language == target_language:
                return TranslationResult(
                    original_text=text,
                    translated_text=text,
                    source_language=source_language,
                    target_language=target_language,
                    confidence=confidence
                )
            
            # Check if translator is available
            if not GOOGLETRANS_AVAILABLE or not self.translator:
                logger.warning("Translation not available - returning original text")
                return TranslationResult(
                    original_text=text,
                    translated_text=text,
                    source_language=source_language,
                    target_language=target_language,
                    confidence=0.0
                )
            
            # Perform translation
            translation = self.translator.translate(
                text,
                src=source_language.value,
                dest=target_language.value
            )
            
            return TranslationResult(
                original_text=text,
                translated_text=translation.text,
                source_language=source_language,
                target_language=target_language,
                confidence=confidence
            )
            
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=source_language or Language.ENGLISH,
                target_language=target_language,
                confidence=0.0
            )
    
    async def suggest_queries(
        self,
        partial_query: str,
        context: Optional[QueryContext] = None,
        limit: int = 10
    ) -> List[QuerySuggestion]:
        """
        Generate query suggestions based on partial input.
        """
        suggestions = []
        
        try:
            # Check cache first if Redis is available
            if REDIS_AVAILABLE and self.redis_client:
                cache_key = f"suggestions:{partial_query.lower()}"
                cached = self.redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            
            # 1. Get historical queries from Redis
            historical_queries = await self._get_historical_queries()
            
            # 2. Filter by fuzzy matching if fuzzywuzzy is available
            if FUZZYWUZZY_AVAILABLE and process and fuzz:
                matches = process.extract(
                    partial_query,
                    historical_queries,
                    scorer=fuzz.token_sort_ratio,
                    limit=limit * 2
                )
            else:
                # Fallback to simple substring matching
                matches = []
                lower_partial = partial_query.lower()
                for query in historical_queries:
                    if lower_partial in query.lower():
                        matches.append((query, 80))  # Default score
                matches = matches[:limit * 2]
            
            # 3. Generate suggestions from templates
            template_suggestions = await self._generate_template_suggestions(
                partial_query, context
            )
            
            # 4. Get related queries based on context
            if context:
                contextual_suggestions = await self._get_contextual_suggestions(
                    partial_query, context
                )
                suggestions.extend(contextual_suggestions)
            
            # 5. Combine and rank suggestions
            for match, score in matches:
                usage_count = await self._get_query_usage_count(match)
                suggestion = QuerySuggestion(
                    query=match,
                    score=score / 100,
                    category=await self._categorize_query(match),
                    usage_count=usage_count,
                    last_used=await self._get_last_used_time(match),
                    related_queries=await self._get_related_queries(match)
                )
                suggestions.append(suggestion)
            
            suggestions.extend(template_suggestions)
            
            # 6. Sort by relevance (score * usage_count weight)
            suggestions.sort(
                key=lambda x: x.score * (1 + np.log1p(x.usage_count)),
                reverse=True
            )
            
            # 7. Limit results
            suggestions = suggestions[:limit]
            
            # Cache results
            self.redis_client.setex(
                cache_key,
                self.cache_ttl,
                json.dumps([s.__dict__ for s in suggestions], default=str)
            )
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Query suggestion failed: {e}")
            return []
    
    async def maintain_conversation(
        self,
        session_id: str,
        user_id: str,
        query: str,
        language: Optional[Language] = None
    ) -> QueryContext:
        """
        Maintain conversational context across queries.
        """
        # Get or create context
        context = self.contexts.get(session_id)
        
        if not context:
            detected_language = language or (await self.detect_language(query))[0]
            context = QueryContext(
                session_id=session_id,
                user_id=user_id,
                language=detected_language
            )
            self.contexts[session_id] = context
        
        # Update context
        context.last_activity = datetime.now()
        
        # Add query to history
        context.previous_queries.append({
            'query': query,
            'timestamp': datetime.now(),
            'language': context.language.value
        })
        
        # Extract entities and resolve pronouns
        await self._extract_entities(query, context)
        await self._resolve_pronouns(query, context)
        
        # Update topic history
        topic = await self._identify_topic(query)
        if topic and topic not in context.topic_history[-3:]:
            context.topic_history.append(topic)
        
        # Clean old contexts (>1 hour inactive)
        await self._clean_old_contexts()
        
        return context
    
    async def resolve_follow_up_query(
        self,
        query: str,
        context: QueryContext
    ) -> str:
        """
        Resolve follow-up questions with pronoun resolution and context carryover.
        """
        resolved_query = query
        
        try:
            # 1. Resolve pronouns (it, they, this, that, etc.)
            for pronoun, entity in context.pronouns_resolved.items():
                resolved_query = resolved_query.replace(pronoun, entity)
            
            # 2. Add context from previous queries
            if context.previous_queries:
                last_query = context.previous_queries[-1]['query']
                
                # Check if current query is a follow-up
                if await self._is_follow_up_query(query):
                    # Extract relevant context from previous query
                    previous_entities = await self._extract_query_entities(last_query)
                    
                    # Add missing context
                    if not any(entity in resolved_query for entity in previous_entities):
                        resolved_query = f"{resolved_query} (continuing from: {last_query})"
            
            # 3. Expand abbreviated queries
            resolved_query = await self._expand_abbreviations(resolved_query, context)
            
            logger.info(f"Resolved query: {query} -> {resolved_query}")
            
        except Exception as e:
            logger.error(f"Query resolution failed: {e}")
        
        return resolved_query
    
    async def _extract_entities(self, query: str, context: QueryContext):
        """Extract named entities from query."""
        try:
            # Use spaCy NER if available for the language
            if context.language in self.nlp_models:
                doc = self.nlp_models[context.language](query)
                
                for ent in doc.ents:
                    entity_type = ent.label_
                    if entity_type not in context.entities:
                        context.entities[entity_type] = []
                    context.entities[entity_type].append(ent.text)
            
            # Also extract common business entities
            business_entities = await self._extract_business_entities(query)
            context.entities.update(business_entities)
            
        except Exception as e:
            logger.warning(f"Entity extraction failed: {e}")
    
    async def _resolve_pronouns(self, query: str, context: QueryContext):
        """Resolve pronouns in query based on context."""
        pronouns = {
            'it': None,
            'they': None,
            'this': None,
            'that': None,
            'these': None,
            'those': None
        }
        
        # Simple pronoun resolution based on last mentioned entities
        if context.previous_queries and context.entities:
            # Get most recent entities
            for entity_type, entities in context.entities.items():
                if entities:
                    last_entity = entities[-1]
                    
                    # Map pronouns to entities based on simple rules
                    if 'it' in query.lower() or 'this' in query.lower():
                        pronouns['it'] = last_entity
                        pronouns['this'] = last_entity
                    
                    if 'they' in query.lower() or 'these' in query.lower():
                        if len(entities) > 1:
                            pronouns['they'] = ', '.join(entities[-2:])
                            pronouns['these'] = ', '.join(entities[-2:])
        
        context.pronouns_resolved = {k: v for k, v in pronouns.items() if v}
    
    async def _generate_template_suggestions(
        self,
        partial_query: str,
        context: Optional[QueryContext]
    ) -> List[QuerySuggestion]:
        """Generate suggestions from templates."""
        suggestions = []
        
        for category, templates in self.query_templates.items():
            for template in templates:
                # Check if template matches partial query
                template_lower = template.lower()
                if partial_query.lower() in template_lower:
                    # Create suggestion
                    suggestion = QuerySuggestion(
                        query=template,
                        score=fuzz.ratio(partial_query.lower(), template_lower) / 100,
                        category=category,
                        usage_count=0,
                        last_used=None
                    )
                    suggestions.append(suggestion)
        
        return suggestions
    
    async def _get_contextual_suggestions(
        self,
        partial_query: str,
        context: QueryContext
    ) -> List[QuerySuggestion]:
        """Get suggestions based on conversation context."""
        suggestions = []
        
        if context.previous_queries:
            # Analyze previous queries for patterns
            prev_topics = [await self._identify_topic(q['query']) 
                          for q in context.previous_queries[-3:]]
            
            # Suggest related queries based on topics
            for topic in prev_topics:
                if topic in self.query_templates:
                    for template in self.query_templates[topic][:3]:
                        suggestion = QuerySuggestion(
                            query=template,
                            score=0.7,  # Context-based score
                            category=topic,
                            usage_count=0,
                            last_used=None
                        )
                        suggestions.append(suggestion)
        
        return suggestions
    
    async def _categorize_query(self, query: str) -> str:
        """Categorize a query into predefined categories."""
        query_lower = query.lower()
        
        category_keywords = {
            "sales": ["sales", "revenue", "orders", "deals", "customers"],
            "inventory": ["inventory", "stock", "warehouse", "products"],
            "customers": ["customer", "client", "user", "account"],
            "financial": ["profit", "loss", "expense", "cost", "budget"],
            "operations": ["efficiency", "performance", "process", "quality"]
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                return category
        
        return "general"
    
    async def _identify_topic(self, query: str) -> Optional[str]:
        """Identify the main topic of a query."""
        return await self._categorize_query(query)
    
    async def _is_follow_up_query(self, query: str) -> bool:
        """Check if query is a follow-up question."""
        follow_up_indicators = [
            "what about", "how about", "and also",
            "additionally", "furthermore", "moreover",
            "what else", "anything else", "more details",
            "drill down", "break down", "expand on"
        ]
        
        query_lower = query.lower()
        return any(indicator in query_lower for indicator in follow_up_indicators)
    
    async def _expand_abbreviations(self, query: str, context: QueryContext) -> str:
        """Expand common abbreviations in queries."""
        abbreviations = {
            "ytd": "year to date",
            "mtd": "month to date",
            "qtd": "quarter to date",
            "yoy": "year over year",
            "mom": "month over month",
            "qoq": "quarter over quarter",
            "roi": "return on investment",
            "kpi": "key performance indicator",
            "ltv": "lifetime value",
            "cac": "customer acquisition cost",
            "aov": "average order value",
            "arr": "annual recurring revenue",
            "mrr": "monthly recurring revenue"
        }
        
        expanded_query = query
        for abbr, full in abbreviations.items():
            pattern = r'\b' + abbr + r'\b'
            expanded_query = re.sub(pattern, full, expanded_query, flags=re.IGNORECASE)
        
        return expanded_query
    
    async def _get_historical_queries(self) -> List[str]:
        """Get historical queries from Redis."""
        try:
            queries = self.redis_client.lrange("query_history", 0, 1000)
            return [q for q in queries if q]
        except:
            return []
    
    async def _get_query_usage_count(self, query: str) -> int:
        """Get usage count for a query."""
        try:
            count = self.redis_client.get(f"query_count:{query}")
            return int(count) if count else 0
        except:
            return 0
    
    async def _get_last_used_time(self, query: str) -> Optional[datetime]:
        """Get last used time for a query."""
        try:
            timestamp = self.redis_client.get(f"query_last_used:{query}")
            if timestamp:
                return datetime.fromisoformat(timestamp)
        except:
            pass
        return None
    
    async def _get_related_queries(self, query: str) -> List[str]:
        """Get queries related to the given query."""
        try:
            related = self.redis_client.smembers(f"related_queries:{query}")
            return list(related) if related else []
        except:
            return []
    
    async def _extract_query_entities(self, query: str) -> List[str]:
        """Extract main entities from a query."""
        entities = []
        
        # Simple entity extraction based on capitalized words and known patterns
        words = query.split()
        for word in words:
            if word[0].isupper() and len(word) > 2:
                entities.append(word)
        
        return entities
    
    async def _extract_business_entities(self, query: str) -> Dict[str, List[str]]:
        """Extract business-specific entities."""
        entities = defaultdict(list)
        
        # Date patterns
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',
            r'\d{1,2}/\d{1,2}/\d{4}',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}',
            r'(last|this|next)\s+(week|month|quarter|year)',
            r'q[1-4]\s+\d{4}'
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, query.lower())
            if matches:
                entities['DATE'].extend(matches)
        
        # Money patterns
        money_pattern = r'\$[\d,]+\.?\d*[MKB]?'
        money_matches = re.findall(money_pattern, query)
        if money_matches:
            entities['MONEY'].extend(money_matches)
        
        # Percentage patterns
        percent_pattern = r'\d+\.?\d*%'
        percent_matches = re.findall(percent_pattern, query)
        if percent_matches:
            entities['PERCENT'].extend(percent_matches)
        
        return dict(entities)
    
    async def _clean_old_contexts(self):
        """Clean up old conversation contexts."""
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, context in self.contexts.items():
            if current_time - context.last_activity > timedelta(hours=1):
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.contexts[session_id]
    
    async def get_language_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user's language preferences."""
        try:
            prefs = self.redis_client.hgetall(f"user_language_prefs:{user_id}")
            return prefs if prefs else {"preferred_language": "en"}
        except:
            return {"preferred_language": "en"}
    
    async def set_language_preference(
        self,
        user_id: str,
        language: Language,
        auto_translate: bool = True
    ):
        """Set user's language preference."""
        try:
            self.redis_client.hset(
                f"user_language_prefs:{user_id}",
                mapping={
                    "preferred_language": language.value,
                    "auto_translate": str(auto_translate)
                }
            )
        except Exception as e:
            logger.error(f"Failed to set language preference: {e}")
    
    async def analyze_query_intent(self, query: str) -> Dict[str, Any]:
        """
        Analyze the intent and structure of a query for better understanding.
        """
        intent = {
            "action": None,  # show, compare, analyze, forecast, etc.
            "subject": None,  # sales, inventory, customers, etc.
            "timeframe": None,  # specific dates or periods
            "filters": [],  # additional conditions
            "aggregation": None,  # sum, average, count, etc.
            "comparison": None,  # vs last year, between X and Y, etc.
        }
        
        query_lower = query.lower()
        
        # Detect action
        action_keywords = {
            "show": ["show", "display", "get", "list"],
            "compare": ["compare", "versus", "vs", "difference"],
            "analyze": ["analyze", "analysis", "breakdown", "examine"],
            "forecast": ["forecast", "predict", "projection", "estimate"],
            "calculate": ["calculate", "compute", "total", "sum"]
        }
        
        for action, keywords in action_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                intent["action"] = action
                break
        
        # Detect subject
        intent["subject"] = await self._categorize_query(query)
        
        # Extract timeframe
        timeframe_matches = re.findall(
            r'(last|this|next)\s+(day|week|month|quarter|year)|'
            r'\d{4}-\d{2}-\d{2}|'
            r'(january|february|march|april|may|june|july|august|september|october|november|december)',
            query_lower
        )
        if timeframe_matches:
            intent["timeframe"] = timeframe_matches[0]
        
        # Detect aggregation
        aggregation_keywords = {
            "sum": ["total", "sum", "combined"],
            "average": ["average", "avg", "mean"],
            "count": ["count", "number of", "how many"],
            "max": ["maximum", "max", "highest", "top"],
            "min": ["minimum", "min", "lowest", "bottom"]
        }
        
        for agg, keywords in aggregation_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                intent["aggregation"] = agg
                break
        
        return intent


# Global instance
natural_language_enhancer = NaturalLanguageEnhancer()