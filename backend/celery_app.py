"""Celery Application Configuration"""

from celery import Celery
from config import settings
import structlog

logger = structlog.get_logger()

celery_app = Celery(
    "ai_analyst",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=['tasks.query_tasks', 'tasks.webhook_tasks']
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    beat_schedule={
        'cleanup-old-query-results': {
            'task': 'tasks.query_tasks.cleanup_old_query_results',
            'schedule': 60.0 * 60.0 * 24,
        },
        'health-check': {
            'task': 'tasks.webhook_tasks.health_check',
            'schedule': 60.0 * 15,
        },
    },
)

@celery_app.task(bind=True)
def debug_task(self):
    """Debug task for testing Celery"""
    logger.info(f'Request: {self.request!r}')
    return 'Debug task completed successfully'

if __name__ == '__main__':
    celery_app.start()