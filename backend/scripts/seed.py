"""Idempotent seed: 3 nodes, 2 runs, sample health checks and metrics."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.db import async_session_maker
from app.models import HealthCheck, Node, Run, RunMetric


async def seed() -> None:
    async with async_session_maker() as session:
        existing = (await session.execute(select(Node).limit(1))).scalar_one_or_none()
        if existing:
            return

        n1 = Node(
            name="seed-lab-a",
            host="gpu-lab-a.internal",
            port=22,
            username="ubuntu",
            ssh_key_path="/keys/id_rsa",
            hourly_rate=Decimal("3.5000"),
        )
        n2 = Node(
            name="seed-lab-b",
            host="gpu-lab-b.internal",
            port=22,
            username="ubuntu",
            ssh_key_path="/keys/id_rsa",
            hourly_rate=Decimal("2.0000"),
        )
        n3 = Node(
            name="seed-edge",
            host="edge-01.internal",
            port=2222,
            username="dev",
            ssh_key_path="/keys/id_rsa",
            hourly_rate=Decimal("5.0000"),
        )
        session.add_all([n1, n2, n3])
        await session.flush()

        now = datetime.now(timezone.utc)
        for nid, scores in [(n1.id, [88, 82, 79]), (n2.id, [72, 70, 91]), (n3.id, [55, 58])]:
            for i, sc in enumerate(scores):
                session.add(
                    HealthCheck(
                        node_id=nid,
                        score=sc,
                        report={"seed": True, "score": sc},
                        checked_at=now - timedelta(hours=len(scores) - i),
                    )
                )

        r1 = Run(
            model_name="llama-finetune-seed",
            base_model="meta-llama/Llama-3.2-1B",
            dataset_name="oasst1",
            hyperparams={"lr": 2e-5, "batch": 4},
            gpu_node_id=n1.id,
            started_at=now - timedelta(hours=2),
            status="running",
            current_loss=0.42,
            current_step=120,
        )
        r2 = Run(
            model_name="bert-classifier-seed",
            base_model="bert-base-uncased",
            dataset_name="imdb",
            hyperparams={"epochs": 3},
            gpu_node_id=n2.id,
            started_at=now - timedelta(days=1),
            status="completed",
            current_loss=0.11,
            current_step=500,
        )
        session.add_all([r1, r2])
        await session.flush()

        for step, loss in zip(range(0, 121, 20), [2.1, 1.4, 1.0, 0.8, 0.55, 0.42, 0.42]):
            session.add(RunMetric(run_id=r1.id, step=step, loss=loss, recorded_at=now))
        for step, loss in zip(range(0, 501, 100), [0.9, 0.5, 0.3, 0.2, 0.15, 0.11]):
            session.add(RunMetric(run_id=r2.id, step=step, loss=loss, recorded_at=now))

        await session.commit()


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()
