"""Best-effort local hardware and model storage observations."""

import csv
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from .preflight import host_memory, processor_name

MIB = 1024 ** 2
GIB = 1024 ** 3


def gpu_memory() -> list[dict]:
    executable = shutil.which("nvidia-smi")
    if executable is None:
        return []
    try:
        result = subprocess.run(
            [executable, "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"],
            check=True, capture_output=True, text=True, timeout=2,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        return [
            {"name": name.strip(), "total": int(total) * MIB, "free": int(free) * MIB}
            for name, total, free in csv.reader(result.stdout.splitlines())
            if total.strip().isdigit() and free.strip().isdigit()
        ]
    except (OSError, subprocess.SubprocessError, ValueError):
        return []


def machine_snapshot() -> dict:
    total, available = host_memory()
    return {
        "os": platform.system(), "machine": platform.machine(), "cpu": processor_name(),
        "ram_total": total, "ram_available": available, "gpus": gpu_memory(),
    }


def model_disk_free() -> int | None:
    """Check the inherited Ollama path or the default model location as an estimate."""
    configured = os.environ.get("OLLAMA_MODELS")
    path = Path(configured).expanduser() if configured else Path.home() / ".ollama" / "models"
    if not path.is_absolute():
        return None
    while not path.exists() and path.parent != path:
        path = path.parent
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def size_label(byte_count: int | None) -> str:
    if byte_count is None:
        return "Unavailable"
    if byte_count >= GIB:
        return f"{byte_count / GIB:.1f} GiB"
    return f"{byte_count / MIB:.0f} MiB"
