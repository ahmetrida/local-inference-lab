"""Bounded requests to the local Ollama service."""

import http.client
import json
import socket
import threading
import time
from contextlib import contextmanager

OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434
DEFAULT_REQUEST_TIMEOUT = 300
MAX_METADATA_BYTES = 8 * 1024 * 1024
MAX_GENERATION_BYTES = 8 * 1024 * 1024
MAX_FRAME_BYTES = 256 * 1024
ROUTES = {"/api/tags": "GET", "/api/version": "GET", "/api/ps": "GET", "/api/generate": "POST", "/api/pull": "POST"}


class RunCancelled(RuntimeError):
    """The experiment requested cancellation."""


@contextmanager
def _response(path, payload, timeout, cancel=None):
    if cancel is not None and cancel.is_set():
        raise RunCancelled("Experiment cancelled")
    method = ROUTES.get(path)
    if method is None or (payload is None) != (method == "GET"):
        raise ValueError("Unsupported Ollama operation")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {} if body is None else {"Content-Type": "application/json"}
    deadline = time.monotonic() + timeout
    connection = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=timeout)
    watcher = None
    finished = threading.Event()
    try:
        connection.connect()
        transport = connection.sock
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError

        def stop_request() -> None:
            try:
                transport.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        def watch_request() -> None:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or (cancel is not None and cancel.is_set()):
                    stop_request()
                    return
                if finished.wait(min(remaining, 0.1) if cancel is not None else remaining):
                    return

        watcher = threading.Thread(target=watch_request, daemon=True)
        watcher.start()
        connection.request(method, path, body=body, headers=headers)
        with connection.getresponse() as response:
            if not 200 <= response.status < 300:
                raise RuntimeError(f"Local Ollama returned HTTP {response.status}")
            yield response
    except (OSError, http.client.HTTPException) as exc:
        if cancel is not None and cancel.is_set():
            raise RunCancelled("Experiment cancelled") from exc
        if isinstance(exc, TimeoutError) or time.monotonic() >= deadline:
            raise RuntimeError("Local Ollama request timed out") from exc
        raise RuntimeError("Connection to local Ollama was lost. Start or restart Ollama, then run the benchmark again.") from exc
    except RuntimeError as exc:
        if cancel is not None and cancel.is_set():
            raise RunCancelled("Experiment cancelled") from exc
        if time.monotonic() >= deadline:
            raise RuntimeError("Local Ollama request timed out") from exc
        raise
    finally:
        finished.set()
        if watcher is not None:
            watcher.join()
        connection.close()
    if cancel is not None and cancel.is_set():
        raise RunCancelled("Experiment cancelled")
    if time.monotonic() >= deadline:
        raise RuntimeError("Local Ollama request timed out")


def request(path: str, payload: dict | None = None, *, timeout: float = DEFAULT_REQUEST_TIMEOUT, cancel=None) -> dict:
    with _response(path, payload, timeout, cancel) as response:
        if response.length is not None and response.length > MAX_METADATA_BYTES:
            raise RuntimeError("Ollama response exceeds size limit")
        raw = response.read(MAX_METADATA_BYTES + 1)
        if len(raw) > MAX_METADATA_BYTES:
            raise RuntimeError("Ollama response exceeds size limit")
        incomplete = response.length not in (None, 0)
    if incomplete:
        raise RuntimeError("Local Ollama returned an incomplete response")
    return _decode(raw)


def _decode(raw: bytes) -> dict:
    try:
        result = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise RuntimeError("Local Ollama returned invalid JSON") from exc
    if not isinstance(result, dict) or "error" in result:
        raise RuntimeError("Local Ollama returned an invalid response or reported an error")
    return result


def installed_models(result: dict) -> dict[str, dict]:
    entries = result.get("models")
    if not isinstance(entries, list):
        raise RuntimeError("Local Ollama returned an invalid model list")
    result_by_name = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            raise RuntimeError("Local Ollama returned invalid model metadata")
        name = entry["name"]
        if not name or len(name) > 512 or not name.isprintable():
            raise RuntimeError("Local Ollama returned an invalid model name")
        if entry.get("remote_host") or entry.get("remote_model") or name.casefold().endswith((":cloud", "-cloud")):
            continue
        result_by_name[name] = entry
    return result_by_name


def generation_sample(result: dict, *, include_output: bool) -> dict:
    response = result.get("response")
    if result.get("done") is not True or not isinstance(response, str):
        raise RuntimeError("Local Ollama returned an incomplete generation")
    try:
        response.encode("utf-8")
    except UnicodeError as exc:
        raise RuntimeError("Local Ollama returned invalid response text") from exc
    fields = {
        "prompt_tokens": "prompt_eval_count",
        "output_tokens": "eval_count",
        "load_ns": "load_duration",
        "prompt_eval_ns": "prompt_eval_duration",
        "generation_ns": "eval_duration",
    }
    sample = {}
    for field, source in fields.items():
        value = result.get(source)
        if value is not None and (type(value) is not int or not 0 <= value < 2**63):
            raise RuntimeError(f"Local Ollama returned an invalid {source}")
        sample[field] = value
    reason = result.get("done_reason")
    if reason is not None and (not isinstance(reason, str) or len(reason) > 64 or not reason.isprintable()):
        raise RuntimeError("Local Ollama returned an invalid stop reason")
    sample["done_reason"] = reason
    if include_output:
        sample["response"] = response
    return sample


