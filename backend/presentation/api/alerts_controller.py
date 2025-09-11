"""
Alerts controller for handling Prometheus AlertManager webhooks.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/alerts",
    tags=["alerts"]
)


class Alert(BaseModel):
    """Single alert from AlertManager."""
    status: str
    labels: Dict[str, str]
    annotations: Dict[str, str]
    startsAt: str
    endsAt: Optional[str] = None
    generatorURL: Optional[str] = None
    fingerprint: Optional[str] = None


class AlertManagerWebhook(BaseModel):
    """AlertManager webhook payload."""
    version: str = "4"
    groupKey: Optional[str] = None
    truncatedAlerts: int = 0
    status: str
    receiver: str
    groupLabels: Dict[str, str]
    commonLabels: Dict[str, str]
    commonAnnotations: Dict[str, str]
    externalURL: str
    alerts: List[Alert]


async def process_alert_async(alert_data: AlertManagerWebhook):
    """Process alert asynchronously."""
    try:
        # Log alert details
        for alert in alert_data.alerts:
            severity = alert.labels.get('severity', 'unknown')
            alert_name = alert.labels.get('alertname', 'unknown')
            
            logger.info(
                f"Alert received: {alert_name}",
                severity=severity,
                status=alert.status,
                labels=alert.labels,
                annotations=alert.annotations,
                starts_at=alert.startsAt
            )
            
            # TODO: Implement actual alert handling logic here
            # - Send notifications (email, slack, etc.)
            # - Store in database for audit trail
            # - Trigger automated remediation if configured
            
    except Exception as e:
        logger.error(f"Failed to process alert: {str(e)}", error=str(e))


@router.post("/critical")
async def receive_critical_alert(
    alert_data: AlertManagerWebhook,
    background_tasks: BackgroundTasks
):
    """Receive critical alerts from AlertManager."""
    try:
        logger.warning(
            "Critical alert received",
            receiver=alert_data.receiver,
            status=alert_data.status,
            alerts_count=len(alert_data.alerts)
        )
        
        # Process alert in background
        background_tasks.add_task(process_alert_async, alert_data)
        
        return {
            "status": "accepted",
            "message": f"Received {len(alert_data.alerts)} critical alerts",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to handle critical alert: {str(e)}", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/warning")
async def receive_warning_alert(
    alert_data: AlertManagerWebhook,
    background_tasks: BackgroundTasks
):
    """Receive warning alerts from AlertManager."""
    try:
        logger.info(
            "Warning alert received",
            receiver=alert_data.receiver,
            status=alert_data.status,
            alerts_count=len(alert_data.alerts)
        )
        
        # Process alert in background
        background_tasks.add_task(process_alert_async, alert_data)
        
        return {
            "status": "accepted",
            "message": f"Received {len(alert_data.alerts)} warning alerts",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to handle warning alert: {str(e)}", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/info")
async def receive_info_alert(
    alert_data: AlertManagerWebhook,
    background_tasks: BackgroundTasks
):
    """Receive info alerts from AlertManager."""
    try:
        logger.debug(
            "Info alert received",
            receiver=alert_data.receiver,
            status=alert_data.status,
            alerts_count=len(alert_data.alerts)
        )
        
        # Process alert in background
        background_tasks.add_task(process_alert_async, alert_data)
        
        return {
            "status": "accepted",
            "message": f"Received {len(alert_data.alerts)} info alerts",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to handle info alert: {str(e)}", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_alerts_status():
    """Get current alerts status."""
    return {
        "status": "operational",
        "message": "Alerts endpoint is operational",
        "timestamp": datetime.utcnow().isoformat(),
        "handlers": {
            "critical": "enabled",
            "warning": "enabled",
            "info": "enabled"
        }
    }