"""
Intelligent Database Router Service
Automatically determines which database(s) to query based on question content analysis
"""

import re
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import UUID
import structlog
from fuzzywuzzy import fuzz
import spacy
from collections import defaultdict

from services.multi_database_coordinator import MultiDatabaseContext, DatabaseContext
from services.ai_intelligence.query_intent_classifier import QueryIntent, QueryIntentClassifier
from services.schema_cache_service import SchemaCacheService, DatabaseSchema
from shared.constants import DatabaseType

logger = structlog.get_logger()


class RoutingStrategy(Enum):
    """Database routing strategies"""
    SINGLE_DATABASE = "single_database"
    MULTI_DATABASE_JOIN = "multi_database_join"
    MULTI_DATABASE_UNION = "multi_database_union"
    FEDERATED_AGGREGATION = "federated_aggregation"
    BROADCAST_TO_ALL = "broadcast_to_all"


class ConfidenceLevel(Enum):
    """Confidence levels for database selection"""
    VERY_HIGH = 0.9  # Exact table/column match
    HIGH = 0.75      # Strong entity match
    MEDIUM = 0.5     # Partial match or pattern
    LOW = 0.25       # Weak signals
    NONE = 0.0       # No match


@dataclass
class EntityMatch:
    """Represents an entity matched in the query"""
    entity_text: str
    entity_type: str  # TABLE, COLUMN, BUSINESS_ENTITY, METRIC
    database_id: UUID
    database_name: str
    table_name: Optional[str] = None
    column_name: Optional[str] = None
    confidence: float = 0.0
    match_type: str = "exact"  # exact, fuzzy, pattern, semantic


@dataclass
class DatabaseSelection:
    """Result of database selection for a query"""
    connection_id: UUID
    database_name: str
    database_type: DatabaseType
    confidence: float
    reasoning: List[str]
    matched_entities: List[EntityMatch]
    estimated_data_size: Optional[int] = None
    is_primary: bool = True
    join_keys: List[str] = field(default_factory=list)


@dataclass
class RoutingDecision:
    """Complete routing decision for a query"""
    strategy: RoutingStrategy
    selected_databases: List[DatabaseSelection]
    requires_federation: bool
    confidence: float
    reasoning: str
    cross_database_joins: List[Dict[str, Any]] = field(default_factory=list)
    estimated_complexity: str = "simple"  # simple, moderate, complex
    fallback_database: Optional[DatabaseSelection] = None


