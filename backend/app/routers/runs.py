from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import DatasetVersion, Node, Run, RunMetric
from app.schemas.runs import RunCreate, RunDetailOut, RunListResponse, RunMetricOut, RunOut, RunPatch

router = APIRouter(prefix="/api/runs", tags=["runs"])


def _elapsed_hours(started_at: datetime) -> float:
    now = datetime.now(timezone.utc)
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    return max(0.0, (now - started_at).total_seconds() / 3600.0)


async def _resolve_dataset_version(
    session: AsyncSession, dataset_version_id: int | None
) -> DatasetVersion | None:
    if dataset_version_id is None:
        return None
    dv = await session.get(DatasetVersion, dataset_version_id)
    if not dv:
        raise HTTPException(status_code=422, detail="dataset_version_id does not exist")
    return dv


@router.post("", response_model=RunDetailOut, status_code=201)
async def create_run(
    body: RunCreate,
    session: AsyncSession = Depends(get_session),
) -> RunDetailOut:
    started = body.start_time or datetime.now(timezone.utc)
    if body.gpu_node_id is not None:
        n = await session.get(Node, body.gpu_node_id)
        if not n:
            raise HTTPException(status_code=422, detail="gpu_node_id does not exist")
    await _resolve_dataset_version(session, body.dataset_version_id)
    run = Run(
        model_name=body.model_name,
        base_model=body.base_model,
        dataset_name=body.dataset_name,
        dataset_version_id=body.dataset_version_id,
        method=body.method,
        hyperparams=body.hyperparams,
        gpu_node_id=body.gpu_node_id,
        started_at=started,
        status="running",
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return await build_run_detail(run.id, session)


@router.patch("/{run_id}", response_model=RunDetailOut)
async def patch_run(
    run_id: int,
    body: RunPatch,
    session: AsyncSession = Depends(get_session),
) -> RunDetailOut:
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if body.status is not None:
        run.status = body.status
    if body.loss is not None:
        run.current_loss = body.loss
    if body.step is not None:
        run.current_step = body.step
    if body.loss is not None and body.step is not None:
        session.add(RunMetric(run_id=run.id, step=body.step, loss=body.loss))
    run.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(run)
    return await build_run_detail(run.id, session)


@router.get("", response_model=RunListResponse)
async def list_runs(session: AsyncSession = Depends(get_session)) -> RunListResponse:
    rows = (await session.execute(select(Run).order_by(Run.started_at.desc()))).scalars().all()
    out: list[RunOut] = []
    for r in rows:
        node_name: str | None = None
        rate: str | None = None
        if r.gpu_node_id:
            n = await session.get(Node, r.gpu_node_id)
            if n:
                node_name = n.name
                rate = str(n.hourly_rate)
        ds_version: int | None = None
        if r.dataset_version_id:
            dv = await session.get(DatasetVersion, r.dataset_version_id)
            if dv:
                ds_version = dv.version
        elapsed = _elapsed_hours(r.started_at)
        loss_f = float(r.current_loss) if r.current_loss is not None else None
        cost = 0.0
        if rate is not None:
            cost = elapsed * float(Decimal(rate))
        out.append(
            RunOut(
                id=r.id,
                model_name=r.model_name,
                method=r.method,
                status=r.status,
                current_loss=loss_f,
                gpu_node_name=node_name,
                hourly_rate=rate,
                started_at=r.started_at,
                elapsed_hours=round(elapsed, 4),
                estimated_cost=f"{cost:.4f}",
                dataset_name=r.dataset_name,
                dataset_version=ds_version,
                dataset_version_id=r.dataset_version_id,
            )
        )
    return RunListResponse(runs=out)


async def build_run_detail(run_id: int, session: AsyncSession) -> RunDetailOut:
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    node_name = None
    if run.gpu_node_id:
        n = await session.get(Node, run.gpu_node_id)
        if n:
            node_name = n.name
    ds_version: int | None = None
    ds_id: int | None = None
    if run.dataset_version_id:
        dv = await session.get(DatasetVersion, run.dataset_version_id)
        if dv:
            ds_version = dv.version
            ds_id = dv.dataset_id
    metrics_rows = (
        (
            await session.execute(
                select(RunMetric).where(RunMetric.run_id == run.id).order_by(RunMetric.step.asc())
            )
        )
        .scalars()
        .all()
    )
    metrics = [
        RunMetricOut(step=m.step, loss=float(m.loss), recorded_at=m.recorded_at) for m in metrics_rows
    ]
    loss_f = float(run.current_loss) if run.current_loss is not None else None
    return RunDetailOut(
        id=run.id,
        model_name=run.model_name,
        base_model=run.base_model,
        method=run.method,
        dataset_name=run.dataset_name,
        dataset_version=ds_version,
        dataset_version_id=run.dataset_version_id,
        dataset_id=ds_id,
        hyperparams=run.hyperparams or {},
        gpu_node_id=run.gpu_node_id,
        gpu_node_name=node_name,
        status=run.status,
        current_loss=loss_f,
        current_step=run.current_step,
        started_at=run.started_at,
        metrics=metrics,
    )


@router.get("/{run_id}", response_model=RunDetailOut)
async def get_run_endpoint(run_id: int, session: AsyncSession = Depends(get_session)) -> RunDetailOut:
    return await build_run_detail(run_id, session)
