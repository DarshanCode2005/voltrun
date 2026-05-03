"""Datasets, versions (commits), samples, and diff endpoints."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Dataset, DatasetSample, DatasetVersion
from app.schemas.datasets import (
    DatasetCreate,
    DatasetDiffResponse,
    DatasetOut,
    DatasetsListResponse,
    DatasetVersionCreate,
    DatasetVersionDetail,
    DatasetVersionOut,
    DiffSampleEntry,
    ModifiedDiffEntry,
    SampleIn,
    SampleOut,
)

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


def _sample_hash(prompt: str, response: str, source: str, metadata: dict[str, Any]) -> str:
    """Deterministic content hash; ignores trivial whitespace differences."""
    payload = json.dumps(
        {
            "prompt": prompt.strip(),
            "response": response.strip(),
            "source": source,
            "metadata": _canonical_metadata(metadata),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


def _prompt_key_hash(prompt: str) -> str:
    """Identity key used to detect 'modified' (same prompt, different response/metadata)."""
    return hashlib.sha256(prompt.strip().encode("utf-8")).hexdigest()[:32]


def _canonical_metadata(md: dict[str, Any]) -> dict[str, Any]:
    return {k: md[k] for k in sorted(md.keys())}


def _aggregate_hash(sample_hashes: list[str]) -> str:
    h = hashlib.sha256()
    for sh in sorted(sample_hashes):
        h.update(sh.encode("utf-8"))
    return h.hexdigest()[:32]


def _sample_to_diff_entry(s: DatasetSample) -> DiffSampleEntry:
    return DiffSampleEntry(
        idx=s.idx,
        prompt=s.prompt,
        response=s.response,
        source=s.source,  # type: ignore[arg-type]
        metadata=s.sample_metadata or {},
        content_hash=s.content_hash,
    )


def _sample_in_to_diff_entry(idx: int, s: SampleIn, content_hash: str) -> DiffSampleEntry:
    return DiffSampleEntry(
        idx=idx,
        prompt=s.prompt,
        response=s.response,
        source=s.source,
        metadata=s.metadata,
        content_hash=content_hash,
    )


def _version_to_out(dv: DatasetVersion) -> DatasetVersionOut:
    return DatasetVersionOut(
        id=dv.id,
        dataset_id=dv.dataset_id,
        version=dv.version,
        parent_version_id=dv.parent_version_id,
        sample_count=dv.sample_count,
        content_hash=dv.content_hash,
        change_summary=dv.change_summary,
        status=dv.status,
        created_at=dv.created_at,
    )


async def _versions_for_dataset(
    session: AsyncSession, dataset_id: int
) -> list[DatasetVersion]:
    stmt = (
        select(DatasetVersion)
        .where(DatasetVersion.dataset_id == dataset_id)
        .order_by(DatasetVersion.version.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def _resolve_dataset(session: AsyncSession, dataset_id: int) -> Dataset:
    ds = await session.get(Dataset, dataset_id)
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return ds


async def _resolve_version_by_number(
    session: AsyncSession, dataset_id: int, version: int
) -> DatasetVersion:
    stmt = select(DatasetVersion).where(
        DatasetVersion.dataset_id == dataset_id,
        DatasetVersion.version == version,
    )
    dv = (await session.execute(stmt)).scalar_one_or_none()
    if not dv:
        raise HTTPException(
            status_code=404, detail=f"Version {version} not found for dataset {dataset_id}"
        )
    return dv


@router.get("", response_model=DatasetsListResponse)
async def list_datasets(session: AsyncSession = Depends(get_session)) -> DatasetsListResponse:
    rows = (
        (await session.execute(select(Dataset).order_by(Dataset.id.asc()))).scalars().all()
    )
    out: list[DatasetOut] = []
    for d in rows:
        versions = await _versions_for_dataset(session, d.id)
        out.append(
            DatasetOut(
                id=d.id,
                name=d.name,
                owner=d.owner,
                description=d.description,
                tags=list(d.tags or []),
                created_at=d.created_at,
                versions=[_version_to_out(v) for v in versions],
                latest_version=versions[-1].version if versions else None,
            )
        )
    return DatasetsListResponse(datasets=out)


@router.post("", response_model=DatasetOut, status_code=201)
async def create_dataset(
    body: DatasetCreate, session: AsyncSession = Depends(get_session)
) -> DatasetOut:
    existing = (
        await session.execute(select(Dataset).where(Dataset.name == body.name))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"Dataset '{body.name}' already exists")
    ds = Dataset(
        name=body.name,
        owner=body.owner,
        description=body.description,
        tags=list(body.tags or []),
    )
    session.add(ds)
    await session.commit()
    await session.refresh(ds)
    return DatasetOut(
        id=ds.id,
        name=ds.name,
        owner=ds.owner,
        description=ds.description,
        tags=list(ds.tags or []),
        created_at=ds.created_at,
        versions=[],
        latest_version=None,
    )


@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset(
    dataset_id: int, session: AsyncSession = Depends(get_session)
) -> DatasetOut:
    ds = await _resolve_dataset(session, dataset_id)
    versions = await _versions_for_dataset(session, ds.id)
    return DatasetOut(
        id=ds.id,
        name=ds.name,
        owner=ds.owner,
        description=ds.description,
        tags=list(ds.tags or []),
        created_at=ds.created_at,
        versions=[_version_to_out(v) for v in versions],
        latest_version=versions[-1].version if versions else None,
    )


@router.post(
    "/{dataset_id}/versions", response_model=DatasetVersionOut, status_code=201
)
async def create_version(
    dataset_id: int,
    body: DatasetVersionCreate,
    session: AsyncSession = Depends(get_session),
) -> DatasetVersionOut:
    ds = await _resolve_dataset(session, dataset_id)

    versions = await _versions_for_dataset(session, ds.id)
    next_version = (versions[-1].version + 1) if versions else 1

    parent: DatasetVersion | None = None
    if body.parent_version is None:
        parent = versions[-1] if versions else None
    elif body.parent_version > 0:
        parent = await _resolve_version_by_number(session, ds.id, body.parent_version)

    sample_hashes: list[str] = []
    sample_rows: list[DatasetSample] = []
    for i, s in enumerate(body.samples):
        h = _sample_hash(s.prompt, s.response, s.source, s.metadata)
        sample_hashes.append(h)
        sample_rows.append(
            DatasetSample(
                idx=i,
                prompt=s.prompt,
                response=s.response,
                source=s.source,
                sample_metadata=s.metadata,
                content_hash=h,
            )
        )

    dv = DatasetVersion(
        dataset_id=ds.id,
        version=next_version,
        parent_version_id=parent.id if parent else None,
        sample_count=len(sample_rows),
        content_hash=_aggregate_hash(sample_hashes),
        change_summary=body.change_summary,
        status="tagged",
    )
    session.add(dv)
    await session.flush()
    for row in sample_rows:
        row.dataset_version_id = dv.id
    session.add_all(sample_rows)
    await session.commit()
    await session.refresh(dv)
    return _version_to_out(dv)


@router.get(
    "/{dataset_id}/versions/{version}",
    response_model=DatasetVersionDetail,
)
async def get_version_detail(
    dataset_id: int,
    version: int,
    q: str | None = Query(None, description="Substring search across prompt and response"),
    source: str | None = Query(None, pattern="^(human|synthetic|unknown)$"),
    tag: str | None = Query(
        None,
        description="Match a tag string in metadata.tags array, e.g. 'safety-refusal'",
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
) -> DatasetVersionDetail:
    ds = await _resolve_dataset(session, dataset_id)
    dv = await _resolve_version_by_number(session, ds.id, version)

    base = select(DatasetSample).where(DatasetSample.dataset_version_id == dv.id)
    if q:
        like = f"%{q}%"
        base = base.where(or_(DatasetSample.prompt.ilike(like), DatasetSample.response.ilike(like)))
    if source:
        base = base.where(DatasetSample.source == source)
    if tag:
        base = base.where(DatasetSample.sample_metadata["tags"].astext.ilike(f"%{tag}%"))

    total = (
        await session.execute(select(func.count()).select_from(base.subquery()))
    ).scalar_one()
    rows = (
        (
            await session.execute(
                base.order_by(DatasetSample.idx.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )

    samples_out = [
        SampleOut(
            id=s.id,
            idx=s.idx,
            prompt=s.prompt,
            response=s.response,
            source=s.source,  # type: ignore[arg-type]
            metadata=s.sample_metadata or {},
            content_hash=s.content_hash,
        )
        for s in rows
    ]

    versions = await _versions_for_dataset(session, ds.id)
    return DatasetVersionDetail(
        dataset=DatasetOut(
            id=ds.id,
            name=ds.name,
            owner=ds.owner,
            description=ds.description,
            tags=list(ds.tags or []),
            created_at=ds.created_at,
            versions=[_version_to_out(v) for v in versions],
            latest_version=versions[-1].version if versions else None,
        ),
        version=_version_to_out(dv),
        samples=samples_out,
        total_samples=int(total),
        page=page,
        page_size=page_size,
    )


@router.get("/{dataset_id}/diff", response_model=DatasetDiffResponse)
async def diff_versions(
    dataset_id: int,
    from_version: int = Query(..., alias="from"),
    to_version: int = Query(..., alias="to"),
    session: AsyncSession = Depends(get_session),
) -> DatasetDiffResponse:
    ds = await _resolve_dataset(session, dataset_id)
    a = await _resolve_version_by_number(session, ds.id, from_version)
    b = await _resolve_version_by_number(session, ds.id, to_version)

    a_samples = (
        (
            await session.execute(
                select(DatasetSample)
                .where(DatasetSample.dataset_version_id == a.id)
                .order_by(DatasetSample.idx.asc())
            )
        )
        .scalars()
        .all()
    )
    b_samples = (
        (
            await session.execute(
                select(DatasetSample)
                .where(DatasetSample.dataset_version_id == b.id)
                .order_by(DatasetSample.idx.asc())
            )
        )
        .scalars()
        .all()
    )

    a_by_prompt: dict[str, DatasetSample] = {_prompt_key_hash(s.prompt): s for s in a_samples}
    b_by_prompt: dict[str, DatasetSample] = {_prompt_key_hash(s.prompt): s for s in b_samples}

    added: list[DiffSampleEntry] = []
    removed: list[DiffSampleEntry] = []
    modified: list[ModifiedDiffEntry] = []

    for key, b_s in b_by_prompt.items():
        a_s = a_by_prompt.get(key)
        if a_s is None:
            added.append(_sample_to_diff_entry(b_s))
        elif a_s.content_hash != b_s.content_hash:
            modified.append(
                ModifiedDiffEntry(
                    idx=b_s.idx,
                    before=_sample_to_diff_entry(a_s),
                    after=_sample_to_diff_entry(b_s),
                )
            )
    for key, a_s in a_by_prompt.items():
        if key not in b_by_prompt:
            removed.append(_sample_to_diff_entry(a_s))

    added.sort(key=lambda e: e.idx)
    removed.sort(key=lambda e: e.idx)
    modified.sort(key=lambda e: e.idx)

    return DatasetDiffResponse(
        dataset_id=ds.id,
        from_version=a.version,
        to_version=b.version,
        added=added,
        removed=removed,
        modified=modified,
        summary={
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
            "from_count": len(a_samples),
            "to_count": len(b_samples),
        },
    )


__all__ = ["router", "_sample_hash", "_aggregate_hash"]