class IntelligentDatabaseRouter:
    """
    Intelligently routes queries to appropriate database(s) based on:
    - Query content analysis
    - Entity recognition
    - Schema matching
    - Historical patterns
    - Intent classification
    """
    
    def __init__(self, schema_cache_service: SchemaCacheService = None):
        self.schema_cache_service = schema_cache_service or SchemaCacheService()
        self.intent_classifier = QueryIntentClassifier()
        
        # Initialize NLP model for entity recognition
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except:
            logger.warning("SpaCy model not found, using basic entity recognition")
            self.nlp = None
        
        # Entity mappings (can be configured or learned)
        self.entity_mappings = self._initialize_entity_mappings()
        
        # Common business terms to database mappings
        self.business_terms = self._initialize_business_terms()
        
        # Table name patterns
        self.table_patterns = self._initialize_table_patterns()
    
    def _initialize_entity_mappings(self) -> Dict[str, List[str]]:
        """Initialize common entity to database mappings"""
        return {
            # E-commerce entities (likely in Supabase)
            'customer': ['customers', 'users', 'clients', 'buyers'],
            'order': ['orders', 'purchases', 'transactions', 'sales'],
            'product': ['products', 'items', 'goods', 'merchandise'],
            'inventory': ['inventory', 'stock', 'warehouse'],
            'payment': ['payments', 'billing', 'invoices'],
            'cart': ['cart', 'basket', 'shopping_cart'],
            'review': ['reviews', 'ratings', 'feedback'],
            'supplier': ['suppliers', 'vendors', 'providers'],
            
            # Business/HR entities (likely in AdventureWorks)
            'employee': ['employees', 'staff', 'workers', 'personnel'],
            'department': ['departments', 'divisions', 'teams'],
            'salary': ['salaries', 'compensation', 'payroll'],
            'manager': ['managers', 'supervisors', 'leads'],
            
            # Analytics entities
            'revenue': ['revenue', 'income', 'earnings'],
            'metric': ['metrics', 'kpis', 'measures'],
            'performance': ['performance', 'efficiency', 'productivity']
        }
    
    def _initialize_business_terms(self) -> Dict[str, Set[str]]:
        """Initialize business term to table mappings"""
        return {
            'sales': {'orders', 'order_items', 'sales', 'transactions'},
            'customers': {'customers', 'users', 'clients'},
            'products': {'products', 'items', 'inventory'},
            'shipping': {'shipping_addresses', 'shipments', 'delivery'},
            'marketing': {'campaigns', 'promotions', 'coupons'},
            'finance': {'payments', 'invoices', 'billing'},
            'hr': {'employees', 'departments', 'payroll'},
            'analytics': {'metrics', 'reports', 'dashboards'}
        }
    
    def _initialize_table_patterns(self) -> List[re.Pattern]:
        """Initialize regex patterns for table detection"""
        return [
            re.compile(r'\b(?:from|join|table)\s+(\w+)', re.IGNORECASE),
            re.compile(r'(\w+)\.(\w+)', re.IGNORECASE),  # schema.table format
            re.compile(r'`(\w+)`', re.IGNORECASE),  # backtick quoted
            re.compile(r'"(\w+)"', re.IGNORECASE),  # double quoted
            re.compile(r'\[(\w+)\]', re.IGNORECASE),  # bracket quoted
        ]
    
    async def determine_target_databases(
        self,
        question: str,
        multi_db_context: MultiDatabaseContext,
        intent: Optional[QueryIntent] = None,
        user_hint: Optional[str] = None
    ) -> RoutingDecision:
        """
        Main method to determine which database(s) should be queried
        
        Args:
            question: The user's natural language question
            multi_db_context: Context of all available databases
            intent: Pre-classified query intent (optional)
            user_hint: Optional hint about which database to use
            
        Returns:
            RoutingDecision with selected database(s) and strategy
        """
        
        logger.info("🧠 Starting intelligent database routing",
                   question_preview=question[:100],
                   available_dbs=len(multi_db_context.database_contexts))
        
        # Step 1: Classify intent if not provided
        if not intent:
            intent_result = self.intent_classifier.classify_intent(question)
            intent = intent_result.primary_intent
        
        # Step 2: Extract entities and patterns from question
        entities = await self._extract_entities(question, multi_db_context)
        
        # Step 3: Match entities to databases using schemas
        database_matches = await self._match_entities_to_databases(
            entities, 
            multi_db_context,
            question
        )
        
        # Step 4: Score and rank databases
        scored_databases = self._score_database_matches(
            database_matches,
            intent,
            question
        )
        
        # Step 5: Determine routing strategy
        strategy = self._determine_routing_strategy(
            scored_databases,
            intent,
            question
        )
        
        # Step 6: Build final routing decision
        routing_decision = await self._build_routing_decision(
            scored_databases,
            strategy,
            multi_db_context,
            question
        )
        
        logger.info("✅ Database routing complete",
                   strategy=routing_decision.strategy.value,
                   selected_dbs=[db.database_name for db in routing_decision.selected_databases],
                   confidence=routing_decision.confidence)
        
        return routing_decision
    
    async def _extract_entities(
        self,
        question: str,
        context: MultiDatabaseContext
    ) -> List[EntityMatch]:
        """Extract potential database entities from the question"""
        
        entities = []
        question_lower = question.lower()
        
        # 1. Extract table names using patterns
        for pattern in self.table_patterns:
            matches = pattern.findall(question)
            for match in matches:
                table_name = match[1] if isinstance(match, tuple) else match
                entities.append(EntityMatch(
                    entity_text=table_name,
                    entity_type="TABLE",
                    database_id=UUID('00000000-0000-0000-0000-000000000000'),  # Placeholder
                    database_name="",
                    table_name=table_name,
                    confidence=ConfidenceLevel.VERY_HIGH.value,
                    match_type="pattern"
                ))
        
        # 2. Extract business entities
        for entity_type, variations in self.entity_mappings.items():
            for variation in variations:
                if variation in question_lower:
                    entities.append(EntityMatch(
                        entity_text=variation,
                        entity_type="BUSINESS_ENTITY",
                        database_id=UUID('00000000-0000-0000-0000-000000000000'),
                        database_name="",
                        table_name=variation,
                        confidence=ConfidenceLevel.HIGH.value,
                        match_type="entity"
                    ))
        
        # 3. Use NLP for named entity recognition if available
        if self.nlp:
            doc = self.nlp(question)
            for ent in doc.ents:
                if ent.label_ in ["ORG", "PRODUCT", "PERSON", "GPE"]:
                    entities.append(EntityMatch(
                        entity_text=ent.text,
                        entity_type=ent.label_,
                        database_id=UUID('00000000-0000-0000-0000-000000000000'),
                        database_name="",
                        confidence=ConfidenceLevel.MEDIUM.value,
                        match_type="nlp"
                    ))
        
        # 4. Extract potential column names (words before operators)
        column_patterns = [
            r'(\w+)\s*(?:=|>|<|>=|<=|!=|like|in)\s*',
            r'(?:sum|avg|count|max|min)\s*\(\s*(\w+)\s*\)',
            r'(?:order by|group by|where)\s+(\w+)',
        ]
        
        for pattern_str in column_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            matches = pattern.findall(question)
            for match in matches:
                entities.append(EntityMatch(
                    entity_text=match,
                    entity_type="COLUMN",
                    database_id=UUID('00000000-0000-0000-0000-000000000000'),
                    database_name="",
                    column_name=match,
                    confidence=ConfidenceLevel.MEDIUM.value,
                    match_type="pattern"
                ))
        
        logger.debug(f"Extracted {len(entities)} entities from question")
        return entities
    
    async def _match_entities_to_databases(
        self,
        entities: List[EntityMatch],
        context: MultiDatabaseContext,
        question: str
    ) -> Dict[UUID, List[EntityMatch]]:
        """Match extracted entities to specific databases using schemas"""
        
        database_matches = defaultdict(list)
        
        for db_ctx in context.database_contexts:
            if not db_ctx.is_active:
                continue
            
            # Get cached schema for this database
            try:
                schema = await self.schema_cache_service.get_or_discover_schema(db_ctx.connection_id)
                if not schema:
                    logger.warning(f"No schema found for {db_ctx.database_name}")
                    continue
                
                # Match entities against this database's schema
                for entity in entities:
                    match_score = await self._match_entity_to_schema(
                        entity,
                        schema,
                        db_ctx
                    )
                    
                    if match_score > 0:
                        # Create a new entity match with database info
                        matched_entity = EntityMatch(
                            entity_text=entity.entity_text,
                            entity_type=entity.entity_type,
                            database_id=db_ctx.connection_id,
                            database_name=db_ctx.connection_name,
                            table_name=entity.table_name,
                            column_name=entity.column_name,
                            confidence=match_score,
                            match_type=entity.match_type
                        )
                        database_matches[db_ctx.connection_id].append(matched_entity)
                
            except Exception as e:
                logger.error(f"Error matching entities for {db_ctx.database_name}: {e}")
                continue
        
        return database_matches
    
    async def _match_entity_to_schema(
        self,
        entity: EntityMatch,
        schema: DatabaseSchema,
        db_context: DatabaseContext
    ) -> float:
        """Match a single entity against a database schema"""
        
        best_score = 0.0
        
        # Check all schemas and tables
        for schema_name, tables in schema.schemas.items():
            for table in tables:
                # Direct table name match
                if entity.entity_type in ["TABLE", "BUSINESS_ENTITY"]:
                    if entity.entity_text.lower() == table.table_name.lower():
                        return ConfidenceLevel.VERY_HIGH.value
                    
                    # Fuzzy match table names
                    similarity = fuzz.ratio(entity.entity_text.lower(), table.table_name.lower())
                    if similarity > 80:
                        best_score = max(best_score, similarity / 100 * ConfidenceLevel.HIGH.value)
                
                # Column name match
                if entity.entity_type == "COLUMN":
                    for column in table.columns:
                        if entity.entity_text.lower() == column.name.lower():
                            return ConfidenceLevel.HIGH.value
                        
                        # Fuzzy match column names
                        similarity = fuzz.ratio(entity.entity_text.lower(), column.name.lower())
                        if similarity > 70:
                            best_score = max(best_score, similarity / 100 * ConfidenceLevel.MEDIUM.value)
        
        return best_score
    
    def _score_database_matches(
        self,
        database_matches: Dict[UUID, List[EntityMatch]],
        intent: QueryIntent,
        question: str
    ) -> List[DatabaseSelection]:
        """Score and rank databases based on matches"""
        
        scored_databases = []
        
        for db_id, matches in database_matches.items():
            if not matches:
                continue
            
            # Calculate aggregate confidence
            total_confidence = sum(m.confidence for m in matches)
            avg_confidence = total_confidence / len(matches)
            
            # Boost score based on match count
            match_bonus = min(len(matches) * 0.1, 0.5)
            final_confidence = min(avg_confidence + match_bonus, 1.0)
            
            # Build reasoning
            reasoning = []
            for match in matches:
                reasoning.append(
                    f"Found {match.entity_type.lower()} '{match.entity_text}' "
                    f"(confidence: {match.confidence:.2f})"
                )
            
            # Create database selection
            # Need to get database info from context
            selection = DatabaseSelection(
                connection_id=db_id,
                database_name="",  # Will be filled from context
                database_type=DatabaseType.POSTGRESQL,  # Will be filled from context
                confidence=final_confidence,
                reasoning=reasoning,
                matched_entities=matches
            )
            
            scored_databases.append(selection)
        
        # Sort by confidence
        scored_databases.sort(key=lambda x: x.confidence, reverse=True)
        
        return scored_databases
    
    def _determine_routing_strategy(
        self,
        scored_databases: List[DatabaseSelection],
        intent: QueryIntent,
        question: str
    ) -> RoutingStrategy:
        """Determine the appropriate routing strategy"""
        
        if not scored_databases:
            return RoutingStrategy.SINGLE_DATABASE  # Default to first available
        
        # Single high-confidence match
        if len(scored_databases) == 1 or (
            len(scored_databases) > 1 and 
            scored_databases[0].confidence > 0.8 and
            scored_databases[0].confidence - scored_databases[1].confidence > 0.3
        ):
            return RoutingStrategy.SINGLE_DATABASE
        
        # Multiple databases with similar confidence
        if len(scored_databases) > 1:
            # Check for join keywords
            join_keywords = ['compare', 'between', 'across', 'combine', 'merge', 'together']
            if any(keyword in question.lower() for keyword in join_keywords):
                return RoutingStrategy.MULTI_DATABASE_JOIN
            
            # Check for aggregation across databases
            if intent in [QueryIntent.AGGREGATION, QueryIntent.REPORTING]:
                return RoutingStrategy.FEDERATED_AGGREGATION
            
            # Union-type queries
            union_keywords = ['all', 'total', 'combined', 'overall']
            if any(keyword in question.lower() for keyword in union_keywords):
                return RoutingStrategy.MULTI_DATABASE_UNION
        
        # Default to single database
        return RoutingStrategy.SINGLE_DATABASE
    
    async def _build_routing_decision(
        self,
        scored_databases: List[DatabaseSelection],
        strategy: RoutingStrategy,
        context: MultiDatabaseContext,
        question: str
    ) -> RoutingDecision:
        """Build the final routing decision"""
        
        # Fill in database details from context
        for selection in scored_databases:
            for db_ctx in context.database_contexts:
                if db_ctx.connection_id == selection.connection_id:
                    selection.database_name = db_ctx.connection_name
                    selection.database_type = db_ctx.database_type
                    break
        
        # Determine which databases to use based on strategy
        selected_databases = []
        
        if strategy == RoutingStrategy.SINGLE_DATABASE:
            if scored_databases:
                selected_databases = [scored_databases[0]]
            else:
                # No matches found, use first active database as fallback
                for db_ctx in context.database_contexts:
                    if db_ctx.is_active:
                        selected_databases = [DatabaseSelection(
                            connection_id=db_ctx.connection_id,
                            database_name=db_ctx.connection_name,
                            database_type=db_ctx.database_type,
                            confidence=ConfidenceLevel.LOW.value,
                            reasoning=["No specific matches found, using default database"],
                            matched_entities=[]
                        )]
                        break
        
        elif strategy in [RoutingStrategy.MULTI_DATABASE_JOIN, 
                         RoutingStrategy.MULTI_DATABASE_UNION,
                         RoutingStrategy.FEDERATED_AGGREGATION]:
            # Use all databases with reasonable confidence
            selected_databases = [db for db in scored_databases if db.confidence > 0.3]
            
            # Identify join keys if needed
            if strategy == RoutingStrategy.MULTI_DATABASE_JOIN:
                selected_databases = await self._identify_join_keys(selected_databases, context)
        
        elif strategy == RoutingStrategy.BROADCAST_TO_ALL:
            # Query all active databases
            selected_databases = []
            for db_ctx in context.database_contexts:
                if db_ctx.is_active:
                    selected_databases.append(DatabaseSelection(
                        connection_id=db_ctx.connection_id,
                        database_name=db_ctx.connection_name,
                        database_type=db_ctx.database_type,
                        confidence=ConfidenceLevel.MEDIUM.value,
                        reasoning=["Broadcasting query to all databases"],
                        matched_entities=[]
                    ))
        
        # Build final decision
        requires_federation = len(selected_databases) > 1
        
        # Calculate overall confidence
        if selected_databases:
            overall_confidence = max(db.confidence for db in selected_databases)
        else:
            overall_confidence = ConfidenceLevel.NONE.value
        
        # Determine complexity
        complexity = "simple"
        if requires_federation:
            complexity = "complex" if strategy == RoutingStrategy.MULTI_DATABASE_JOIN else "moderate"
        
        # Build reasoning message
        reasoning_parts = []
        if selected_databases:
            reasoning_parts.append(f"Selected {len(selected_databases)} database(s)")
            reasoning_parts.append(f"Strategy: {strategy.value}")
            if requires_federation:
                reasoning_parts.append("Federation required for cross-database query")
        else:
            reasoning_parts.append("No specific database matches found")
        
        reasoning = ". ".join(reasoning_parts)
        
        return RoutingDecision(
            strategy=strategy,
            selected_databases=selected_databases,
            requires_federation=requires_federation,
            confidence=overall_confidence,
            reasoning=reasoning,
            estimated_complexity=complexity
        )
    
    async def _identify_join_keys(
        self,
        databases: List[DatabaseSelection],
        context: MultiDatabaseContext
    ) -> List[DatabaseSelection]:
        """Identify potential join keys between databases"""
        
        # Look for common column names that could be join keys
        common_join_columns = [
            'id', 'user_id', 'customer_id', 'product_id', 'order_id',
            'employee_id', 'department_id', 'account_id', 'tenant_id'
        ]
        
        for i, db1 in enumerate(databases):
            potential_joins = []
            
            # Get schema for this database
            schema1 = await self.schema_cache_service.get_or_discover_schema(db1.connection_id)
            if not schema1:
                continue
            
            # Check for common columns with other databases
            for j, db2 in enumerate(databases):
                if i >= j:  # Skip self and already processed pairs
                    continue
                
                schema2 = await self.schema_cache_service.get_or_discover_schema(db2.connection_id)
                if not schema2:
                    continue
                
                # Find common columns
                for schema_name1, tables1 in schema1.schemas.items():
                    for table1 in tables1:
                        columns1 = {col.name.lower() for col in table1.columns}
                        
                        for schema_name2, tables2 in schema2.schemas.items():
                            for table2 in tables2:
                                columns2 = {col.name.lower() for col in table2.columns}
                                
                                # Find intersection
                                common_cols = columns1.intersection(columns2)
                                join_candidates = [col for col in common_cols 
                                                 if col in common_join_columns]
                                
                                if join_candidates:
                                    potential_joins.extend(join_candidates)
            
            # Add unique join keys to the database selection
            db1.join_keys = list(set(potential_joins))
        
        return databases
    
    def get_fallback_database(
        self,
        context: MultiDatabaseContext
    ) -> Optional[DatabaseSelection]:
        """Get a fallback database when no matches are found"""
        
        # Prefer databases in this order:
        # 1. Database with most tables
        # 2. Most recently used
        # 3. First active database
        
        if not context.database_contexts:
            return None
        
        # Sort by table count
        sorted_dbs = sorted(
            [db for db in context.database_contexts if db.is_active],
            key=lambda x: x.table_count,
            reverse=True
        )
        
        if sorted_dbs:
            best_db = sorted_dbs[0]
            return DatabaseSelection(
                connection_id=best_db.connection_id,
                database_name=best_db.connection_name,
                database_type=best_db.database_type,
                confidence=ConfidenceLevel.LOW.value,
                reasoning=["Fallback to database with most tables"],
                matched_entities=[]
            )
        
        return None