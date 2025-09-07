"""
Natural Language Enhancer Service - Safe version with optional dependencies
This version works even if some packages are missing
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

# Check for optional dependencies
FEATURES_AVAILABLE = {
    'translation': False,
    'language_detection': False,
    'fuzzy_matching': False,
    'spacy_nlp': False,
    'sklearn_ml': False,
    'transformers': False
}

# Try importing optional packages
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available")

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
    FEATURES_AVAILABLE['transformers'] = True
except ImportError:
    logger.warning("Transformers not available - some NLP features disabled")

try:
    import langdetect
    FEATURES_AVAILABLE['language_detection'] = True
except ImportError:
    logger.warning("Language detection not available")

try:
    from googletrans import Translator
    FEATURES_AVAILABLE['translation'] = True
except ImportError:
    logger.warning("Translation not available")

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available - caching disabled")

try:
    from fuzzywuzzy import fuzz, process
    FEATURES_AVAILABLE['fuzzy_matching'] = True
except ImportError:
    logger.warning("Fuzzy matching not available")

try:
    import spacy
    FEATURES_AVAILABLE['spacy_nlp'] = True
except ImportError:
    logger.warning("spaCy NLP not available")

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    FEATURES_AVAILABLE['sklearn_ml'] = True
except ImportError:
    logger.warning("scikit-learn not available")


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
    Natural Language Processing service with graceful degradation.
    Works even if optional dependencies are missing.
    """
    
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        
        # Initialize only available components
        self.translator = None
        if FEATURES_AVAILABLE['translation']:
            from googletrans import Translator
            self.translator = Translator()
        
        # NLP models
        self.nlp_models = {}
        if FEATURES_AVAILABLE['spacy_nlp']:
            try:
                import spacy
                self.nlp_models[Language.ENGLISH] = spacy.load("en_core_web_sm")
            except:
                logger.warning("spaCy English model not available")
        
        # Query templates (always available)
        self.query_templates = {
            "sales": [
                "Show me sales for {period}",
                "What are the top selling {products}",
                "Compare sales between {period1} and {period2}",
                "Sales trend analysis for {product}",
                "Revenue breakdown by {dimension}"
            ],
            "inventory": [
                "Current inventory levels for {product}",
                "Stock turnover rate",
                "Products running low on stock",
                "Inventory aging report"
            ],
            "customers": [
                "Customer segmentation analysis",
                "Customer lifetime value",
                "Churn rate analysis",
                "Customer satisfaction scores"
            ]
        }
        
        # Context storage
        self.contexts: Dict[str, QueryContext] = {}
        
        # Configuration
        self.language_confidence_threshold = 0.7
        self.suggestion_cache = {}
        self.cache_ttl = 3600
        
        logger.info(f"Natural Language Enhancer initialized with features: {FEATURES_AVAILABLE}")
    
    async def detect_language(self, text: str) -> Tuple[Language, float]:
        """Detect the language of input text with confidence score."""
        if not FEATURES_AVAILABLE['language_detection']:
            # Fallback: assume English
            return Language.ENGLISH, 1.0
        
        try:
            import langdetect
            detected = langdetect.detect_langs(text)
            if detected:
                lang_code = detected[0].lang
                confidence = detected[0].prob
                
                language_map = {
                    'en': Language.ENGLISH,
                    'es': Language.SPANISH,
                    'fr': Language.FRENCH,
                    'de': Language.GERMAN,
                    'zh-cn': Language.CHINESE,
                    'ja': Language.JAPANESE,
                    'ar': Language.ARABIC,
                    'ru': Language.RUSSIAN,
                    'pt': Language.PORTUGUESE,
                    'it': Language.ITALIAN,
                    'ko': Language.KOREAN,
                    'nl': Language.DUTCH,
                    'tr': Language.TURKISH,
                    'pl': Language.POLISH,
                    'sv': Language.SWEDISH
                }
                
                language = language_map.get(lang_code, Language.ENGLISH)
                return language, confidence
        except Exception as e:
            logger.warning(f"Language detection failed: {e}")
        
        return Language.ENGLISH, 1.0
    
    async def translate_query(
        self, 
        text: str, 
        target_language: Language = Language.ENGLISH,
        source_language: Optional[Language] = None
    ) -> TranslationResult:
        """Translate query to target language."""
        # If translation not available, return original
        if not FEATURES_AVAILABLE['translation'] or not self.translator:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=source_language or Language.ENGLISH,
                target_language=target_language,
                confidence=0.0
            )
        
        try:
            if not source_language:
                source_language, confidence = await self.detect_language(text)
            else:
                confidence = 1.0
            
            if source_language == target_language:
                return TranslationResult(
                    original_text=text,
                    translated_text=text,
                    source_language=source_language,
                    target_language=target_language,
                    confidence=confidence
                )
            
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
        """Generate query suggestions based on partial input."""
        suggestions = []
        
        # Use templates (always available)
        for category, templates in self.query_templates.items():
            for template in templates:
                if partial_query.lower() in template.lower():
                    suggestion = QuerySuggestion(
                        query=template,
                        score=0.5,  # Base score
                        category=category,
                        usage_count=0,
                        last_used=None,
                        related_queries=[]
                    )
                    suggestions.append(suggestion)
        
        # Use fuzzy matching if available
        if FEATURES_AVAILABLE['fuzzy_matching']:
            from fuzzywuzzy import process
            all_templates = [t for templates in self.query_templates.values() for t in templates]
            matches = process.extract(partial_query, all_templates, limit=limit)
            
            for match, score in matches:
                if score > 50:  # Threshold
                    category = self._categorize_query(match)
                    suggestion = QuerySuggestion(
                        query=match,
                        score=score / 100,
                        category=category,
                        usage_count=0,
                        last_used=None,
                        related_queries=[]
                    )
                    if suggestion not in suggestions:
                        suggestions.append(suggestion)
        
        # Sort and limit
        suggestions.sort(key=lambda x: x.score, reverse=True)
        return suggestions[:limit]
    
    async def maintain_conversation(
        self,
        session_id: str,
        user_id: str,
        query: str,
        language: Optional[Language] = None
    ) -> QueryContext:
        """Maintain conversational context across queries."""
        context = self.contexts.get(session_id)
        
        if not context:
            detected_language = language or (await self.detect_language(query))[0]
            context = QueryContext(
                session_id=session_id,
                user_id=user_id,
                language=detected_language
            )
            self.contexts[session_id] = context
        
        context.last_activity = datetime.now()
        context.previous_queries.append({
            'query': query,
            'timestamp': datetime.now(),
            'language': context.language.value
        })
        
        # Extract entities if spaCy available
        if FEATURES_AVAILABLE['spacy_nlp'] and Language.ENGLISH in self.nlp_models:
            try:
                doc = self.nlp_models[Language.ENGLISH](query)
                for ent in doc.ents:
                    if ent.label_ not in context.entities:
                        context.entities[ent.label_] = []
                    context.entities[ent.label_].append(ent.text)
            except:
                pass
        
        # Clean old contexts
        current_time = datetime.now()
        expired = [sid for sid, ctx in self.contexts.items() 
                  if (current_time - ctx.last_activity).seconds > 3600]
        for sid in expired:
            del self.contexts[sid]
        
        return context
    
    async def resolve_follow_up_query(
        self,
        query: str,
        context: QueryContext
    ) -> str:
        """Resolve follow-up questions with context."""
        resolved_query = query
        
        # Simple pronoun resolution
        if context.previous_queries:
            last_query = context.previous_queries[-1]['query']
            
            # Check for follow-up indicators
            follow_up_words = ['it', 'they', 'this', 'that', 'those', 'these']
            query_lower = query.lower()
            
            for word in follow_up_words:
                if word in query_lower:
                    # Add context from previous query
                    if 'what about' in query_lower or 'how about' in query_lower:
                        resolved_query = f"{query} (context: {last_query})"
                        break
        
        return resolved_query
    
    def _categorize_query(self, query: str) -> str:
        """Categorize a query into predefined categories."""
        query_lower = query.lower()
        
        category_keywords = {
            "sales": ["sales", "revenue", "orders"],
            "inventory": ["inventory", "stock", "warehouse"],
            "customers": ["customer", "client", "user"],
            "financial": ["profit", "loss", "expense"],
            "operations": ["efficiency", "performance", "process"]
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                return category
        
        return "general"
    
    async def analyze_query_intent(self, query: str) -> Dict[str, Any]:
        """Analyze the intent and structure of a query."""
        intent = {
            "action": None,
            "subject": None,
            "timeframe": None,
            "filters": [],
            "aggregation": None,
            "comparison": None,
        }
        
        query_lower = query.lower()
        
        # Detect action
        action_keywords = {
            "show": ["show", "display", "get", "list"],
            "compare": ["compare", "versus", "vs"],
            "analyze": ["analyze", "analysis", "examine"],
            "forecast": ["forecast", "predict", "estimate"],
            "calculate": ["calculate", "compute", "total"]
        }
        
        for action, keywords in action_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                intent["action"] = action
                break
        
        # Detect subject
        intent["subject"] = self._categorize_query(query)
        
        # Detect timeframe using regex
        timeframe_patterns = [
            r'(last|this|next)\s+(day|week|month|quarter|year)',
            r'\d{4}-\d{2}-\d{2}',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)'
        ]
        
        for pattern in timeframe_patterns:
            match = re.search(pattern, query_lower)
            if match:
                intent["timeframe"] = match.group(0)
                break
        
        return intent


# Create a safe global instance
natural_language_enhancer = NaturalLanguageEnhancer()