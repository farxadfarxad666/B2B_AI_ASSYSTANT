from .base import AIAnalystException


class InvalidQueryError(AIAnalystException):
    """Raised when SQL query is invalid or not allowed."""
    pass


class QueryExecutionError(AIAnalystException):
    """Raised when query execution fails."""
    pass