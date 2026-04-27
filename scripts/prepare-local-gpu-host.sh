#!/usr/bin/env bash
# Run on the machine that has the GPU (same machine where Docker runs voltrun, usually).
# Creates a dedicated venv (.venv-gpu-target) with the *system* Python so Debian/Ubuntu
# PEP 668 does not block installs, and your dev venv is not used for SSH diagnostics.
set -euo pipefail

if ! command -v python3 >/dev/null; then
  echo "python3 is required." >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KEYDIR="${VOLTRUN_KEYS_DIR:-$ROOT/keys}"
AUTO_AUTHORIZE="${VOLTRUN_AUTO_AUTHORIZE:-0}"
INSTALL_TORCH="${INSTALL_TORCH:-0}"
VENV_DIR="$ROOT/.venv-gpu-target"

# Interpreter used to CREATE the target venv (must not be a PEP 668 user-site install path only).
# Prefer distro Python so we avoid an accidentally activated dev virtualenv.
if [[ -n "${VIRTUAL_ENV:-}" ]]; then
  echo "Note: A virtualenv is active ($VIRTUAL_ENV). Using /usr/bin/python3 for .venv-gpu-target if present." >&2
fi
if [[ -x /usr/bin/python3 ]]; then
  BASE_PY=/usr/bin/python3
else
  BASE_PY="$(command -v python3)"
fi

if ! "$BASE_PY" -m pip --version >/dev/null 2>&1; then
  echo "pip missing for $BASE_PY — install e.g. sudo apt install python3-pip python3-venv" >&2
  exit 1
fi
if ! "$BASE_PY" -m venv -h >/dev/null 2>&1; then
  echo "venv module missing — install e.g. sudo apt install python3-venv" >&2
  exit 1
fi

mkdir -p "$KEYDIR"

if [[ ! -f "$KEYDIR/id_rsa" ]]; then
  echo "Generating $KEYDIR/id_rsa (no passphrase) for voltrun → localhost SSH..."
  ssh-keygen -t rsa -b 4096 -f "$KEYDIR/id_rsa" -N "" -C "voltrun-gpu-check"
fi
chmod 600 "$KEYDIR/id_rsa" || true
chmod 644 "$KEYDIR/id_rsa.pub" || true

mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
AUTH="$HOME/.ssh/authorized_keys"
touch "$AUTH"
chmod 600 "$AUTH"

PUB="$(cat "$KEYDIR/id_rsa.pub")"
if grep -qF "$PUB" "$AUTH" 2>/dev/null; then
  echo "Public key already in $AUTH"
else
  if [[ "$AUTO_AUTHORIZE" == "1" ]]; then
    echo "$PUB" >> "$AUTH"
    echo "Appended public key to $AUTH"
  else
    echo ""
    echo "Add this line to $AUTH (or re-run with VOLTRUN_AUTO_AUTHORIZE=1):"
    echo ""
    echo "$PUB"
    echo ""
  fi
fi

echo ""
echo "Creating GPU diagnostic venv at $VENV_DIR (using $BASE_PY)..."
if [[ ! -d "$VENV_DIR" ]]; then
  "$BASE_PY" -m venv "$VENV_DIR"
fi
# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"
python -m pip install -U pip setuptools wheel >/dev/null
python -m pip install -U pynvml numpy

if [[ "$INSTALL_TORCH" == "1" ]]; then
  echo "INSTALL_TORCH=1: installing PyTorch with CUDA 12.4 wheels (large download)..."
  python -m pip install torch --index-url https://download.pytorch.org/whl/cu124 || {
    echo "CUDA torch install failed; installing CPU torch..."
    python -m pip install torch || true
  }
fi

GPU_PY="$(cd "$ROOT" && pwd)/.venv-gpu-target/bin/python"
printf '%s\n' "$GPU_PY" > "$ROOT/.gpu-remote-python"
echo "Wrote interpreter path for API checks to $ROOT/.gpu-remote-python"

echo ""
python - <<'PY'
import sys
try:
    import pynvml
    pynvml.nvmlInit()
    h = pynvml.nvmlDeviceGetHandleByIndex(0)
    name = pynvml.nvmlDeviceGetName(h)
    if isinstance(name, bytes):
        name = name.decode()
    print("pynvml OK:", name)
    pynvml.nvmlShutdown()
except Exception as e:
    print("pynvml check failed:", e, file=sys.stderr)
    sys.exit(1)
PY

if python -c "import torch; assert torch.cuda.is_available()" 2>/dev/null; then
  echo "PyTorch CUDA: OK"
else
  echo "PyTorch CUDA: not available (optional). For RTX: INSTALL_TORCH=1 ./scripts/prepare-local-gpu-host.sh"
fi

deactivate || true

echo ""
echo "Ensure SSH server is running, e.g.:"
echo "  sudo apt install openssh-server   # Debian/Ubuntu"
echo "  sudo systemctl enable --now ssh"
echo ""
echo "Test over SSH (uses the same Python as the API will):"
echo "  ssh -i $KEYDIR/id_rsa -p 22 ${USER}@127.0.0.1 \"$(cat "$ROOT/.gpu-remote-python") -c 'import pynvml; pynvml.nvmlInit(); print(\\\"ok\\\")'\""
echo ""
echo "Then (stack running):"
echo "  $ROOT/scripts/trigger-gpu-check.sh"
