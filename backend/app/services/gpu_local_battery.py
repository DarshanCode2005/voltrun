"""GPU diagnostic battery: same logic runs on the host (push) or is uploaded over SSH."""

from __future__ import annotations

import json
import warnings
from typing import Any


def _check(name: str, passed: bool, detail: str, metrics: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"name": name, "pass": passed, "detail": detail, "metrics": metrics or {}}


_SKIP_BINARY_SCORE = frozenset({"memory_bandwidth_info", "utilization"})


def run_gpu_battery() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    temp_c: int | None = None

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", FutureWarning)
            import pynvml

        pynvml.nvmlInit()
        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        name = pynvml.nvmlDeviceGetName(h)
        if isinstance(name, bytes):
            name = name.decode()
        mem = pynvml.nvmlDeviceGetMemoryInfo(h)
        bus_width = None
        try:
            bus_width = pynvml.nvmlDeviceGetAttributes(h).memoryBusWidth
        except Exception:
            pass
        ecc_ok = True
        ecc_detail = "ECC not reported or unsupported on this GPU"
        try:
            dbl = getattr(pynvml, "NVML_MEMORY_ERROR_TYPE_DOUBLE_BIT_ECC", None) or getattr(
                pynvml, "NVML_MEMORY_ERROR_TYPE_DOUBLE_BIT", None
            )
            sgl = getattr(pynvml, "NVML_MEMORY_ERROR_TYPE_SINGLE_BIT_ECC", None) or getattr(
                pynvml, "NVML_MEMORY_ERROR_TYPE_SINGLE_BIT", None
            )
            ct = getattr(pynvml, "NVML_VOLATILE_ECC", None) or getattr(
                pynvml, "NVML_AGGREGATE_ECC", None
            )
            if dbl is None or sgl is None or ct is None:
                raise RuntimeError("ECC constants not available in this pynvml build")
            ecc_dbe = pynvml.nvmlDeviceGetTotalEccErrors(h, dbl, ct)
            ecc_sbe = pynvml.nvmlDeviceGetTotalEccErrors(h, sgl, ct)
            ecc_detail = f"volatile double_bit={ecc_dbe}, single_bit={ecc_sbe}"
            ecc_ok = ecc_dbe == 0 and ecc_sbe == 0
        except Exception as e:
            ecc_detail = f"ECC query unavailable: {e}"
        nvlink_detail: list[dict[str, Any]] | str = []
        nvlink_ok = True
        for i in range(18):
            try:
                st = pynvml.nvmlDeviceGetNvLinkState(h, i)
                nvlink_detail.append({"link": i, "active": bool(st)})
            except Exception:
                break
        if not nvlink_detail:
            nvlink_detail = "NVLink not present or not queryable (common on GeForce)"
            nvlink_ok = True
        temp = pynvml.nvmlDeviceGetTemperature(h, pynvml.NVML_TEMPERATURE_GPU)
        temp_c = int(temp)
        gpu_u: int | None = None
        mem_u: int | None = None
        try:
            ur = pynvml.nvmlDeviceGetUtilizationRates(h)
            gpu_u, mem_u = int(ur.gpu), int(ur.memory)
        except Exception:
            pass
        power_mw: int | None = None
        try:
            power_mw = int(pynvml.nvmlDeviceGetPowerUsage(h))
        except Exception:
            pass
        throttle = None
        try:
            throttle = pynvml.nvmlDeviceGetCurrentClocksThrottleReasons(h)
        except Exception:
            pass
        thermal_ok = temp < 95
        checks.append(_check("nvml_init", True, f"GPU: {name}", {"device_index": 0}))
        checks.append(
            _check(
                "memory",
                mem.free > 0,
                f"free={mem.free} total={mem.total}",
                {"free_bytes": mem.free, "total_bytes": mem.total},
            )
        )
        bw_detail = f"memoryBusWidth={bus_width}" if bus_width else "bus width not exposed"
        checks.append(_check("memory_bandwidth_info", True, bw_detail, {"bus_width": bus_width}))
        checks.append(_check("ecc_errors", ecc_ok, ecc_detail, {}))
        checks.append(_check("nvlink", nvlink_ok, str(nvlink_detail), {}))
        checks.append(
            _check(
                "utilization",
                True,
                f"sample: GPU compute {gpu_u}% · memory controller {mem_u}%",
                {
                    "gpu_percent": gpu_u,
                    "mem_controller_percent": mem_u,
                    "power_mw": power_mw,
                },
            )
        )
        checks.append(
            _check(
                "thermal",
                thermal_ok,
                f"GPU temp C={temp}, throttle_reasons={throttle}",
                {"temp_c": temp, "throttle": throttle},
            )
        )
        pynvml.nvmlShutdown()
    except Exception as e:
        checks.append(_check("nvml_init", False, str(e), {}))

    cuda_pass = False
    cuda_detail = ""
    try:
        import torch

        if torch.cuda.is_available():
            a = torch.randn(256, 256, device="cuda")
            b = torch.randn(256, 256, device="cuda")
            c = a @ b
            _ = float(c[0, 0].item())
            cuda_pass = True
            cuda_detail = "torch CUDA matmul OK"
        else:
            cuda_detail = "torch present but CUDA not available"
    except Exception as e:
        try:
            import cupy as cp

            a = cp.random.randn(256, 256)
            b = cp.random.randn(256, 256)
            c = a @ b
            float(c[0, 0])
            cuda_pass = True
            cuda_detail = "CuPy matmul OK"
        except Exception as e2:
            import numpy as np

            a = np.random.randn(256, 256).astype("float32")
            b = np.random.randn(256, 256).astype("float32")
            _ = a @ b
            cuda_pass = False
            cuda_detail = (
                f"No CUDA backend (torch/cupy failed: {e!s}; {e2!s}). "
                "NumPy CPU matmul only — not a GPU sanity check."
            )

    checks.append(_check("cuda_matmul", cuda_pass, cuda_detail, {}))

    passed = [c["pass"] for c in checks if c["name"] not in _SKIP_BINARY_SCORE]
    binary_score = int(round(100.0 * sum(1 for p in passed if p) / max(len(passed), 1)))
    # Under load, temperature rises before hard thermal failure — nudge the headline score down so the chart moves.
    heat_penalty = 0
    if temp_c is not None:
        heat_penalty = max(0, min(28, int((temp_c - 52) * 0.42)))
    score = max(0, binary_score - heat_penalty)
    return {
        "checks": checks,
        "score": score,
        "binary_score": binary_score,
        "heat_penalty": heat_penalty,
        "temp_c_sampled": temp_c,
        "overall_pass": score >= 70,
    }


if __name__ == "__main__":
    print(json.dumps(run_gpu_battery()))
