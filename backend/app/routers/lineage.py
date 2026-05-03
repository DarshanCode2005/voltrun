"""Output -> data lineage. Transparent TF-IDF nearest-neighbors over a dataset version."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Dataset, DatasetVersion, Run
from app.schemas.lineage import LineageMatch, LineageTraceRequest, LineageTraceResponse
from app.services.lineage import trace_top_k

router = APIRouter(prefix="/api/lineage", tags=["lineage"])


@router.post("/trace", response_model=LineageTraceResponse)
async def trace_lineage(
    body: LineageTraceRequest,
    session: AsyncSession = Depends(get_session),
) -> LineageTraceResponse:
    dataset_version_id = body.dataset_version_id
    if dataset_version_id is None and body.run_id is None:
        raise HTTPException(
            status_code=422,
            detail="Provide either dataset_version_id or run_id.",
        )

    if dataset_version_id is None and body.run_id is not None:
        run = await session.get(Run, body.run_id)
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")
        if run.dataset_version_id is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Run is not linked to a dataset_version. Trace requires a versioned "
                    "training set; pass dataset_version_id explicitly."
                ),
            )
        dataset_version_id = run.dataset_version_id

    assert dataset_version_id is not None
    dv = await session.get(DatasetVersion, dataset_version_id)
    if not dv:
        raise HTTPException(status_code=404, detail="Dataset version not found")
    ds = await session.get(Dataset, dv.dataset_id)
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    hits = await trace_top_k(session, dataset_version_id, body.output, k=body.k)
    matches = [
        LineageMatch(
            sample_id=h.sample.id,
            idx=h.sample.idx,
            prompt=h.sample.prompt,
            response=h.sample.response,
            source=h.sample.source,
            metadata=h.sample.sample_metadata or {},
            similarity=round(h.similarity, 6),
        )
        for h in hits
    ]
    return LineageTraceResponse(
        method="tfidf_neighbors",
        dataset_id=ds.id,
        dataset_name=ds.name,
        dataset_version_id=dv.id,
        dataset_version=dv.version,
        run_id=body.run_id,
        output=body.output,
        matches=matches,
    )
