from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional


class Tenant:
    """Tenant domain entity - represents a customer organization."""
    
    def __init__(
        self,
        name: str,
        plan: str = "basic",
        settings: Optional[str] = None,
        is_active: bool = True,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or uuid4()
        self.name = name
        self.plan = plan
        self.settings = settings
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def deactivate(self):
        """Deactivate tenant."""
        self.is_active = False
        self.updated_at = datetime.utcnow()
    
    def change_plan(self, new_plan: str):
        """Change tenant subscription plan."""
        self.plan = new_plan
        self.updated_at = datetime.utcnow()
    
    def update_settings(self, settings: str):
        """Update tenant settings."""
        self.settings = settings
        self.updated_at = datetime.utcnow()