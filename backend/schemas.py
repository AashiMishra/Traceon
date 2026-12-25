from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import Optional


class MonitoringEvent(BaseModel):
    application: str
    endpoint: str
    method: str
    response_time: float
    status_code: int

    error_message: Optional[str] = None
    error_type: Optional[str] = None
    stack_trace: Optional[str] = None

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )