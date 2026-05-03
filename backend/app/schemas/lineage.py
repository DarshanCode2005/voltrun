from typing import Any, Literal

from pydantic import BaseModel, Field


class LineageTraceRequest(BaseModel):
    output: str = Field(..., min_length=1, description="Model output to trace.")
    dataset_version_id: int | None = Field(
        None,
        description=(
            "Dataset version to search. If omitted, run_id is used to resolve the run's "
            "dataset_version_id."
        ),
    )
    run_id: int | None = Field(
        None,
        description=(
            "Run to scope the trace. If both dataset_version_id and run_id are provided, "
            "dataset_version_id takes precedence."
        ),
    )
    k: int = Field(5, ge=1, le=25)


class LineageMatch(BaseModel):
    sample_id: int
    idx: int
    prompt: str
    response: str
    source: str
    metadata: dict[str, Any]
    similarity: float


class LineageTraceResponse(BaseModel):
    method: Literal["tfidf_neighbors"]
    dataset_id: int
    dataset_name: str
    dataset_version_id: int
    dataset_version: int
    run_id: int | None
    output: str
    matches: list[LineageMatch]
    note: str = (
        "Top-K nearest neighbors by TF-IDF cosine similarity. This is a "
        "transparent proxy for influence; gradient-based attribution is on the roadmap."
    )
