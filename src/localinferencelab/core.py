"""Single-model experiment orchestration and measured results."""

from __future__ import annotations

import hashlib
import math
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from .ollama import DEFAULT_REQUEST_TIMEOUT, generation_sample, installed_models, request
from .preflight import MAX_RESPONSE_TEXT_BYTES, MIN_AVAILABLE_RAM_BYTES, available_ram_bytes, read_prompt_file, validate_prompts

DEFAULT_RUN_TIMEOUT = 1800
MAX_ELAPSED_TIMEOUT = 7200


def validate_timeout(seconds: float, maximum: int = MAX_ELAPSED_TIMEOUT) -> None:
    if not math.isfinite(seconds) or not 1 <= seconds <= maximum:
        raise ValueError(f"Timeout must be between 1 and {maximum} seconds")


def models() -> list[str]:
    return list(installed_models(request("/api/tags")))


def load_prompts(path: Path) -> tuple[list[str], str]:
    items, content = read_prompt_file(path)
    return items, hashlib.sha256(content).hexdigest()


def run(
    model: str,
    prompts: list[str],
    prompt_hash: str,
    repeats: int,
    output_tokens: int,
    *,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    run_timeout: float = DEFAULT_RUN_TIMEOUT,
    include_output: bool = False,
) -> dict:
    validate_prompts(prompts)
    validate_timeout(request_timeout, 600)
    validate_timeout(run_timeout)
    if type(repeats) is not int or not 1 <= repeats <= 20:
        raise ValueError("Repeats must be between 1 and 20")
    if type(output_tokens) is not int or not 1 <= output_tokens <= 2048:
        raise ValueError("Output token limit must be between 1 and 2048")
    memory = available_ram_bytes()
    if memory is not None and memory < MIN_AVAILABLE_RAM_BYTES:
        raise ValueError("Available system RAM is below 256 MiB. Close other applications and retry.")

    created_at = datetime.now(timezone.utc).isoformat()
    deadline = time.monotonic() + run_timeout

    def request_budget() -> float:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError("Experiment reached its time limit")
        return min(request_timeout, remaining)

    model_metadata = installed_models(request("/api/tags", timeout=request_budget())).get(model)
    if model_metadata is None:
        raise ValueError("Model is not installed locally or is marked as remote")

    version = request("/api/version", timeout=request_budget()).get("version")
    if not isinstance(version, str) or not version or len(version) > 128 or not version.isprintable():
        raise RuntimeError("Local Ollama returned an invalid version")

    digest = model_metadata.get("digest")
    details = model_metadata.get("details")
    quantization = details.get("quantization_level") if isinstance(details, dict) else None
    options = {"temperature": 0, "seed": 0, "num_predict": output_tokens}
    results = []
    retained_bytes = 0
    for prompt_index, prompt in enumerate(prompts):
        for repeat in range(repeats + 1):
            payload = {"model": model, "prompt": prompt, "stream": False, "options": options}
            timeout = request_budget()
            start = time.perf_counter_ns()
            response = request("/api/generate", payload, timeout=timeout)
            elapsed = time.perf_counter_ns() - start
            sample = generation_sample(response, include_output=include_output)
            if include_output:
                retained_bytes += len(sample["response"].encode("utf-8"))
                if retained_bytes > MAX_RESPONSE_TEXT_BYTES:
                    raise RuntimeError("Retained output exceeds 8 MiB. Reduce the workload or omit --include-output.")
            sample.update(prompt_index=prompt_index, repeat=repeat, warmup=repeat == 0, elapsed_ns=elapsed)
            results.append(sample)
    request_budget()
    measured = [sample["elapsed_ns"] / 1e9 for sample in results if not sample["warmup"]]
    return {
        "schema_version": 1,
        "created_at": created_at,
        "engine": "ollama",
        "engine_version": version,
        "model": model,
        "model_digest": digest if isinstance(digest, str) and len(digest) <= 128 else None,
        "quantization": quantization if isinstance(quantization, str) and len(quantization) <= 64 else None,
        "platform": platform.platform(),
        "prompt_sha256": prompt_hash,
        "prompt_count": len(prompts),
        "repeats": repeats,
        "output_token_limit": output_tokens,
        "generation_options": options,
        "preflight_available_ram_bytes": memory,
        "request_timeout_seconds": request_timeout,
        "run_timeout_seconds": run_timeout,
        "includes_output_text": include_output,
        "median_elapsed_seconds": statistics.median(measured),
        "samples": results,
        "limits": [
            "Warm-up runs are excluded from the median.",
            "Elapsed time is client-observed. Token counts and phase durations come from Ollama.",
            "First-token time, cold-start status, and hardware power are not measured.",
            "Available RAM is a host snapshot. It does not establish model fit.",
        ],
    }
