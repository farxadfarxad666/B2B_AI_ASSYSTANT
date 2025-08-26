"""
Webhook Service for n8n Integration

Handles sending webhook payloads to n8n and processing responses.
"""

import httpx
import structlog
from typing import Optional, Dict, Any
from datetime import datetime
from presentation.schemas.webhook_schemas import WebhookPayload, WebhookResponse, WebhookConfig
from config import settings

logger = structlog.get_logger()


class WebhookService:
    """Service for managing webhook calls to n8n"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.default_config = WebhookConfig(
            webhook_url=settings.n8n_webhook_url,
            enabled=settings.webhook_enabled,
            retry_count=settings.webhook_retry_count,
            timeout=settings.webhook_timeout,
            headers={
                "Content-Type": "application/json",
                "User-Agent": f"{settings.app_name}/{settings.app_version}"
            }
        )
    
    async def send_webhook(
        self, 
        payload: WebhookPayload, 
        config: Optional[WebhookConfig] = None
    ) -> WebhookResponse:
        """
        Send webhook payload to n8n
        
        Args:
            payload: Data to send to n8n
            config: Webhook configuration (uses default if not provided)
            
        Returns:
            WebhookResponse with the result
        """
        if config is None:
            config = self.default_config
            
        if not config.enabled:
            logger.warning("Webhook is disabled, skipping webhook call", 
                         tenant_id=payload.tenant_id, query_id=payload.query_id)
            return WebhookResponse(
                ok=False,
                message="Webhook is disabled",
                timestamp=datetime.now()
            )
        
        # Prepare headers
        headers = config.headers.copy() if config.headers else {}
        
        # Add authentication if configured
        if settings.n8n_webhook_token:
            headers["Authorization"] = f"Bearer {settings.n8n_webhook_token}"
        
        # Prepare payload data with JSON-serializable format
        payload_data = payload.model_dump(mode='json')
        payload_data["idempotency_key"] = f"{payload.tenant_id}_{payload.query_id}"
        payload_data["received_at"] = datetime.now().isoformat()
        
        # Send webhook with retry logic
        for attempt in range(config.retry_count):
            try:
                logger.info("Sending webhook to n8n", 
                           attempt=attempt + 1,
                           tenant_id=payload.tenant_id, 
                           query_id=payload.query_id,
                           webhook_url=config.webhook_url)
                
                response = await self.client.post(
                    config.webhook_url,
                    json=payload_data,
                    headers=headers,
                    timeout=config.timeout
                )
                
                if response.status_code == 200:
                    try:
                        response_data = response.json()
                        logger.info("Webhook sent successfully", 
                                   tenant_id=payload.tenant_id, 
                                   query_id=payload.query_id,
                                   response_status=response.status_code)
                        
                        return WebhookResponse(
                            ok=True,
                            stored=response_data.get("stored"),
                            message=response_data.get("message", "Webhook processed successfully"),
                            timestamp=datetime.now()
                        )
                    except Exception as e:
                        logger.warning("Failed to parse webhook response", 
                                     error=str(e),
                                     tenant_id=payload.tenant_id, 
                                     query_id=payload.query_id)
                        return WebhookResponse(
                            ok=True,
                            message="Webhook sent but response parsing failed",
                            timestamp=datetime.now()
                        )
                else:
                    logger.warning("Webhook failed with status", 
                                 status_code=response.status_code,
                                 response_text=response.text,
                                 attempt=attempt + 1,
                                 tenant_id=payload.tenant_id, 
                                 query_id=payload.query_id)
                    
                    if attempt == config.retry_count - 1:
                        return WebhookResponse(
                            ok=False,
                            message=f"Webhook failed after {config.retry_count} attempts. Status: {response.status_code}",
                            timestamp=datetime.now()
                        )
                        
            except httpx.TimeoutException:
                logger.warning("Webhook timeout", 
                             attempt=attempt + 1,
                             tenant_id=payload.tenant_id, 
                             query_id=payload.query_id)
                if attempt == config.retry_count - 1:
                    return WebhookResponse(
                        ok=False,
                        message=f"Webhook timeout after {config.retry_count} attempts",
                        timestamp=datetime.now()
                    )
                    
            except Exception as e:
                logger.error("Webhook error", 
                           error=str(e),
                           attempt=attempt + 1,
                           tenant_id=payload.tenant_id, 
                           query_id=payload.query_id)
                if attempt == config.retry_count - 1:
                    return WebhookResponse(
                        ok=False,
                        message=f"Webhook error: {str(e)}",
                        timestamp=datetime.now()
                    )
        
        return WebhookResponse(
            ok=False,
            message="Webhook failed after all retry attempts",
            timestamp=datetime.now()
        )
    
    async def send_query_completed_webhook(
        self,
        tenant_id: str,
        query_id: str,
        status: str,
        row_count: Optional[int] = None,
        preview_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> WebhookResponse:
        """
        Convenience method for sending query completion webhooks
        
        Args:
            tenant_id: Tenant identifier
            query_id: Query identifier
            status: Query status
            row_count: Number of rows returned
            preview_url: URL to preview results
            metadata: Additional metadata
            
        Returns:
            WebhookResponse with the result
        """
        payload = WebhookPayload(
            tenant_id=tenant_id,
            query_id=query_id,
            status=status,
            row_count=row_count,
            preview_url=preview_url,
            event="query_completed",
            metadata=metadata
        )
        
        return await self.send_webhook(payload)
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()


# Global webhook service instance
webhook_service = WebhookService() 