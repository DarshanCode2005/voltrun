# voltrun

Full-stack MLOps prototype: **FastAPI** (async SQLAlchemy + Alembic), **Next.js 14** (App Router), **PostgreSQL**, **Docker Compose**. GPU diagnostics run **over SSH** on the target machine (so the API container does not need a GPU).

## Quick start

```bash
cd voltrun
cp .env.example .env
# Place a read-only SSH private key in ./keys/id_rsa (or set SSH_KEYS_DIR)
docker compose up --build
```

- API: http://localhost:8000/docs  
- UI: http://localhost:3000  
- Postgres: **localhost:5433** → container 5432 (`voltrun` / `voltrun`). Port 5433 avoids conflicts with a local PostgreSQL on 5432.

On first backend start: `alembic upgrade head`, seed data, then Uvicorn.

## Environment

See [.env.example](.env.example): `DATABASE_URL`, `SLACK_WEBHOOK_URL` (optional), `SSH_KEY_PATH`, `NEXT_PUBLIC_API_URL`, `INTERNAL_API_URL` (Compose sets this for server-side Next fetches).

## Real GPU data on this machine (automated setup)

The UI shows **seed rows** until you run a successful check.

### Easiest: real GPU from your laptop (no SSH from Docker)

**Wi‑Fi vs Ethernet does not matter** for this path. The API stays in Docker; you run NVML/CUDA **on the host** and **push** JSON in:

```bash
chmod +x scripts/push-local-gpu.sh
./scripts/push-local-gpu.sh
```

Requires **`.venv-gpu-target`** from `prepare-local-gpu-host.sh`. Optional: `VOLTRUN_NODE_NAME="RTX laptop" ./scripts/push-local-gpu.sh`

If you see **`curl: (52) Empty reply`**, the backend was still starting (Alembic/seed/Uvicorn). The script now waits for **`GET /health`** first (override seconds with `VOLTRUN_PUSH_WAIT=90`). For a **passing `cuda_matmul`** check, install PyTorch in the GPU venv: `INSTALL_TORCH=1 VOLTRUN_AUTO_AUTHORIZE=1 ./scripts/prepare-local-gpu-host.sh`.

**See the chart move under load:** the UI reflects **stored** checks (SSE refreshes the DB every ~30s), not a live NVML stream. To watch **this laptop** change while the GPU works:

1. Terminal A: `chmod +x scripts/stream-local-gpu.sh scripts/gpu-stress.sh && ./scripts/stream-local-gpu.sh 10`
2. Terminal B: `./scripts/gpu-stress.sh` (CUDA torch; Ctrl+C when done)

Each push records utilization, power (if available), temperature, and a **score** that soft-penalizes heat so the line can dip under stress then recover when idle.

The dashboard shows a node **`__local__:0`** (“This laptop”) with a full NVML/CUDA report—no `host.docker.internal`, no `sshd` from the container.

---

### Optional: SSH check (production-style)

To wire **remote** GPU nodes over SSH (API in Docker, diagnostic on the target via SSH):

### 1. Start the stack

```bash
cd voltrun
cp -n .env.example .env
docker compose up -d --build
```

Compose mounts [`keys/`](keys/) read-only at `/keys` in the backend. Do not commit real private keys.

### 2. Prepare the GPU host (run on the same PC that has the GPU)

From the `voltrun` repo root. **Deactivate any `source …/venv/bin/activate`** first if you like—the script uses **`/usr/bin/python3`** to create **`.venv-gpu-target/`** so **PEP 668** (Debian/Ubuntu “externally managed environment”) and `pip install --user` are avoided.

```bash
chmod +x scripts/prepare-local-gpu-host.sh scripts/trigger-gpu-check.sh

sudo apt install -y python3-pip python3-venv openssh-server   # if needed

# Creates .venv-gpu-target, keys/id_rsa, optional authorized_keys, writes .gpu-remote-python
VOLTRUN_AUTO_AUTHORIZE=1 ./scripts/prepare-local-gpu-host.sh

# Optional: CUDA PyTorch for the matmul check (large download)
INSTALL_TORCH=1 VOLTRUN_AUTO_AUTHORIZE=1 ./scripts/prepare-local-gpu-host.sh
```

The API will SSH to your host and run diagnostics with the interpreter path saved in **`.gpu-remote-python`** (passed as `remote_python` in `POST /api/nodes/check`).

Ensure **sshd** is running (e.g. `sudo systemctl enable --now ssh` on Ubuntu).

### 3. Trigger a check (with the stack running)

```bash
./scripts/trigger-gpu-check.sh
```

The script **auto-picks the SSH host** the backend container should use:

- **Linux:** asks Docker for the **gateway IP of the backend container’s compose network** (reliable path host ↔ container). Falls back to `172.17.0.1` if the backend isn’t running.
- **macOS / Windows (Docker Desktop):** falls back to `host.docker.internal`.

If you still see **`Network is unreachable`** or **`[Errno 101]`**, `host.docker.internal` may resolve badly on your setup—**override explicitly**:

```bash
VOLTRUN_SSH_HOST=172.17.0.1 ./scripts/trigger-gpu-check.sh
# or the gateway printed by: docker inspect "$(docker compose ps -q backend)" -f '{{json .NetworkSettings.Networks}}' | python3 -c "import json,sys; n=json.load(sys.stdin); print(next(iter(n.values()))['Gateway'])"
```

Ensure **sshd** listens on the interface Docker uses (often **`0.0.0.0:22`**, not only `127.0.0.1`), or use your **LAN IP** as `VOLTRUN_SSH_HOST` if the daemon is bound that way.

Other overrides: `VOLTRUN_SSH_USER`, `VOLTRUN_SSH_PORT`, `VOLTRUN_REMOTE_PYTHON`.

### 4. Confirm in the UI

Open [http://localhost:3000/dashboard](http://localhost:3000/dashboard). You should see a node for **`host.docker.internal:22`** (or the host you used) with a **recent** score and, in the API/DB, a `report` containing NVML checks and optional CUDA matmul—not `"seed": true`.

**Note:** Seed nodes (`gpu-lab-a.internal`, etc.) stay in the database until you remove them or run `docker compose down -v` (wipes Postgres). They do not affect your real GPU row.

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

SSH private keys are **paths on the API server**. Mount keys read-only and restrict file permissions; do not commit real keys.
