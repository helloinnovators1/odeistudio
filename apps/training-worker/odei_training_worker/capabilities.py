"""Read-only hardware capability discovery for isolated training workers.

The probe uses standard-library facilities and vendor CLI tools when present.
It never installs drivers, imports heavyweight ML frameworks, or starts training.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _read_meminfo() -> int | None:
    """Return host-visible memory in bytes when Linux exposes /proc/meminfo."""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def _run_probe(command: list[str], timeout_seconds: float = 3.0) -> dict[str, Any] | None:
    executable = shutil.which(command[0])
    if not executable:
        return None
    try:
        completed = subprocess.run(
            [executable, *command[1:]],
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"available": False, "reason": "probe_failed"}
    output = (completed.stdout or completed.stderr).strip()
    return {
        "available": completed.returncode == 0,
        "return_code": completed.returncode,
        "summary": output[:4_000],
    }


def detect_capabilities() -> dict[str, Any]:
    """Return a conservative inventory; unknown means unavailable, not inferred."""
    system = platform.system().lower()
    cpu_count = os.cpu_count() or 1
    memory_bytes = _read_meminfo()
    nvidia = _run_probe([
        "nvidia-smi",
        "--query-gpu=name,uuid,memory.total,compute_cap",
        "--format=csv,noheader",
    ])
    rocm = _run_probe(["rocm-smi", "--showproductname", "--showmeminfo", "vram"])
    return {
        "schema_version": 1,
        "probe": "odei-training-worker-capabilities",
        "execution_ready": False,
        "training_started": False,
        "host": {
            "os": system,
            "os_release": platform.release(),
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "cpu_count": cpu_count,
            "memory_bytes_visible": memory_bytes,
            "containerized": Path("/.dockerenv").exists() or bool(os.getenv("container")),
        },
        "accelerators": {
            "cuda": nvidia,
            "rocm": rocm,
            "cpu": {"available": True, "logical_cores": cpu_count},
        },
        "limits": {
            "gpu_memory_bytes": None,
            "disk_free_bytes": None,
            "notes": [
                "Vendor CLI output is inventory evidence, not proof that a training framework can use the device.",
                "Container and scheduler limits may differ from host-visible hardware.",
                "Run a framework-specific allocation and smoke test before scheduling training.",
            ],
        },
    }


def main() -> int:
    print(json.dumps(detect_capabilities(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
