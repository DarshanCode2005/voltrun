"""SSH to a GPU node and run a bundled Python diagnostic; return structured JSON + score."""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import uuid
from pathlib import Path
from typing import Any

import paramiko


def _remote_battery_source() -> str:
    p = Path(__file__).resolve().with_name("gpu_local_battery.py")
    return p.read_text(encoding="utf-8")


class SSHGPUError(Exception):
    """User-facing SSH / remote execution failure."""

    def __init__(self, message: str, code: str = "ssh_error"):
        self.message = message
        self.code = code
        super().__init__(message)


def _safe_remote_python(interp: str | None) -> str:
    s = (interp or "python3").strip()
    if not s:
        s = "python3"
    if s in ("python3", "python"):
        return s
    if not s.startswith("/"):
        raise SSHGPUError(
            "remote_python must be 'python3' or an absolute path on the GPU host.",
            "bad_remote_python",
        )
    if ".." in s or len(s) > 512:
        raise SSHGPUError("remote_python path is invalid.", "bad_remote_python")
    if any(ch in s for ch in ';|&$`\n\r<>()"\''):
        raise SSHGPUError("remote_python contains forbidden characters.", "bad_remote_python")
    return s


def _validate_key_path(path: str) -> None:
    if not path or not os.path.isfile(path):
        raise SSHGPUError(
            f"SSH private key not found or not a file: {path!r}. Mount keys and set ssh_key_path.",
            "missing_key",
        )
    if not os.access(path, os.R_OK):
        raise SSHGPUError(f"SSH private key is not readable: {path!r}", "key_unreadable")


def run_remote_gpu_diagnostic(
    host: str,
    port: int,
    username: str,
    ssh_key_path: str,
    remote_python: str | None = None,
    connect_timeout: float = 30.0,
) -> dict[str, Any]:
    _validate_key_path(ssh_key_path)
    py = _safe_remote_python(remote_python)
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=host,
            port=port,
            username=username,
            key_filename=ssh_key_path,
            timeout=connect_timeout,
            banner_timeout=connect_timeout,
            auth_timeout=connect_timeout,
        )
    except paramiko.AuthenticationException as e:
        raise SSHGPUError(
            "SSH authentication failed. Verify username, key, and authorized_keys on the target.",
            "auth_failed",
        ) from e
    except (paramiko.SSHException, OSError, TimeoutError) as e:
        raise SSHGPUError(
            f"SSH connection failed: {e!s}. Check host reachability from the API (e.g. host.docker.internal on Linux).",
            "connect_failed",
        ) from e

    remote_name = f"/tmp/voltrun_gpu_{uuid.uuid4().hex}.py"
    try:
        sftp = client.open_sftp()
        with sftp.file(remote_name, "w") as rf:
            rf.write(_remote_battery_source())
        sftp.close()

        q_py = shlex.quote(py)
        q_script = shlex.quote(remote_name)
        cmd = f"{q_py} {q_script} 2>&1; rc=$?; rm -f {q_script}; exit $rc"
        stdin, stdout, stderr = client.exec_command(cmd, timeout=120)
        out_bytes = stdout.read()
        err_bytes = stderr.read()
        exit_status = stdout.channel.recv_exit_status()
        text = (out_bytes or b"").decode("utf-8", errors="replace").strip()
        err_text = (err_bytes or b"").decode("utf-8", errors="replace").strip()
        if exit_status != 0:
            raise SSHGPUError(
                f"Remote diagnostic exited with {exit_status}. stdout={text[:2000]!r} stderr={err_text[:1000]!r}",
                "remote_failed",
            )
        payload = None
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{"):
                try:
                    payload = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue
        if payload is None:
            raise SSHGPUError(
                f"Remote did not return valid JSON in stdout: {text[:1500]!r}",
                "bad_json",
            )
        return payload
    finally:
        client.close()


async def run_remote_gpu_diagnostic_async(
    host: str,
    port: int,
    username: str,
    ssh_key_path: str,
    remote_python: str | None = None,
) -> dict[str, Any]:
    return await asyncio.to_thread(
        run_remote_gpu_diagnostic, host, port, username, ssh_key_path, remote_python
    )
