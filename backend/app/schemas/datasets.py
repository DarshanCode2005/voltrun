from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

SourceLiteral = Literal["human", "synthetic", "unknown"]


class SampleIn(BaseModel):
    prompt: str = Field(..., min_length=1)
    response: str = Field(..., min_length=1)
    source: SourceLiteral = "human"
    metadata: dict[str, Any] = Field(default_factory=dict)


class SampleOut(BaseModel):
    id: int
    idx: int
    prompt: str
    response: str
    source: SourceLiteral
    metadata: dict[str, Any]
    content_hash: str


class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    owner: str = Field("local", max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)


class DatasetVersionCreate(BaseModel):
    samples: list[SampleIn] = Field(..., min_length=1)
    change_summary: str | None = None
    parent_version: int | None = Field(
        None,
        description="Version number of parent (defaults to most recent). Set to 0 for root.",
    )


class DatasetVersionOut(BaseModel):
    id: int
    dataset_id: int
    version: int
    parent_version_id: int | None
    sample_count: int
    content_hash: str
    change_summary: str | None
    status: str
    created_at: datetime


class DatasetOut(BaseModel):
    id: int
    name: str
    owner: str
    description: str | None
    tags: list[str]
    created_at: datetime
    versions: list[DatasetVersionOut] = Field(default_factory=list)
    latest_version: int | None = None


class DatasetsListResponse(BaseModel):
    datasets: list[DatasetOut]


class DatasetVersionDetail(BaseModel):
    dataset: DatasetOut
    version: DatasetVersionOut
    samples: list[SampleOut]
    total_samples: int
    page: int
    page_size: int


class DiffSampleEntry(BaseModel):
    idx: int
    prompt: str
    response: str
    source: SourceLiteral
    metadata: dict[str, Any]
    content_hash: str


class ModifiedDiffEntry(BaseModel):
    idx: int
    before: DiffSampleEntry
    after: DiffSampleEntry


class DatasetDiffResponse(BaseModel):
    dataset_id: int
    from_version: int
    to_version: int
    added: list[DiffSampleEntry]
    removed: list[DiffSampleEntry]
    modified: list[ModifiedDiffEntry]
    summary: dict[str, int]
