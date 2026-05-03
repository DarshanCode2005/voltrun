import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db import async_session_maker, get_session
from app.models import HealthCheck, Node
from app.schemas.nodes import (
    NodeCheckRequest,
    NodeCheckResponse,
    NodeLocalIngestRequest,
    NodeOut,
    NodesListResponse,
)
from app.services.gpu_health import SSHGPUError, run_remote_gpu_diagnostic_async

router = APIRouter(prefix="/api/nodes", tags=["nodes"])

HISTORY_LIMIT = 40
LOCAL_NODE_HOST = "__local__"
LOCAL_NODE_PORT = 0
# Matches placeholder hosts from scripts/seed.py — hide for clean investor/demo UI.
SEED_PLACEHOLDER_HOSTS = frozenset(
    {"gpu-lab-a.internal", "gpu-lab-b.internal", "edge-01.internal"}
)


async def _nodes_payload(session: AsyncSession, exclude_seed_placeholders: bool = False) -> list[NodeOut]:
    nodes = (await session.execute(select(Node).order_by(Node.id))).scalars().all()
    if exclude_seed_placeholders:
        nodes = [n for n in nodes if n.host not in SEED_PLACEHOLDER_HOSTS]
    if not nodes:
        return []

    node_ids = [n.id for n in nodes]
    hc = (
        (
            await session.execute(
                select(HealthCheck)
                .where(HealthCheck.node_id.in_(node_ids))
                .order_by(HealthCheck.checked_at.desc())
            )
        )
        .scalars()
        .all()
    )

    by_node: dict[int, list[HealthCheck]] = defaultdict(list)
    for h in hc:
        if len(by_node[h.node_id]) < HISTORY_LIMIT:
            by_node[h.node_id].append(h)

    latest: dict[int, HealthCheck | None] = {nid: None for nid in node_ids}
    for h in hc:
        if latest[h.node_id] is None:
            latest[h.node_id] = h

    out: list[NodeOut] = []
    for n in nodes:
        last = latest.get(n.id)
        hist = by_node.get(n.id, [])
        hist_chrono = list(reversed(hist))
        out.append(
            NodeOut(
                id=n.id,
                name=n.name,
                host=n.host,
                port=n.port,
                username=n.username,
                hourly_rate=str(n.hourly_rate),
                latest_score=last.score if last else None,
                latest_checked_at=last.checked_at if last else None,
                history=[
                    {"checked_at": h.checked_at.isoformat(), "score": h.score}
                    for h in hist_chrono
                ],
            )
        )
    return out


@router.get("", response_model=NodesListResponse)
async def list_nodes(
    session: AsyncSession = Depends(get_session),
    exclude_seed: bool = False,
) -> NodesListResponse:
    """Set exclude_seed=true to hide seeded placeholder nodes (demo / recording)."""
    nodes = await _nodes_payload(session, exclude_seed_placeholders=exclude_seed)
    return NodesListResponse(nodes=nodes)


@router.get("/stream")
async def stream_nodes(exclude_seed: bool = False) -> StreamingResponse:
    async def gen():
        while True:
            async with asyncio.timeout(120):
                async with async_session_maker() as session:
                    payload = await _nodes_payload(
                        session, exclude_seed_placeholders=exclude_seed
                    )
            body = {
                "nodes": [m.model_dump(mode="json") for m in payload],
                "server_time": datetime.now(timezone.utc).isoformat(),
            }
            yield f"data: {json.dumps(body)}\n\n"
            await asyncio.sleep(30)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/check", response_model=NodeCheckResponse)
async def check_node(
    body: NodeCheckRequest,
    session: AsyncSession = Depends(get_session),
) -> NodeCheckResponse:
    key_path = body.ssh_key_path or settings.ssh_key_path
    try:
        report = await run_remote_gpu_diagnostic_async(
            body.host,
            body.port,
            body.username,
            key_path,
            body.remote_python,
        )
    except SSHGPUError as e:
        raise HTTPException(
            status_code=422,
            detail={"message": e.message, "code": e.code},
        ) from e

    score = int(report.get("score", 0))
    report_dict = dict(report)

    existing = (
        await session.execute(select(Node).where(Node.host == body.host, Node.port == body.port))
    ).scalar_one_or_none()

    if existing:
        existing.username = body.username
        existing.ssh_key_path = key_path
        node = existing
    else:
        from decimal import Decimal

        node = Node(
            name=f"{body.host}:{body.port}",
            host=body.host,
            port=body.port,
            username=body.username,
            ssh_key_path=key_path,
            hourly_rate=Decimal("2.5000"),
        )
        session.add(node)
        await session.flush()

    hc = HealthCheck(node_id=node.id, score=score, report=report_dict)
    session.add(hc)
    await session.commit()
    await session.refresh(hc)
    await session.refresh(node)

    return NodeCheckResponse(
        node_id=node.id,
        health_check_id=hc.id,
        score=score,
        report=report_dict,
    )


@router.post("/ingest-local", response_model=NodeCheckResponse)
async def ingest_local_gpu_report(
    body: NodeLocalIngestRequest,
    session: AsyncSession = Depends(get_session),
) -> NodeCheckResponse:
    """Store a health check produced on this laptop (run diagnostic locally, POST JSON). No SSH from Docker."""
    report_dict = {**dict(body.report), "ingest": "local_push"}
    score = int(report_dict.get("score", 0))
    name = body.node_name or "This laptop"

    existing = (
        await session.execute(
            select(Node).where(Node.host == LOCAL_NODE_HOST, Node.port == LOCAL_NODE_PORT)
        )
    ).scalar_one_or_none()

    if existing:
        existing.name = name
        existing.username = "local"
        existing.ssh_key_path = "local-ingest"
        node = existing
    else:
        from decimal import Decimal

        node = Node(
            name=name,
            host=LOCAL_NODE_HOST,
            port=LOCAL_NODE_PORT,
            username="local",
            ssh_key_path="local-ingest",
            hourly_rate=Decimal("2.5000"),
        )
        session.add(node)
        await session.flush()

    hc = HealthCheck(node_id=node.id, score=score, report=report_dict)
    session.add(hc)
    await session.commit()
    await session.refresh(hc)
    await session.refresh(node)

    return NodeCheckResponse(
        node_id=node.id,
        health_check_id=hc.id,
        score=score,
        report=report_dict,
    )
