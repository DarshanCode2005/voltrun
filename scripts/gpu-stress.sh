#!/usr/bin/env bash
# Sustained CUDA matmul workload so utilization and temperature rise (Ctrl+C to stop).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENV_PY="${VOLTRUN_GPU_PYTHON:-$ROOT/.venv-gpu-target/bin/python}"

if [[ ! -x "$VENV_PY" ]]; then
  echo "Need $VENV_PY with CUDA torch — run prepare-local-gpu-host with INSTALL_TORCH=1" >&2
  exit 1
fi

exec "$VENV_PY" -u - <<'PY'
import sys

try:
    import torch
except ImportError:
    print("torch not installed", file=sys.stderr)
    sys.exit(1)

if not torch.cuda.is_available():
    print("CUDA not available in this venv", file=sys.stderr)
    sys.exit(1)

print("GPU stress running (Ctrl+C to stop). Keep stream-local-gpu.sh running to chart samples.", flush=True)
n = 1536
a = torch.randn(n, n, device="cuda", dtype=torch.float32)
b = torch.randn(n, n, device="cuda", dtype=torch.float32)
i = 0
while True:
    c = torch.mm(a, b)
    a = torch.tanh(c)
    b = torch.mm(a, b)
    torch.cuda.synchronize()
    i += 1
    if i % 50 == 0:
        print(f"  iterations={i}", flush=True)
PY
