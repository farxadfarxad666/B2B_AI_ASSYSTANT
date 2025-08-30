"""
Dashboard Router - API endpoints for business intelligence dashboards
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
from uuid import UUID
from datetime import datetime
from presentation.schemas.dashboard_schemas import (
    BusinessDashboardResponse, 
    AllBusinessDashboardsResponse, 
    BusinessDashboard, 
    DashboardMetricData, 
    DashboardChartData,
    AllDashboardsData
)
from presentation.api.auth_controller import get_current_user
from domain.value_objects.jwt_payload import JWTPayload
from services.dashboard_service import DashboardService
from services.dynamic_insights_service import DynamicInsightsService, DashboardInsights
from services.query_service import QueryService
from infrastructure.repositories.connection_repository import ConnectionRepository
from infrastructure.repositories.query_repository import QueryRepository
from infrastructure.external_services.llm_service import LLMService
from infrastructure.database.internal_db import get_internal_db
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

logger = structlog.get_logger()

router = APIRouter(prefix="/dashboards", tags=["dashboards"])


async def get_dashboard_service(db: AsyncSession = Depends(get_internal_db)) -> DashboardService:
    """Dependency to get dashboard service."""
    connection_repo = ConnectionRepository(db)
    llm_service = LLMService()
    return DashboardService(connection_repo, llm_service)


async def get_insights_service(db: AsyncSession = Depends(get_internal_db)) -> DynamicInsightsService:
    """Dependency to get dynamic insights service."""
    connection_repo = ConnectionRepository(db)
    query_repo = QueryRepository(db)
    query_service = QueryService(query_repo, LLMService(), connection_repo)
    return DynamicInsightsService(query_service, connection_repo)


def convert_dashboard_to_schema(dashboard) -> BusinessDashboard:
    """Convert dashboard dataclass to pydantic model"""
    return BusinessDashboard(
        id=dashboard.id,
        name=dashboard.name,
        description=dashboard.description,
        insights=dashboard.insights,
        metrics=[
            DashboardMetricData(
                title=metric.title,
                value=metric.value,
                change=metric.change,
                trend=metric.trend,
                color=metric.color
            )
            for metric in dashboard.metrics
        ],
        charts=[
            DashboardChartData(
                type=chart.type,
                title=chart.title,
                data=chart.data,
                insight=chart.insight,
                color=chart.color
            )
            for chart in dashboard.charts
        ]
    )


@router.get("/sales/{connection_id}")
async def get_sales_dashboard(
    connection_id: UUID,
    current_user: JWTPayload = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
) -> BusinessDashboardResponse:
    """Get sales performance dashboard with real data from connected database"""
    try:
        logger.info("Generating sales dashboard", 
                   connection_id=str(connection_id), 
                   user_id=str(current_user.user_id))
        
        dashboard = await dashboard_service.generate_sales_dashboard(connection_id)
        dashboard_schema = convert_dashboard_to_schema(dashboard)
        
        logger.info("Sales dashboard generated successfully", 
                   dashboard_id=dashboard.id,
                   metrics_count=len(dashboard.metrics),
                   charts_count=len(dashboard.charts))
        
        return BusinessDashboardResponse(
            success=True,
            message="Sales dashboard generated successfully",
            data=dashboard_schema
        )
        
    except Exception as e:
        logger.error("Failed to generate sales dashboard", 
                    connection_id=str(connection_id), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate sales dashboard: {str(e)}"
        )


@router.get("/customer/{connection_id}")
async def get_customer_dashboard(
    connection_id: UUID,
    current_user: JWTPayload = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
) -> BusinessDashboardResponse:
    """Get customer analytics dashboard with real data from connected database"""
    try:
        logger.info("Generating customer dashboard", 
                   connection_id=str(connection_id), 
                   user_id=str(current_user.user_id))
        
        dashboard = await dashboard_service.generate_customer_dashboard(connection_id)
        dashboard_schema = convert_dashboard_to_schema(dashboard)
        
        return BusinessDashboardResponse(
            success=True,
            message="Customer dashboard generated successfully",
            data=dashboard_schema
        )
        
    except Exception as e:
        logger.error("Failed to generate customer dashboard", 
                    connection_id=str(connection_id), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate customer dashboard: {str(e)}"
        )


@router.get("/operations/{connection_id}")
async def get_operations_dashboard(
    connection_id: UUID,
    current_user: JWTPayload = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
) -> BusinessDashboardResponse:
    """Get operations dashboard with real data from connected database"""
    try:
        logger.info("Generating operations dashboard", 
                   connection_id=str(connection_id), 
                   user_id=str(current_user.user_id))
        
        dashboard = await dashboard_service.generate_operations_dashboard(connection_id)
        dashboard_schema = convert_dashboard_to_schema(dashboard)
        
        return BusinessDashboardResponse(
            success=True,
            message="Operations dashboard generated successfully",
            data=dashboard_schema
        )
        
    except Exception as e:
        logger.error("Failed to generate operations dashboard", 
                    connection_id=str(connection_id), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate operations dashboard: {str(e)}"
        )


@router.get("/all/{connection_id}")
async def get_all_dashboards(
    connection_id: UUID,
    current_user: JWTPayload = Depends(get_current_user),
    dashboard_service: DashboardService = Depends(get_dashboard_service)
) -> AllBusinessDashboardsResponse:
    """Get all dashboard types for a connection"""
    try:
        logger.info("Generating all dashboards", 
                   connection_id=str(connection_id), 
                   user_id=str(current_user.user_id))
        
        # Generate all three dashboard types
        sales_dashboard = await dashboard_service.generate_sales_dashboard(connection_id)
        customer_dashboard = await dashboard_service.generate_customer_dashboard(connection_id)
        operations_dashboard = await dashboard_service.generate_operations_dashboard(connection_id)
        
        # Convert to schema format
        all_dashboards_data = AllDashboardsData(
            sales=convert_dashboard_to_schema(sales_dashboard),
            customer=convert_dashboard_to_schema(customer_dashboard),
            operations=convert_dashboard_to_schema(operations_dashboard)
        )
        
        logger.info("All dashboards generated successfully", 
                   connection_id=str(connection_id),
                   dashboards_count=3)
        
        return AllBusinessDashboardsResponse(
            success=True,
            message="All dashboards generated successfully",
            data=all_dashboards_data
        )
        
    except Exception as e:
        logger.error("Failed to generate all dashboards", 
                    connection_id=str(connection_id), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate dashboards: {str(e)}"
        )


@router.get("/")
async def list_dashboards(
    current_user: JWTPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict[str, Any]:
    """List all dashboards for the current user"""
    try:
        # For now, return mock data - you can implement actual database queries later
        dashboards = [
            {
                "id": "dashboard-1",
                "name": "Sales Overview",
                "description": "Monitor sales performance and trends",
                "tiles_count": 6,
                "created_at": datetime.now().isoformat(),
                "is_public": False
            },
            {
                "id": "dashboard-2", 
                "name": "Customer Analytics",
                "description": "Track customer behavior and insights",
                "tiles_count": 4,
                "created_at": datetime.now().isoformat(),
                "is_public": False
            }
        ]
        
        return {
            "dashboards": dashboards,
            "total": len(dashboards)
        }
    except Exception as e:
        logger.error("Failed to list dashboards", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list dashboards: {str(e)}"
        )


@router.post("/")
async def create_dashboard(
    dashboard_data: Dict[str, Any],
    current_user: JWTPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict[str, Any]:
    """Create a new dashboard"""
    try:
        # Create new dashboard (mock implementation)
        new_dashboard = {
            "id": f"dashboard-{datetime.now().timestamp()}",
            "name": dashboard_data.get("name", "New Dashboard"),
            "description": dashboard_data.get("description", ""),
            "tiles_count": 0,
            "created_at": datetime.now().isoformat(),
            "is_public": dashboard_data.get("is_public", False)
        }
        
        logger.info("Dashboard created", dashboard_id=new_dashboard["id"])
        return new_dashboard
        
    except Exception as e:
        logger.error("Failed to create dashboard", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create dashboard: {str(e)}"
        )


@router.post("/{dashboard_id}/tiles")
async def add_tile_to_dashboard(
    dashboard_id: str,
    tile_data: Dict[str, Any],
    current_user: JWTPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_internal_db)
) -> Dict[str, Any]:
    """Add a tile to a dashboard"""
    try:
        # Add tile to dashboard (mock implementation)
        new_tile = {
            "id": f"tile-{datetime.now().timestamp()}",
            "dashboard_id": dashboard_id,
            "title": tile_data.get("title", "New Tile"),
            "type": tile_data.get("type", "insights"),
            "position_x": tile_data.get("position_x", 0),
            "position_y": tile_data.get("position_y", 0),
            "width": tile_data.get("width", 6),
            "height": tile_data.get("height", 4),
            "config": tile_data.get("config", {}),
            "created_at": datetime.now().isoformat()
        }
        
        logger.info("Tile added to dashboard", 
                   dashboard_id=dashboard_id, 
                   tile_id=new_tile["id"])
        return new_tile
        
    except Exception as e:
        logger.error("Failed to add tile to dashboard", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add tile: {str(e)}"
        )


@router.post("/insights/{connection_id}")
async def get_dynamic_insights(
    connection_id: UUID,
    request_data: Dict[str, Any],
    current_user: JWTPayload = Depends(get_current_user),
    insights_service: DynamicInsightsService = Depends(get_insights_service)
) -> Dict[str, Any]:
    """Generate dynamic insights from user query and data analysis"""
    try:
        logger.info("Generating dynamic insights", 
                   connection_id=str(connection_id), 
                   user_id=str(current_user.user_id),
                   request_data=request_data)
        
        user_query = request_data.get("query", "")
        query_results = request_data.get("data", [])
        
        if not user_query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query is required"
            )
        
        # Generate comprehensive insights
        insights = await insights_service.generate_comprehensive_insights(
            connection_id=connection_id,
            user_query=user_query,
            base_data=query_results
        )
        
        # Convert to response format
        response = {
            "success": True,
            "message": "Dynamic insights generated successfully",
            "data": {
                "title": insights.title,
                "summary": insights.summary,
                "key_metrics": [
                    {
                        "name": metric.name,
                        "value": metric.value,
                        "percentage_change": metric.percentage_change,
                        "trend": metric.trend,
                        "category": metric.category,
                        "description": metric.description
                    }
                    for metric in insights.key_metrics
                ],
                "departments": insights.departments,
                "customers": insights.customers,
                "sales": insights.sales,
                "charts": insights.charts,
                "recommendations": insights.recommendations,
                "generated_at": datetime.now().isoformat()
            }
        }
        
        logger.info("Dynamic insights generated successfully", 
                   connection_id=str(connection_id),
                   metrics_count=len(insights.key_metrics),
                   charts_count=len(insights.charts),
                   recommendations_count=len(insights.recommendations))
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to generate dynamic insights", 
                    connection_id=str(connection_id), 
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate insights: {str(e)}"
        )