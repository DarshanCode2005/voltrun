#!/usr/bin/env bash
# Repeatedly push local GPU samples so the dashboard chart moves (SSE still polls DB every ~30s).
# Run ./scripts/gpu-stress.sh in a second terminal to heat/load the GPU.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
INTERVAL="${1:-12}"

echo "Pushing a GPU sample every ${INTERVAL}s (VOLTRUN_PUSH_SKIP_WAIT=1)." >&2
echo "For visible movement: run in another terminal: $ROOT/scripts/gpu-stress.sh" >&2
echo "Press Ctrl+C to stop." >&2

export VOLTRUN_PUSH_SKIP_WAIT=1
while true; do
  "$ROOT/scripts/push-local-gpu.sh" || true
  sleep "$INTERVAL"
done
