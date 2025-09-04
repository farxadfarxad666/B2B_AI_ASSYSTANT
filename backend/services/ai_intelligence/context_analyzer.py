import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
import json
import re
from collections import defaultdict, Counter
import networkx as nx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
import spacy
import asyncio
from enum import Enum
import structlog

logger = structlog.get_logger()

class ContextType(Enum):
    BUSINESS = "business"
    TECHNICAL = "technical"
    TEMPORAL = "temporal"
    BEHAVIORAL = "behavioral"
    SEMANTIC = "semantic"

class ContextAnalyzer:
    """
    Advanced context analyzer with pattern recognition and semantic understanding.
    Uses NLP and graph analysis to understand query context and business domain.
    """
    
    def __init__(self):
        self.nlp = self._initialize_nlp()
        self.context_graph = nx.DiGraph()
        self.domain_knowledge = self._initialize_domain_knowledge()
        self.pattern_memory = defaultdict(list)
        self.semantic_cache = {}
        self.entity_relationships = defaultdict(set)
        self.behavioral_patterns = defaultdict(lambda: {'count': 0, 'patterns': []})
        self.context_history = []
        self.industry_models = self._initialize_industry_models()
        
    def _initialize_nlp(self):
        """Initialize NLP model with custom entities"""
        # In production, load spacy model: spacy.load("en_core_web_lg")
        # For now, simulate with a mock
        class MockNLP:
            def __call__(self, text):
                class Doc:
                    def __init__(self, text):
                        self.text = text
                        self.ents = self._extract_entities(text)
                        self.noun_chunks = self._extract_chunks(text)
                    
                    def _extract_entities(self, text):
                        entities = []
                        # Simulate entity extraction
                        if 'customer' in text.lower():
                            entities.append(type('Entity', (), {'text': 'customer', 'label_': 'BUSINESS_ENTITY'}))
                        if 'revenue' in text.lower():
                            entities.append(type('Entity', (), {'text': 'revenue', 'label_': 'METRIC'}))
                        if 'last month' in text.lower():
                            entities.append(type('Entity', (), {'text': 'last month', 'label_': 'TIME'}))
                        return entities
                    
                    def _extract_chunks(self, text):
                        # Simulate noun chunk extraction
                        chunks = []
                        if 'total revenue' in text.lower():
                            chunks.append(type('Chunk', (), {'text': 'total revenue'}))
                        return chunks
                
                return Doc(text)
        
        return MockNLP()
    
    def _initialize_domain_knowledge(self) -> Dict:
        """Initialize domain-specific knowledge base"""
        return {
            'metrics': {
                'revenue': {
                    'type': 'financial',
                    'aggregations': ['sum', 'avg', 'growth_rate'],
                    'related': ['sales', 'income', 'earnings'],
                    'formulas': {
                        'growth_rate': '(current - previous) / previous * 100',
                        'run_rate': 'current_period * periods_per_year'
                    }
                },
                'churn_rate': {
                    'type': 'customer',
                    'aggregations': ['percentage', 'cohort'],
                    'related': ['retention', 'attrition'],
                    'formulas': {
                        'monthly': 'lost_customers / total_customers * 100',
                        'annual': '1 - (1 - monthly_churn) ^ 12'
                    }
                },
                'inventory_turnover': {
                    'type': 'operational',
                    'aggregations': ['ratio', 'days'],
                    'related': ['stock', 'supply_chain'],
                    'formulas': {
                        'ratio': 'cost_of_goods_sold / average_inventory',
                        'days': '365 / inventory_turnover_ratio'
                    }
                }
            },
            'entities': {
                'customer': {
                    'attributes': ['id', 'name', 'segment', 'lifetime_value', 'acquisition_date'],
                    'metrics': ['orders', 'revenue', 'retention', 'satisfaction'],
                    'relationships': ['orders', 'products', 'support_tickets']
                },
                'product': {
                    'attributes': ['id', 'name', 'category', 'price', 'cost'],
                    'metrics': ['sales', 'revenue', 'margin', 'inventory'],
                    'relationships': ['orders', 'customers', 'suppliers']
                },
                'order': {
                    'attributes': ['id', 'date', 'status', 'total', 'customer_id'],
                    'metrics': ['count', 'value', 'items', 'fulfillment_time'],
                    'relationships': ['customer', 'products', 'shipments']
                }
            },
            'time_grains': {
                'hourly': {'sql': "DATE_TRUNC('hour', {col})", 'display': 'HH:00'},
                'daily': {'sql': "DATE({col})", 'display': 'YYYY-MM-DD'},
                'weekly': {'sql': "DATE_TRUNC('week', {col})", 'display': 'Week of YYYY-MM-DD'},
                'monthly': {'sql': "DATE_TRUNC('month', {col})", 'display': 'YYYY-MM'},
                'quarterly': {'sql': "DATE_TRUNC('quarter', {col})", 'display': 'YYYY Q#'},
                'yearly': {'sql': "DATE_TRUNC('year', {col})", 'display': 'YYYY'}
            }
        }
    
    def _initialize_industry_models(self) -> Dict:
        """Initialize industry-specific models and patterns"""
        return {
            'ecommerce': {
                'key_metrics': ['conversion_rate', 'cart_abandonment', 'aov', 'ltv'],
                'patterns': {
                    'seasonal': {'black_friday': 11, 'christmas': 12, 'back_to_school': 8},
                    'weekly': {'peak_days': ['friday', 'saturday'], 'low_days': ['tuesday']},
                    'hourly': {'peak_hours': [19, 20, 21], 'low_hours': [3, 4, 5]}
                }
            },
            'saas': {
                'key_metrics': ['mrr', 'arr', 'churn', 'cac', 'ltv_cac_ratio'],
                'patterns': {
                    'billing': {'cycles': [1, 12], 'renewal_patterns': 'end_of_month'},
                    'usage': {'peak_days': ['monday', 'tuesday'], 'low_days': ['saturday', 'sunday']}
                }
            },
            'manufacturing': {
                'key_metrics': ['oee', 'yield', 'cycle_time', 'defect_rate'],
                'patterns': {
                    'production': {'shifts': [3], 'maintenance_windows': 'sunday'},
                    'quality': {'inspection_points': ['incoming', 'in_process', 'final']}
                }
            }
        }
    
    async def analyze_context(self, query: str, metadata: Dict) -> Dict[str, Any]:
        """
        Perform comprehensive context analysis on a query
        """
        logger.info("📊 Context analysis starting", query_preview=query[:50])
        context = {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'types': [],
            'entities': {},
            'intent': {},
            'domain': {},
            'temporal': {},
            'semantic': {},
            'recommendations': [],
            'confidence': 0
        }
        
        # Extract entities and relationships
        logger.debug("Extracting entities...")
        context['entities'] = await self._extract_entities(query)
        
        # Analyze intent
        logger.debug("Analyzing intent...")
        context['intent'] = await self._analyze_intent(query, context['entities'])
        
        # Detect domain context
        logger.debug("Detecting domain context...")
        context['domain'] = await self._detect_domain_context(query, metadata)
        
        # Analyze temporal context
        logger.debug("Analyzing temporal context...")
        context['temporal'] = await self._analyze_temporal_context(query)
        
        # Perform semantic analysis
        logger.debug("Performing semantic analysis...")
        context['semantic'] = await self._semantic_analysis(query)
        
        # Identify context types (convert enums to strings for JSON serialization)
        context['types'] = [ct.value for ct in self._identify_context_types(context)]
        
        # Generate recommendations
        context['recommendations'] = await self._generate_recommendations(context)
        
        # Calculate confidence
        context['confidence'] = self._calculate_confidence(context)
        
        # Update context graph
        self._update_context_graph(context)
        
        # Store in history
        self.context_history.append(context)
        if len(self.context_history) > 1000:
            self.context_history = self.context_history[-1000:]
        
        logger.info("✅ Context analysis complete", 
                   confidence=context['confidence'],
                   entity_count=len(context['entities']),
                   intent_type=context['intent'].get('type'))
        
        return context
    
    async def _extract_entities(self, query: str) -> Dict:
        """Extract business entities and their relationships"""
        doc = self.nlp(query)
        entities = {
            'business_entities': [],
            'metrics': [],
            'time_references': [],
            'conditions': [],
            'relationships': []
        }
        
        # Extract named entities
        for ent in doc.ents:
            if ent.label_ == 'BUSINESS_ENTITY':
                entities['business_entities'].append({
                    'text': ent.text,
                    'type': self._classify_entity(ent.text),
                    'confidence': 0.85
                })
            elif ent.label_ == 'METRIC':
                entities['metrics'].append({
                    'text': ent.text,
                    'type': self._classify_metric(ent.text),
                    'unit': self._infer_unit(ent.text)
                })
            elif ent.label_ == 'TIME':
                entities['time_references'].append({
                    'text': ent.text,
                    'parsed': self._parse_time_reference(ent.text),
                    'grain': self._infer_time_grain(ent.text)
                })
        
        # Extract relationships
        relationships = self._extract_relationships(query)
        entities['relationships'] = relationships
        
        # Extract conditions
        conditions = self._extract_conditions(query)
        entities['conditions'] = conditions
        
        return entities
    
    async def _analyze_intent(self, query: str, entities: Dict) -> Dict:
        """Analyze user intent from query"""
        intent = {
            'primary': None,
            'secondary': [],
            'action': None,
            'target': None,
            'confidence': 0
        }
        
        query_lower = query.lower()
        
        # Detect primary intent
        if any(word in query_lower for word in ['total', 'sum', 'aggregate', 'count']):
            intent['primary'] = 'aggregation'
            intent['action'] = 'aggregate'
        elif any(word in query_lower for word in ['compare', 'versus', 'difference', 'vs']):
            intent['primary'] = 'comparison'
            intent['action'] = 'compare'
        elif any(word in query_lower for word in ['trend', 'over time', 'growth', 'change']):
            intent['primary'] = 'trend_analysis'
            intent['action'] = 'analyze_trend'
        elif any(word in query_lower for word in ['top', 'best', 'worst', 'rank']):
            intent['primary'] = 'ranking'
            intent['action'] = 'rank'
        elif any(word in query_lower for word in ['predict', 'forecast', 'will', 'expected']):
            intent['primary'] = 'prediction'
            intent['action'] = 'predict'
        elif any(word in query_lower for word in ['anomaly', 'unusual', 'outlier', 'strange']):
            intent['primary'] = 'anomaly_detection'
            intent['action'] = 'detect_anomaly'
        else:
            intent['primary'] = 'exploration'
            intent['action'] = 'explore'
        
        # Detect secondary intents
        if 'by' in query_lower:
            intent['secondary'].append('grouping')
        if 'filter' in query_lower or 'where' in query_lower:
            intent['secondary'].append('filtering')
        if 'sort' in query_lower or 'order' in query_lower:
            intent['secondary'].append('sorting')
        
        # Identify target
        if entities['metrics']:
            intent['target'] = entities['metrics'][0]['text']
        elif entities['business_entities']:
            intent['target'] = entities['business_entities'][0]['text']
        
        intent['confidence'] = 0.75 if intent['primary'] else 0.5
        
        return intent
    
    async def _detect_domain_context(self, query: str, metadata: Dict) -> Dict:
        """Detect business domain context"""
        domain = {
            'industry': None,
            'department': None,
            'use_case': None,
            'kpis': [],
            'business_rules': []
        }
        
        # Detect industry
        query_lower = query.lower()
        if any(word in query_lower for word in ['customer', 'order', 'product', 'cart']):
            domain['industry'] = 'ecommerce'
        elif any(word in query_lower for word in ['subscription', 'mrr', 'churn', 'retention']):
            domain['industry'] = 'saas'
        elif any(word in query_lower for word in ['production', 'manufacturing', 'defect', 'yield']):
            domain['industry'] = 'manufacturing'
        
        # Detect department
        if any(word in query_lower for word in ['sales', 'revenue', 'pipeline']):
            domain['department'] = 'sales'
        elif any(word in query_lower for word in ['marketing', 'campaign', 'lead']):
            domain['department'] = 'marketing'
        elif any(word in query_lower for word in ['support', 'ticket', 'issue']):
            domain['department'] = 'support'
        
        # Detect use case
        if 'report' in query_lower:
            domain['use_case'] = 'reporting'
        elif 'dashboard' in query_lower:
            domain['use_case'] = 'dashboarding'
        elif 'alert' in query_lower or 'monitor' in query_lower:
            domain['use_case'] = 'monitoring'
        
        # Get relevant KPIs
        if domain['industry'] in self.industry_models:
            domain['kpis'] = self.industry_models[domain['industry']]['key_metrics']
        
        # Apply business rules
        domain['business_rules'] = self._get_business_rules(domain['industry'], domain['department'])
        
        return domain
    
    async def _analyze_temporal_context(self, query: str) -> Dict:
        """Analyze temporal aspects of the query"""
        temporal = {
            'has_time_element': False,
            'time_range': None,
            'granularity': None,
            'comparison_period': None,
            'seasonality': None,
            'relative_time': []
        }
        
        query_lower = query.lower()
        
        # Detect time elements
        time_patterns = {
            'last_n_days': r'last (\d+) days?',
            'last_n_months': r'last (\d+) months?',
            'yesterday': r'yesterday',
            'today': r'today',
            'this_week': r'this week',
            'this_month': r'this month',
            'this_year': r'this year',
            'ytd': r'year to date|ytd',
            'mtd': r'month to date|mtd'
        }
        
        for pattern_name, pattern in time_patterns.items():
            match = re.search(pattern, query_lower)
            if match:
                temporal['has_time_element'] = True
                temporal['relative_time'].append({
                    'type': pattern_name,
                    'value': match.group(1) if match.groups() else None
                })
        
        # Detect granularity
        if any(word in query_lower for word in ['daily', 'per day', 'by day']):
            temporal['granularity'] = 'daily'
        elif any(word in query_lower for word in ['weekly', 'per week', 'by week']):
            temporal['granularity'] = 'weekly'
        elif any(word in query_lower for word in ['monthly', 'per month', 'by month']):
            temporal['granularity'] = 'monthly'
        elif any(word in query_lower for word in ['yearly', 'per year', 'by year']):
            temporal['granularity'] = 'yearly'
        
        # Detect comparison periods
        if 'compared to' in query_lower or 'vs' in query_lower:
            temporal['comparison_period'] = self._extract_comparison_period(query_lower)
        
        # Detect seasonality hints
        if any(word in query_lower for word in ['seasonal', 'holiday', 'peak']):
            temporal['seasonality'] = 'expected'
        
        return temporal
    
    async def _semantic_analysis(self, query: str) -> Dict:
        """Perform semantic analysis of the query"""
        semantic = {
            'topics': [],
            'sentiment': None,
            'complexity': None,
            'ambiguity': [],
            'synonyms': {}
        }
        
        # Extract topics using TF-IDF
        words = query.lower().split()
        word_freq = Counter(words)
        semantic['topics'] = [word for word, count in word_freq.most_common(5) 
                             if word not in ['the', 'a', 'an', 'and', 'or', 'in', 'on', 'at']]
        
        # Analyze complexity
        semantic['complexity'] = self._calculate_complexity(query)
        
        # Detect ambiguity
        ambiguous_terms = self._detect_ambiguous_terms(query)
        semantic['ambiguity'] = ambiguous_terms
        
        # Find synonyms for key terms
        for topic in semantic['topics']:
            semantic['synonyms'][topic] = self._get_synonyms(topic)
        
        return semantic
    
    def _identify_context_types(self, context: Dict) -> List[ContextType]:
        """Identify the types of context present"""
        types = []
        
        if context['domain'].get('industry') or context['domain'].get('department'):
            types.append(ContextType.BUSINESS)
        
        if context['entities'].get('metrics') or context['entities'].get('conditions'):
            types.append(ContextType.TECHNICAL)
        
        if context['temporal']['has_time_element']:
            types.append(ContextType.TEMPORAL)
        
        if len(self.context_history) > 10:
            types.append(ContextType.BEHAVIORAL)
        
        if context['semantic'].get('topics'):
            types.append(ContextType.SEMANTIC)
        
        return types
    
    async def _generate_recommendations(self, context: Dict) -> List[Dict]:
        """Generate context-aware recommendations"""
        recommendations = []
        
        # Time-based recommendations
        if context['temporal']['has_time_element'] and not context['temporal']['granularity']:
            recommendations.append({
                'type': 'granularity',
                'suggestion': 'Consider specifying time granularity (daily, weekly, monthly)',
                'impact': 'Clearer time-series analysis'
            })
        
        # Metric recommendations
        if context['intent']['primary'] == 'comparison' and len(context['entities']['metrics']) < 2:
            recommendations.append({
                'type': 'metrics',
                'suggestion': 'Add comparison metrics for better insights',
                'impact': 'More comprehensive comparison'
            })
        
        # Domain-specific recommendations
        if context['domain']['industry'] == 'ecommerce' and 'conversion' not in str(context['entities']):
            recommendations.append({
                'type': 'kpi',
                'suggestion': 'Consider including conversion rate for e-commerce analysis',
                'impact': 'Better understanding of customer behavior'
            })
        
        # Ambiguity recommendations
        if context['semantic']['ambiguity']:
            for term in context['semantic']['ambiguity']:
                recommendations.append({
                    'type': 'clarification',
                    'suggestion': f"Clarify '{term['term']}' - could mean {', '.join(term['possibilities'])}",
                    'impact': 'More accurate query results'
                })
        
        return recommendations
    
    def _calculate_confidence(self, context: Dict) -> float:
        """Calculate confidence score for context analysis"""
        score = 0.5  # Base score
        
        # Boost for clear intent
        if context['intent']['primary']:
            score += 0.15
        
        # Boost for identified entities
        if context['entities']['business_entities']:
            score += 0.1
        if context['entities']['metrics']:
            score += 0.1
        
        # Boost for domain detection
        if context['domain']['industry']:
            score += 0.1
        
        # Reduce for ambiguity
        score -= len(context['semantic']['ambiguity']) * 0.05
        
        return min(1.0, max(0.0, score))
    
    def _update_context_graph(self, context: Dict):
        """Update the context graph with new relationships"""
        # Add nodes for entities
        for entity in context['entities']['business_entities']:
            self.context_graph.add_node(entity['text'], type='entity')
        
        for metric in context['entities']['metrics']:
            self.context_graph.add_node(metric['text'], type='metric')
        
        # Add edges for relationships
        for rel in context['entities']['relationships']:
            if 'source' in rel and 'target' in rel:
                self.context_graph.add_edge(
                    rel['source'], 
                    rel['target'], 
                    relationship=rel.get('type', 'related')
                )
    
    def _classify_entity(self, text: str) -> str:
        """Classify business entity type"""
        text_lower = text.lower()
        if 'customer' in text_lower or 'client' in text_lower:
            return 'customer'
        elif 'product' in text_lower or 'item' in text_lower:
            return 'product'
        elif 'order' in text_lower or 'transaction' in text_lower:
            return 'transaction'
        return 'general'
    
    def _classify_metric(self, text: str) -> str:
        """Classify metric type"""
        text_lower = text.lower()
        if any(word in text_lower for word in ['revenue', 'sales', 'income']):
            return 'financial'
        elif any(word in text_lower for word in ['count', 'number', 'quantity']):
            return 'count'
        elif any(word in text_lower for word in ['rate', 'percentage', 'ratio']):
            return 'rate'
        return 'general'
    
    def _infer_unit(self, text: str) -> Optional[str]:
        """Infer unit of measurement"""
        if '$' in text or any(word in text.lower() for word in ['dollar', 'revenue', 'cost']):
            return 'currency'
        elif '%' in text or 'percent' in text.lower():
            return 'percentage'
        elif any(word in text.lower() for word in ['count', 'number']):
            return 'count'
        return None
    
    def _parse_time_reference(self, text: str) -> Dict:
        """Parse time reference into structured format"""
        # Simplified parsing - in production use dateutil or similar
        return {
            'original': text,
            'type': 'relative' if 'last' in text.lower() else 'absolute',
            'parsed': datetime.now().isoformat()
        }
    
    def _infer_time_grain(self, text: str) -> str:
        """Infer time granularity from text"""
        text_lower = text.lower()
        if 'day' in text_lower:
            return 'daily'
        elif 'week' in text_lower:
            return 'weekly'
        elif 'month' in text_lower:
            return 'monthly'
        elif 'year' in text_lower:
            return 'yearly'
        return 'unknown'
    
    def _extract_relationships(self, query: str) -> List[Dict]:
        """Extract entity relationships from query"""
        relationships = []
        # Simplified extraction - in production use dependency parsing
        if 'customer' in query.lower() and 'order' in query.lower():
            relationships.append({
                'source': 'customer',
                'target': 'order',
                'type': 'has_many'
            })
        return relationships
    
    def _extract_conditions(self, query: str) -> List[Dict]:
        """Extract filter conditions from query"""
        conditions = []
        # Simplified extraction
        pattern = r'where\s+(\w+)\s*(=|>|<|>=|<=)\s*([^\s]+)'
        matches = re.findall(pattern, query.lower())
        for match in matches:
            conditions.append({
                'field': match[0],
                'operator': match[1],
                'value': match[2]
            })
        return conditions
    
    def _extract_comparison_period(self, query: str) -> str:
        """Extract comparison period from query"""
        if 'last year' in query:
            return 'year_over_year'
        elif 'last month' in query:
            return 'month_over_month'
        elif 'last week' in query:
            return 'week_over_week'
        return 'previous_period'
    
    def _calculate_complexity(self, query: str) -> str:
        """Calculate query complexity"""
        word_count = len(query.split())
        if word_count < 10:
            return 'simple'
        elif word_count < 25:
            return 'moderate'
        else:
            return 'complex'
    
    def _detect_ambiguous_terms(self, query: str) -> List[Dict]:
        """Detect potentially ambiguous terms"""
        ambiguous = []
        ambiguous_dict = {
            'sales': ['revenue', 'units_sold', 'transactions'],
            'users': ['active_users', 'registered_users', 'unique_visitors'],
            'performance': ['speed', 'accuracy', 'revenue', 'efficiency']
        }
        
        query_lower = query.lower()
        for term, possibilities in ambiguous_dict.items():
            if term in query_lower:
                ambiguous.append({
                    'term': term,
                    'possibilities': possibilities
                })
        
        return ambiguous
    
    def _get_synonyms(self, word: str) -> List[str]:
        """Get synonyms for a word"""
        synonym_dict = {
            'revenue': ['income', 'sales', 'earnings'],
            'customer': ['client', 'user', 'buyer'],
            'product': ['item', 'sku', 'merchandise']
        }
        return synonym_dict.get(word, [])
    
    def _get_business_rules(self, industry: str, department: str) -> List[Dict]:
        """Get applicable business rules"""
        rules = []
        
        if industry == 'ecommerce' and department == 'sales':
            rules.append({
                'rule': 'Exclude test orders',
                'condition': "status != 'test'",
                'priority': 'high'
            })
        
        return rules
    
    async def get_context_suggestions(self, partial_query: str) -> List[str]:
        """Get context-aware query suggestions"""
        suggestions = []
        
        # Use context history to suggest completions
        similar_contexts = self._find_similar_contexts(partial_query)
        
        for ctx in similar_contexts[:5]:
            suggestions.append(ctx['query'])
        
        return suggestions
    
    def _find_similar_contexts(self, query: str) -> List[Dict]:
        """Find similar contexts from history"""
        if not self.context_history:
            return []
        
        # Simple similarity based on common words
        query_words = set(query.lower().split())
        similarities = []
        
        for ctx in self.context_history:
            ctx_words = set(ctx['query'].lower().split())
            similarity = len(query_words & ctx_words) / max(len(query_words), 1)
            similarities.append((similarity, ctx))
        
        similarities.sort(reverse=True, key=lambda x: x[0])
        return [ctx for _, ctx in similarities[:10]]