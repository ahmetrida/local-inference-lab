"""Bounded requests to the local Ollama service."""

import http.client
import json
import socket
import threading
import time

OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434
DEFAULT_REQUEST_TIMEOUT = 300
MAX_METADATA_BYTES = 8 * 1024 * 1024
MAX_GENERATION_BYTES = 256 * 1024
ROUTES = {"/api/tags": "GET", "/api/version": "GET", "/api/generate": "POST"}


def request(path: str, payload: dict | None = None, *, timeout: float = DEFAULT_REQUEST_TIMEOUT) -> dict:
    method = ROUTES.get(path)
    if method is None or (payload is None) != (method == "GET"):
        raise ValueError("Unsupported Ollama operation")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {} if body is None else {"Content-Type": "application/json"}
    limit = MAX_GENERATION_BYTES if method == "POST" else MAX_METADATA_BYTES
    deadline = time.monotonic() + timeout
    connection = http.client.HTTPConnection(OLLAMA_HOST, OLLAMA_PORT, timeout=timeout)
    timer = None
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

        # Bound the entire exchange, including peers that send data slowly.
        timer = threading.Timer(remaining, stop_request)
        timer.daemon = True
        timer.start()
        connection.request(method, path, body=body, headers=headers)
        with connection.getresponse() as response:
            if not 200 <= response.status < 300:
                raise RuntimeError(f"Local Ollama returned HTTP {response.status}")
            if response.length is not None and response.length > limit:
                raise RuntimeError("Ollama response exceeds size limit")
            raw = response.read(limit + 1)
            if time.monotonic() >= deadline:
                raise TimeoutError
            if len(raw) > limit:
                raise RuntimeError("Ollama response exceeds size limit")
            if response.length not in (None, 0):
                raise RuntimeError("Local Ollama returned an incomplete response")
    except (OSError, http.client.HTTPException) as exc:
        if isinstance(exc, TimeoutError) or time.monotonic() >= deadline:
            raise RuntimeError("Local Ollama request timed out") from exc
        raise RuntimeError("Local Ollama request failed. Check that Ollama is running.") from exc
    finally:
        if timer is not None:
            timer.cancel()
        connection.close()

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
