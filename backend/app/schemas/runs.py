from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class RunCreate(BaseModel):
    model_name: str = Field(..., max_length=255)
    base_model: str = Field(..., max_length=255)
    dataset_name: str = Field(..., max_length=255)
    hyperparams: dict[str, Any] = Field(default_factory=dict)
    gpu_node_id: int | None = None
    start_time: datetime | None = Field(None, description="Defaults to server UTC now")


class RunPatch(BaseModel):
    loss: float | None = None
    step: int | None = None
    status: str | None = Field(None, max_length=64)


class RunMetricOut(BaseModel):
    step: int
    loss: float
    recorded_at: datetime


class RunOut(BaseModel):
    id: int
    model_name: str
    status: str
    current_loss: float | None
    gpu_node_name: str | None
    hourly_rate: str | None
    started_at: datetime
    elapsed_hours: float
    estimated_cost: str

    model_config = {"from_attributes": False}


class RunDetailOut(BaseModel):
    id: int
    model_name: str
    base_model: str
    dataset_name: str
    hyperparams: dict[str, Any]
    gpu_node_id: int | None
    gpu_node_name: str | None
    status: str
    current_loss: float | None
    current_step: int | None
    started_at: datetime
    metrics: list[RunMetricOut]


class RunListResponse(BaseModel):
    runs: list[RunOut]
