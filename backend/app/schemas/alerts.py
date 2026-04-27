from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AlertOut(BaseModel):
    id: int
    kind: str
    title: str
    body: str
    payload: dict[str, Any] | None
    created_at: datetime


class AlertDismissOut(BaseModel):
    id: int
    dismissed: bool = True
