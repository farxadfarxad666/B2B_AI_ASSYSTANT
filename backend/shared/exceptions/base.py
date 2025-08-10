class AIAnalystException(Exception):
    """Base exception for AI Analyst application."""
    
    def __init__(self, message: str, code: str = None):
        self.message = message
        self.code = code
        super().__init__(self.message)