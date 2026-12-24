"""A browser worker with a persistent SQLite identity and run lease."""

from threading import Event, Lock, Thread

from ..core import run
from ..history import History, utc_now


class Jobs:
    def __init__(self, history: History):
        self.history = history
        self._lock = Lock()
        self._active: tuple[str, Event] | None = None

    def start(self, *, prompts: list[str], repeats: int, **settings) -> str:
        with self._lock:
            if self._active is not None:
                raise ValueError("Another workspace run is active.")
            key = self.history.start({
                "schema_version": 1, "created_at": utc_now(), "engine": "ollama",
                "model": settings["model"], "model_identity": "unavailable", "platform": "Unavailable",
                "prompt_sha256": settings["prompt_hash"], "preset": settings["preset"],
                "prompt_count": len(prompts), "repeats": repeats,
                "load_policy": "unloaded_then_warmup" if settings.get("cold_start") else "warmup_and_repeat",
                "limits": ["Preflight did not complete. No performance measurements are available."],
            })
            stop = Event()
            self._active = key, stop
            worker = Thread(
                target=self._execute, args=(key, stop, {"prompts": prompts, "repeats": repeats, **settings}),
                name="lilab-run", daemon=True,
            )
            try:
                worker.start()
            except RuntimeError:
                self._active = None
                self.history.finish(key, "failed", "The workspace could not start a worker. Retry the run.")
            return key

    def _execute(self, key: str, stop: Event, settings: dict) -> None:
        try:
            run(**settings, history=self.history, cancel=stop, reserved_run_id=key)
        except Exception as exc:
            # Core normally finalises the lease. This path handles preflight and storage errors.
            message = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else (
                "The run stopped unexpectedly. Check local history before retrying."
            )
            try:
                self.history.finish(key, "failed", message)
            except Exception:
                # If storage is unavailable, reopening history recovers an expired lease.
                pass
        finally:
            with self._lock:
                self._active = None

    def current(self) -> str | None:
        return self.history.active_run_id()

    def state(self, key: str) -> dict | None:
        return self.history.job_state(key)

    def cancel(self, key: str) -> None:
        self.history.cancel(key)
        with self._lock:
            if self._active is not None and self._active[0] == key:
                self._active[1].set()
