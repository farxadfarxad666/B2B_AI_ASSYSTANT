"""
Dynamic Pattern Learning Engine - NO hardcoded templates
Learns SQL patterns dynamically from actual usage
"""
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime, timedelta
from uuid import UUID
import asyncio
import re
import json
from collections import defaultdict
import asyncpg
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import structlog

logger = structlog.get_logger()


class DynamicPatternEngine:
    """Completely dynamic SQL pattern learning - NO hardcoded templates"""
    
    def __init__(self, learning_db_url: str):
        self.learning_db_url = learning_db_url
        self.pool = None
        
        # Dynamic pattern storage - learned from actual queries
        self.learned_patterns = defaultdict(lambda: defaultdict(list))
        
        # Pattern components discovered from usage
        self.discovered_aggregations = defaultdict(set)
        self.discovered_joins = defaultdict(set)
        self.discovered_filters = defaultdict(set)
        self.discovered_groupings = defaultdict(set)
        
        # Similarity engine for finding related patterns
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            stop_words='english',
            max_features=1000
        )
        
    async def initialize(self):
        """Initialize connection pool and load learned patterns"""
        self.pool = await asyncpg.create_pool(
            self.learning_db_url,
            min_size=2,
            max_size=10
        )
        await self.load_learned_patterns()
    
    async def learn_from_query(
        self,
        tenant_id: UUID,
        natural_query: str,
        generated_sql: str,
        success: bool,
        execution_time: float,
        result_count: int,
        user_rating: Optional[int] = None
    ):
        """Learn patterns dynamically from every successful query"""
        if not success:
            return
        
        # Extract pattern components from the SQL
        components = self.extract_sql_components(generated_sql)
        
        # Calculate pattern score based on success metrics
        score = self.calculate_pattern_score(
            success=success,
            execution_time=execution_time,
            result_count=result_count,
            user_rating=user_rating
        )
        
        # Store the learned pattern
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO dynamic_patterns (
                    tenant_id, pattern_hash, natural_template,
                    sql_structure, components, score,
                    usage_count, last_used
                ) VALUES ($1, $2, $3, $4, $5, $6, 1, NOW())
                ON CONFLICT (tenant_id, pattern_hash) 
                DO UPDATE SET
                    usage_count = dynamic_patterns.usage_count + 1,
                    score = (dynamic_patterns.score * dynamic_patterns.usage_count + $6) 
                            / (dynamic_patterns.usage_count + 1),
                    last_used = NOW()
            """, tenant_id, 
                self.hash_pattern(natural_query, generated_sql),
                self.extract_natural_template(natural_query),
                self.extract_sql_structure(generated_sql),
                json.dumps(components),
                score
            )
        
        # Update in-memory pattern components
        tenant_key = str(tenant_id)
        if components.get('aggregations'):
            self.discovered_aggregations[tenant_key].update(components['aggregations'])
        if components.get('joins'):
            self.discovered_joins[tenant_key].update(components['joins'])
        if components.get('filters'):
            self.discovered_filters[tenant_key].update(components['filters'])
        if components.get('groupings'):
            self.discovered_groupings[tenant_key].update(components['groupings'])
    
    def extract_sql_components(self, sql: str) -> Dict[str, List[str]]:
        """Extract reusable components from SQL dynamically"""
        components = {
            'aggregations': [],
            'joins': [],
            'filters': [],
            'groupings': [],
            'orderings': [],
            'calculations': []
        }
        
        sql_upper = sql.upper()
        
        # Extract aggregations
        agg_pattern = r'(COUNT|SUM|AVG|MAX|MIN|GROUP_CONCAT)\s*\([^)]+\)'
        components['aggregations'] = re.findall(agg_pattern, sql_upper)
        
        # Extract JOIN patterns
        join_pattern = r'(INNER|LEFT|RIGHT|FULL|CROSS)?\s*JOIN\s+(\w+)\s+ON\s+([^;]+?)(?=\s+(?:INNER|LEFT|RIGHT|FULL|CROSS)?\s*JOIN|\s+WHERE|\s+GROUP|\s+ORDER|\s*$)'
        joins = re.findall(join_pattern, sql_upper)
        components['joins'] = [f"{j[0]} JOIN {j[1]} ON {j[2]}" for j in joins]
        
        # Extract WHERE conditions
        where_match = re.search(r'WHERE\s+(.+?)(?=\s+GROUP|\s+ORDER|\s*$)', sql_upper)
        if where_match:
            components['filters'] = self.parse_conditions(where_match.group(1))
        
        # Extract GROUP BY
        group_match = re.search(r'GROUP\s+BY\s+(.+?)(?=\s+HAVING|\s+ORDER|\s*$)', sql_upper)
        if group_match:
            components['groupings'] = [g.strip() for g in group_match.group(1).split(',')]
        
        # Extract ORDER BY
        order_match = re.search(r'ORDER\s+BY\s+(.+?)(?=\s+LIMIT|\s*$)', sql_upper)
        if order_match:
            components['orderings'] = [o.strip() for o in order_match.group(1).split(',')]
        
        # Extract calculated fields
        calc_pattern = r'(\w+)\s*[+\-*/]\s*(\w+)'
        components['calculations'] = re.findall(calc_pattern, sql)
        
        return components
    
    def parse_conditions(self, where_clause: str) -> List[str]:
        """Parse WHERE clause into individual conditions"""
        conditions = []
        
        # Split by AND/OR but keep the operators
        parts = re.split(r'\s+(AND|OR)\s+', where_clause)
        
        current_condition = ""
        for part in parts:
            if part in ('AND', 'OR'):
                if current_condition:
                    conditions.append(current_condition.strip())
                conditions.append(part)
                current_condition = ""
            else:
                current_condition = part
        
        if current_condition:
            conditions.append(current_condition.strip())
        
        return conditions
    
    def extract_natural_template(self, natural_query: str) -> str:
        """Convert natural language to a reusable template"""
        # Replace specific values with placeholders
        template = natural_query.lower()
        
        # Replace numbers with placeholders
        template = re.sub(r'\b\d+\b', '{number}', template)
        
        # Replace quoted strings with placeholders
        template = re.sub(r'"[^"]*"', '{value}', template)
        template = re.sub(r"'[^']*'", '{value}', template)
        
        # Replace date patterns
        template = re.sub(r'\b\d{4}-\d{2}-\d{2}\b', '{date}', template)
        
        # Replace common entities with placeholders
        entities = ['customer', 'product', 'order', 'employee', 'sale', 'transaction']
        for entity in entities:
            template = re.sub(rf'\b{entity}s?\b', f'{{{entity}}}', template)
        
        return template
    
    def extract_sql_structure(self, sql: str) -> str:
        """Extract SQL structure as a template"""
        structure = sql
        
        # Replace literal values with placeholders
        structure = re.sub(r"'[^']*'", '?', structure)
        structure = re.sub(r'"[^"]*"', '?', structure)
        structure = re.sub(r'\b\d+\b', '?', structure)
        
        # Normalize whitespace
        structure = ' '.join(structure.split())
        
        return structure
    
    def hash_pattern(self, natural_query: str, sql: str) -> str:
        """Generate unique hash for a pattern"""
        import hashlib
        template = self.extract_natural_template(natural_query)
        structure = self.extract_sql_structure(sql)
        combined = f"{template}|{structure}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def calculate_pattern_score(
        self,
        success: bool,
        execution_time: float,
        result_count: int,
        user_rating: Optional[int] = None
    ) -> float:
        """Calculate pattern quality score"""
        score = 0.0
        
        # Success is baseline
        if success:
            score += 50.0
        
        # Fast execution is good
        if execution_time < 0.1:
            score += 20.0
        elif execution_time < 0.5:
            score += 10.0
        elif execution_time < 1.0:
            score += 5.0
        
        # Results returned indicate usefulness
        if result_count > 0:
            score += min(20.0, result_count / 10)
        
        # User rating is most important
        if user_rating:
            score = (score + user_rating * 20) / 2
        
        return min(100.0, score)
    
    async def find_similar_patterns(
        self,
        tenant_id: UUID,
        natural_query: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Find similar patterns learned from previous queries"""
        
        # Get tenant's learned patterns
        async with self.pool.acquire() as conn:
            patterns = await conn.fetch("""
                SELECT pattern_hash, natural_template, sql_structure,
                       components, score, usage_count
                FROM dynamic_patterns
                WHERE tenant_id = $1
                    AND score > 60
                ORDER BY score DESC, usage_count DESC
                LIMIT 100
            """, tenant_id)
        
        if not patterns:
            return []
        
        # Convert query to template
        query_template = self.extract_natural_template(natural_query)
        
        # Calculate similarity scores
        templates = [p['natural_template'] for p in patterns]
        templates.append(query_template)
        
        # Fit vectorizer and calculate similarities
        try:
            tfidf_matrix = self.vectorizer.fit_transform(templates)
            query_vector = tfidf_matrix[-1]
            pattern_vectors = tfidf_matrix[:-1]
            
            similarities = cosine_similarity(query_vector, pattern_vectors)[0]
            
            # Combine with pattern scores
            scored_patterns = []
            for i, (pattern, similarity) in enumerate(zip(patterns, similarities)):
                if similarity > 0.3:  # Minimum similarity threshold
                    combined_score = (similarity * 0.6 + pattern['score'] / 100 * 0.4)
                    scored_patterns.append({
                        'pattern': pattern,
                        'similarity': similarity,
                        'combined_score': combined_score
                    })
            
            # Sort by combined score
            scored_patterns.sort(key=lambda x: x['combined_score'], reverse=True)
            
            return scored_patterns[:limit]
            
        except Exception as e:
            logger.error(f"Error calculating pattern similarity: {e}")
            return []
    
    async def generate_sql_from_patterns(
        self,
        tenant_id: UUID,
        natural_query: str,
        table_schema: Dict[str, Any]
    ) -> Optional[str]:
        """Generate SQL using learned patterns - completely dynamic"""
        
        # Find similar patterns
        similar_patterns = await self.find_similar_patterns(tenant_id, natural_query)
        
        if not similar_patterns:
            return None
        
        best_pattern = similar_patterns[0]['pattern']
        
        # Extract components from best pattern
        components = json.loads(best_pattern['components'])
        
        # Adapt the pattern to current query
        adapted_sql = await self.adapt_pattern_to_query(
            pattern_sql=best_pattern['sql_structure'],
            pattern_template=best_pattern['natural_template'],
            current_query=natural_query,
            components=components,
            table_schema=table_schema
        )
        
        return adapted_sql
    
    async def adapt_pattern_to_query(
        self,
        pattern_sql: str,
        pattern_template: str,
        current_query: str,
        components: Dict[str, List[str]],
        table_schema: Dict[str, Any]
    ) -> str:
        """Adapt a learned pattern to current query context"""
        
        # Extract entities and values from current query
        query_entities = self.extract_entities(current_query, table_schema)
        query_values = self.extract_values(current_query)
        
        # Start with the pattern SQL structure
        adapted_sql = pattern_sql
        
        # Replace placeholders with actual values
        for i, value in enumerate(query_values):
            adapted_sql = adapted_sql.replace('?', value, 1)
        
        # Adapt table names based on entities mentioned
        for entity in query_entities:
            # Find closest matching table
            table_name = self.find_matching_table(entity, table_schema)
            if table_name:
                # Replace generic references with actual table
                adapted_sql = re.sub(
                    r'\b(FROM|JOIN)\s+\w+\b',
                    f'\\1 {table_name}',
                    adapted_sql,
                    count=1
                )
        
        # Add any missing components based on query intent
        adapted_sql = self.enhance_with_components(
            adapted_sql,
            current_query,
            components,
            table_schema
        )
        
        return adapted_sql
    
    def extract_entities(self, query: str, schema: Dict[str, Any]) -> List[str]:
        """Extract entity references from natural language"""
        entities = []
        query_lower = query.lower()
        
        # Check for table names in query
        for table in schema.get('tables', []):
            table_name = table['name'].lower()
            if table_name in query_lower or table_name[:-1] in query_lower:
                entities.append(table_name)
        
        # Check for common entity keywords
        entity_keywords = ['customer', 'product', 'order', 'sale', 'employee', 
                          'transaction', 'inventory', 'supplier', 'invoice']
        for keyword in entity_keywords:
            if keyword in query_lower:
                entities.append(keyword)
        
        return entities
    
    def extract_values(self, query: str) -> List[str]:
        """Extract literal values from query"""
        values = []
        
        # Extract quoted strings
        quoted = re.findall(r"'([^']*)'", query) + re.findall(r'"([^"]*)"', query)
        values.extend([f"'{v}'" for v in quoted])
        
        # Extract numbers
        numbers = re.findall(r'\b\d+(?:\.\d+)?\b', query)
        values.extend(numbers)
        
        # Extract dates
        dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', query)
        values.extend([f"'{d}'" for d in dates])
        
        return values
    
    def find_matching_table(self, entity: str, schema: Dict[str, Any]) -> Optional[str]:
        """Find best matching table for an entity"""
        entity_lower = entity.lower()
        
        for table in schema.get('tables', []):
            table_name = table['name'].lower()
            
            # Exact match
            if entity_lower == table_name:
                return table['name']
            
            # Singular/plural match
            if entity_lower == table_name[:-1] or entity_lower + 's' == table_name:
                return table['name']
            
            # Partial match
            if entity_lower in table_name or table_name in entity_lower:
                return table['name']
        
        return None
    
    def enhance_with_components(
        self,
        sql: str,
        query: str,
        components: Dict[str, List[str]],
        schema: Dict[str, Any]
    ) -> str:
        """Enhance SQL with learned components"""
        query_lower = query.lower()
        
        # Add aggregations if needed
        if any(word in query_lower for word in ['total', 'sum', 'count', 'average', 'max', 'min']):
            if 'total' in query_lower or 'sum' in query_lower:
                sql = self.add_aggregation(sql, 'SUM', components.get('aggregations', []))
            elif 'count' in query_lower:
                sql = self.add_aggregation(sql, 'COUNT', components.get('aggregations', []))
            elif 'average' in query_lower:
                sql = self.add_aggregation(sql, 'AVG', components.get('aggregations', []))
        
        # Add ordering if needed
        if any(word in query_lower for word in ['top', 'bottom', 'highest', 'lowest', 'most', 'least']):
            if 'top' in query_lower or 'highest' in query_lower or 'most' in query_lower:
                sql = self.add_ordering(sql, 'DESC')
            else:
                sql = self.add_ordering(sql, 'ASC')
            
            # Add LIMIT for top/bottom
            if 'top' in query_lower or 'bottom' in query_lower:
                match = re.search(r'(top|bottom)\s+(\d+)', query_lower)
                if match:
                    limit = match.group(2)
                    if 'LIMIT' not in sql.upper():
                        sql += f' LIMIT {limit}'
        
        return sql
    
    def add_aggregation(self, sql: str, agg_type: str, learned_aggs: List[str]) -> str:
        """Add aggregation to SQL based on learned patterns"""
        if agg_type not in sql.upper():
            # Find a similar aggregation from learned patterns
            for agg in learned_aggs:
                if agg_type in agg:
                    # Adapt and add the aggregation
                    sql = re.sub(
                        r'SELECT\s+',
                        f'SELECT {agg}, ',
                        sql,
                        count=1
                    )
                    break
        return sql
    
    def add_ordering(self, sql: str, direction: str) -> str:
        """Add ORDER BY clause if not present"""
        if 'ORDER BY' not in sql.upper():
            sql += f' ORDER BY 1 {direction}'
        return sql
    
    async def evolve_patterns(self, tenant_id: UUID):
        """Continuously evolve and improve patterns based on usage"""
        async with self.pool.acquire() as conn:
            # Find patterns that need improvement
            weak_patterns = await conn.fetch("""
                SELECT pattern_hash, natural_template, sql_structure,
                       components, score
                FROM dynamic_patterns
                WHERE tenant_id = $1
                    AND score < 70
                    AND usage_count > 5
            """, tenant_id)
            
            for pattern in weak_patterns:
                # Find similar successful patterns
                similar_successful = await conn.fetch("""
                    SELECT components, score
                    FROM dynamic_patterns
                    WHERE tenant_id = $1
                        AND score > 85
                        AND natural_template SIMILAR TO $2
                    ORDER BY score DESC
                    LIMIT 3
                """, tenant_id, pattern['natural_template'].replace('{', '\\{').replace('}', '\\}') + '%')
                
                if similar_successful:
                    # Merge successful components into weak pattern
                    improved_components = self.merge_components(
                        json.loads(pattern['components']),
                        [json.loads(p['components']) for p in similar_successful]
                    )
                    
                    # Update the pattern
                    await conn.execute("""
                        UPDATE dynamic_patterns
                        SET components = $1,
                            score = score + 5
                        WHERE tenant_id = $2 AND pattern_hash = $3
                    """, json.dumps(improved_components), tenant_id, pattern['pattern_hash'])
    
    def merge_components(
        self,
        weak_components: Dict[str, List[str]],
        successful_components: List[Dict[str, List[str]]]
    ) -> Dict[str, List[str]]:
        """Merge successful pattern components into weak pattern"""
        merged = weak_components.copy()
        
        for comp_dict in successful_components:
            for key, values in comp_dict.items():
                if key not in merged:
                    merged[key] = []
                
                # Add unique successful components
                for value in values:
                    if value not in merged[key]:
                        merged[key].append(value)
        
        return merged
    
    async def load_learned_patterns(self):
        """Load previously learned patterns into memory"""
        async with self.pool.acquire() as conn:
            # Load recent successful patterns
            patterns = await conn.fetch("""
                SELECT tenant_id, components
                FROM dynamic_patterns
                WHERE score > 75
                    AND last_used > NOW() - INTERVAL '30 days'
            """)
            
            for pattern in patterns:
                tenant_key = str(pattern['tenant_id'])
                components = json.loads(pattern['components'])
                
                if components.get('aggregations'):
                    self.discovered_aggregations[tenant_key].update(components['aggregations'])
                if components.get('joins'):
                    self.discovered_joins[tenant_key].update(components['joins'])
                if components.get('filters'):
                    self.discovered_filters[tenant_key].update(components['filters'])
                if components.get('groupings'):
                    self.discovered_groupings[tenant_key].update(components['groupings'])
    
    async def get_pattern_suggestions(
        self,
        tenant_id: UUID,
        partial_query: str
    ) -> List[str]:
        """Suggest query completions based on learned patterns"""
        async with self.pool.acquire() as conn:
            # Find patterns starting with the partial query
            patterns = await conn.fetch("""
                SELECT DISTINCT natural_template
                FROM dynamic_patterns
                WHERE tenant_id = $1
                    AND natural_template ILIKE $2 || '%'
                    AND score > 70
                ORDER BY usage_count DESC, score DESC
                LIMIT 5
            """, tenant_id, partial_query)
            
            return [p['natural_template'] for p in patterns]
    
    async def cleanup(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()