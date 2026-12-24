"""A bounded in-process worker backed by the shared persistent run lease."""

from dataclasses import dataclass, field
from threading import Event, Lock, Thread
from uuid import uuid4

from ..core import run
from ..history import History


@dataclass
class Job:
    key: str
    total: int
    stop: Event = field(default_factory=Event)
    run_id: str | None = None
    finished: bool = False
    error: str | None = None


class Jobs:
    def __init__(self, history: History):
        self.history = history
        self._lock = Lock()
        self._job: Job | None = None

    def start(self, *, prompts: list[str], repeats: int, **settings) -> str:
        with self._lock:
            if self._job is not None and not self._job.finished:
                raise ValueError("Another workspace run is active.")
            job = Job(uuid4().hex, len(prompts) * (repeats + 1))
            self._job = job
            Thread(
                target=self._execute, args=(job, {"prompts": prompts, "repeats": repeats, **settings}),
                name="lilab-run", daemon=True,
            ).start()
            return job.key

    def _execute(self, job: Job, settings: dict) -> None:
        def started(run_id: str) -> None:
            with self._lock:
                job.run_id = run_id

        error = None
        try:
            run(**settings, history=self.history, cancel=job.stop, on_started=started)
        except (ValueError, RuntimeError) as exc:
            error = str(exc)
        except Exception:
            error = "The run stopped unexpectedly. Check the runtime and history before retrying."
        finally:
            with self._lock:
                job.error = error
                job.finished = True

    def current(self) -> str | None:
        with self._lock:
            if self._job is not None and not self._job.finished:
                return self._job.key
        return None

    def state(self, key: str) -> dict | None:
        with self._lock:
            job = self._job
            if job is None or job.key != key:
                return None
            result = {
                "id": job.key, "run_id": job.run_id, "finished": job.finished,
                "error": job.error, "cancel_requested": job.stop.is_set(),
                "total": job.total, "saved": 0,
            }
        if result["run_id"]:
            try:
                result["saved"] = len(self.history.get(result["run_id"])["samples"])
            except ValueError:
                pass
        return result

    def cancel(self, key: str) -> None:
        with self._lock:
            if self._job is None or self._job.key != key or self._job.finished:
                raise ValueError("There is no active workspace run.")
            self._job.stop.set()
