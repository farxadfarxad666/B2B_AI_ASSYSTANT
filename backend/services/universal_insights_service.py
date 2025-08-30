"""
Universal Dynamic Insights Service
Works with ANY database schema - no hardcoding
Automatically detects entities, relationships, and generates appropriate visualizations
"""

from typing import Dict, Any, List, Optional, Tuple
import logging
from datetime import datetime, timedelta
import json
import re
from sqlalchemy import text, inspect, MetaData
from sqlalchemy.engine import Engine
from sqlalchemy.sql import func, select
import pandas as pd
import numpy as np

from infrastructure.external_services.llm_service import LLMService
from infrastructure.database.connection_manager import ConnectionManager

logger = logging.getLogger(__name__)

class UniversalInsightsService:
    """
    Completely dynamic insights service that works with ANY database schema.
    No hardcoded table names, column names, or business logic.
    """
    
    def __init__(self, llm_service: LLMService, connection_manager: ConnectionManager):
        self.llm_service = llm_service
        self.connection_manager = connection_manager
        
    async def analyze_database_schema(self, connection_id: str) -> Dict[str, Any]:
        """
        Dynamically analyze the database schema to understand:
        - Table structures and relationships
        - Data types and patterns
        - Business entities
        """
        try:
            async with self.connection_manager.get_connection(connection_id) as conn:
                engine = conn.engine
                inspector = inspect(engine)
                
                # Get all schemas and tables
                schemas = inspector.get_schema_names()
                schema_info = {}
                
                for schema in schemas:
                    if schema in ['information_schema', 'pg_catalog', 'sys']:
                        continue  # Skip system schemas
                        
                    tables = inspector.get_table_names(schema=schema)
                    schema_info[schema] = {}
                    
                    for table in tables:
                        columns = inspector.get_columns(table, schema=schema)
                        pk = inspector.get_pk_constraint(table, schema=schema)
                        fks = inspector.get_foreign_keys(table, schema=schema)
                        
                        # Analyze table characteristics
                        table_info = {
                            'columns': columns,
                            'primary_key': pk,
                            'foreign_keys': fks,
                            'row_count': await self._get_table_row_count(engine, schema, table),
                            'entity_type': self._detect_entity_type(table, columns),
                            'data_patterns': await self._analyze_data_patterns(engine, schema, table, columns[:5])  # Sample first 5 columns
                        }
                        schema_info[schema][table] = table_info
                
                return schema_info
                
        except Exception as e:
            logger.error(f"Error analyzing schema: {str(e)}")
            raise
            
    def _detect_entity_type(self, table_name: str, columns: List[Dict]) -> str:
        """
        Intelligently detect what type of entity this table represents
        based on naming patterns and column structures.
        """
        table_lower = table_name.lower()
        column_names = [col['name'].lower() for col in columns]
        
        # Entity detection patterns (works for any database)
        entity_patterns = {
            'user': ['user', 'customer', 'client', 'member', 'subscriber', 'account', 'person', 'contact', 'employee', 'staff'],
            'product': ['product', 'item', 'article', 'sku', 'merchandise', 'goods', 'inventory', 'catalog'],
            'transaction': ['order', 'sale', 'transaction', 'payment', 'invoice', 'purchase', 'receipt', 'bill'],
            'location': ['location', 'address', 'store', 'warehouse', 'branch', 'office', 'region', 'country', 'city'],
            'time': ['date', 'calendar', 'period', 'time', 'year', 'month', 'quarter'],
            'category': ['category', 'type', 'class', 'group', 'department', 'division', 'tag', 'label'],
            'relationship': ['mapping', 'junction', 'bridge', 'link', 'association', 'relation'],
            'event': ['event', 'activity', 'log', 'history', 'audit', 'tracking', 'record'],
            'financial': ['account', 'ledger', 'budget', 'expense', 'revenue', 'profit', 'cost'],
            'metric': ['metric', 'measure', 'kpi', 'stat', 'count', 'sum', 'average', 'total']
        }
        
        # Check table name against patterns
        for entity_type, patterns in entity_patterns.items():
            for pattern in patterns:
                if pattern in table_lower:
                    return entity_type
                    
        # Check column names for hints
        if any('email' in col or 'phone' in col for col in column_names):
            return 'user'
        if any('price' in col or 'cost' in col for col in column_names):
            return 'product' if 'product' not in table_lower else 'transaction'
        if any('latitude' in col or 'longitude' in col or 'zip' in col for col in column_names):
            return 'location'
        if any('amount' in col or 'total' in col or 'quantity' in col for col in column_names):
            return 'transaction'
            
        # Check for junction table patterns (usually have multiple foreign keys)
        fk_count = sum(1 for col in columns if 'id' in col['name'].lower() and col['name'].lower() != 'id')
        if fk_count >= 2:
            return 'relationship'
            
        return 'general'  # Default entity type
        
    async def _get_table_row_count(self, engine: Engine, schema: str, table: str) -> int:
        """Get row count for a table."""
        try:
            query = f"SELECT COUNT(*) FROM {schema}.{table}"
            result = engine.execute(text(query))
            return result.scalar()
        except:
            return 0
            
    async def _analyze_data_patterns(self, engine: Engine, schema: str, table: str, columns: List[Dict]) -> Dict:
        """
        Analyze data patterns in table columns to understand the data better.
        """
        patterns = {}
        
        for col in columns:
            col_name = col['name']
            col_type = str(col['type']).lower()
            
            try:
                # Analyze based on data type
                if 'int' in col_type or 'numeric' in col_type or 'decimal' in col_type or 'float' in col_type:
                    # Numeric analysis
                    query = f"""
                    SELECT 
                        MIN({col_name}) as min_val,
                        MAX({col_name}) as max_val,
                        AVG({col_name}) as avg_val,
                        COUNT(DISTINCT {col_name}) as unique_count
                    FROM {schema}.{table}
                    WHERE {col_name} IS NOT NULL
                    LIMIT 1
                    """
                    result = engine.execute(text(query)).first()
                    patterns[col_name] = {
                        'type': 'numeric',
                        'min': float(result[0]) if result[0] else 0,
                        'max': float(result[1]) if result[1] else 0,
                        'avg': float(result[2]) if result[2] else 0,
                        'unique_count': result[3] if result[3] else 0
                    }
                    
                elif 'date' in col_type or 'time' in col_type:
                    # Temporal analysis
                    query = f"""
                    SELECT 
                        MIN({col_name}) as earliest,
                        MAX({col_name}) as latest,
                        COUNT(DISTINCT DATE({col_name})) as unique_dates
                    FROM {schema}.{table}
                    WHERE {col_name} IS NOT NULL
                    LIMIT 1
                    """
                    result = engine.execute(text(query)).first()
                    patterns[col_name] = {
                        'type': 'temporal',
                        'earliest': str(result[0]) if result[0] else None,
                        'latest': str(result[1]) if result[1] else None,
                        'unique_dates': result[2] if result[2] else 0
                    }
                    
                elif 'char' in col_type or 'text' in col_type or 'varchar' in col_type:
                    # Text analysis
                    query = f"""
                    SELECT 
                        COUNT(DISTINCT {col_name}) as unique_count,
                        MAX(LENGTH({col_name})) as max_length
                    FROM {schema}.{table}
                    WHERE {col_name} IS NOT NULL
                    LIMIT 1
                    """
                    result = engine.execute(text(query)).first()
                    patterns[col_name] = {
                        'type': 'text',
                        'unique_count': result[0] if result[0] else 0,
                        'max_length': result[1] if result[1] else 0
                    }
                    
            except Exception as e:
                patterns[col_name] = {'type': 'unknown', 'error': str(e)}
                
        return patterns
        
    async def generate_dynamic_insights(self, connection_id: str, query_result: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Generate insights dynamically based on the actual database structure and data.
        Works with ANY database schema.
        """
        try:
            # First, analyze the schema if not provided with query result
            if not query_result:
                schema_info = await self.analyze_database_schema(connection_id)
            else:
                # Analyze the query result structure
                schema_info = self._analyze_query_result_structure(query_result)
                
            # Generate insights based on discovered patterns
            insights = {
                'entities': [],
                'metrics': [],
                'distributions': [],
                'trends': [],
                'relationships': []
            }
            
            async with self.connection_manager.get_connection(connection_id) as conn:
                engine = conn.engine
                
                # Process each discovered entity type
                for schema_name, tables in schema_info.items():
                    for table_name, table_info in tables.items():
                        entity_type = table_info.get('entity_type', 'general')
                        
                        # Generate appropriate insights based on entity type
                        if entity_type == 'user':
                            insights['entities'].append(await self._generate_user_insights(engine, schema_name, table_name, table_info))
                        elif entity_type == 'product':
                            insights['entities'].append(await self._generate_product_insights(engine, schema_name, table_name, table_info))
                        elif entity_type == 'transaction':
                            insights['metrics'].append(await self._generate_transaction_metrics(engine, schema_name, table_name, table_info))
                        elif entity_type == 'category':
                            insights['distributions'].append(await self._generate_category_distribution(engine, schema_name, table_name, table_info))
                        elif entity_type == 'time':
                            insights['trends'].append(await self._generate_time_trends(engine, schema_name, table_name, table_info))
                        else:
                            # Generic insights for unknown entities
                            insights['entities'].append(await self._generate_generic_insights(engine, schema_name, table_name, table_info))
                
            return self._format_insights_response(insights)
            
        except Exception as e:
            logger.error(f"Error generating insights: {str(e)}")
            return self._generate_fallback_insights(query_result)
            
    def _analyze_query_result_structure(self, query_result: List[Dict]) -> Dict:
        """
        Analyze the structure of a query result to understand the data.
        """
        if not query_result:
            return {}
            
        # Get column names and types from first row
        first_row = query_result[0]
        columns = []
        
        for col_name, value in first_row.items():
            col_type = 'text'  # Default
            
            if isinstance(value, (int, float)):
                col_type = 'numeric'
            elif isinstance(value, datetime):
                col_type = 'temporal'
            elif value and any(date_pattern in str(value) for date_pattern in ['-', '/', 'T']):
                try:
                    datetime.fromisoformat(str(value).replace('Z', '+00:00'))
                    col_type = 'temporal'
                except:
                    pass
                    
            columns.append({
                'name': col_name,
                'type': col_type,
                'sample_values': list(set([row.get(col_name) for row in query_result[:10]]))
            })
            
        # Create a pseudo table info structure
        return {
            'query_result': {
                'dynamic_table': {
                    'columns': columns,
                    'row_count': len(query_result),
                    'entity_type': self._detect_entity_type_from_columns(columns),
                    'data': query_result
                }
            }
        }
        
    def _detect_entity_type_from_columns(self, columns: List[Dict]) -> str:
        """
        Detect entity type from column names when table name is not available.
        """
        column_names = [col['name'].lower() for col in columns]
        
        # Check for common patterns
        if any('customer' in col or 'user' in col or 'email' in col for col in column_names):
            return 'user'
        if any('product' in col or 'item' in col or 'sku' in col for col in column_names):
            return 'product'
        if any('order' in col or 'sale' in col or 'transaction' in col for col in column_names):
            return 'transaction'
        if any('category' in col or 'type' in col or 'group' in col for col in column_names):
            return 'category'
            
        return 'general'
        
    async def _generate_user_insights(self, engine: Engine, schema: str, table: str, table_info: Dict) -> Dict:
        """Generate insights for user/customer entities."""
        insights = {
            'type': 'users',
            'title': f"{table.replace('_', ' ').title()} Analysis",
            'metrics': []
        }
        
        try:
            # Find relevant columns dynamically
            columns = table_info['columns']
            date_cols = [c['name'] for c in columns if 'date' in c['name'].lower() or 'time' in c['name'].lower()]
            status_cols = [c['name'] for c in columns if 'status' in c['name'].lower() or 'type' in c['name'].lower()]
            
            # Total users
            total_query = f"SELECT COUNT(*) FROM {schema}.{table}"
            total = engine.execute(text(total_query)).scalar()
            insights['metrics'].append({'label': 'Total Records', 'value': total})
            
            # New users (if date column exists)
            if date_cols:
                date_col = date_cols[0]
                new_query = f"""
                SELECT COUNT(*) FROM {schema}.{table}
                WHERE {date_col} >= CURRENT_DATE - INTERVAL '30 days'
                """
                new_count = engine.execute(text(new_query)).scalar()
                insights['metrics'].append({'label': 'Recent (30 days)', 'value': new_count})
                
            # User distribution (if status/type column exists)
            if status_cols:
                status_col = status_cols[0]
                dist_query = f"""
                SELECT {status_col}, COUNT(*) as cnt
                FROM {schema}.{table}
                GROUP BY {status_col}
                ORDER BY cnt DESC
                LIMIT 10
                """
                result = engine.execute(text(dist_query))
                distribution = [{'label': row[0] if row[0] else 'Unknown', 'value': row[1]} for row in result]
                insights['distribution'] = distribution
                
        except Exception as e:
            logger.error(f"Error generating user insights: {str(e)}")
            
        return insights
        
    async def _generate_product_insights(self, engine: Engine, schema: str, table: str, table_info: Dict) -> Dict:
        """Generate insights for product entities."""
        insights = {
            'type': 'products',
            'title': f"{table.replace('_', ' ').title()} Analysis",
            'metrics': []
        }
        
        try:
            columns = table_info['columns']
            price_cols = [c['name'] for c in columns if 'price' in c['name'].lower() or 'cost' in c['name'].lower()]
            category_cols = [c['name'] for c in columns if 'category' in c['name'].lower() or 'type' in c['name'].lower()]
            
            # Total products
            total_query = f"SELECT COUNT(*) FROM {schema}.{table}"
            total = engine.execute(text(total_query)).scalar()
            insights['metrics'].append({'label': 'Total Products', 'value': total})
            
            # Price analysis (if price column exists)
            if price_cols:
                price_col = price_cols[0]
                price_query = f"""
                SELECT 
                    MIN({price_col}) as min_price,
                    MAX({price_col}) as max_price,
                    AVG({price_col}) as avg_price
                FROM {schema}.{table}
                WHERE {price_col} IS NOT NULL
                """
                result = engine.execute(text(price_query)).first()
                insights['metrics'].extend([
                    {'label': 'Min Price', 'value': f"${result[0]:.2f}" if result[0] else '$0'},
                    {'label': 'Max Price', 'value': f"${result[1]:.2f}" if result[1] else '$0'},
                    {'label': 'Avg Price', 'value': f"${result[2]:.2f}" if result[2] else '$0'}
                ])
                
        except Exception as e:
            logger.error(f"Error generating product insights: {str(e)}")
            
        return insights
        
    async def _generate_transaction_metrics(self, engine: Engine, schema: str, table: str, table_info: Dict) -> Dict:
        """Generate metrics for transaction entities."""
        metrics = {
            'type': 'transactions',
            'title': f"{table.replace('_', ' ').title()} Metrics",
            'values': []
        }
        
        try:
            columns = table_info['columns']
            amount_cols = [c['name'] for c in columns if 'amount' in c['name'].lower() or 'total' in c['name'].lower()]
            date_cols = [c['name'] for c in columns if 'date' in c['name'].lower()]
            
            # Transaction totals
            if amount_cols:
                amount_col = amount_cols[0]
                date_filter = ""
                
                if date_cols:
                    date_col = date_cols[0]
                    date_filter = f"WHERE {date_col} >= CURRENT_DATE - INTERVAL '30 days'"
                    
                totals_query = f"""
                SELECT 
                    COUNT(*) as transaction_count,
                    SUM({amount_col}) as total_amount,
                    AVG({amount_col}) as avg_amount
                FROM {schema}.{table}
                {date_filter}
                """
                result = engine.execute(text(totals_query)).first()
                
                metrics['values'] = [
                    {'label': 'Transactions', 'value': result[0] if result[0] else 0},
                    {'label': 'Total Volume', 'value': f"${result[1]:.2f}" if result[1] else '$0'},
                    {'label': 'Avg Transaction', 'value': f"${result[2]:.2f}" if result[2] else '$0'}
                ]
                
        except Exception as e:
            logger.error(f"Error generating transaction metrics: {str(e)}")
            
        return metrics
        
    async def _generate_category_distribution(self, engine: Engine, schema: str, table: str, table_info: Dict) -> Dict:
        """Generate distribution insights for category entities."""
        distribution = {
            'type': 'distribution',
            'title': f"{table.replace('_', ' ').title()} Distribution",
            'data': []
        }
        
        try:
            # Get the name column (usually first text column)
            columns = table_info['columns']
            name_cols = [c['name'] for c in columns if 'name' in c['name'].lower() or 'title' in c['name'].lower()]
            
            if name_cols:
                name_col = name_cols[0]
                
                # Get distribution with counts
                dist_query = f"""
                SELECT {name_col}, COUNT(*) as cnt
                FROM {schema}.{table}
                GROUP BY {name_col}
                ORDER BY cnt DESC
                LIMIT 15
                """
                result = engine.execute(text(dist_query))
                
                distribution['data'] = [
                    {'label': row[0] if row[0] else 'Unknown', 'value': row[1]} 
                    for row in result
                ]
                
        except Exception as e:
            logger.error(f"Error generating category distribution: {str(e)}")
            
        return distribution
        
    async def _generate_time_trends(self, engine: Engine, schema: str, table: str, table_info: Dict) -> Dict:
        """Generate time-based trend insights."""
        trends = {
            'type': 'trends',
            'title': f"{table.replace('_', ' ').title()} Trends",
            'data': []
        }
        
        # Implementation for time-based trends
        # Would analyze date columns and create time series data
        
        return trends
        
    async def _generate_generic_insights(self, engine: Engine, schema: str, table: str, table_info: Dict) -> Dict:
        """Generate generic insights for unclassified entities."""
        insights = {
            'type': 'general',
            'title': f"{table.replace('_', ' ').title()} Overview",
            'metrics': []
        }
        
        try:
            # Row count
            count_query = f"SELECT COUNT(*) FROM {schema}.{table}"
            count = engine.execute(text(count_query)).scalar()
            insights['metrics'].append({'label': 'Total Records', 'value': count})
            
            # Column count
            insights['metrics'].append({'label': 'Total Fields', 'value': len(table_info['columns'])})
            
            # Find unique counts for interesting columns
            for col in table_info['columns'][:5]:  # First 5 columns
                col_name = col['name']
                try:
                    unique_query = f"SELECT COUNT(DISTINCT {col_name}) FROM {schema}.{table}"
                    unique_count = engine.execute(text(unique_query)).scalar()
                    insights['metrics'].append({
                        'label': f"Unique {col_name.replace('_', ' ').title()}",
                        'value': unique_count
                    })
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error generating generic insights: {str(e)}")
            
        return insights
        
    def _format_insights_response(self, insights: Dict) -> Dict:
        """
        Format insights into a response structure that frontend can handle.
        This is completely dynamic and works with any data structure.
        """
        response = {
            'tabs': [],
            'summary': {
                'total_entities': len(insights['entities']),
                'total_metrics': len(insights['metrics']),
                'data_quality': 'good'
            }
        }
        
        # Create tabs dynamically based on discovered entities
        for entity in insights['entities']:
            tab = {
                'id': entity['type'],
                'name': entity['title'],
                'type': entity['type'],
                'kpis': entity.get('metrics', []),
                'distribution': entity.get('distribution', []),
                'insights': []
            }
            response['tabs'].append(tab)
            
        # Add metrics tab if any metrics exist
        if insights['metrics']:
            metrics_tab = {
                'id': 'metrics',
                'name': 'Key Metrics',
                'type': 'metrics',
                'kpis': [],
                'insights': []
            }
            for metric in insights['metrics']:
                metrics_tab['kpis'].extend(metric.get('values', []))
            response['tabs'].append(metrics_tab)
            
        # Add distributions tab
        if insights['distributions']:
            dist_tab = {
                'id': 'distributions',
                'name': 'Data Distributions',
                'type': 'distributions',
                'charts': insights['distributions'],
                'insights': []
            }
            response['tabs'].append(dist_tab)
            
        return response
        
    def _generate_fallback_insights(self, query_result: Optional[List[Dict]]) -> Dict:
        """
        Generate basic fallback insights when advanced analysis fails.
        """
        if not query_result:
            return {
                'tabs': [{
                    'id': 'overview',
                    'name': 'Data Overview',
                    'type': 'general',
                    'kpis': [{'label': 'No data available', 'value': 0}],
                    'insights': ['No data to analyze']
                }]
            }
            
        # Basic analysis of query result
        total_records = len(query_result)
        columns = list(query_result[0].keys()) if query_result else []
        
        return {
            'tabs': [{
                'id': 'overview',
                'name': 'Query Results',
                'type': 'general',
                'kpis': [
                    {'label': 'Total Records', 'value': total_records},
                    {'label': 'Total Columns', 'value': len(columns)}
                ],
                'charts': [],
                'insights': [
                    f"Found {total_records} records with {len(columns)} fields",
                    f"Fields: {', '.join(columns[:5])}{'...' if len(columns) > 5 else ''}"
                ]
            }],
            'summary': {
                'total_entities': 1,
                'data_quality': 'basic'
            }
        }