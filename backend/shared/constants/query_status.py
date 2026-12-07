from enum import Enum


class QueryStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    LEARNING = "learning"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"