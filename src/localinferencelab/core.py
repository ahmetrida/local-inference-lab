"""Bounded local Ollama experiments and portable reports."""

from __future__ import annotations

import csv
import hashlib
import html
import json
import platform
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OLLAMA_URL = "http://127.0.0.1:11434"
MAX_RESPONSE_BYTES = 8 * 1024 * 1024


def request(path: str, payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as response:
            if response.headers.get("Content-Length") and int(response.headers["Content-Length"]) > MAX_RESPONSE_BYTES:
                raise ValueError("Ollama response exceeds size limit")
            body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("Ollama response exceeds size limit")
            return json.loads(body)
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Local Ollama request failed: {exc}") from exc


def models() -> list[str]:
    return [item["name"] for item in request("/api/tags").get("models", [])]


def load_prompts(path: Path) -> tuple[list[str], str]:
    raw = path.read_bytes()
    if len(raw) > 1024 * 1024:
        raise ValueError("Prompt file exceeds 1 MiB")
    items = json.loads(raw)
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError("Prompt file must contain 1 to 100 strings")
    if any(not isinstance(item, str) or not item.strip() or len(item) > 16000 for item in items):
        raise ValueError("Each prompt must be a nonempty string of at most 16000 characters")
    return items, hashlib.sha256(raw).hexdigest()


def run(model: str, prompts: list[str], prompt_hash: str, repeats: int, output_tokens: int) -> dict:
    if model not in models():
        raise ValueError("Model is not installed in local Ollama")
    if not 1 <= repeats <= 20 or not 1 <= output_tokens <= 2048:
        raise ValueError("Repeats or output token limit is out of range")
    results = []
    for prompt_index, prompt in enumerate(prompts):
        for repeat in range(repeats + 1):
            payload = {"model": model, "prompt": prompt, "stream": False,
                       "options": {"temperature": 0, "seed": 0, "num_predict": output_tokens}}
            start = time.perf_counter_ns()
            response = request("/api/generate", payload)
            elapsed = time.perf_counter_ns() - start
            results.append({"prompt_index": prompt_index, "repeat": repeat,
                            "warmup": repeat == 0, "elapsed_ns": elapsed,
                            "prompt_tokens": response.get("prompt_eval_count"),
                            "output_tokens": response.get("eval_count"),
                            "load_ns": response.get("load_duration"),
                            "prompt_eval_ns": response.get("prompt_eval_duration"),
                            "generation_ns": response.get("eval_duration"),
                            "done_reason": response.get("done_reason"),
                            "response": response.get("response", "")})
    measured = [r["elapsed_ns"] / 1e9 for r in results if not r["warmup"]]
    return {"schema_version": 1, "created_at": datetime.now(timezone.utc).isoformat(),
            "engine": "ollama", "model": model, "platform": platform.platform(),
            "prompt_sha256": prompt_hash, "prompt_count": len(prompts),
            "repeats": repeats, "output_token_limit": output_tokens,
            "median_elapsed_seconds": statistics.median(measured), "samples": results,
            "limits": ["Warm-up runs are excluded from the median.",
                       "Elapsed time is client-observed. Token counts and phase durations come from Ollama.",
                       "First-token time, cold-start status, and hardware power are not measured."]}


def save_report(report: dict, path: Path, kind: str) -> None:
    if kind == "json":
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    elif kind == "csv":
        fields = ("prompt_index", "repeat", "warmup", "elapsed_ns", "prompt_tokens",
                  "output_tokens", "load_ns", "prompt_eval_ns", "generation_ns", "done_reason")
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(report["samples"])
    elif kind == "html":
        rows = "".join("<tr>" + "".join(f"<td>{html.escape(str(row.get(key, '')))}</td>" for key in
               ("prompt_index", "repeat", "warmup", "elapsed_ns", "prompt_tokens", "output_tokens")) + "</tr>"
               for row in report["samples"])
        title = html.escape(report["model"])
        notes = "".join(f"<li>{html.escape(note)}</li>" for note in report["limits"])
        page = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>LocalInferenceLab Report</title><style>body{{font:16px system-ui;max-width:1000px;margin:3rem auto;padding:0 1rem;color:#172033;background:#f7f9fc}}main{{background:white;padding:2rem;border-radius:14px;box-shadow:0 2px 18px #dce2ec}}table{{border-collapse:collapse;width:100%;overflow:auto}}td,th{{padding:.7rem;border-bottom:1px solid #ddd;text-align:left}}th{{background:#edf3fb}}.scroll{{overflow:auto}}</style><main><h1>LocalInferenceLab Report</h1><p>Model: {title}</p><p>Median Elapsed Time: {report['median_elapsed_seconds']:.3f} s</p><h2>Measurement Limits</h2><ul>{notes}</ul><h2>Samples</h2><div class="scroll"><table><thead><tr><th>Prompt</th><th>Repeat</th><th>Warm-Up</th><th>Elapsed (ns)</th><th>Input Tokens</th><th>Output Tokens</th></tr></thead><tbody>{rows}</tbody></table></div></main></html>'''
        path.write_text(page, encoding="utf-8")
    else:
        raise ValueError("Unsupported report format")
