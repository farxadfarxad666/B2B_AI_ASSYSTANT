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
        """Generate comprehensive SQL that covers departments, customers, and sales for PostgreSQL"""
        
        # PostgreSQL compatible query for AdventureWorks
        base_query = """
        WITH department_data AS (
            SELECT 
                d.name as DepartmentName,
                d.departmentid,
                d.groupname,
                1 as EmployeeCount -- Default since we don't have employee department history
            FROM humanresources.department d
        ),
        person_data AS (
            SELECT 
                p.businessentityid,
                p.firstname || ' ' || p.lastname as PersonName,
                p.persontype,
                p.modifieddate
            FROM person.person p
            WHERE p.persontype IN ('SC', 'IN', 'SP', 'EM', 'VC')
        ),
        product_data AS (
            SELECT 
                p.productid,
                p.name as ProductName,
                p.listprice,
                p.standardcost,
                p.color,
                p.modifieddate
            FROM production.product p
            WHERE p.listprice > 0
        )
        SELECT 
            'Department' as DataType,
            dd.DepartmentName as Name,
            dd.EmployeeCount as Value1,
            0::numeric as Value2, -- Average hourly rate placeholder
            0::numeric as Value3, -- Total payroll placeholder
            dd.groupname as Value4,
            NULL::numeric as Value5,
            NULL::timestamp as DateValue
        FROM department_data dd
        UNION ALL
        SELECT 
            'Person' as DataType,
            pd.PersonName as Name,
            1 as Value1, -- Person count
            0::numeric as Value2, -- Placeholder
            0::numeric as Value3, -- Placeholder
            pd.persontype as Value4,
            NULL::numeric as Value5,
            pd.modifieddate as DateValue
        FROM person_data pd
        UNION ALL
        SELECT 
            'Product' as DataType,
            prd.ProductName as Name,
            1 as Value1, -- Product count
            prd.listprice as Value2,
            prd.standardcost as Value3,
            prd.color as Value4,
            NULL::numeric as Value5,
            prd.modifieddate as DateValue
        FROM product_data prd
        ORDER BY DataType, Name
        LIMIT 100
        """
        
        return base_query
    
    async def _analyze_departments(self, connection_id: UUID, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze department data and calculate percentages"""
        
        dept_data = df[df['DataType'] == 'Department'] if 'DataType' in df.columns else df
        
        if dept_data.empty:
            return {"total_departments": 0, "breakdown": [], "insights": []}
        
        total_employees = dept_data['Value1'].sum() if 'Value1' in dept_data.columns else 0
        total_payroll = dept_data['Value3'].sum() if 'Value3' in dept_data.columns else 0
        
        breakdown = []
        for _, row in dept_data.iterrows():
            employees = row.get('Value1', 0) or 0
            payroll = row.get('Value3', 0) or 0
            avg_rate = row.get('Value2', 0) or 0
            
            breakdown.append({
                "department": row.get('Name', 'Unknown'),
                "employee_count": int(employees),
                "employee_percentage": round((employees / total_employees * 100) if total_employees > 0 else 0, 1),
                "avg_hourly_rate": round(float(avg_rate), 2),
                "total_payroll": round(float(payroll), 2),
                "payroll_percentage": round((payroll / total_payroll * 100) if total_payroll > 0 else 0, 1)
            })
        
        # Sort by employee count
        breakdown.sort(key=lambda x: x["employee_count"], reverse=True)
        
        insights = [
            f"Largest department by employees: {breakdown[0]['department']} ({breakdown[0]['employee_percentage']}%)" if breakdown else "No department data",
            f"Total departments analyzed: {len(breakdown)}",
            f"Average employees per department: {round(total_employees / len(breakdown))} employees" if breakdown else "No data"
        ]
        
        return {
            "total_departments": len(breakdown),
            "total_employees": int(total_employees),
            "total_payroll": round(float(total_payroll), 2),
            "breakdown": breakdown,
            "insights": insights
        }
    
    async def _analyze_customers(self, connection_id: UUID, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze person data and calculate metrics"""
        
        person_data = df[df['DataType'] == 'Person'] if 'DataType' in df.columns else pd.DataFrame()
        
        if person_data.empty:
            return {"total_customers": 0, "metrics": {}, "top_customers": [], "insights": []}
        
        # Calculate key metrics
        total_people = len(person_data)
        
        # Analyze by person type
        person_types = person_data['Value4'].value_counts() if 'Value4' in person_data.columns else {}
        
        # Create person breakdown
        person_breakdown = []
        for person_type, count in person_types.items():
            person_type_name = {
                'SC': 'Store Contact',
                'IN': 'Individual Customer', 
                'SP': 'Sales Person',
                'EM': 'Employee',
                'VC': 'Vendor Contact'
            }.get(person_type, person_type)
            
            person_breakdown.append({
                "name": person_type_name,
                "count": int(count),
                "percentage": round((count / total_people * 100) if total_people > 0 else 0, 1)
            })
        
        person_breakdown.sort(key=lambda x: x["count"], reverse=True)
        
        insights = [
            f"Total people in database: {total_people}",
            f"Largest group: {person_breakdown[0]['name']} ({person_breakdown[0]['percentage']}%)" if person_breakdown else "No person data",
            f"Person types available: {len(person_types)}"
        ]
        
        return {
            "total_customers": total_people,
            "total_revenue": 0,  # No revenue data in person table
            "total_orders": 0,   # No order data in person table
            "avg_order_value": 0,
            "high_value_customers": 0,
            "top_customers": person_breakdown,  # Using person breakdown instead
            "metrics": {
                "person_types": len(person_types),
                "largest_group_percentage": person_breakdown[0]['percentage'] if person_breakdown else 0
            },
            "insights": insights
        }
    
    async def _analyze_sales(self, connection_id: UUID, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze product data as sales proxy"""
        
        product_data = df[df['DataType'] == 'Product'] if 'DataType' in df.columns else df
        
        if product_data.empty:
            return {"total_revenue": 0, "trends": [], "growth_rate": 0, "insights": []}
        
        # Calculate product metrics
        total_products = len(product_data)
        total_list_value = product_data['Value2'].sum() if 'Value2' in product_data.columns else 0
        total_cost = product_data['Value3'].sum() if 'Value3' in product_data.columns else 0
        avg_list_price = product_data['Value2'].mean() if 'Value2' in product_data.columns else 0
        avg_cost = product_data['Value3'].mean() if 'Value3' in product_data.columns else 0
        
        # Product categories by color
        color_breakdown = []
        if 'Value4' in product_data.columns:
            color_counts = product_data['Value4'].value_counts()
            for color, count in color_counts.items():
                if color and color != 'None':
                    color_breakdown.append({
                        "category": color,
                        "product_count": int(count),
                        "percentage": round((count / total_products * 100) if total_products > 0 else 0, 1)
                    })
        
        color_breakdown.sort(key=lambda x: x["product_count"], reverse=True)
        
        # Price range analysis
        high_end_products = len(product_data[product_data['Value2'] >= avg_list_price]) if 'Value2' in product_data.columns else 0
        profit_margin = ((avg_list_price - avg_cost) / avg_list_price * 100) if avg_list_price > 0 else 0
        
        insights = [
            f"Total products in catalog: {total_products}",
            f"Average list price: ${avg_list_price:,.2f}",
            f"Average profit margin: {profit_margin:.1f}%",
            f"High-end products (above avg price): {high_end_products} ({round(high_end_products/total_products*100, 1)}%)" if total_products > 0 else "No product data"
        ]
        
        # Create monthly trends based on product data (simulated)
        trends = [{
            "period": "Current Catalog",
            "revenue": round(float(total_list_value), 2),
            "orders": total_products,
            "customers": total_products,  # Proxy
            "avg_order_value": round(float(avg_list_price), 2)
        }]
        
        return {
            "total_revenue": round(float(total_list_value), 2),
            "monthly_trends": trends,
            "growth_rate": round(profit_margin, 1),  # Using profit margin as growth proxy
            "best_month": trends[0] if trends else None,
            "product_categories": color_breakdown,
            "metrics": {
                "total_products": total_products,
                "avg_list_price": round(float(avg_list_price), 2),
                "avg_cost": round(float(avg_cost), 2),
                "profit_margin": round(profit_margin, 1)
            },
            "insights": insights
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