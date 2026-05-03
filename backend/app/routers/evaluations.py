"""Evaluations and run-vs-run compare."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime  # noqa: F401  (used by Pydantic schemas)
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Dataset, DatasetVersion, EvalResult, Evaluation, Run
from app.schemas.evaluations import (
    CompareMetric,
    EvalResultOut,
    EvaluationCreate,
    EvaluationOut,
    EvaluationsListResponse,
    RunCompareResponse,
    RunSummary,
)

router = APIRouter(tags=["evaluations"])


# Lower-is-better metrics; explicit so direction interpretation stays honest.
_LOWER_IS_BETTER = {
    "verbosity",
    "hallucination",
    "hallucination_rate",
    "toxicity",
    "latency",
    "loss",
    "perplexity",
}


def _metric_direction(metric: str, delta: float | None) -> Literal["up", "down", "flat", "unknown"]:
    if delta is None:
        return "unknown"
    if abs(delta) < 1e-9:
        return "flat"
    return "up" if delta > 0 else "down"


def _summarize_metrics(results: list[EvalResult]) -> dict[str, float]:
    by_metric: dict[str, list[float]] = defaultdict(list)
    for r in results:
        by_metric[r.metric_name].append(float(r.value))
    return {k: round(sum(v) / len(v), 6) for k, v in by_metric.items() if v}


async def _build_evaluation_out(
    session: AsyncSession, ev: Evaluation
) -> EvaluationOut:
    results = (
        (
            await session.execute(
                select(EvalResult).where(EvalResult.evaluation_id == ev.id)
            )
        )
        .scalars()
        .all()
    )
    eval_ds_name: str | None = None
    eval_ds_version: int | None = None
    if ev.eval_dataset_version_id:
        dv = await session.get(DatasetVersion, ev.eval_dataset_version_id)
        if dv:
            eval_ds_version = dv.version
            ds = await session.get(Dataset, dv.dataset_id)
            if ds:
                eval_ds_name = ds.name
    return EvaluationOut(
        id=ev.id,
        run_id=ev.run_id,
        suite_name=ev.suite_name,
        eval_dataset_version_id=ev.eval_dataset_version_id,
        eval_dataset_name=eval_ds_name,
        eval_dataset_version=eval_ds_version,
        created_at=ev.created_at,
        results=[
            EvalResultOut(
                id=r.id,
                metric_name=r.metric_name,
                value=float(r.value),
                model_output=r.model_output,
                sample_idx=r.sample_idx,
                passed=r.passed,
            )
            for r in results
        ],
        metric_summary=_summarize_metrics(list(results)),
    )


@router.get("/api/runs/{run_id}/evaluations", response_model=EvaluationsListResponse)
async def list_run_evaluations(
    run_id: int, session: AsyncSession = Depends(get_session)
) -> EvaluationsListResponse:
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    rows = (
        (
            await session.execute(
                select(Evaluation)
                .where(Evaluation.run_id == run.id)
                .order_by(Evaluation.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    out = [await _build_evaluation_out(session, ev) for ev in rows]
    return EvaluationsListResponse(evaluations=out)


@router.post(
    "/api/runs/{run_id}/evaluations", response_model=EvaluationOut, status_code=201
)
async def create_run_evaluation(
    run_id: int,
    body: EvaluationCreate,
    session: AsyncSession = Depends(get_session),
) -> EvaluationOut:
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    if body.eval_dataset_version_id is not None:
        dv = await session.get(DatasetVersion, body.eval_dataset_version_id)
        if not dv:
            raise HTTPException(
                status_code=422, detail="eval_dataset_version_id does not exist"
            )

    ev = Evaluation(
        run_id=run.id,
        suite_name=body.suite_name,
        eval_dataset_version_id=body.eval_dataset_version_id,
    )
    session.add(ev)
    await session.flush()
    for r in body.results:
        session.add(
            EvalResult(
                evaluation_id=ev.id,
                metric_name=r.metric_name,
                value=r.value,
                model_output=r.model_output,
                sample_idx=r.sample_idx,
                passed=r.passed,
            )
        )
    await session.commit()
    await session.refresh(ev)
    return await _build_evaluation_out(session, ev)


async def _summary_for_run(session: AsyncSession, run: Run) -> dict[str, float]:
    rows = (
        (
            await session.execute(
                select(EvalResult)
                .join(Evaluation, EvalResult.evaluation_id == Evaluation.id)
                .where(Evaluation.run_id == run.id)
            )
        )
        .scalars()
        .all()
    )
    return _summarize_metrics(list(rows))


async def _run_summary(session: AsyncSession, run: Run) -> RunSummary:
    ds_version: int | None = None
    if run.dataset_version_id:
        dv = await session.get(DatasetVersion, run.dataset_version_id)
        if dv:
            ds_version = dv.version
    return RunSummary(
        id=run.id,
        model_name=run.model_name,
        base_model=run.base_model,
        method=run.method,
        dataset_name=run.dataset_name,
        dataset_version=ds_version,
        dataset_version_id=run.dataset_version_id,
        status=run.status,
        started_at=run.started_at,
    )


@router.get("/api/runs/compare", response_model=RunCompareResponse)
async def compare_runs(
    a: int = Query(..., description="Run id A"),
    b: int = Query(..., description="Run id B"),
    session: AsyncSession = Depends(get_session),
) -> RunCompareResponse:
    if a == b:
        raise HTTPException(status_code=422, detail="a and b must differ")
    run_a = await session.get(Run, a)
    run_b = await session.get(Run, b)
    if not run_a or not run_b:
        raise HTTPException(status_code=404, detail="Run not found")

    a_metrics = await _summary_for_run(session, run_a)
    b_metrics = await _summary_for_run(session, run_b)
    metric_names = sorted(set(a_metrics) | set(b_metrics))

    metrics_out: list[CompareMetric] = []
    for m in metric_names:
        av = a_metrics.get(m)
        bv = b_metrics.get(m)
        delta = None if (av is None or bv is None) else round(bv - av, 6)
        delta_pct: float | None = None
        if av is not None and bv is not None and abs(av) > 1e-9:
            delta_pct = round((bv - av) / abs(av) * 100.0, 4)
        metrics_out.append(
            CompareMetric(
                metric_name=m,
                a_value=av,
                b_value=bv,
                delta=delta,
                delta_pct=delta_pct,
                direction=_metric_direction(m, delta),
            )
        )

    return RunCompareResponse(
        a=await _run_summary(session, run_a),
        b=await _run_summary(session, run_b),
        metrics=metrics_out,
    )
