from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EvalResultIn(BaseModel):
    metric_name: str = Field(..., max_length=128)
    value: float
    model_output: str | None = None
    sample_idx: int | None = None
    passed: bool | None = None


class EvaluationCreate(BaseModel):
    suite_name: str = Field(..., max_length=255)
    eval_dataset_version_id: int | None = None
    results: list[EvalResultIn] = Field(default_factory=list)


class EvalResultOut(BaseModel):
    id: int
    metric_name: str
    value: float
    model_output: str | None
    sample_idx: int | None
    passed: bool | None


class EvaluationOut(BaseModel):
    id: int
    run_id: int
    suite_name: str
    eval_dataset_version_id: int | None
    eval_dataset_name: str | None = None
    eval_dataset_version: int | None = None
    created_at: datetime
    results: list[EvalResultOut]
    metric_summary: dict[str, float] = Field(default_factory=dict)


class EvaluationsListResponse(BaseModel):
    evaluations: list[EvaluationOut]


class CompareMetric(BaseModel):
    metric_name: str
    a_value: float | None
    b_value: float | None
    delta: float | None
    delta_pct: float | None
    direction: Literal["up", "down", "flat", "unknown"]


class RunSummary(BaseModel):
    id: int
    model_name: str
    base_model: str
    method: str | None
    dataset_name: str
    dataset_version: int | None
    dataset_version_id: int | None
    status: str
    started_at: datetime


class RunCompareResponse(BaseModel):
    a: RunSummary
    b: RunSummary
    metrics: list[CompareMetric]
