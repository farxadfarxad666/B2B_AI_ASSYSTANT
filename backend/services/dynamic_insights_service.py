"""
Dynamic Insights Service - Generates real-time insights from query results
"""
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from uuid import UUID
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass
import structlog

from services.query_service import QueryService
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.external_services.llm_service import LLMService

logger = structlog.get_logger()


@dataclass
class InsightMetric:
    """Represents a single insight metric"""
    name: str
    value: Any
    percentage_change: Optional[float] = None
    trend: str = "stable"  # "up", "down", "stable"
    category: str = "general"
    description: str = ""


@dataclass
class DashboardInsights:
    """Complete dashboard insights"""
    title: str
    summary: str
    key_metrics: List[InsightMetric]
    departments: Dict[str, Any]
    customers: Dict[str, Any]
    sales: Dict[str, Any]
    charts: List[Dict[str, Any]]
    recommendations: List[str]


class DynamicInsightsService:
    """Service for generating dynamic insights from query results"""
    
    def __init__(self, query_service: QueryService, connection_repository: ConnectionRepository):
        self.query_service = query_service
        self.connection_repository = connection_repository
        self.llm_service = LLMService()
    
    async def generate_comprehensive_insights(
        self, 
        connection_id: UUID, 
        user_query: str,
        base_data: List[Dict[str, Any]] = None
    ) -> DashboardInsights:
        """Generate comprehensive insights based on user query and data analysis"""
        
        logger.info("Generating comprehensive insights", 
                   connection_id=connection_id, 
                   user_query=user_query,
                   base_data_count=len(base_data) if base_data else 0)
        
        # If no base data provided, execute a comprehensive query
        if not base_data:
            base_data = await self._execute_comprehensive_query(connection_id, user_query)
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(base_data) if base_data else pd.DataFrame()
        
        if df.empty:
            return self._create_empty_insights()
        
        # Generate insights in parallel
        tasks = [
            self._analyze_departments(connection_id, df),
            self._analyze_customers(connection_id, df),
            self._analyze_sales(connection_id, df),
            self._generate_key_metrics(connection_id, df),
            self._create_visualizations(df),
        ]
        
        departments, customers, sales, key_metrics, charts = await asyncio.gather(*tasks)
        
        # Generate AI-powered recommendations
        recommendations = await self._generate_recommendations(df, user_query)
        
        # Create comprehensive summary
        summary = await self._generate_summary(departments, customers, sales, key_metrics)
        
        return DashboardInsights(
            title=f"Business Intelligence Insights",
            summary=summary,
            key_metrics=key_metrics,
            departments=departments,
            customers=customers,
            sales=sales,
            charts=charts,
            recommendations=recommendations
        )
    
    async def _execute_comprehensive_query(self, connection_id: UUID, user_query: str) -> List[Dict[str, Any]]:
        """Execute a comprehensive query to gather data for analysis"""
        
        # Get database connection to understand schema
        connection = await self.connection_repository.get_by_id(connection_id)
        if not connection:
            return []
        
        try:
            # Generate a comprehensive SQL query based on user intent
            comprehensive_sql = await self._generate_comprehensive_sql(connection_id, user_query)
            
            # Execute the query using our query service
            from infrastructure.database.customer_db import CustomerDatabaseService
            from domain.value_objects.database_connection import DatabaseConnection
            
            db_service = CustomerDatabaseService()
            db_connection = DatabaseConnection(
                database_type=connection.database_type,
                host=connection.host,
                port=connection.port,
                database=connection.database_name,
                username=connection.username,
                password=connection.password
            )
            
            result = await db_service.execute_query(db_connection, comprehensive_sql, limit=1000)
            return result.get('rows', [])
            
        except Exception as e:
            logger.error("Failed to execute comprehensive query", error=str(e))
            return []
    
    async def _generate_comprehensive_sql(self, connection_id: UUID, user_query: str) -> str:
        """Generate comprehensive SQL dynamically based on cached schema for ANY database"""
        
        try:
            # Get cached schema
            from services.schema_cache_service import SchemaCacheService
            schema_service = SchemaCacheService(self.connection_repository)
            cached_schema = await schema_service.get_or_discover_schema(connection_id)
            
            if not cached_schema:
                logger.error("No cached schema available")
                return "SELECT 1 as id, 'No schema' as message"
            
            # Use LLM to generate comprehensive insights query based on the schema
            insights_queries = await self._generate_insights_queries_from_schema(cached_schema, user_query)
            
            if not insights_queries:
                # Fallback to a simple query
                return self._generate_fallback_query(cached_schema)
            
            # Combine queries into a comprehensive result set
            return self._combine_insights_queries(insights_queries, cached_schema)
            
        except Exception as e:
            logger.error("Failed to generate comprehensive SQL", error=str(e))
            return "SELECT 1 as id, 'Error generating query' as message"
    
    async def _generate_insights_queries_from_schema(self, cached_schema: Any, user_query: str) -> List[str]:
        """Use LLM to generate insights queries based on the database schema"""
        
        # Build a concise schema summary for the LLM
        schema_summary = self._build_schema_summary_for_insights(cached_schema)
        
        prompt = f"""
        Based on this database schema, generate SQL queries to gather comprehensive business insights.
        
        Database Schema Summary:
        {schema_summary}
        
        User Request: {user_query}
        
        Generate 3-5 SQL queries that will provide:
        1. Key aggregated metrics (counts, sums, averages)
        2. Category breakdowns (departments, products, customers, etc.)
        3. Time-based trends if date columns exist
        4. Top performers or rankings
        5. Relationships between entities
        
        Each query should return results in this format:
        - DataType (string): Category of data (e.g., 'Department', 'Customer', 'Product')
        - Name (string): Item name
        - Value1 (numeric): Primary metric
        - Value2 (numeric): Secondary metric
        - Value3 (numeric): Tertiary metric
        - Value4 (string): Category or type
        - Value5 (numeric): Additional metric
        - DateValue (timestamp): Date reference
        
        Return ONLY valid SQL queries, one per line, no explanations.
        Use COALESCE to handle nulls and ensure numeric fields return 0 instead of null.
        """
        
        try:
            response = await self.llm_service.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.3
            )
            
            queries_text = response.choices[0].message.content
            # Parse queries from response
            queries = [q.strip() for q in queries_text.split(';') if q.strip() and 'SELECT' in q.upper()]
            
            return queries[:5]  # Limit to 5 queries
            
        except Exception as e:
            logger.error("Failed to generate insights queries via LLM", error=str(e))
            return []
    
    def _build_schema_summary_for_insights(self, cached_schema: Any) -> str:
        """Build a concise schema summary for insights generation"""
        
        summary_lines = []
        summary_lines.append(f"Database: {cached_schema.database_name} ({cached_schema.database_type})")
        summary_lines.append(f"Total Tables: {cached_schema.statistics.get('total_tables', 0)}")
        summary_lines.append("\nKey Tables:")
        
        # Focus on tables likely to contain business data
        business_keywords = ['customer', 'order', 'sale', 'product', 'employee', 'department', 
                           'invoice', 'payment', 'transaction', 'user', 'account', 'inventory',
                           'supplier', 'vendor', 'purchase', 'revenue', 'person', 'staff']
        
        relevant_tables = []
        for schema_name, tables in cached_schema.schemas.items():
            for table in tables:
                table_name_lower = table.table_name.lower()
                if any(keyword in table_name_lower for keyword in business_keywords):
                    relevant_tables.append(table)
        
        # Show up to 10 most relevant tables
        for table in relevant_tables[:10]:
            key_columns = [col.name for col in table.columns if col.is_primary_key or col.is_foreign_key or 
                          any(k in col.name.lower() for k in ['amount', 'price', 'total', 'count', 'date', 'name'])]
            summary_lines.append(f"  - {table.full_name}: {len(table.columns)} columns, key: {', '.join(key_columns[:5])}")
        
        return "\n".join(summary_lines)
    
    def _combine_insights_queries(self, queries: List[str], cached_schema: Any) -> str:
        """Combine multiple insights queries into a single comprehensive query"""
        
        if not queries:
            return self._generate_fallback_query(cached_schema)
        
        # If we have multiple queries, combine them with UNION ALL
        combined_parts = []
        for i, query in enumerate(queries):
            # Wrap each query to ensure consistent column names
            wrapped = f"""
            SELECT 
                COALESCE(DataType, 'Unknown') as DataType,
                COALESCE(Name, 'Unknown') as Name,
                COALESCE(Value1, 0) as Value1,
                COALESCE(Value2, 0) as Value2,
                COALESCE(Value3, 0) as Value3,
                COALESCE(Value4, 'N/A') as Value4,
                COALESCE(Value5, 0) as Value5,
                COALESCE(DateValue, CURRENT_TIMESTAMP) as DateValue
            FROM ({query}) as query_{i}
            """
            combined_parts.append(wrapped)
        
        combined_query = " UNION ALL ".join(combined_parts)
        return f"{combined_query} LIMIT 500"
    
    def _generate_fallback_query(self, cached_schema: Any) -> str:
        """Generate a simple fallback query when LLM fails"""
        
        # Find the first table with data
        for schema_name, tables in cached_schema.schemas.items():
            if tables:
                table = tables[0]
                return f"""
                SELECT 
                    '{table.table_name}' as DataType,
                    CAST(1 as VARCHAR(255)) as Name,
                    COUNT(*) as Value1,
                    0 as Value2,
                    0 as Value3,
                    'Fallback' as Value4,
                    0 as Value5,
                    CURRENT_TIMESTAMP as DateValue
                FROM {table.full_name}
                LIMIT 10
                """
        
        return "SELECT 1 as id, 'No tables found' as message"
    
    async def _analyze_departments(self, connection_id: UUID, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze organizational/department-like data dynamically"""
        
        # Look for department-like data (could be Department, Organization, Division, Team, etc.)
        dept_keywords = ['department', 'division', 'team', 'organization', 'branch', 'office', 'group']
        dept_data = pd.DataFrame()
        
        if 'datatype' in df.columns:
            df_lower = df.copy()
            df_lower['datatype_lower'] = df['datatype'].str.lower() if df['datatype'].dtype == 'object' else df['datatype']
            for keyword in dept_keywords:
                mask = df_lower['datatype_lower'].str.contains(keyword, na=False)
                if mask.any():
                    dept_data = df[mask]
                    break
        
        if dept_data.empty and 'DataType' in df.columns:
            # Try with uppercase column
            for keyword in dept_keywords:
                mask = df['DataType'].str.lower().str.contains(keyword, na=False)
                if mask.any():
                    dept_data = df[mask]
                    break
        
        if dept_data.empty:
            # No department-like data found, try to infer from data patterns
            return self._infer_organizational_insights(df)
        
        # Process department data dynamically
        total_count = dept_data['Value1'].sum() if 'Value1' in dept_data.columns else len(dept_data)
        total_value = dept_data['Value3'].sum() if 'Value3' in dept_data.columns else 0
        
        breakdown = []
        for _, row in dept_data.iterrows():
            count = float(row.get('Value1', 1) or 1)
            value = float(row.get('Value3', 0) or 0)
            secondary = float(row.get('Value2', 0) or 0)
            
            breakdown.append({
                "department": str(row.get('Name', row.get('name', 'Unknown'))),
                "employee_count": int(count),
                "employee_percentage": round((count / total_count * 100) if total_count > 0 else 0, 1),
                "avg_hourly_rate": round(secondary, 2),
                "total_payroll": round(value, 2),
                "payroll_percentage": round((value / total_value * 100) if total_value > 0 else 0, 1)
            })
        
        # Sort by count
        breakdown.sort(key=lambda x: x["employee_count"], reverse=True)
        
        insights = [
            f"Largest unit: {breakdown[0]['department']} ({breakdown[0]['employee_percentage']}%)" if breakdown else "No organizational data",
            f"Total units analyzed: {len(breakdown)}",
            f"Average size per unit: {round(total_count / len(breakdown)) if breakdown else 0}"
        ]
        
        return {
            "total_departments": len(breakdown),
            "total_employees": int(total_count),
            "total_payroll": round(float(total_value), 2),
            "breakdown": breakdown[:10],  # Limit to top 10
            "insights": insights
        }
    
    def _infer_organizational_insights(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Infer organizational insights from generic data"""
        
        # Try to find any grouping or categorical data
        if df.empty:
            return {"total_departments": 0, "breakdown": [], "insights": ["No organizational data available"]}
        
        # Look for categorical columns that might represent groups
        categorical_cols = []
        for col in df.columns:
            if df[col].dtype == 'object' and df[col].nunique() < 50:  # Reasonable number of categories
                categorical_cols.append(col)
        
        if not categorical_cols:
            return {"total_departments": 0, "breakdown": [], "insights": ["No categorical data found"]}
        
        # Use the first categorical column as proxy for departments
        group_col = categorical_cols[0]
        grouped = df.groupby(group_col).size().reset_index(name='count')
        
        breakdown = []
        total = grouped['count'].sum()
        for _, row in grouped.iterrows():
            breakdown.append({
                "department": str(row[group_col]),
                "employee_count": int(row['count']),
                "employee_percentage": round((row['count'] / total * 100) if total > 0 else 0, 1),
                "avg_hourly_rate": 0,
                "total_payroll": 0,
                "payroll_percentage": 0
            })
        
        breakdown.sort(key=lambda x: x["employee_count"], reverse=True)
        
        return {
            "total_departments": len(breakdown),
            "total_employees": int(total),
            "total_payroll": 0,
            "breakdown": breakdown[:10],
            "insights": [
                f"Data grouped by {group_col}",
                f"Total groups: {len(breakdown)}",
                f"Largest group: {breakdown[0]['department'] if breakdown else 'N/A'}"
            ]
        }
    
    async def _analyze_customers(self, connection_id: UUID, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze customer/person/user data dynamically"""
        
        # Look for customer-like data
        customer_keywords = ['customer', 'client', 'person', 'user', 'account', 'member', 'contact', 'buyer']
        customer_data = pd.DataFrame()
        
        if 'datatype' in df.columns or 'DataType' in df.columns:
            dtype_col = 'DataType' if 'DataType' in df.columns else 'datatype'
            for keyword in customer_keywords:
                mask = df[dtype_col].str.lower().str.contains(keyword, na=False)
                if mask.any():
                    customer_data = df[mask]
                    break
        
        if customer_data.empty:
            # Try to find any entity that looks like customer data
            return self._infer_customer_insights(df)
        
        # Process customer data dynamically
        total_customers = len(customer_data)
        total_revenue = customer_data['Value2'].sum() if 'Value2' in customer_data.columns else 0
        total_orders = customer_data['Value1'].sum() if 'Value1' in customer_data.columns else total_customers
        avg_value = customer_data['Value5'].mean() if 'Value5' in customer_data.columns else 0
        
        # Group by category if available
        category_col = 'Value4' if 'Value4' in customer_data.columns else None
        customer_breakdown = []
        
        if category_col and customer_data[category_col].notna().any():
            category_counts = customer_data[category_col].value_counts()
            for category, count in category_counts.items():
                customer_breakdown.append({
                    "name": str(category),
                    "count": int(count),
                    "percentage": round((count / total_customers * 100) if total_customers > 0 else 0, 1),
                    "revenue": float(customer_data[customer_data[category_col] == category]['Value2'].sum() if 'Value2' in customer_data.columns else 0)
                })
        else:
            # Create a simple breakdown by value ranges
            if 'Value2' in customer_data.columns:
                top_customers = customer_data.nlargest(10, 'Value2')
                for _, row in top_customers.iterrows():
                    customer_breakdown.append({
                        "name": str(row.get('Name', row.get('name', 'Customer'))),
                        "count": 1,
                        "percentage": round((1 / total_customers * 100) if total_customers > 0 else 0, 1),
                        "revenue": float(row.get('Value2', 0))
                    })
        
        customer_breakdown.sort(key=lambda x: x.get('revenue', x['count']), reverse=True)
        
        insights = [
            f"Total entities: {total_customers}",
            f"Total value: ${total_revenue:,.2f}" if total_revenue > 0 else "No revenue data",
            f"Categories identified: {len(customer_breakdown)}"
        ]
        
        return {
            "total_customers": total_customers,
            "total_revenue": float(total_revenue),
            "total_orders": int(total_orders),
            "avg_order_value": float(avg_value),
            "high_value_customers": len([c for c in customer_breakdown if c.get('revenue', 0) > avg_value]),
            "top_customers": customer_breakdown[:10],
            "metrics": {
                "categories": len(customer_breakdown),
                "avg_per_category": round(total_customers / len(customer_breakdown)) if customer_breakdown else 0
            },
            "insights": insights
        }
    
    def _infer_customer_insights(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Infer customer insights from generic data"""
        
        if df.empty:
            return {"total_customers": 0, "metrics": {}, "top_customers": [], "insights": ["No customer data available"]}
        
        # Use any name-like column as proxy for customers
        name_cols = [col for col in df.columns if 'name' in col.lower() or col.lower() in ['name', 'title', 'description']]
        
        if name_cols:
            # Count unique values in name column
            total = df[name_cols[0]].nunique()
            top_items = df[name_cols[0]].value_counts().head(10)
            
            breakdown = []
            for name, count in top_items.items():
                breakdown.append({
                    "name": str(name),
                    "count": int(count),
                    "percentage": round((count / len(df) * 100), 1),
                    "revenue": 0
                })
            
            return {
                "total_customers": total,
                "total_revenue": 0,
                "total_orders": len(df),
                "avg_order_value": 0,
                "high_value_customers": 0,
                "top_customers": breakdown,
                "metrics": {"unique_entries": total},
                "insights": [f"Found {total} unique entries in {name_cols[0]}"]
            }
        
        return {
            "total_customers": len(df),
            "total_revenue": 0,
            "total_orders": 0,
            "avg_order_value": 0,
            "high_value_customers": 0,
            "top_customers": [],
            "metrics": {},
            "insights": ["Unable to identify customer-specific data"]
        }
    
    async def _analyze_sales(self, connection_id: UUID, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze sales/revenue/product data dynamically"""
        
        # Look for sales-like data
        sales_keywords = ['sale', 'order', 'revenue', 'product', 'invoice', 'transaction', 'payment', 'purchase']
        sales_data = pd.DataFrame()
        
        if 'datatype' in df.columns or 'DataType' in df.columns:
            dtype_col = 'DataType' if 'DataType' in df.columns else 'datatype'
            for keyword in sales_keywords:
                mask = df[dtype_col].str.lower().str.contains(keyword, na=False)
                if mask.any():
                    sales_data = df[mask]
                    break
        
        if sales_data.empty:
            # Try to infer from numeric columns
            return self._infer_sales_insights(df)
        
        # Process sales data dynamically
        total_items = len(sales_data)
        total_revenue = sales_data['Value2'].sum() if 'Value2' in sales_data.columns else sales_data['Value1'].sum() if 'Value1' in sales_data.columns else 0
        total_cost = sales_data['Value3'].sum() if 'Value3' in sales_data.columns else 0
        avg_price = sales_data['Value2'].mean() if 'Value2' in sales_data.columns else 0
        avg_cost = sales_data['Value3'].mean() if 'Value3' in sales_data.columns else 0
        
        # Category breakdown
        category_breakdown = []
        if 'Value4' in sales_data.columns:
            categories = sales_data['Value4'].value_counts()
            for category, count in categories.items():
                if category and str(category).lower() not in ['none', 'null', 'n/a']:
                    category_revenue = sales_data[sales_data['Value4'] == category]['Value2'].sum() if 'Value2' in sales_data.columns else 0
                    category_breakdown.append({
                        "category": str(category),
                        "product_count": int(count),
                        "percentage": round((count / total_items * 100) if total_items > 0 else 0, 1),
                        "revenue": float(category_revenue)
                    })
        
        category_breakdown.sort(key=lambda x: x.get('revenue', x['product_count']), reverse=True)
        
        # Calculate metrics
        profit_margin = ((avg_price - avg_cost) / avg_price * 100) if avg_price > 0 else 0
        high_value_items = len(sales_data[sales_data['Value2'] >= avg_price]) if 'Value2' in sales_data.columns and avg_price > 0 else 0
        
        # Create trends (could be enhanced with date analysis if DateValue column has real dates)
        trends = []
        if 'DateValue' in sales_data.columns:
            try:
                sales_data['DateValue'] = pd.to_datetime(sales_data['DateValue'])
                monthly = sales_data.groupby(pd.Grouper(key='DateValue', freq='M')).agg({
                    'Value2': 'sum' if 'Value2' in sales_data.columns else 'count',
                    'Value1': 'count'
                }).reset_index()
                
                for _, row in monthly.iterrows():
                    trends.append({
                        "period": row['DateValue'].strftime('%Y-%m'),
                        "revenue": float(row.get('Value2', 0)),
                        "orders": int(row.get('Value1', 0)),
                        "customers": int(row.get('Value1', 0)),
                        "avg_order_value": float(row.get('Value2', 0) / row.get('Value1', 1) if row.get('Value1', 0) > 0 else 0)
                    })
            except:
                pass
        
        if not trends:
            # Create a single summary trend
            trends = [{
                "period": "Current Period",
                "revenue": round(float(total_revenue), 2),
                "orders": total_items,
                "customers": total_items,
                "avg_order_value": round(float(avg_price), 2)
            }]
        
        # Calculate growth rate
        growth_rate = 0
        if len(trends) >= 2:
            latest = trends[-1]['revenue']
            previous = trends[-2]['revenue']
            growth_rate = ((latest - previous) / previous * 100) if previous > 0 else 0
        elif profit_margin > 0:
            growth_rate = profit_margin  # Use profit margin as proxy
        
        insights = [
            f"Total items analyzed: {total_items}",
            f"Total value: ${total_revenue:,.2f}" if total_revenue > 0 else "No revenue data",
            f"Average price: ${avg_price:,.2f}" if avg_price > 0 else "No pricing data",
            f"Profit margin: {profit_margin:.1f}%" if profit_margin > 0 else "Unable to calculate margin"
        ]
        
        return {
            "total_revenue": round(float(total_revenue), 2),
            "monthly_trends": trends[:12],  # Limit to 12 months
            "growth_rate": round(growth_rate, 1),
            "best_month": max(trends, key=lambda x: x['revenue']) if trends else None,
            "product_categories": category_breakdown[:10],  # Top 10 categories
            "metrics": {
                "total_items": total_items,
                "avg_price": round(float(avg_price), 2),
                "avg_cost": round(float(avg_cost), 2),
                "profit_margin": round(profit_margin, 1),
                "high_value_items": high_value_items
            },
            "insights": insights
        }
    
    def _infer_sales_insights(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Infer sales insights from generic numeric data"""
        
        if df.empty:
            return {"total_revenue": 0, "trends": [], "growth_rate": 0, "insights": ["No sales data available"]}
        
        # Find numeric columns that might represent values
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if not numeric_cols:
            return {"total_revenue": 0, "trends": [], "growth_rate": 0, "insights": ["No numeric data found"]}
        
        # Use the first numeric column as revenue proxy
        value_col = numeric_cols[0]
        total_value = df[value_col].sum()
        avg_value = df[value_col].mean()
        
        trends = [{
            "period": "Current Dataset",
            "revenue": float(total_value),
            "orders": len(df),
            "customers": len(df),
            "avg_order_value": float(avg_value)
        }]
        
        return {
            "total_revenue": float(total_value),
            "monthly_trends": trends,
            "growth_rate": 0,
            "best_month": trends[0],
            "product_categories": [],
            "metrics": {
                "total_items": len(df),
                "avg_value": float(avg_value),
                "column_analyzed": value_col
            },
            "insights": [
                f"Analyzed {value_col} column",
                f"Total value: {total_value:,.2f}",
                f"Average: {avg_value:,.2f}"
            ]
        }
    
    async def _generate_key_metrics(self, connection_id: UUID, df: pd.DataFrame) -> List[InsightMetric]:
        """Generate key performance metrics"""
        
        metrics = []
        
        # Department metrics
        dept_data = df[df['DataType'] == 'Department'] if 'DataType' in df.columns else pd.DataFrame()
        if not dept_data.empty:
            total_employees = dept_data['Value1'].sum() if 'Value1' in dept_data.columns else 0
            avg_hourly_rate = dept_data['Value2'].mean() if 'Value2' in dept_data.columns else 0
            
            metrics.extend([
                InsightMetric(
                    name="Total Employees",
                    value=int(total_employees),
                    category="departments",
                    description="Total employees across all departments"
                ),
                InsightMetric(
                    name="Departments Count", 
                    value=len(dept_data),
                    category="departments",
                    description="Number of active departments"
                ),
                InsightMetric(
                    name="Avg Hourly Rate",
                    value=f"${avg_hourly_rate:.2f}",
                    category="departments", 
                    description="Average hourly rate across departments"
                )
            ])
        
        # Customer metrics
        customer_data = df[df['DataType'] == 'Customer'] if 'DataType' in df.columns else pd.DataFrame()
        if not customer_data.empty:
            total_customers = len(customer_data)
            total_revenue = customer_data['Value2'].sum() if 'Value2' in customer_data.columns else 0
            avg_order_value = customer_data['Value3'].mean() if 'Value3' in customer_data.columns else 0
            
            metrics.extend([
                InsightMetric(
                    name="Active Customers",
                    value=total_customers,
                    category="customers",
                    description="Customers with recent orders"
                ),
                InsightMetric(
                    name="Total Revenue",
                    value=f"${total_revenue:,.2f}",
                    category="customers",
                    description="Total customer revenue"
                ),
                InsightMetric(
                    name="Avg Order Value",
                    value=f"${avg_order_value:.2f}",
                    category="customers",
                    description="Average order value per customer"
                )
            ])
        
        # Sales metrics  
        sales_data = df[df['DataType'] == 'Sales'] if 'DataType' in df.columns else pd.DataFrame()
        if not sales_data.empty and len(sales_data) >= 2:
            # Calculate month-over-month growth
            latest_revenue = float(sales_data.iloc[-1]['Value2']) if 'Value2' in sales_data.columns else 0
            previous_revenue = float(sales_data.iloc[-2]['Value2']) if 'Value2' in sales_data.columns else 0
            mom_growth = ((latest_revenue - previous_revenue) / previous_revenue * 100) if previous_revenue > 0 else 0
            
            metrics.append(
                InsightMetric(
                    name="Month-over-Month Growth",
                    value=f"{mom_growth:+.1f}%",
                    percentage_change=mom_growth,
                    trend="up" if mom_growth > 0 else "down" if mom_growth < 0 else "stable",
                    category="sales",
                    description="Revenue growth compared to previous month"
                )
            )
        
        return metrics
    
    async def _create_visualizations(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Create visualization specifications for the data"""
        
        charts = []
        
        # Department Distribution Chart
        dept_data = df[df['DataType'] == 'Department'] if 'DataType' in df.columns else pd.DataFrame()
        if not dept_data.empty:
            dept_chart_data = []
            for _, row in dept_data.iterrows():
                dept_chart_data.append({
                    "name": row.get('Name', 'Unknown'),
                    "value": int(row.get('Value1', 0) or 0),  # Employee count
                    "percentage": 0  # Will be calculated on frontend
                })
            
            charts.append({
                "id": "department-distribution",
                "title": "Employee Distribution by Department",
                "type": "doughnut",
                "data": dept_chart_data,
                "description": "Breakdown of employees across departments"
            })
        
        # Person Types Chart
        person_data = df[df['DataType'] == 'Person'] if 'DataType' in df.columns else pd.DataFrame()
        if not person_data.empty:
            person_types = person_data['Value4'].value_counts() if 'Value4' in person_data.columns else {}
            person_chart_data = []
            
            for person_type, count in person_types.items():
                person_type_name = {
                    'SC': 'Store Contact',
                    'IN': 'Individual Customer', 
                    'SP': 'Sales Person',
                    'EM': 'Employee',
                    'VC': 'Vendor Contact'
                }.get(person_type, person_type)
                
                person_chart_data.append({
                    "name": person_type_name,
                    "value": int(count),
                    "percentage": round((count / len(person_data) * 100) if len(person_data) > 0 else 0, 1)
                })
            
            charts.append({
                "id": "person-types",
                "title": "Person Types Distribution",
                "type": "doughnut",
                "data": person_chart_data,
                "description": "Breakdown of different person types in the system"
            })
        
        # Product Price Analysis Chart
        product_data = df[df['DataType'] == 'Product'] if 'DataType' in df.columns else pd.DataFrame()
        if not product_data.empty:
            top_products = product_data.nlargest(10, 'Value2') if 'Value2' in product_data.columns else product_data.head(10)
            product_chart_data = []
            
            for _, row in top_products.iterrows():
                list_price = float(row.get('Value2', 0) or 0)
                cost = float(row.get('Value3', 0) or 0)
                product_name = row.get('Name', 'Unknown')
                if len(product_name) > 25:
                    product_name = product_name[:25] + "..."
                
                product_chart_data.append({
                    "name": product_name,
                    "list_price": round(list_price, 2),
                    "cost": round(cost, 2),
                    "margin": round(((list_price - cost) / list_price * 100) if list_price > 0 else 0, 1)
                })
            
            charts.append({
                "id": "product-pricing",
                "title": "Top 10 Products by List Price",
                "type": "bar",
                "data": product_chart_data,
                "description": "Highest priced products with cost and margin analysis"
            })
        
        return charts
    
    async def _generate_recommendations(self, df: pd.DataFrame, user_query: str) -> List[str]:
        """Generate AI-powered business recommendations"""
        
        try:
            # Create a summary of the data for the LLM
            data_summary = {
                "total_records": len(df),
                "data_types": df['DataType'].value_counts().to_dict() if 'DataType' in df.columns else {},
                "user_query": user_query
            }
            
            # Use LLM to generate insights
            prompt = f"""
            Based on this business data analysis, provide 3-5 specific, actionable business recommendations:
            
            User Query: {user_query}
            Data Summary: {data_summary}
            
            Focus on:
            - Operational improvements
            - Revenue optimization opportunities  
            - Customer relationship enhancements
            - Department efficiency gains
            
            Provide specific, measurable recommendations in a list format.
            """
            
            if self.llm_service.openai_client:
                response = await self.llm_service.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=500,
                    temperature=0.3
                )
                
                recommendations_text = response.choices[0].message.content
                # Parse into list
                recommendations = [
                    line.strip().lstrip('-').lstrip('•').strip() 
                    for line in recommendations_text.split('\n') 
                    if line.strip() and not line.strip().startswith('#')
                ]
                
                return recommendations[:5]  # Limit to 5 recommendations
            
        except Exception as e:
            logger.warning("Failed to generate AI recommendations", error=str(e))
        
        # Fallback recommendations
        return [
            "Analyze top-performing departments for best practices to replicate",
            "Focus on high-value customer retention strategies",
            "Investigate seasonal trends for better inventory planning",
            "Consider cross-selling opportunities with existing customers",
            "Optimize department resource allocation based on performance metrics"
        ]
    
    async def _generate_summary(self, departments: Dict, customers: Dict, sales: Dict, metrics: List[InsightMetric]) -> str:
        """Generate executive summary of insights"""
        
        dept_count = departments.get('total_departments', 0)
        employee_count = departments.get('total_employees', 0)
        customer_count = customers.get('total_customers', 0)
        total_revenue = customers.get('total_revenue', 0)
        
        summary = f"Analysis reveals {dept_count} departments with {employee_count} total employees, "
        summary += f"{customer_count} active customers generating ${total_revenue:,.2f} in revenue. "
        
        # Add growth insight if available
        growth_metrics = [m for m in metrics if m.percentage_change is not None]
        if growth_metrics:
            best_growth = max(growth_metrics, key=lambda x: x.percentage_change or 0)
            summary += f"Key growth indicator: {best_growth.name} shows {best_growth.value} trend."
        
        return summary
    
    def _create_empty_insights(self) -> DashboardInsights:
        """Create empty insights when no data is available"""
        return DashboardInsights(
            title="No Data Available",
            summary="Unable to generate insights due to insufficient data.",
            key_metrics=[],
            departments={"total_departments": 0, "breakdown": [], "insights": ["No department data available"]},
            customers={"total_customers": 0, "metrics": {}, "top_customers": [], "insights": ["No customer data available"]},
            sales={"total_revenue": 0, "trends": [], "growth_rate": 0, "insights": ["No sales data available"]},
            charts=[],
            recommendations=["Connect to a database to start generating insights"]
        )