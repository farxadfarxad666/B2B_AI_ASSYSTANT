"""
Query Processing Tasks
"""

from celery import current_task
from celery_app import celery_app
from datetime import datetime, timedelta
import structlog
import asyncio
import httpx

logger = structlog.get_logger()

@celery_app.task(bind=True)
def process_query_async(self, query_id: str, tenant_id: str, user_id: str, connection_id: str, question: str):
    """
    Process a query asynchronously with Celery
    
    Args:
        query_id: UUID of the query
        tenant_id: Tenant identifier
        user_id: User identifier  
        connection_id: Database connection identifier
        question: Natural language question
    """
    try:
        logger.info("Starting async query processing", 
                   query_id=query_id, 
                   tenant_id=tenant_id,
                   task_id=self.request.id)
        
        # Update task progress
        self.update_state(
            state='PROGRESS',
            meta={'status': 'processing', 'step': 'initializing'}
        )
        
        # This would typically run the actual query processing
        # For now, we'll simulate the processing
        import time
        
        # Simulate SQL generation
        self.update_state(
            state='PROGRESS', 
            meta={'status': 'processing', 'step': 'generating_sql'}
        )
        time.sleep(2)
        
        # Simulate query execution
        self.update_state(
            state='PROGRESS',
            meta={'status': 'processing', 'step': 'executing_query'}
        )
        time.sleep(3)
        
        # Mock result
        result = {
            'query_id': query_id,
            'status': 'completed',
            'generated_sql': f'SELECT * FROM table WHERE question LIKE "%{question}%"',
            'row_count': 42,
            'execution_time_ms': 150,
            'result_preview': [
                {'id': 1, 'name': 'Sample Data', 'value': 100},
                {'id': 2, 'name': 'More Data', 'value': 200}
            ]
        }
        
        logger.info("Query processing completed successfully", 
                   query_id=query_id,
                   row_count=result['row_count'])
        
        # Send webhook notification (fire and forget)
        try:
            send_webhook_notification.delay(
                tenant_id=tenant_id,
                query_id=query_id,
                status='success',
                row_count=result['row_count'],
                metadata={
                    'execution_time_ms': result['execution_time_ms'],
                    'question': question
                }
            )
        except Exception as e:
            logger.warning("Failed to schedule webhook notification", error=str(e))
        
        return result
        
    except Exception as e:
        logger.error("Query processing failed", 
                    query_id=query_id, 
                    error=str(e),
                    task_id=self.request.id)
        
        # Send failure webhook
        try:
            send_webhook_notification.delay(
                tenant_id=tenant_id,
                query_id=query_id,
                status='failed',
                metadata={'error_message': str(e), 'question': question}
            )
        except Exception as webhook_error:
            logger.warning("Failed to schedule failure webhook", error=str(webhook_error))
        
        # Re-raise the exception so Celery marks the task as failed
        raise


@celery_app.task(bind=True)
def send_webhook_notification(self, tenant_id: str, query_id: str, status: str, 
                             row_count: int = None, preview_url: str = None, 
                             metadata: dict = None):
    """
    Send webhook notification for query completion
    """
    try:
        logger.info("Sending webhook notification", 
                   query_id=query_id,
                   tenant_id=tenant_id,
                   status=status)
        
        # This is a synchronous call to the webhook service
        # In a real async environment, you'd use asyncio.run() or similar
        import asyncio
        
        async def send_webhook():
            return await webhook_service.send_query_completed_webhook(
                tenant_id=tenant_id,
                query_id=query_id,
                status=status,
                row_count=row_count,
                preview_url=preview_url,
                metadata=metadata
            )
        
        # Run the async webhook call
        result = asyncio.run(send_webhook())
        
        if result.ok:
            logger.info("Webhook notification sent successfully", query_id=query_id)
        else:
            logger.warning("Webhook notification failed", 
                          query_id=query_id, 
                          message=result.message)
        
        return {'success': result.ok, 'message': result.message}
        
    except Exception as e:
        logger.error("Webhook notification task failed", 
                    query_id=query_id, 
                    error=str(e))
        raise


@celery_app.task
def cleanup_old_query_results():
    """
    Periodic task to clean up old query results
    """
    try:
        logger.info("Starting cleanup of old query results")
        
        # Clean up results older than 30 days
        cutoff_date = datetime.now() - timedelta(days=30)
        
        # This would typically clean up old files, database records, etc.
        # For now, just log the action
        logger.info("Cleanup completed", cutoff_date=cutoff_date.isoformat())
        
        return {'cleaned_up': True, 'cutoff_date': cutoff_date.isoformat()}
        
    except Exception as e:
        logger.error("Cleanup task failed", error=str(e))
        raise


@celery_app.task
def test_task():
    """Simple test task to verify Celery is working"""
    logger.info("Test task executed successfully")
    return {'status': 'success', 'message': 'Celery is working!', 'timestamp': datetime.now().isoformat()}