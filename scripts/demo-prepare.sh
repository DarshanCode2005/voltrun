#!/usr/bin/env bash
# Prepare a clean-ish demo: optional seed hide via env (see README), wait for API, push local GPU ingest.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "Voltrun demo prep"
echo "================="
echo ""
echo "1. Ensure stack is up: docker compose up -d --build"
echo "2. To show ONLY your machine + DB rows (hide seeded placeholder nodes), set in .env:"
echo "     NEXT_PUBLIC_HIDE_SEED_NODES=true"
echo "   then rebuild the frontend image so Next.js inlines the flag."
echo ""
echo "3. For a completely empty nodes/runs table, stop compose and remove the volume:"
echo "     docker compose down"
echo "     docker volume rm voltrun_pgdata   # name may differ; use: docker volume ls"
echo "     docker compose up -d --build"
echo ""

API_URL="${VOLTRUN_API_URL:-http://localhost:8000}"
WAIT="${VOLTRUN_PUSH_WAIT:-45}"
for ((i = 1; i <= WAIT; i++)); do
  if curl -sf "$API_URL/health" >/dev/null 2>&1; then
    echo "API ready at $API_URL"
    break
  fi
  if [[ "$i" -eq 1 ]]; then
    echo "Waiting for $API_URL/health …"
  fi
  sleep 1
  if [[ "$i" -eq "$WAIT" ]]; then
    echo "Timed out — start the stack first." >&2
    exit 1
  fi
done

if [[ -x "$ROOT/.venv-gpu-target/bin/python" ]]; then
  echo ""
  echo "Pushing local GPU ingest (override name: VOLTRUN_NODE_NAME='My GPU' ./scripts/push-local-gpu.sh)"
  VOLTRUN_NODE_NAME="${VOLTRUN_NODE_NAME:-RTX laptop (local)}" "$ROOT/scripts/push-local-gpu.sh"
else
  echo ""
  echo "Skip ingest: no $ROOT/.venv-gpu-target — run prepare-local-gpu-host.sh first if you want live NVML."
fi

echo ""
echo "Lineage-led demo path (open these tabs in order before recording):"
echo "  http://localhost:3000/                                       # tagline"
echo "  http://localhost:3000/datasets                               # versioned corpus"
echo "  http://localhost:3000/datasets/1/diff?from=12&to=13          # the wow diff"
echo "  http://localhost:3000/lineage                                # paste sample bad output"
echo "  http://localhost:3000/runs                                   # pin runs to versions"
echo "  http://localhost:3000/runs/compare?a=1&b=2                   # eval deltas"
echo "  http://localhost:3000/dashboard                              # reliability close"
