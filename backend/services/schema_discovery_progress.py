"""
Schema Discovery Progress Tracker - Provides real-time updates during schema discovery
"""
from typing import Dict, Any, Optional
from datetime import datetime
import asyncio
from uuid import UUID
import structlog

logger = structlog.get_logger()


class SchemaDiscoveryProgress:
    """Tracks and reports schema discovery progress"""
    
    # Singleton instance for progress tracking
    _instance = None
    _progress_data: Dict[str, Dict[str, Any]] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def start_discovery(self, connection_id: UUID, database_name: str) -> str:
        """Start tracking schema discovery progress"""
        
        discovery_id = f"discovery_{connection_id}_{datetime.now().timestamp()}"
        
        self._progress_data[discovery_id] = {
            "connection_id": str(connection_id),
            "database_name": database_name,
            "started_at": datetime.now().isoformat(),
            "status": "starting",
            "current_step": 0,
            "total_steps": 10,
            "steps_completed": [],
            "current_message": "Initializing schema discovery...",
            "progress_percentage": 0,
            "errors": [],
            "verification_attempts": 0,
            "tables_discovered": 0,
            "columns_discovered": 0
        }
        
        logger.info("Schema discovery started", 
                   discovery_id=discovery_id,
                   database=database_name)
        
        return discovery_id
    
    def update_progress(
        self, 
        discovery_id: str, 
        step_name: str,
        message: str,
        progress_percentage: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Update discovery progress"""
        
        if discovery_id not in self._progress_data:
            return
        
        progress = self._progress_data[discovery_id]
        progress["current_message"] = message
        progress["steps_completed"].append({
            "step": step_name,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        })
        
        if progress_percentage is not None:
            progress["progress_percentage"] = progress_percentage
        else:
            # Auto-calculate based on steps
            progress["current_step"] += 1
            progress["progress_percentage"] = int(
                (progress["current_step"] / progress["total_steps"]) * 100
            )
        
        # Update metadata if provided
        if metadata:
            if "tables_discovered" in metadata:
                progress["tables_discovered"] = metadata["tables_discovered"]
            if "columns_discovered" in metadata:
                progress["columns_discovered"] = metadata["columns_discovered"]
            if "verification_attempt" in metadata:
                progress["verification_attempts"] = metadata["verification_attempt"]
        
        logger.info("Schema discovery progress updated",
                   discovery_id=discovery_id,
                   step=step_name,
                   progress=progress["progress_percentage"])
    
    def get_progress(self, discovery_id: str) -> Optional[Dict[str, Any]]:
        """Get current progress for a discovery session"""
        return self._progress_data.get(discovery_id)
    
    def complete_discovery(
        self, 
        discovery_id: str, 
        success: bool = True,
        final_stats: Optional[Dict[str, Any]] = None
    ):
        """Mark discovery as complete"""
        
        if discovery_id not in self._progress_data:
            return
        
        progress = self._progress_data[discovery_id]
        progress["completed_at"] = datetime.now().isoformat()
        progress["status"] = "completed" if success else "failed"
        progress["progress_percentage"] = 100 if success else progress["progress_percentage"]
        
        if final_stats:
            progress["final_stats"] = final_stats
        
        if success:
            progress["current_message"] = "Schema discovery completed successfully!"
        else:
            progress["current_message"] = "Schema discovery failed. Please try again."
        
        logger.info("Schema discovery completed",
                   discovery_id=discovery_id,
                   success=success,
                   duration=self._calculate_duration(progress))
        
        # Clean up after 5 minutes
        asyncio.create_task(self._cleanup_progress(discovery_id, delay=300))
    
    def _calculate_duration(self, progress: Dict[str, Any]) -> float:
        """Calculate discovery duration in seconds"""
        if "completed_at" in progress and "started_at" in progress:
            start = datetime.fromisoformat(progress["started_at"])
            end = datetime.fromisoformat(progress["completed_at"])
            return (end - start).total_seconds()
        return 0
    
    async def _cleanup_progress(self, discovery_id: str, delay: int = 300):
        """Clean up progress data after delay"""
        await asyncio.sleep(delay)
        if discovery_id in self._progress_data:
            del self._progress_data[discovery_id]
            logger.debug("Cleaned up discovery progress", discovery_id=discovery_id)


# Global instance
discovery_progress = SchemaDiscoveryProgress()