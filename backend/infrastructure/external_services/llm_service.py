import openai
import anthropic
from config import settings
from typing import List, Dict, Any, Optional
from uuid import UUID
import json
import structlog
import asyncio
from openai import AsyncOpenAI

logger = structlog.get_logger()


class LLMService:
    """Service for LLM integrations (Claude, OpenAI)."""
    
    def __init__(self):
        logger.debug(" LLMService init starting",
                    openai_key_exists=bool(settings.openai_api_key),
                    openai_key_length=len(settings.openai_api_key) if settings.openai_api_key else 0,
                    openai_key_preview=settings.openai_api_key[:20] if settings.openai_api_key else None,
                    anthropic_key_exists=bool(settings.anthropic_api_key))
        
        # Initialize OpenAI client with error handling
        self.openai_client = None
        if settings.openai_api_key:
            try:
                logger.debug(" Creating OpenAI client")
                self.openai_client = AsyncOpenAI(
                    api_key=settings.openai_api_key,
                    timeout=60.0,  # 60 second timeout for complex queries
                    max_retries=3   # Retry up to 3 times for better reliability
                )
                logger.debug(" OpenAI client created successfully", 
                           client_type=type(self.openai_client).__name__)
            except Exception as e:
                logger.debug(" Failed to create OpenAI client", 
                           error=str(e),
                           error_type=type(e).__name__)
        else:
            logger.debug(" No OpenAI API key found in settings")
        
        # Initialize Anthropic client with error handling  
        self.anthropic_client = None
        if settings.anthropic_api_key:
            try:
                logger.debug(" Creating Anthropic client")
                self.anthropic_client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
                logger.debug(" Anthropic client created successfully")
            except Exception as e:
                logger.debug(" Failed to create Anthropic client", error=str(e))
        else:
            logger.debug(" No Anthropic API key found in settings")
            
        logger.debug(" LLMService initialization complete",
                    has_openai_client=bool(self.openai_client),
                    has_anthropic_client=bool(self.anthropic_client))
    
    async def generate_sql(
        self, 
        question: str, 
        schema_context: Any,  # Can be List or Dict with full schema
        connection_id: UUID,
        cached_schema: Any = None  # Optional cached schema object
    ) -> Dict[str, Any]:
        """Generate SQL from natural language question."""
        
        logger.debug(" === LLM SERVICE: generate_sql called ===",
                   question_preview=question[:100],
                   has_schema_context=bool(schema_context),
                   has_cached_schema=bool(cached_schema),
                   schema_context_type=type(schema_context).__name__ if schema_context else None,
                   cached_schema_type=type(cached_schema).__name__ if cached_schema else None,
                   tables_count=len(schema_context.get('tables', [])) if isinstance(schema_context, dict) else 0,
                   sample_table=schema_context.get('tables', [{}])[0].get('full_name', 'N/A') if isinstance(schema_context, dict) and schema_context.get('tables') else 'N/A')
        
        # Check for multi-database context
        multi_db_context = schema_context.get('multi_database_context') if isinstance(schema_context, dict) else None
        
        # Build schema context for prompt
        if cached_schema:
            logger.info("→ LLM: Using enhanced schema prompt from cached_schema")
            # Use enhanced schema context from cache
            schema_prompt = self._build_enhanced_schema_prompt(cached_schema, question)
        else:
            logger.info("→ LLM: Using basic schema prompt from schema_context")
            # Fallback to basic schema context
            schema_prompt = self._build_schema_prompt(
                schema_context.get('tables', schema_context) if isinstance(schema_context, dict) else schema_context
            )
        
        # Add multi-database context if available
        if multi_db_context:
            logger.info("🔗 Adding multi-database context",
                       total_dbs=multi_db_context.get('total_databases'),
                       active_dbs=multi_db_context.get('active_databases'),
                       total_tables=multi_db_context.get('total_tables'))
            
            multi_db_info = [
                "\n\n=== MULTI-DATABASE ENVIRONMENT ===",
                f"You have access to {multi_db_context.get('total_databases')} connected databases.",
                f"Total tables across all databases: {multi_db_context.get('total_tables')}",
                f"Total rows across all databases: {multi_db_context.get('total_rows'):,}",
                "\nConnected Databases:"
            ]
            
            for db in multi_db_context.get('databases', []):
                multi_db_info.append(f"  • {db['name']} ({db['type']}): {db['tables']} tables, {db['rows']:,} rows")
                if db.get('sample_queries'):
                    multi_db_info.append(f"    Sample queries: {', '.join(db['sample_queries'][:2])}")
            
            if multi_db_context.get('cross_database_relationships'):
                multi_db_info.append("\nDetected Cross-Database Relationships:")
                for rel in multi_db_context['cross_database_relationships'][:3]:
                    multi_db_info.append(f"  • {rel['source_db']} ↔ {rel['target_db']}: {', '.join(rel['patterns'][:2])}")
            
            multi_db_info.append("\nNOTE: The current query is for the primary database shown in the schema above.")
            multi_db_info.append("If the user asks about data from other databases, explain what's available.")
            
            # Append to schema prompt
            schema_prompt = schema_prompt + "\n" + "\n".join(multi_db_info)
        
        logger.info("→ LLM: Schema prompt built",
                   prompt_length=len(schema_prompt),
                   has_multi_db=bool(multi_db_context),
                   prompt_preview=schema_prompt[:200] if schema_prompt else None)
        
        system_prompt = f"""
You are an expert SQL analyst. Generate safe, read-only SQL queries based on user questions.

CRITICAL RULES:
1. Only SELECT statements allowed
2. No DDL/DML operations (CREATE, DROP, INSERT, UPDATE, DELETE)
3. Use proper table aliases and JOIN syntax
4. Include LIMIT clauses for large result sets
5. Handle NULL values appropriately
6. **IMPORTANT**: ONLY use columns that are EXPLICITLY listed in the schema below
7. **NEVER ASSUME** columns exist - if a column like 'salary', 'price', 'amount' is not in the schema, DO NOT USE IT
8. If the requested data doesn't exist, explain what's available instead
9. **JOIN RULES**: 
   - ALWAYS check foreign key relationships in the schema
   - Tables marked [BRIDGE TABLE] are junction tables for many-to-many relationships
   - When two tables don't have direct foreign keys, look for a [BRIDGE TABLE] that connects them
   - Bridge tables typically have multiple foreign keys to connect other tables
   - NEVER join tables on incorrect columns - always use the FK relationships shown
   - Example: If Employee and Department tables exist but have no direct FK, find a bridge table
     that has FKs to both (it will be marked [BRIDGE TABLE] in the schema)

DATABASE SCHEMA:
{schema_prompt}

JOIN VALIDATION:
- Check the foreign key relationships shown above
- If tables are not directly related, look for a bridge table
- Common bridge tables: employeedepartmenthistory, orderdetails, etc.
- JOIN ON the correct columns as specified in foreign key relationships

COLUMN VALIDATION:
- Before using ANY column, verify it exists in the table schema above
- Common columns that might NOT exist: salary, wage, price, cost, amount, revenue
- If a requested metric doesn't exist, suggest alternative columns that ARE available

Respond with valid JSON containing:
- "sql": the generated SQL query (or null if requested data doesn't exist)
- "explanation": brief explanation of the query or why it can't be generated
- "confidence": confidence score 0-1
- "missing_data": list of requested data that doesn't exist in the schema
- "alternatives": suggested alternative queries using available columns
"""

        user_prompt = f"Generate SQL for: {question}"
        
        logger.info("→ LLM: Prompts prepared",
                   system_prompt_length=len(system_prompt),
                   user_prompt_length=len(user_prompt))
        
        # Check if prompt is complete
        if "Respond with valid JSON containing:" in system_prompt:
            logger.debug("System prompt appears complete")
        else:
            logger.warning("System prompt may be truncated!")
            
        try:
            # Try OpenAI first (GPT-4o-mini is cost-effective and fast)
            if self.openai_client:
                # Use gpt-4o-mini for cost-effective SQL generation
                model = "gpt-4o-mini"  # Using cost-effective model
                logger.info(f"→ LLM: Calling OpenAI API ({model})")
                result = await self._generate_with_openai(system_prompt, user_prompt, model)
                logger.info("✓ LLM: OpenAI response received",
                           sql_preview=result.get("sql", "")[:100],
                           confidence=result.get("confidence"))
            elif self.anthropic_client:
                logger.info("→ LLM: Calling Claude API")
                result = await self._generate_with_claude(system_prompt, user_prompt)
                logger.info("✓ LLM: Claude response received",
                           sql_preview=result.get("sql", "")[:100],
                           confidence=result.get("confidence"))
            else:
                logger.error("❌ LLM: No LLM service configured!",
                            has_openai=bool(self.openai_client),
                            has_anthropic=bool(self.anthropic_client))
                # Return a debug response to see what's happening
                return {
                    "sql": "SELECT 'No LLM configured - this is a debug message' as debug FROM database_type",
                    "explanation": "No LLM service is configured",
                    "confidence": 0.0,
                    "tokens_used": 0,
                    "cost": 0.0
                }
            
            logger.info("=== LLM SERVICE: SQL generation complete ===",
                       final_sql=result.get("sql", "")[:150])
            return result
            
        except Exception as e:
            logger.error("❌ LLM: SQL generation failed", error=str(e), question=question)
            raise
    
    async def _generate_with_claude(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Generate SQL using Claude."""
        
        # Combine system and user prompts for older anthropic version
        combined_prompt = f"{system_prompt}\n\nUser: {user_prompt}\n\nAssistant:"
        
        response = await self.anthropic_client.completions.create(
            model="claude-2.1",
            max_tokens_to_sample=2000,
            prompt=combined_prompt,
            temperature=0.1
        )
        
        content = response.completion
        
        try:
            # Clean up content to extract JSON
            cleaned_content = self._extract_json_from_text(content)
            result = json.loads(cleaned_content)
            # For older anthropic API, we don't have detailed token usage
            result["tokens_used"] = len(content.split()) * 1.3  # Rough estimate
            result["cost"] = self._calculate_claude_cost(100, len(content.split()))  # Rough estimate
            return result
        except json.JSONDecodeError as e:
            logger.warning("JSON parsing failed, trying SQL extraction", 
                         content_preview=content[:200], error=str(e))
            # Fallback: extract SQL from text response
            sql = self._extract_sql_from_text(content)
            return {
                "sql": sql,
                "explanation": "Generated by Claude",
                "confidence": 0.8,
                "tokens_used": len(content.split()) * 1.3,  # Rough estimate
                "cost": self._calculate_claude_cost(100, len(content.split()))  # Rough estimate
            }
    
    async def _generate_with_openai(self, system_prompt: str, user_prompt: str, model: str = "gpt-4o") -> Dict[str, Any]:
        """Generate SQL using OpenAI with timeout and retry."""
        
        try:
            # Create request WITHOUT asyncio.wait_for - rely on client timeout
            response = await self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=2000,
                temperature=0.1
            )
        except asyncio.TimeoutError:
            logger.error("OpenAI API timeout after 30 seconds")
            # Return a fallback that indicates timeout
            return {
                "sql": None,
                "explanation": "OpenAI API timeout - please try again",
                "confidence": 0.0,
                "tokens_used": 0,
                "cost": 0.0,
                "error": "timeout"
            }
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            return {
                "sql": None,
                "explanation": f"OpenAI API error: {str(e)}",
                "confidence": 0.0,
                "tokens_used": 0,
                "cost": 0.0,
                "error": str(e)
            }
        
        # Check if response has content
        if not response.choices or not response.choices[0].message:
            logger.error("OpenAI returned empty response")
            return {
                "sql": None,
                "explanation": "OpenAI returned empty response",
                "confidence": 0.0,
                "tokens_used": 0,
                "cost": 0.0,
                "error": "empty_response"
            }
        
        # Debug logging to see what we got
        logger.debug(f"OpenAI response type: {type(response)}")
        logger.debug(f"Response choices: {response.choices}")
        if response.choices:
            logger.debug(f"First choice: {response.choices[0]}")
            logger.debug(f"Message: {response.choices[0].message}")
            
        content = response.choices[0].message.content
        
        # Check if content is None or empty
        if not content:
            logger.error(f"OpenAI returned None content. Full response: {response}")
            return {
                "sql": None,
                "explanation": "OpenAI returned no content",
                "confidence": 0.0,
                "tokens_used": response.usage.total_tokens if response.usage else 0,
                "cost": 0.0,
                "error": "no_content"
            }
        
        try:
            # Clean up content to extract JSON
            cleaned_content = self._extract_json_from_text(content)
            result = json.loads(cleaned_content)
            result["tokens_used"] = response.usage.total_tokens
            result["cost"] = self._calculate_openai_cost(response.usage.total_tokens, model)
            return result
        except json.JSONDecodeError as e:
            logger.warning("JSON parsing failed, trying SQL extraction", 
                         content_preview=content[:200], error=str(e))
            sql = self._extract_sql_from_text(content)
            return {
                "sql": sql,
                "explanation": "Generated by GPT-4o",
                "confidence": 0.8,
                "tokens_used": response.usage.total_tokens,
                "cost": self._calculate_openai_cost(response.usage.total_tokens, model)
            }
    
    def _build_schema_prompt(self, schema_context: List[Dict[str, Any]]) -> str:
        """Build schema description for prompt."""
        logger.info("→ _build_schema_prompt called",
                   schema_type=type(schema_context).__name__,
                   is_list=isinstance(schema_context, list),
                   is_dict=isinstance(schema_context, dict),
                   length=len(schema_context) if schema_context else 0)
        
        if not schema_context:
            logger.warning("❌ No schema context provided!")
            return "No schema information available."
        
        schema_text = []
        for table in schema_context:
            table_name = table.get('full_name', table.get('table_name', table.get('name', 'unknown')))
            columns = ", ".join([
                f"{col['name']} {col.get('type', col.get('data_type', 'unknown'))}" + 
                (" PRIMARY KEY" if col.get('is_primary_key', col.get('is_pk')) else "")
                for col in table.get('columns', [])
            ])
            schema_text.append(f"Table: {table_name} ({columns})")
            if table.get('description'):
                schema_text.append(f"  Description: {table['description']}")
        
        return "\n".join(schema_text)
    
    def _build_enhanced_schema_prompt(self, cached_schema, question: str) -> str:
        """Build enhanced schema prompt using full cached schema."""
        
        logger.info("→ _build_enhanced_schema_prompt called",
                   schema_type=type(cached_schema).__name__,
                   has_database_name=hasattr(cached_schema, 'database_name') if cached_schema else False,
                   is_dict=isinstance(cached_schema, dict),
                   question_preview=question[:50])
        
        if not cached_schema:
            logger.warning("❌ No cached schema provided!")
            return "No schema information available."
        
        # Handle both DatabaseSchema objects and serialized dicts
        if hasattr(cached_schema, 'database_name'):
            logger.info("→ Schema is a DatabaseSchema object")
            # It's a DatabaseSchema object
            pass
        elif isinstance(cached_schema, dict):
            logger.info("→ Schema is a dict (serialized)")
            # It's already serialized, use it as-is
            pass
        else:
            logger.warning("❌ Unknown schema type!", type=type(cached_schema).__name__)
            return "No schema information available."
        
        # DYNAMIC APPROACH: Extract meaningful terms from question without hardcoding
        question_lower = question.lower()
        
        # Extract question terms by removing common SQL/query words
        stop_words = {'show', 'me', 'the', 'all', 'get', 'find', 'list', 'what', 'which',
                     'how', 'many', 'count', 'sum', 'average', 'by', 'per', 'in', 'from',
                     'where', 'group', 'order', 'with', 'total', 'number', 'of', 'for',
                     'distribution', 'top', 'bottom', 'best', 'worst', 'highest', 'lowest', 'is', 'are'}
        
        # Get meaningful words from question
        words = [w.strip() for w in question_lower.replace(',', ' ').replace('.', ' ').split()]
        question_terms = []
        for word in words:
            if word not in stop_words and len(word) > 2:
                question_terms.append(word)
                # Add variations for better matching
                if word.endswith('s') and len(word) > 3:
                    question_terms.append(word[:-1])  # Remove 's' for singular
                elif word.endswith('ies'):
                    question_terms.append(word[:-3] + 'y')  # cities -> city
                elif not word.endswith('s'):
                    question_terms.append(word + 's')  # Add 's' for plural
        
        # Remove duplicates
        question_terms = list(set(question_terms))
        logger.info(f"Dynamically extracted terms: {question_terms}")
        
        # Build comprehensive schema description
        schema_text = []
        
        # Handle both object and dict forms
        if isinstance(cached_schema, dict):
            db_name = cached_schema.get('database_name', 'Unknown')
            db_type = cached_schema.get('database_type', 'Unknown')
            statistics = cached_schema.get('statistics', {})
            schemas = cached_schema.get('schemas', {})
        else:
            db_name = cached_schema.database_name
            db_type = cached_schema.database_type
            statistics = cached_schema.statistics
            schemas = cached_schema.schemas
        
        logger.info("→ Schema info extracted",
                   database=db_name,
                   type=db_type,
                   total_tables=statistics.get('total_tables', 0),
                   schemas_count=len(schemas))
        
        schema_text.append(f"Database: {db_name} ({db_type})")
        schema_text.append(f"Total Tables: {statistics.get('total_tables', 0)}")
        schema_text.append(f"Total Relationships: {statistics.get('total_relationships', 0)}")
        schema_text.append("\n=== RELEVANT TABLES ===")
        
        # First, add highly relevant tables
        relevant_tables_added = set()
        tables_checked = 0
        for schema_name, tables in schemas.items():
            logger.info(f"→ Checking schema '{schema_name}' with {len(tables)} tables")
            for table in tables:
                # Handle both object and dict forms for tables
                if isinstance(table, dict):
                    table_name = table.get('table_name', '')
                    full_name = table.get('full_name', '')
                    row_count = table.get('row_count', 0)
                    columns = table.get('columns', [])
                else:
                    table_name = table.table_name
                    full_name = table.full_name
                    row_count = table.row_count
                    columns = table.columns
                
                table_lower = table_name.lower()
                schema_lower = schema_name.lower()
                
                # DYNAMIC RELEVANCE SCORING instead of hardcoded keywords
                relevance_score = 0.0
                
                # Check if question terms match table or schema name
                for term in question_terms:
                    if term in table_lower:
                        relevance_score += 2.0  # High weight for table name match
                    if term in schema_lower:
                        relevance_score += 1.0  # Medium weight for schema match
                
                # Check column matches
                for col in columns:
                    col_name = col.get('name', '') if isinstance(col, dict) else col.name
                    col_lower = col_name.lower()
                    for term in question_terms:
                        if term in col_lower:
                            relevance_score += 0.5  # Column match
                
                # Auto-detect bridge tables (multiple foreign keys)
                fk_count = sum(1 for col in columns 
                              if (col.get('is_foreign_key', False) if isinstance(col, dict) 
                                 else getattr(col, 'is_foreign_key', False)))
                if fk_count >= 2:
                    relevance_score += 1.5  # Bridge tables important for joins
                    # Extra bonus if any question term appears in a bridge table
                    for term in question_terms:
                        if term in table_lower:
                            relevance_score += 1.0
                
                is_relevant = relevance_score > 0
                
                if is_relevant:
                    schema_text.append(f"\nTable: {full_name}")
                    if row_count:
                        schema_text.append(f"  Rows: {row_count:,}")
                    
                    # Add all columns with detailed info
                    schema_text.append("  Columns:")
                    for col in columns:
                        # Handle both object and dict forms for columns
                        if isinstance(col, dict):
                            col_name = col.get('name', '')
                            col_type = col.get('data_type', '') or col.get('type', '')
                            is_pk = col.get('is_primary_key', False)
                            is_fk = col.get('is_foreign_key', False)
                            fk_table = col.get('foreign_key_table', '')
                            fk_column = col.get('foreign_key_column', '')
                        else:
                            col_name = col.name
                            col_type = col.data_type
                            is_pk = col.is_primary_key
                            is_fk = col.is_foreign_key
                            fk_table = col.foreign_key_table if is_fk else ''
                            fk_column = col.foreign_key_column if is_fk else ''
                        
                        col_desc = f"    - {col_name} ({col_type})"
                        if is_pk:
                            col_desc += " [PK]"
                        if is_fk and fk_table:
                            col_desc += f" [FK -> {fk_table}.{fk_column}]"
                        schema_text.append(col_desc)
                    
                    # Add sample data if available
                    sample_data = table.get('sample_data', []) if isinstance(table, dict) else (table.sample_data if hasattr(table, 'sample_data') else [])
                    if sample_data and len(sample_data) > 0:
                        schema_text.append("  Sample Values:")
                        sample = sample_data[0]
                        for key, value in list(sample.items())[:3]:
                            schema_text.append(f"    - {key}: {value}")
                    
                    relevant_tables_added.add(full_name)
        
        # SECOND PASS: Find and add bridge tables that connect relevant tables
        # This is crucial for proper JOINs
        logger.info(f"Looking for bridge tables to connect {len(relevant_tables_added)} relevant tables")
        for schema_name, tables in schemas.items():
            for table in tables:
                if isinstance(table, dict):
                    table_name = table.get('table_name', '')
                    full_name = table.get('full_name', '')
                    columns = table.get('columns', [])
                else:
                    table_name = table.table_name
                    full_name = table.full_name
                    columns = table.columns
                
                # Skip if already added
                if full_name in relevant_tables_added:
                    continue
                
                # Count foreign keys
                fk_tables = []
                for col in columns:
                    if isinstance(col, dict):
                        if col.get('is_foreign_key', False):
                            fk_table = col.get('foreign_key_table', '')
                            if fk_table:
                                fk_tables.append(fk_table)
                    else:
                        if getattr(col, 'is_foreign_key', False):
                            fk_table = getattr(col, 'foreign_key_table', '')
                            if fk_table:
                                fk_tables.append(fk_table)
                
                # If this table has foreign keys to multiple relevant tables, it's a bridge table
                relevant_fk_count = sum(1 for fk_table in fk_tables 
                                       if any(fk_table in added_table for added_table in relevant_tables_added))
                
                # Also check if table name contains multiple question terms (likely a bridge table)
                terms_in_table_name = sum(1 for term in question_terms if term in table_name.lower())
                is_likely_bridge = any(pattern in table_name.lower() for pattern in ['history', 'map', 'junction', 'relationship', 'detail'])
                
                # Include bridge table if:
                # 1. It connects 2+ relevant tables, OR
                # 2. It has 2+ foreign keys AND connects at least 1 relevant table, OR  
                # 3. It has 2+ foreign keys AND its name suggests it's a bridge table, OR
                # 4. It has 2+ foreign keys AND contains multiple question terms
                if (relevant_fk_count >= 2 or 
                    (len(fk_tables) >= 2 and relevant_fk_count >= 1) or
                    (len(fk_tables) >= 2 and is_likely_bridge) or
                    (len(fk_tables) >= 2 and terms_in_table_name >= 2)):
                    logger.info(f"Found bridge table: {full_name} with {len(fk_tables)} FKs, {relevant_fk_count} to relevant tables, {terms_in_table_name} question terms")
                    schema_text.append(f"\nTable: {full_name} [BRIDGE TABLE]")
                    schema_text.append("  Columns:")
                    for col in columns:
                        if isinstance(col, dict):
                            col_name = col.get('name', '')
                            col_type = col.get('data_type', '') or col.get('type', '')
                            is_pk = col.get('is_primary_key', False)
                            is_fk = col.get('is_foreign_key', False)
                            fk_table = col.get('foreign_key_table', '')
                            fk_column = col.get('foreign_key_column', '')
                        else:
                            col_name = col.name
                            col_type = col.data_type
                            is_pk = col.is_primary_key
                            is_fk = col.is_foreign_key
                            fk_table = col.foreign_key_table if is_fk else ''
                            fk_column = col.foreign_key_column if is_fk else ''
                        
                        col_desc = f"    - {col_name} ({col_type})"
                        if is_pk:
                            col_desc += " [PK]"
                        if is_fk and fk_table:
                            col_desc += f" [FK -> {fk_table}.{fk_column}]"
                        schema_text.append(col_desc)
                    relevant_tables_added.add(full_name)
        
        # Add related tables through foreign keys
        schema_text.append("\n=== RELATED TABLES (via Foreign Keys) ===")
        relationships = cached_schema.get('relationships', []) if isinstance(cached_schema, dict) else (cached_schema.relationships if hasattr(cached_schema, 'relationships') else [])
        
        # Use already identified bridge tables from our dynamic analysis
        bridge_tables_found = set()
        for table_full_name in relevant_tables_added:
            # Check if this was marked as a bridge table
            if '[BRIDGE TABLE]' in ''.join(schema_text):
                # Extract bridge tables from our schema text
                for line in schema_text:
                    if '[BRIDGE TABLE]' in line and 'Table:' in line:
                        # Extract the table name
                        table_part = line.split('Table:')[1].split('[BRIDGE TABLE]')[0].strip()
                        bridge_tables_found.add(table_part)
        
        # Add relationships with special notation for bridge tables
        relationships_shown = 0
        for rel in relationships:
            if relationships_shown >= 15:  # Limit total relationships shown
                break
            from_table = rel.get('from_table', '')
            to_table = rel.get('to_table', '')
            
            if any(table in relevant_tables_added for table in [from_table, to_table]):
                if from_table in bridge_tables_found:
                    schema_text.append(f"  [BRIDGE] {from_table}.{rel['from_column']} -> {to_table}.{rel['to_column']}")
                else:
                    schema_text.append(f"  {from_table}.{rel['from_column']} -> {to_table}.{rel['to_column']}")
                relationships_shown += 1
        
        # Add explicit bridge table note if found
        if bridge_tables_found:
            schema_text.append("\n  NOTE: Tables marked [BRIDGE] are junction/bridge tables for many-to-many relationships")
        
        # Add other important tables summary
        schema_text.append("\n=== OTHER AVAILABLE SCHEMAS ===")
        for schema_name in schemas.keys():
            table_count = len(schemas[schema_name])
            schema_text.append(f"  - {schema_name}: {table_count} tables")
        
        return "\n".join(schema_text)
    
    def _extract_json_from_text(self, text: str) -> str:
        """Extract JSON from text response that may contain markdown or other formatting."""
        text = text.strip()
        
        # Remove common prefixes that LLM might add
        if text.startswith("json"):
            text = text[4:].strip()
        if text.startswith("```json"):
            text = text[7:].strip()
        if text.startswith("```"):
            text = text[3:].strip()
        
        # Find JSON object boundaries
        start = text.find('{')
        if start == -1:
            raise json.JSONDecodeError("No JSON object found", text, 0)
        
        # Find matching closing brace
        brace_count = 0
        end = start
        for i, char in enumerate(text[start:], start):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    end = i + 1
                    break
        
        return text[start:end]
    
    def _extract_sql_from_text(self, text: str) -> str:
        """Extract SQL from text response."""
        # Look for SQL code blocks
        if "```sql" in text:
            start = text.find("```sql") + 6
            end = text.find("```", start)
            return text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            return text[start:end].strip()
        else:
            # Return the whole text if no code blocks found
            return text.strip()
    
    def _calculate_claude_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for Claude API usage."""
        # Claude 3.5 Sonnet pricing (example rates)
        input_cost = input_tokens * 0.003 / 1000  # $3 per 1M tokens
        output_cost = output_tokens * 0.015 / 1000  # $15 per 1M tokens
        return input_cost + output_cost
    
    def _calculate_openai_cost(self, total_tokens: int, model: str = "gpt-4o-mini") -> float:
        """Calculate cost for OpenAI API usage."""
        if model == "gpt-4o-mini":
            # GPT-4o-mini pricing: $0.15 per 1M input tokens, $0.60 per 1M output tokens
            # Using average since we don't separate input/output tokens here
            return total_tokens * 0.375 / 1000  # Average of $0.15 and $0.60
        else:
            # GPT-4 pricing (fallback)
            return total_tokens * 0.03 / 1000
    
    async def generate_multi_sql(
        self,
        question: str,
        cached_schema: Any,
        connection_id: UUID,
        max_queries: int = 3
    ) -> Dict[str, Any]:
        """Generate multiple SQL queries for comprehensive data analysis."""
        
        if not cached_schema:
            # Fallback to single query if no schema available
            return await self.generate_sql(question, {}, connection_id)
        
        from services.schema_cache_service import DatabaseSchema
        
        # Build enhanced schema context
        schema_summary = self._build_enhanced_schema_prompt(cached_schema, question)
        
        system_prompt = f"""
You are an expert SQL analyst. Generate multiple complementary SQL queries to comprehensively answer the user's question.

RULES:
1. Generate 2-3 different queries that provide different perspectives on the data
2. Only SELECT statements allowed
3. No DDL/DML operations (CREATE, DROP, INSERT, UPDATE, DELETE)
4. Use proper table aliases and JOIN syntax
5. Include LIMIT clauses for large result sets
6. Each query should provide unique insights

DATABASE SCHEMA:
{schema_summary}

Respond with valid JSON containing:
- "queries": array of query objects, each with:
  - "sql": the generated SQL query
  - "purpose": what this query analyzes (e.g., "Department employee distribution", "Sales trends")
  - "expected_insights": what insights this query will provide
- "explanation": overall explanation of the analysis approach
- "confidence": confidence score 0-1
"""

        user_prompt = f"""Generate {max_queries} complementary SQL queries to answer: {question}

Focus on different aspects like:
- Aggregated summaries
- Detailed breakdowns
- Trends and patterns
- Relationships between entities"""

        try:
            if self.openai_client:
                result = await self._generate_multi_with_openai(system_prompt, user_prompt)
            elif self.anthropic_client:
                result = await self._generate_multi_with_claude(system_prompt, user_prompt)
            else:
                # Fallback to single query
                single_result = await self.generate_sql(question, {}, connection_id, cached_schema)
                result = {
                    "queries": [{
                        "sql": single_result["sql"],
                        "purpose": "Main query",
                        "expected_insights": single_result.get("explanation", "")
                    }],
                    "explanation": single_result.get("explanation", ""),
                    "confidence": single_result.get("confidence", 0.8),
                    "tokens_used": single_result.get("tokens_used", 0),
                    "cost": single_result.get("cost", 0)
                }
            
            return result
            
        except Exception as e:
            logger.error("Multi-SQL generation failed", error=str(e), question=question)
            # Fallback to single query
            return await self.generate_sql(question, {}, connection_id, cached_schema)
    
    async def _generate_multi_with_openai(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Generate multiple SQL queries using OpenAI."""
        
        response = await self.openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=3000,
            temperature=0.1
        )
        
        content = response.choices[0].message.content
        
        try:
            cleaned_content = self._extract_json_from_text(content)
            result = json.loads(cleaned_content)
            result["tokens_used"] = response.usage.total_tokens
            result["cost"] = self._calculate_openai_cost(response.usage.total_tokens, model)
            return result
        except json.JSONDecodeError as e:
            logger.warning("JSON parsing failed for multi-query", error=str(e))
            # Return single query as fallback
            return {
                "queries": [{
                    "sql": self._extract_sql_from_text(content),
                    "purpose": "Main query",
                    "expected_insights": "Data analysis"
                }],
                "explanation": "Generated query",
                "confidence": 0.7,
                "tokens_used": response.usage.total_tokens,
                "cost": self._calculate_openai_cost(response.usage.total_tokens, model)
            }
    
    async def _generate_multi_with_claude(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Generate multiple SQL queries using Claude."""
        
        combined_prompt = f"{system_prompt}\n\nUser: {user_prompt}\n\nAssistant:"
        
        response = await self.anthropic_client.completions.create(
            model="claude-2.1",
            max_tokens_to_sample=3000,
            prompt=combined_prompt,
            temperature=0.1
        )
        
        content = response.completion
        
        try:
            cleaned_content = self._extract_json_from_text(content)
            result = json.loads(cleaned_content)
            result["tokens_used"] = len(content.split()) * 1.3
            result["cost"] = self._calculate_claude_cost(100, len(content.split()))
            return result
        except json.JSONDecodeError:
            # Return single query as fallback
            return {
                "queries": [{
                    "sql": self._extract_sql_from_text(content),
                    "purpose": "Main query",
                    "expected_insights": "Data analysis"
                }],
                "explanation": "Generated query",
                "confidence": 0.7,
                "tokens_used": len(content.split()) * 1.3,
                "cost": self._calculate_claude_cost(100, len(content.split()))
            }
    
    async def explain_query(self, sql: str) -> str:
        """Generate explanation for SQL query."""
        prompt = f"Explain this SQL query in simple terms:\n\n{sql}"
        
        if self.anthropic_client:
            response = await self.anthropic_client.completions.create(
                model="claude-2.1",
                max_tokens_to_sample=500,
                prompt=f"Human: {prompt}\n\nAssistant:",
                temperature=0.1
            )
            return response.completion
        
        elif self.openai_client:
            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500
            )
            return response.choices[0].message.content
        
        return "Query explanation not available"

    async def generate_with_viz_spec(
        self, 
        question: str, 
        schema_context: List[Dict[str, Any]],
        connection_id: UUID,
        datasource_id: str
    ) -> Dict[str, Any]:
        """Generate SQL and visualization specification from natural language question."""
        
        # Build schema context for prompt
        schema_prompt = self._build_schema_prompt(schema_context)
        
        system_prompt = f"""
You are an expert SQL analyst and data visualization specialist. Generate safe, read-only SQL queries and appropriate visualizations based on user questions.

RULES:
1. Only SELECT statements allowed
2. No DDL/DML operations (CREATE, DROP, INSERT, UPDATE, DELETE)
3. Use proper table aliases and JOIN syntax
4. Include LIMIT clauses for large result sets
5. Handle NULL values appropriately
6. Generate appropriate visualization specifications

DATABASE SCHEMA:
{schema_prompt}

Respond with valid JSON containing:
- "sql": the parameterized SQL query using :param_name syntax
- "params": default parameter values (if any)
- "viz_spec": visualization specification following this schema:
  {{
    "type": "bar|line|area|pie|table",
    "title": "Chart title",
    "description": "Brief description",
    "datasource_id": "{datasource_id}",
    "sql": "same as above sql field",
    "params": "same as above params field",
    "encoding": {{
      "x": {{"field": "column_name", "type": "temporal|quantitative|ordinal|nominal"}},
      "y": {{"field": "column_name", "type": "quantitative"}},
      "series": {{"field": "category_column", "type": "nominal"}} // optional for multi-series
    }},
    "formatting": {{
      "y_axis_short": true,
      "currency": "USD", // if monetary data
      "tooltip": "auto"
    }},
    "cache_ttl_seconds": 300
  }}
- "explanation": brief explanation of the query
- "confidence": confidence score 0-1

Choose visualization types based on data:
- bar/column: categorical comparisons, rankings
- line: time series, trends
- area: time series with emphasis on magnitude
- pie: part-to-whole relationships (max 7 categories)
- table: detailed data, many columns, exact values needed
"""

        user_prompt = f"Generate SQL and visualization for: {question}"
        
        try:
            # Try OpenAI first
            if self.openai_client:
                result = await self._generate_with_openai_viz(system_prompt, user_prompt, "gpt-4o-mini")
            elif self.anthropic_client:
                result = await self._generate_with_claude_viz(system_prompt, user_prompt)
            else:
                raise Exception("No LLM service configured")
            
            return result
            
        except Exception as e:
            logger.error("SQL+Viz generation failed", error=str(e), question=question)
            raise

    async def _generate_with_openai_viz(self, system_prompt: str, user_prompt: str, model: str = "gpt-4o-mini") -> Dict[str, Any]:
        """Generate SQL and viz spec using OpenAI."""
        
        response = await self.openai_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=3000,
            temperature=0.1
        )
        
        content = response.choices[0].message.content
        
        try:
            result = json.loads(content)
            result["tokens_used"] = response.usage.total_tokens
            result["cost"] = self._calculate_openai_cost(response.usage.total_tokens, model)
            return result
        except json.JSONDecodeError:
            # Fallback: create basic result
            sql = self._extract_sql_from_text(content)
            return {
                "sql": sql,
                "params": {},
                "viz_spec": {
                    "type": "table",
                    "title": "Query Results",
                    "description": "Results from your query",
                    "datasource_id": "default",
                    "sql": sql,
                    "params": {},
                    "cache_ttl_seconds": 300
                },
                "explanation": "Generated by GPT-4o-mini",
                "confidence": 0.7,
                "tokens_used": response.usage.total_tokens,
                "cost": self._calculate_openai_cost(response.usage.total_tokens, model)
            }

    async def _generate_with_claude_viz(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Generate SQL and viz spec using Claude."""
        
        # Combine system and user prompts
        combined_prompt = f"{system_prompt}\n\nUser: {user_prompt}\n\nAssistant:"
        
        response = await self.anthropic_client.completions.create(
            model="claude-2.1",
            max_tokens_to_sample=3000,
            prompt=combined_prompt,
            temperature=0.1
        )
        
        content = response.completion
        
        try:
            result = json.loads(content)
            result["tokens_used"] = len(content.split()) * 1.3  # Rough estimate
            result["cost"] = self._calculate_claude_cost(100, len(content.split()))
            return result
        except json.JSONDecodeError:
            # Fallback
            sql = self._extract_sql_from_text(content)
            return {
                "sql": sql,
                "params": {},
                "viz_spec": {
                    "type": "table",
                    "title": "Query Results",
                    "description": "Results from your query",
                    "datasource_id": "default",
                    "sql": sql,
                    "params": {},
                    "cache_ttl_seconds": 300
                },
                "explanation": "Generated by Claude",
                "confidence": 0.7,
                "tokens_used": len(content.split()) * 1.3,
                "cost": self._calculate_claude_cost(100, len(content.split()))
            }