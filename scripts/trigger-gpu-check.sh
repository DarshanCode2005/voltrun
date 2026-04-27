#!/usr/bin/env bash
# Call POST /api/nodes/check so the backend SSHs to your GPU host and stores a real health_check.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_URL="${VOLTRUN_API_URL:-http://localhost:8000}"

# Host IP as seen FROM the backend container: Docker Desktop often uses host.docker.internal;
# on Linux, host.docker.internal can resolve to an unreachable IPv6 — prefer the compose network gateway.
SSH_HOST="${VOLTRUN_SSH_HOST:-}"
if [[ -z "$SSH_HOST" ]]; then
  if command -v docker >/dev/null 2>&1; then
    CID="$(cd "$ROOT" && docker compose ps -q backend 2>/dev/null | head -1 || true)"
    if [[ -n "${CID:-}" ]]; then
      SSH_HOST="$(
        docker inspect "$CID" -f '{{json .NetworkSettings.Networks}}' 2>/dev/null | python3 -c "
import json, sys
try:
    n = json.load(sys.stdin)
    print(next(iter(n.values()))['Gateway'])
except Exception:
    sys.exit(1)
" 2>/dev/null || true
      )"
    fi
  fi
fi
if [[ -z "$SSH_HOST" ]]; then
  case "$(uname -s)" in
    Darwin | MINGW* | MSYS*)
      SSH_HOST="host.docker.internal"
      ;;
    *)
      SSH_HOST="172.17.0.1"
      ;;
  esac
fi

export VOLTRUN_JSON_HOST="$SSH_HOST"
echo "Using SSH target host (from container → your machine): $SSH_HOST" >&2
echo "(override with VOLTRUN_SSH_HOST=... if SSH still fails)" >&2

export VOLTRUN_JSON_PORT="${VOLTRUN_SSH_PORT:-22}"
export VOLTRUN_JSON_USER="${VOLTRUN_SSH_USER:-$USER}"
export VOLTRUN_JSON_KEY="${VOLTRUN_SSH_KEY_CONTAINER_PATH:-/keys/id_rsa}"

REMOTE_PY="${VOLTRUN_REMOTE_PYTHON:-}"
if [[ -z "$REMOTE_PY" && -f "$ROOT/.gpu-remote-python" ]]; then
  REMOTE_PY="$(tr -d '\r\n' <"$ROOT/.gpu-remote-python")"
fi
if [[ -z "$REMOTE_PY" ]]; then
  REMOTE_PY="python3"
fi
export VOLTRUN_JSON_REMOTE_PY="$REMOTE_PY"

BODY=$(python3 -c 'import json, os; d={
  "host": os.environ["VOLTRUN_JSON_HOST"],
  "port": int(os.environ["VOLTRUN_JSON_PORT"]),
  "username": os.environ["VOLTRUN_JSON_USER"],
  "ssh_key_path": os.environ["VOLTRUN_JSON_KEY"],
}; rp=os.environ.get("VOLTRUN_JSON_REMOTE_PY","").strip();
if rp: d["remote_python"]=rp
print(json.dumps(d))')

echo "POST $API_URL/api/nodes/check"
python3 -c "import json,sys; print(json.dumps(json.loads(sys.argv[1]), indent=2))" "$BODY"

TMP=$(mktemp)
CODE=$(curl -sS -o "$TMP" -w "%{http_code}" -X POST "$API_URL/api/nodes/check" \
  -H "Content-Type: application/json" \
  -d "$BODY")
if python3 -m json.tool <"$TMP" 2>/dev/null; then
  :
else
  cat "$TMP"
  echo ""
fi
rm -f "$TMP"
if [[ "$CODE" != "200" ]]; then
  echo "HTTP $CODE" >&2
  echo "" >&2
  echo "Tips:" >&2
  echo "  - Find host IP from container: docker compose exec backend getent ahostsv4 \$HOSTNAME || ip route" >&2
  echo "  - Try: VOLTRUN_SSH_HOST=172.17.0.1 $ROOT/scripts/trigger-gpu-check.sh" >&2
  echo "  - Or your LAN IP if SSH only listens there: VOLTRUN_SSH_HOST=192.168.x.x ..." >&2
  echo "  - Ensure sshd listens on 0.0.0.0:22 (not only 127.0.0.1) if using bridge IP" >&2
  exit 1
fi
echo ""
echo "Done. Open http://localhost:3000/dashboard — latest score should reflect this check."
