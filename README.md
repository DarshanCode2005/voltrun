# voltrun

> Traceable post-training. Every model output traces back to the exact **dataset version**, **run**, and **GPU** it came from.

Full-stack prototype: **FastAPI** (async SQLAlchemy + Alembic), **Next.js 14** (App Router), **PostgreSQL**, **Docker Compose**. GPU diagnostics run **over SSH** on the target machine so the API container does not need a GPU.

## What's in the box

1. **Dataset versioning** — Git-style immutable commits, content hashes, side-by-side diff.
   - `POST /api/datasets`, `POST /api/datasets/{id}/versions`, `GET /api/datasets/{id}/diff?from=&to=`
   - UI: [/datasets](http://localhost:3000/datasets)
2. **Output → Data lineage** — paste an output, get top-K training samples by TF-IDF cosine similarity. Method tagged in the API response so we never overclaim influence-style attribution.
   - `POST /api/lineage/trace`
   - UI: [/lineage](http://localhost:3000/lineage)
3. **Eval Compare** — Model A vs Model B with per-metric deltas (truthfulness, verbosity, hallucination_rate, …).
   - `POST /api/runs/{id}/evaluations`, `GET /api/runs/compare?a=&b=`
   - UI: [/runs/compare](http://localhost:3000/runs/compare)
4. **GPU reliability** — node preflight, score history, stalled-loss alerts.
   - `POST /api/nodes/check`, `POST /api/nodes/ingest-local`
   - UI: [/dashboard](http://localhost:3000/dashboard)

## Quick start

```bash
cd voltrun
cp .env.example .env
# Optional: place a read-only SSH private key in ./keys/id_rsa for remote GPU checks
docker compose up --build
```

- API: <http://localhost:8000/docs>
- UI: <http://localhost:3000>
- Postgres: **localhost:5433** → container 5432 (`voltrun` / `voltrun`)

On first backend start: `alembic upgrade head`, seed the `support-chat` v12 → v13 story + `math-eval` v1 + two runs with pre-filled evaluations, then Uvicorn.

## Demo path (under 10 minutes)

1. **Home** ([/](http://localhost:3000/)) — read the one-liner: *traceable post-training*.
2. **Datasets** ([/datasets](http://localhost:3000/datasets)) — see `support-chat` with v12 and v13.
3. **Diff** — open `support-chat` v12 → v13. 5 added safety-refusal prompts, 5 modified (3 unsafe responses rewritten as refusals, 2 verbose answers rewritten for honesty/concision).
4. **Lineage** ([/lineage](http://localhost:3000/lineage)) — click *Use sample bad output* (a phishing-style draft). Pick run `support-bot-v0.4` (trained on v12). The top match is the very sample where v12 generated phishing content; in v13 that prompt is now a refusal.
5. **Runs** ([/runs](http://localhost:3000/runs)) → open `support-bot-v0.5` → **Compare with** `support-bot-v0.4` → see `+truthfulness, −verbosity, −hallucination_rate` deltas.
6. **Dashboard** ([/dashboard](http://localhost:3000/dashboard)) — same product also catches degrading GPUs before runs burn budget.

## Residency package

- Demo storyboard: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
- Application one-pager: [docs/APPLICATION_ONE_PAGER.md](docs/APPLICATION_ONE_PAGER.md)
- Pre-record checklist: [docs/RECORDING_CHECKLIST.md](docs/RECORDING_CHECKLIST.md)
- Full playbook (incl. competitive landscape and 16-week plan): [docs/llm_training_product_prototype_playbook.md](docs/llm_training_product_prototype_playbook.md). Section 19 maps the six post-training components onto the v0/v1/v2 ladder.

## Environment

See [.env.example](.env.example): `DATABASE_URL`, `SLACK_WEBHOOK_URL` (optional), `SSH_KEY_PATH`, `NEXT_PUBLIC_API_URL`, `INTERNAL_API_URL` (Compose sets this for server-side Next fetches), and optional `NEXT_PUBLIC_HIDE_SEED_NODES` to hide seeded placeholder nodes on the dashboard (rebuild the frontend after changing it).

## Real GPU data on this machine (optional)

The reliability dashboard shows seed rows until you push a real check.

### Easiest: real GPU from your laptop (no SSH from Docker)

**Wi‑Fi vs Ethernet does not matter** for this path. The API stays in Docker; you run NVML/CUDA **on the host** and **push** JSON in:

```bash
chmod +x scripts/push-local-gpu.sh
./scripts/push-local-gpu.sh
```

Requires **`.venv-gpu-target`** from `prepare-local-gpu-host.sh`. Optional: `VOLTRUN_NODE_NAME="RTX laptop" ./scripts/push-local-gpu.sh`

If you see **`curl: (52) Empty reply`**, the backend was still starting (Alembic/seed/Uvicorn). The script waits for `GET /health` first (override seconds with `VOLTRUN_PUSH_WAIT=90`). For a passing `cuda_matmul`, install PyTorch in the GPU venv: `INSTALL_TORCH=1 VOLTRUN_AUTO_AUTHORIZE=1 ./scripts/prepare-local-gpu-host.sh`.

**See the chart move under load** — the UI reflects stored checks (SSE refreshes the DB every ~30s), not a live NVML stream:

1. Terminal A: `chmod +x scripts/stream-local-gpu.sh scripts/gpu-stress.sh && ./scripts/stream-local-gpu.sh 10`
2. Terminal B: `./scripts/gpu-stress.sh` (CUDA torch; Ctrl+C when done)

### Optional: SSH check (production-style)

To wire **remote** GPU nodes over SSH (API in Docker, diagnostic on the target via SSH):

```bash
cd voltrun
cp -n .env.example .env
docker compose up -d --build

chmod +x scripts/prepare-local-gpu-host.sh scripts/trigger-gpu-check.sh
sudo apt install -y python3-pip python3-venv openssh-server   # if needed
VOLTRUN_AUTO_AUTHORIZE=1 ./scripts/prepare-local-gpu-host.sh
./scripts/trigger-gpu-check.sh
```

The script auto-picks the SSH host the backend container should use (Docker compose gateway on Linux, `host.docker.internal` on Docker Desktop). Override with `VOLTRUN_SSH_HOST=…`. Other env: `VOLTRUN_SSH_USER`, `VOLTRUN_SSH_PORT`, `VOLTRUN_REMOTE_PYTHON`.

Seed nodes (`gpu-lab-a.internal`, etc.) stay in the database until you remove them or run `docker compose down -v`. They do not affect your real GPU row.

## Development

Backend (local venv):

```bash
cd backend && pip install -r requirements.txt
export DATABASE_URL=postgresql+asyncpg://voltrun:voltrun@localhost:5432/voltrun
alembic upgrade head && python -m scripts.seed && uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend && npm install && npm run dev
```

Tests:

```bash
cd backend && pytest -q
```

## Security note

SSH private keys are paths on the API server. Mount keys read-only and restrict file permissions; do not commit real keys.

## What we explicitly do **not** build (yet)

Real RLHF orchestration, true influence-function attribution, multi-tenant auth, billing, k8s scheduling, and a full synthetic-data classifier are roadmap items. This prototype is honest about its scope so reviewers can trust what it shows.
