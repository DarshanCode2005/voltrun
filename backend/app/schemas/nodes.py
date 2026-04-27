from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class NodeCheckRequest(BaseModel):
    host: str = Field(..., min_length=1, max_length=512)
    port: int = Field(22, ge=1, le=65535)
    username: str = Field(..., min_length=1, max_length=255)
    ssh_key_path: str | None = Field(
        None,
        description="Path on the API server; defaults to SSH_KEY_PATH env",
        max_length=1024,
    )
    remote_python: str | None = Field(
        None,
        description=(
            "Interpreter on the SSH target for the diagnostic script: "
            "'python3' or an absolute path (e.g. repo .venv-gpu-target/bin/python)."
        ),
        max_length=512,
    )

    @field_validator("remote_python")
    @classmethod
    def validate_remote_python(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        s = v.strip()
        if len(s) > 512:
            raise ValueError("remote_python is too long")
        if s in ("python3", "python"):
            return s
        if not s.startswith("/"):
            raise ValueError("remote_python must be 'python3' or an absolute path on the target host")
        if ".." in s:
            raise ValueError("remote_python path must not contain '..'")
        _bad = ';|&$`()<>"\'' + "\n\r"
        if any(ch in s for ch in _bad):
            raise ValueError("remote_python contains forbidden characters")
        return s


class NodeLocalIngestRequest(BaseModel):
    """Push a GPU report from the machine that ran the diagnostic (no SSH from API)."""

    node_name: str | None = Field(None, max_length=255, description='Dashboard label, e.g. "My laptop"')
    report: dict[str, Any] = Field(..., description="Full JSON from run_gpu_battery() / gpu_local_battery")


class NodeCheckResponse(BaseModel):
    node_id: int
    health_check_id: int
    score: int
    report: dict[str, Any]


class NodeOut(BaseModel):
    id: int
    name: str
    host: str
    port: int
    username: str
    hourly_rate: str
    latest_score: int | None = None
    latest_checked_at: datetime | None = None
    history: list[dict[str, Any]] = Field(default_factory=list)

    model_config = {"from_attributes": False}


class NodesListResponse(BaseModel):
    nodes: list[NodeOut]


class NodeStreamPayload(BaseModel):
    nodes: list[NodeOut]
    server_time: datetime
