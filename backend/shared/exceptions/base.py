class AIAnalystException(Exception):
    """Base exception for AI Analyst application."""
    
    def __init__(self, message: str, code: str = None):
        self.message = message
        self.code = code
        super().__init__(self.message)


class BusinessLogicException(AIAnalystException):
    """Exception for business logic errors."""
    
    def __init__(self, message: str, code: str = "BUSINESS_LOGIC_ERROR"):
        super().__init__(message, code)