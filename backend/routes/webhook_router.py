"""
Webhook Router for n8n Integration

Provides API endpoints for managing webhooks and testing n8n integration.
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer
from typing import Optional, Dict, Any
from presentation.schemas.webhook_schemas import (
    WebhookPayload, 
    WebhookResponse, 
    WebhookConfig
)
from services.webhook_service import webhook_service
from services.auth_service import get_current_user
from presentation.schemas.auth_schemas import UserResponse
import structlog
from datetime import datetime

logger = structlog.get_logger()
security = HTTPBearer()

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/send", response_model=WebhookResponse)
async def send_webhook(
    payload: WebhookPayload,
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Send a webhook to n8n
    
    This endpoint allows you to manually trigger webhooks to n8n.
    In production, webhooks are typically sent automatically when events occur.
    """
    try:
        logger.info("Manual webhook request", 
                   user_id=current_user.id,
                   tenant_id=payload.tenant_id, 
                   query_id=payload.query_id)
        
        # Send webhook
        response = await webhook_service.send_webhook(payload)
        
        # Log the result
        if response.ok:
            logger.info("Manual webhook sent successfully", 
                       user_id=current_user.id,
                       tenant_id=payload.tenant_id, 
                       query_id=payload.query_id)
        else:
            logger.warning("Manual webhook failed", 
                          user_id=current_user.id,
                          tenant_id=payload.tenant_id, 
                          query_id=payload.query_id,
                          error=response.message)
        
        return response
        
    except Exception as e:
        logger.error("Error sending manual webhook", 
                    error=str(e),
                    user_id=current_user.id,
                    tenant_id=payload.tenant_id, 
                    query_id=payload.query_id)
        raise HTTPException(status_code=500, detail=f"Failed to send webhook: {str(e)}")


@router.post("/test", response_model=WebhookResponse)
async def test_webhook(
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Test the n8n webhook integration with sample data
    
    This endpoint sends a test payload to verify the webhook is working correctly.
    """
    try:
        # Create test payload
        test_payload = WebhookPayload(
            tenant_id="test_tenant",
            query_id="test_query_001",
            status="success",
            row_count=100,
            preview_url="https://example.com/test-preview",
            event="test_event",
            metadata={
                "test": True,
                "user_id": current_user.id,
                "timestamp": "2025-01-10T10:00:00Z"
            }
        )
        
        logger.info("Testing webhook integration", user_id=current_user.id)
        
        # Send test webhook
        response = await webhook_service.send_webhook(test_payload)
        
        # Log the test result
        if response.ok:
            logger.info("Webhook test successful", 
                       user_id=current_user.id,
                       response=response.model_dump())
        else:
            logger.warning("Webhook test failed", 
                          user_id=current_user.id,
                          error=response.message)
        
        return response
        
    except Exception as e:
        logger.error("Error testing webhook", 
                    error=str(e),
                    user_id=current_user.id)
        raise HTTPException(status_code=500, detail=f"Failed to test webhook: {str(e)}")


@router.get("/config", response_model=WebhookConfig)
async def get_webhook_config(
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Get the current webhook configuration
    
    Returns the current webhook settings including URL, retry count, etc.
    """
    try:
        config = webhook_service.default_config
        logger.info("Webhook config retrieved", user_id=current_user.id)
        return config
        
    except Exception as e:
        logger.error("Error retrieving webhook config", 
                    error=str(e),
                    user_id=current_user.id)
        raise HTTPException(status_code=500, detail=f"Failed to get webhook config: {str(e)}")


@router.put("/config", response_model=WebhookConfig)
async def update_webhook_config(
    config: WebhookConfig,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Update the webhook configuration
    
    Allows updating webhook settings like URL, retry count, timeout, etc.
    """
    try:
        # Update the default config
        webhook_service.default_config = config
        
        logger.info("Webhook config updated", 
                   user_id=current_user.id,
                   new_url=config.webhook_url,
                   enabled=config.enabled)
        
        return config
        
    except Exception as e:
        logger.error("Error updating webhook config", 
                    error=str(e),
                    user_id=current_user.id)
        raise HTTPException(status_code=500, detail=f"Failed to update webhook config: {str(e)}")


@router.post("/query-completed", response_model=WebhookResponse)
async def notify_query_completed(
    tenant_id: str,
    query_id: str,
    status: str,
    row_count: Optional[int] = None,
    preview_url: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    background_tasks: BackgroundTasks = None,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Notify n8n that a query has completed
    
    This is a convenience endpoint for sending query completion notifications.
    """
    try:
        logger.info("Query completion notification", 
                   user_id=current_user.id,
                   tenant_id=tenant_id, 
                   query_id=query_id,
                   status=status)
        
        # Send the webhook
        response = await webhook_service.send_query_completed_webhook(
            tenant_id=tenant_id,
            query_id=query_id,
            status=status,
            row_count=row_count,
            preview_url=preview_url,
            metadata=metadata
        )
        
        # Log the result
        if response.ok:
            logger.info("Query completion webhook sent successfully", 
                       user_id=current_user.id,
                       tenant_id=tenant_id, 
                       query_id=query_id)
        else:
            logger.warning("Query completion webhook failed", 
                          user_id=current_user.id,
                          tenant_id=tenant_id, 
                          query_id=query_id,
                          error=response.message)
        
        return response
        
    except Exception as e:
        logger.error("Error sending query completion webhook", 
                    error=str(e),
                    user_id=current_user.id,
                    tenant_id=tenant_id, 
                    query_id=query_id)
        raise HTTPException(status_code=500, detail=f"Failed to send query completion webhook: {str(e)}")


@router.get("/health")
async def webhook_health_check(
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Check webhook service health
    
    Verifies that the webhook service is properly configured and can reach n8n.
    """
    try:
        # Try to send a minimal test webhook
        test_payload = WebhookPayload(
            tenant_id="health_check",
            query_id="health_check_001",
            status="health_check",
            event="health_check"
        )
        
        response = await webhook_service.send_webhook(test_payload)
        
        if response.ok:
            return {
                "status": "healthy",
                "webhook_service": "operational",
                "n8n_connection": "successful",
                "timestamp": response.timestamp.isoformat()
            }
        else:
            return {
                "status": "unhealthy",
                "webhook_service": "operational",
                "n8n_connection": "failed",
                "error": response.message,
                "timestamp": response.timestamp.isoformat()
            }
            
    except Exception as e:
        logger.error("Webhook health check failed", 
                    error=str(e),
                    user_id=current_user.id)
        return {
            "status": "unhealthy",
            "webhook_service": "failed",
            "n8n_connection": "unknown",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        } 