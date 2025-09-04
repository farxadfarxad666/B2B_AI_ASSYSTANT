from enum import Enum


class QueryStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    LEARNING = "learning"  # AI is learning/optimizing the query
    PROCESSING = "processing"  # Query is being processed (can be used for retries)
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"