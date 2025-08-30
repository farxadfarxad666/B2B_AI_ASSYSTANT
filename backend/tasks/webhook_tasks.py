"""
Webhook Related Tasks
"""

from celery_app import celery_app
from datetime import datetime
import structlog
import asyncio
import httpx
import os

logger = structlog.get_logger()

@celery_app.task(bind=True)
def send_webhook_async(self, payload_data: dict):
    """
    Send webhook asynchronously via Celery
    
    Args:
        payload_data: Webhook payload as dictionary
    """
    try:
        # Check if webhooks are enabled
        webhook_enabled = os.getenv('WEBHOOK_ENABLED', 'false').lower() == 'true'
        
        if not webhook_enabled:
            logger.info("Webhooks disabled, skipping", 
                       tenant_id=payload_data.get('tenant_id'),
                       query_id=payload_data.get('query_id'))
            return {
                'success': False,
                'status_code': 0,
                'message': 'Webhooks are disabled',
                'timestamp': datetime.now().isoformat()
            }
        
        logger.info("Sending async webhook", 
                   tenant_id=payload_data.get('tenant_id'),
                   query_id=payload_data.get('query_id'))
        
        # Get webhook URL from environment
        webhook_url = os.getenv('N8N_WEBHOOK_URL', 'https://riadsultanov.app.n8n.cloud/webhook/296540a4-aca7-4c6a-a5a8-384decc4b624')
        
        async def send_webhook():
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    webhook_url,
                    json=payload_data,
                    headers={"Content-Type": "application/json"}
                )
                return {
                    'status_code': response.status_code,
                    'success': response.status_code == 200,
                    'response': response.text if response.status_code != 200 else 'OK'
                }
        
        # Run the async webhook call
        result = asyncio.run(send_webhook())
        
        if result['success']:
            logger.info("Async webhook sent successfully", 
                       tenant_id=payload_data.get('tenant_id'),
                       query_id=payload_data.get('query_id'))
        else:
            logger.warning("Async webhook failed", 
                          tenant_id=payload_data.get('tenant_id'),
                          query_id=payload_data.get('query_id'),
                          status_code=result['status_code'],
                          response=result['response'])
        
        return {
            'success': result['success'],
            'status_code': result['status_code'],
            'message': result['response'],
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error("Async webhook task failed", 
                    payload_data=payload_data,
                    error=str(e))
        raise


@celery_app.task
def health_check():
    """
    Periodic health check task
    """
    try:
        logger.info("Running periodic health check")
        
        # Check if webhooks are enabled before testing
        webhook_enabled = os.getenv('WEBHOOK_ENABLED', 'false').lower() == 'true'
        
        if webhook_enabled:
            # Test webhook connectivity
            test_payload = {
                "tenant_id": "health_check",
                "query_id": "health_check_" + datetime.now().strftime("%Y%m%d_%H%M%S"),
                "status": "health_check",
                "event": "periodic_health_check",
                "metadata": {
                    "source": "celery_beat",
                    "timestamp": datetime.now().isoformat()
                },
                "timestamp": datetime.now().isoformat()
            }
            
            # Schedule webhook task
            send_webhook_async.delay(test_payload)
        
        health_status = {
            'celery_worker': 'healthy',
            'webhook_task': 'scheduled' if webhook_enabled else 'skipped (disabled)',
            'webhook_enabled': webhook_enabled,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info("Health check passed", **health_status)
        return health_status
        
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return {
            'celery_worker': 'healthy',
            'webhook_task': 'failed',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


@celery_app.task
def batch_webhook_notifications(webhook_payloads: list):
    """
    Send multiple webhooks in batch
    
    Args:
        webhook_payloads: List of webhook payload dictionaries
    """
    try:
        logger.info("Processing batch webhook notifications", count=len(webhook_payloads))
        
        results = []
        for payload_data in webhook_payloads:
            try:
                # Schedule individual webhook tasks
                result = send_webhook_async.delay(payload_data)
                results.append({
                    'task_id': result.id,
                    'query_id': payload_data.get('query_id'),
                    'status': 'scheduled'
                })
            except Exception as e:
                results.append({
                    'query_id': payload_data.get('query_id'),
                    'status': 'failed',
                    'error': str(e)
                })
        
        logger.info("Batch webhook notifications scheduled", 
                   total=len(webhook_payloads),
                   scheduled=sum(1 for r in results if r['status'] == 'scheduled'),
                   failed=sum(1 for r in results if r['status'] == 'failed'))
        
        return results
        
    except Exception as e:
        logger.error("Batch webhook processing failed", error=str(e))
        raise