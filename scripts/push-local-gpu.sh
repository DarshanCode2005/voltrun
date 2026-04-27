#!/usr/bin/env bash
# Run the GPU diagnostic on THIS machine (same Python env as prepare-local-gpu-host) and
# POST results to the API. No SSH from Docker — works when WiFi/bridge/firewall block container→host SSH.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_URL="${VOLTRUN_API_URL:-http://localhost:8000}"
VENV_PY="${VOLTRUN_GPU_PYTHON:-$ROOT/.venv-gpu-target/bin/python}"

if [[ ! -x "$VENV_PY" ]]; then
  echo "Missing $VENV_PY — run: VOLTRUN_AUTO_AUTHORIZE=1 $ROOT/scripts/prepare-local-gpu-host.sh" >&2
  exit 1
fi

# After `docker compose up`, the API may still be starting — avoid curl (52) empty reply.
# For tight loops use: VOLTRUN_PUSH_SKIP_WAIT=1 ./scripts/stream-local-gpu.sh
if [[ "${VOLTRUN_PUSH_SKIP_WAIT:-0}" != "1" ]]; then
  WAIT_SECS="${VOLTRUN_PUSH_WAIT:-45}"
  for ((i = 1; i <= WAIT_SECS; i++)); do
    if curl -sf "$API_URL/health" >/dev/null 2>&1; then
      break
    fi
    if [[ "$i" -eq 1 ]]; then
      echo "Waiting for $API_URL/health (backend starting)…" >&2
    fi
    sleep 1
    if [[ "$i" -eq "$WAIT_SECS" ]]; then
      echo "Timed out after ${WAIT_SECS}s — is the backend up? Try: docker compose ps" >&2
      exit 1
    fi
  done
fi

export PYTHONPATH="$ROOT/backend"
REPORT="$("$VENV_PY" -m app.services.gpu_local_battery)"
export VOLTRUN_NODE_NAME="${VOLTRUN_NODE_NAME:-}"
BODY="$(python3 -c 'import json, os, sys
r = json.loads(sys.argv[1])
d = {"report": r}
nn = os.environ.get("VOLTRUN_NODE_NAME", "").strip()
if nn:
    d["node_name"] = nn
print(json.dumps(d))
' "$REPORT")"

echo "POST $API_URL/api/nodes/ingest-local" >&2
TMP=$(mktemp)
CODE=$(curl -sS -o "$TMP" -w "%{http_code}" -X POST "$API_URL/api/nodes/ingest-local" \
  -H "Content-Type: application/json" \
  -d "$BODY")
python3 -m json.tool <"$TMP" 2>/dev/null || cat "$TMP"
rm -f "$TMP"
echo "" >&2
if [[ "$CODE" != "200" ]]; then
  echo "HTTP $CODE" >&2
  exit 1
fi
echo "Done. Open http://localhost:3000/dashboard — look for \"This laptop\" (__local__:0)." >&2
