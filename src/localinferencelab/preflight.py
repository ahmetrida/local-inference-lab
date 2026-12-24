"""Input and resource checks performed before an experiment."""

import ctypes
import json
import os
import platform
import shutil
import stat
import sys
from pathlib import Path

MAX_PROMPT_FILE_BYTES = 1024 * 1024
MAX_RESPONSE_TEXT_BYTES = 8 * 1024 * 1024
MIN_AVAILABLE_RAM_BYTES = 256 * 1024 * 1024


def validate_prompts(items: object) -> None:
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError("Prompt file must contain 1 to 100 strings")
    for item in items:
        if not isinstance(item, str) or not item.strip() or len(item) > 16000:
            raise ValueError("Each prompt must be a nonempty string of at most 16000 characters")
        try:
            item.encode("utf-8")
        except UnicodeError as exc:
            raise ValueError("Prompt contains invalid Unicode") from exc


def read_prompt_file(path: Path) -> tuple[list[str], bytes]:
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Prompt input must be a regular file")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(descriptor, "rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("Prompt input must be a regular file")
        raw = file.read(MAX_PROMPT_FILE_BYTES + 1)
    return parse_prompt_input(raw), raw


def parse_prompt_input(raw: bytes) -> list[str]:
    if len(raw) > MAX_PROMPT_FILE_BYTES:
        raise ValueError("Prompt file exceeds 1 MiB")
    try:
        items = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Prompt file must be valid JSON") from exc
    validate_prompts(items)
    return items


def check_output_path(path: Path, *, overwrite: bool, input_path: Path | None = None) -> None:
    if path.is_symlink():
        raise ValueError("Report destination must not be a symbolic link")
    if not path.parent.is_dir():
        raise ValueError("Report destination directory does not exist")
    if path.exists():
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("Report destination must be a regular file")
        if input_path is not None and path.samefile(input_path):
            raise ValueError("Report destination aliases the prompt file")
        if not overwrite:
            raise ValueError("Report already exists. Choose another path or pass --overwrite.")


def check_export_space(path: Path, trial_count: int, *, include_output: bool) -> None:
    # Reserve room for metadata, trial rows, and worst-case JSON escaping.
    required = 1024 * 1024 + 2048 * trial_count
    if include_output:
        required += 6 * MAX_RESPONSE_TEXT_BYTES
    if shutil.disk_usage(path.parent).free < required:
        raise ValueError("Report destination has insufficient free disk space")


def available_ram_bytes() -> int | None:
    return host_memory()[1]


def host_memory() -> tuple[int | None, int | None]:
    """Return total and currently available physical bytes when the platform exposes them."""
    try:
        if sys.platform == "win32":
            class MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("length", ctypes.c_ulong),
                    ("load", ctypes.c_ulong),
                    ("total_physical", ctypes.c_ulonglong),
                    ("available_physical", ctypes.c_ulonglong),
                    ("total_page", ctypes.c_ulonglong),
                    ("available_page", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong),
                    ("available_virtual", ctypes.c_ulonglong),
                    ("available_extended_virtual", ctypes.c_ulonglong),
                ]

            status = MemoryStatus()
            status.length = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.total_physical, status.available_physical
        elif sys.platform.startswith("linux"):
            with Path("/proc/meminfo").open(encoding="ascii") as file:
                stats = {}
                for line in file:
                    field, _, value = line.partition(":")
                    if field in {"MemTotal", "MemAvailable"}:
                        stats[field] = int(value.split()[0]) * 1024
                return stats.get("MemTotal"), stats.get("MemAvailable")
        elif sys.platform == "darwin":
            from subprocess import SubprocessError, check_output

            try:
                total = int(check_output(("/usr/sbin/sysctl", "-n", "hw.memsize"), timeout=2))
            except SubprocessError:
                return None, None
            return total, None
    except (OSError, ValueError):
        pass
    return None, None


def processor_name() -> str | None:
    try:
        if sys.platform == "win32":
            import winreg

            key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as cpu:
                name, _kind = winreg.QueryValueEx(cpu, "ProcessorNameString")
                if isinstance(name, str) and name.strip():
                    return name.strip()
        elif sys.platform.startswith("linux"):
            with Path("/proc/cpuinfo").open(encoding="utf-8", errors="replace") as file:
                for line in file:
                    key, _, value = line.partition(":")
                    if key.strip() == "model name" and value.strip():
                        return value.strip()
    except OSError:
        pass
    return platform.processor() or None