def generate(payload: dict, *, timeout: float, cancel=None, include_output: bool = False) -> dict:
    """Measure client-observed NDJSON frames and backend counters independently."""
    started = time.perf_counter_ns()
    first_output = first_answer = first_output_kind = None
    chunks = []
    total = 0
    sample = None
    with _response("/api/generate", {**payload, "stream": True}, timeout, cancel) as response:
        while line := response.readline(MAX_FRAME_BYTES + 1):
            observed = time.perf_counter_ns() - started
            total += len(line)
            if len(line) > MAX_FRAME_BYTES or total > MAX_GENERATION_BYTES:
                raise RuntimeError("Ollama generation stream exceeds size limit")
            if not line.strip():
                continue
            frame = _decode(line)
            answer = frame.get("response", "")
            thinking = frame.get("thinking", "")
            done = frame.get("done")
            if not isinstance(answer, str) or not isinstance(thinking, str) or type(done) is not bool:
                raise RuntimeError("Local Ollama returned an invalid generation frame")
            if first_output is None and (answer or thinking):
                first_output = observed
                first_output_kind = "thinking_and_answer" if thinking and answer else "thinking" if thinking else "answer"
            if first_answer is None and answer:
                first_answer = observed
            if include_output and answer:
                chunks.append(answer)
            if done:
                sample = generation_sample(
                    {**frame, "response": "".join(chunks)}, include_output=include_output
                )
                sample.update(
                    elapsed_ns=observed,
                    first_output_ns=first_output,
                    first_output_kind=first_output_kind,
                    first_answer_ns=first_answer,
                )
                break
    if sample is None:
        raise RuntimeError("Local Ollama ended the generation stream before a final frame. Check that Ollama is running and retry.")
    return sample


def pull_model(tag: str, *, cancel, progress, maximum_bytes: int) -> None:
    """Consume bounded Ollama pull frames and aggregate observed layer progress."""
    layers: dict[str, tuple[int, int]] = {}
    received = 0
    succeeded = False
    with _response("/api/pull", {"model": tag, "stream": True}, 1800, cancel) as response:
        while line := response.readline(MAX_FRAME_BYTES + 1):
            received += len(line)
            if len(line) > MAX_FRAME_BYTES or received > MAX_METADATA_BYTES:
                raise RuntimeError("The download returned too many progress events.")
            if not line.strip():
                continue
            frame = _decode(line)
            status = frame.get("status")
            if not isinstance(status, str):
                raise RuntimeError("Ollama returned an invalid download status.")
            digest = frame.get("digest")
            total, completed = frame.get("total"), frame.get("completed")
            if (
                isinstance(digest, str) and len(digest) == 71 and digest.startswith("sha256:")
                and type(total) is int and 0 < total <= maximum_bytes
                and type(completed) is int and 0 <= completed <= total
            ):
                if digest not in layers and len(layers) >= 32:
                    raise RuntimeError("The download returned too many layer records.")
                layers[digest] = (completed, total)
            bytes_seen = sum(record[0] for record in layers.values())
            if bytes_seen > maximum_bytes:
                raise RuntimeError("Progress exceeded the reviewed download size.")
            if status == "success":
                succeeded = True
                break
            stage = {"pulling manifest": "Preparing Download", "verifying sha256 digest": "Verifying Layers",
                     "writing manifest": "Registering Local Model"}.get(status, "Downloading Layers")
            progress(stage, bytes_seen)
    if not succeeded:
        raise RuntimeError("Ollama ended the download before confirming success. Check the runtime and retry.")



def is_resident(result: dict, model: str, digest: str | None) -> bool:
    entries = result.get("models")
    if not isinstance(entries, list) or any(
        not isinstance(entry, dict) or not isinstance(entry.get("name", entry.get("model")), str)
        for entry in entries
    ):
        raise RuntimeError("Ollama did not provide a valid resident model list.")
    return any(entry.get("name", entry.get("model")) == model
               or (digest is not None and entry.get("digest") == digest) for entry in entries)


def runtime_observation(result: dict, model: str, digest: str | None) -> dict | None:
    """Parse Ollama's resident allocation snapshot without guessing actual placement."""
    entries = result.get("models")
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("name", entry.get("model")) != model:
            continue
        if digest is not None and entry.get("digest") != digest:
            return None

        def nonnegative(field: str) -> int | None:
            value = entry.get(field)
            return value if type(value) is int and 0 <= value < 2**63 else None

        allocation = nonnegative("size_vram")
        context = nonnegative("context_length") or None
        return {
            "source": "ollama_ps_after_trials", "context_length": context,
            "resident_bytes": nonnegative("size"), "vram_bytes": allocation,
            "vram_reported": allocation > 0 if allocation is not None else None,
        }
    return None
