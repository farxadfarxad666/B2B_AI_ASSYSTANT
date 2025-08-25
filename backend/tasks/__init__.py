"""
Celery Tasks Package
"""

from celery_app import celery_app

# Import all task modules to register them
from . import query_tasks
from . import webhook_tasks

__all__ = ['celery_app']