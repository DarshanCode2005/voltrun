import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import alerts, datasets, evaluations, health, lineage, nodes, runs
from app.services.alerting import alert_loop

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    stop = asyncio.Event()
    task = asyncio.create_task(alert_loop(stop))
    yield
    stop.set()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="voltrun", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(nodes.router)
# Evaluations router contains GET /api/runs/compare; must be included before
# runs router so the static segment beats /api/runs/{run_id}.
app.include_router(evaluations.router)
app.include_router(runs.router)
app.include_router(datasets.router)
app.include_router(lineage.router)
app.include_router(alerts.router)
