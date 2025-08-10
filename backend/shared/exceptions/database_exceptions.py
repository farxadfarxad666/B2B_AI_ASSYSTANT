from .base import AIAnalystException


class DatabaseConnectionError(AIAnalystException):
    """Raised when database connection fails."""
    pass


class DatabaseQueryError(AIAnalystException):
    """Raised when database query execution fails."""
    pass


class InvalidConnectionCredentialsError(AIAnalystException):
    """Raised when provided database credentials are invalid."""
    pass