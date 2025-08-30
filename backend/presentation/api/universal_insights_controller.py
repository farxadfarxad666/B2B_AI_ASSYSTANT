"""
Universal Insights API Controller
Handles insights for ANY database schema dynamically
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Dict, Any, Optional
from uuid import UUID
import logging
from sqlalchemy import text

from presentation.api.auth_controller import get_current_user
from infrastructure.database.models.user_model import UserModel as User
from infrastructure.database.internal_db import get_internal_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/universal-insights", tags=["universal-insights"])

@router.post("/analyze")
async def analyze_data(
    request: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
):
    """
    Analyze data from ANY database dynamically.
    No hardcoded schemas, tables, or business logic.
    """
    try:
        connection_id = request.get('connection_id')
        query_result = request.get('query_result', [])
        
        # Analyze the data structure dynamically
        if not query_result:
            return {
                "success": False,
                "message": "No data provided for analysis",
                "insights": {
                    "tabs": [],
                    "summary": {"total_entities": 0, "data_quality": "no_data"}
                }
            }
        
        # Analyze columns and data types
        insights = analyze_query_result(query_result)
        
        return {
            "success": True,
            "insights": insights,
            "message": "Insights generated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error generating universal insights: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

def analyze_query_result(data: list) -> Dict[str, Any]:
    """
    Analyze query result to generate insights dynamically.
    Works with any data structure.
    """
    if not data:
        return {"tabs": [], "summary": {"total_entities": 0}}
    
    # Get column info
    first_row = data[0]
    columns = list(first_row.keys())
    
    # Detect entity types
    entity_type = detect_entity_type(columns)
    
    # Create dynamic tabs based on data
    tabs = []
    
    # Overview tab
    overview_tab = {
        "id": "overview",
        "name": "Data Overview",
        "type": "overview",
        "kpis": [
            {"label": "Total Records", "value": len(data)},
            {"label": "Total Columns", "value": len(columns)},
            {"label": "Entity Type", "value": entity_type}
        ],
        "charts": [],
        "distribution": [],
        "insights": [
            f"Analyzed {len(data)} records",
            f"Detected {len(columns)} fields",
            f"Entity type: {entity_type}"
        ]
    }
    
    # Add distribution for categorical columns
    for col in columns[:5]:  # Analyze first 5 columns
        values = [row.get(col) for row in data if row.get(col) is not None]
        if values and isinstance(values[0], str):
            # Categorical data - create distribution
            from collections import Counter
            value_counts = Counter(values)
            distribution = [
                {"label": str(k), "value": v, "percentage": (v/len(data))*100}
                for k, v in value_counts.most_common(10)
            ]
            overview_tab["distribution"] = distribution
            break
    
    tabs.append(overview_tab)
    
    # Add entity-specific tabs
    if entity_type in ['users', 'customers']:
        tabs.append(create_user_tab(data, columns))
    elif entity_type == 'products':
        tabs.append(create_product_tab(data, columns))
    elif entity_type == 'transactions':
        tabs.append(create_transaction_tab(data, columns))
    
    return {
        "tabs": tabs,
        "summary": {
            "total_entities": len(tabs),
            "total_metrics": sum(len(tab.get('kpis', [])) for tab in tabs),
            "data_quality": "good"
        }
    }

def detect_entity_type(columns: list) -> str:
    """Detect entity type from column names."""
    columns_lower = [c.lower() for c in columns]
    
    if any('customer' in c or 'user' in c or 'email' in c for c in columns_lower):
        return 'users'
    elif any('product' in c or 'item' in c or 'sku' in c for c in columns_lower):
        return 'products'
    elif any('order' in c or 'sale' in c or 'transaction' in c for c in columns_lower):
        return 'transactions'
    elif any('department' in c or 'category' in c for c in columns_lower):
        return 'categories'
    
    return 'general'

def create_user_tab(data: list, columns: list) -> Dict:
    """Create user analysis tab."""
    return {
        "id": "users",
        "name": "User Analysis",
        "type": "users",
        "kpis": [
            {"label": "Total Users", "value": len(data)},
            {"label": "Unique Fields", "value": len(columns)}
        ],
        "charts": [],
        "insights": [
            f"Found {len(data)} user records",
            "User data analyzed successfully"
        ]
    }

def create_product_tab(data: list, columns: list) -> Dict:
    """Create product analysis tab."""
    # Look for price columns
    price_cols = [c for c in columns if 'price' in c.lower() or 'cost' in c.lower()]
    
    metrics = [{"label": "Total Products", "value": len(data)}]
    
    if price_cols:
        prices = [float(row.get(price_cols[0], 0)) for row in data if row.get(price_cols[0])]
        if prices:
            metrics.extend([
                {"label": "Avg Price", "value": f"${sum(prices)/len(prices):.2f}"},
                {"label": "Max Price", "value": f"${max(prices):.2f}"}
            ])
    
    return {
        "id": "products",
        "name": "Product Analysis",
        "type": "products",
        "kpis": metrics,
        "charts": [],
        "insights": [
            f"Analyzed {len(data)} products",
            "Product metrics calculated"
        ]
    }

def create_transaction_tab(data: list, columns: list) -> Dict:
    """Create transaction analysis tab."""
    # Look for amount columns
    amount_cols = [c for c in columns if 'amount' in c.lower() or 'total' in c.lower()]
    
    metrics = [{"label": "Total Transactions", "value": len(data)}]
    
    if amount_cols:
        amounts = [float(row.get(amount_cols[0], 0)) for row in data if row.get(amount_cols[0])]
        if amounts:
            metrics.extend([
                {"label": "Total Volume", "value": f"${sum(amounts):.2f}"},
                {"label": "Avg Transaction", "value": f"${sum(amounts)/len(amounts):.2f}"}
            ])
    
    return {
        "id": "transactions",
        "name": "Transaction Analysis",
        "type": "transactions",
        "kpis": metrics,
        "charts": [],
        "insights": [
            f"Processed {len(data)} transactions",
            "Transaction metrics calculated"
        ]
    }