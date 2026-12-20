from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


class SensorReadingIn(BaseModel):
    temperature: float
    vibration: float
    pressure: float
    rpm: int
    power_kw: float
    efficiency: float


class AnomalyRequest(BaseModel):
    machine_id: str
    anomaly_type: Literal["high_temperature", "high_vibration", "pressure_anomaly"]


class AgentMessageSchema(BaseModel):
    message_id: str
    source_agent: str
    target_agent: str
    machine_id: str
    event_type: str
    payload: dict[str, Any]
    priority: str
    timestamp: datetime
    correlation_id: str


class ApprovalRequest(BaseModel):
    comment: str = Field(default="", max_length=1000)
    actor: str = Field(default="dashboard-operator", max_length=80)
