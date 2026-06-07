from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Alert(BaseModel):
    id: str
    timestamp: datetime
    camera_id: str
    analytics_type: str
    severity: str = "medium"
    label: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: list[float] | None = None
    snapshot_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ModuleStatus(BaseModel):
    module_key: str
    module_name: str
    source_folder: str
    base_url: str
    reachable: bool
    message: str


class ProxyResponse(BaseModel):
    module_key: str
    endpoint: str
    ok: bool
    data: dict[str, Any]
