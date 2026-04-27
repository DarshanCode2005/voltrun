"""Background alerts: low node health score, flat training loss."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import httpx
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import async_session_maker
from app.models import Alert, HealthCheck, Node, Run, RunMetric

logger = logging.getLogger(__name__)

_slack_last_sent: dict[str, float] = {}
_SLACK_COOLDOWN_SEC = 900.0


def _slack_key(kind: str, nid: int | None, rid: int | None) -> str:
    return f"{kind}:{nid or 0}:{rid or 0}"


async def _post_slack(text: str, key: str) -> None:
    url = (settings.slack_webhook_url or "").strip()
    if not url:
        return

    now = time.monotonic()
    last = _slack_last_sent.get(key, 0.0)
    if now - last < _SLACK_COOLDOWN_SEC:
        return
    _slack_last_sent[key] = now
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(url, json={"text": text})
            r.raise_for_status()
    except Exception as e:
        logger.warning("Slack webhook failed: %s", e)


async def _latest_health_score(session: AsyncSession, node_id: int) -> int | None:
    q = (
        select(HealthCheck.score)
        .where(HealthCheck.node_id == node_id)
        .order_by(HealthCheck.checked_at.desc())
        .limit(1)
    )
    return (await session.execute(q)).scalar_one_or_none()


async def _has_open_alert(
    session: AsyncSession, kind: str, node_id: int | None, run_id: int | None
) -> bool:
    conds = [Alert.kind == kind, Alert.dismissed_at.is_(None)]
    if node_id is not None:
        conds.append(Alert.node_id == node_id)
    if run_id is not None:
        conds.append(Alert.run_id == run_id)
    q = select(Alert.id).where(and_(*conds)).limit(1)
    return (await session.execute(q)).scalar_one_or_none() is not None


async def _last_n_metrics(session: AsyncSession, run_id: int, n: int) -> list[RunMetric]:
    q = (
        select(RunMetric)
        .where(RunMetric.run_id == run_id)
        .order_by(RunMetric.step.desc())
        .limit(n)
    )
    rows = (await session.execute(q)).scalars().all()
    return list(reversed(rows))


def _loss_never_decreased_last_10(metrics: list[RunMetric]) -> bool:
    if len(metrics) < 10:
        return False
    losses = [float(m.loss) for m in metrics]
    for i in range(1, len(losses)):
        if losses[i] < losses[i - 1] - 1e-12:
            return False
    return True


def _suggested_fix_node(score: int | None) -> str:
    if score is None:
        return "Run a health check (POST /api/nodes/check) and verify SSH and NVML on the target."
    if score < 40:
        return "Inspect GPU thermals, power, and drivers; reseat if desktop; check ECC logs on datacenter GPUs."
    return "Review thermal throttling, driver/CUDA versions, and rerun diagnostics after idle cool-down."


async def run_alert_cycle() -> None:
    async with async_session_maker() as session:
        nodes = (await session.execute(select(Node))).scalars().all()
        for node in nodes:
            score = await _latest_health_score(session, node.id)
            if score is None or score >= 70:
                continue
            if await _has_open_alert(session, "node_health", node.id, None):
                continue
            title = f"Node {node.name} health low ({score})"
            body = _suggested_fix_node(score)
            payload: dict[str, Any] = {"score": score, "node_id": node.id}
            session.add(
                Alert(
                    kind="node_health",
                    title=title,
                    body=body,
                    payload=payload,
                    node_id=node.id,
                    run_id=None,
                )
            )
            await session.commit()
            await _post_slack(f"*{title}*\n{body}", _slack_key("node_health", node.id, None))

        runs = (
            (
                await session.execute(
                    select(Run).where(
                        Run.status.in_(("running", "pending")),
                    )
                )
            )
            .scalars()
            .all()
        )
        for run in runs:
            metrics = await _last_n_metrics(session, run.id, 10)
            if not _loss_never_decreased_last_10(metrics):
                continue
            if await _has_open_alert(session, "run_stalled", None, run.id):
                continue
            title = f"Run {run.model_name} loss not decreasing (last 10 steps)"
            body = (
                "Try lowering learning rate, checking data, gradient clipping, or verifying the loss is logged correctly."
            )
            session.add(
                Alert(
                    kind="run_stalled",
                    title=title,
                    body=body,
                    payload={"run_id": run.id, "last_step": run.current_step},
                    node_id=run.gpu_node_id,
                    run_id=run.id,
                )
            )
            await session.commit()
            await _post_slack(f"*{title}*\n{body}", _slack_key("run_stalled", run.gpu_node_id, run.id))


async def alert_loop(stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await run_alert_cycle()
        except Exception:
            logger.exception("alert cycle failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=60.0)
        except TimeoutError:
            continue
