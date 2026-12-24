"""Persistent download status for one browser-managed Ollama pull."""

from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
from threading import Event, Lock, Thread
import time
from uuid import uuid4

from ..catalogue import Model, verify_manifest
from ..hardware import MIB, model_disk_free
from ..ollama import RunCancelled, installed_models, pull_model, request

STALE_SECONDS = 45


class Downloads:
    def __init__(self, database: Path):
        self.path = database.with_name(database.name + ".downloads.sqlite3")
        self._lock = Lock()
        self._active: tuple[str, Event] | None = None
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS downloads (
                id TEXT PRIMARY KEY, model TEXT NOT NULL, state TEXT NOT NULL, stage TEXT NOT NULL,
                completed INTEGER NOT NULL, total INTEGER NOT NULL, heartbeat REAL NOT NULL,
                cancel_requested INTEGER NOT NULL DEFAULT 0, error TEXT
            )""")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS active_download ON downloads(state) WHERE state = 'running'")

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.row_factory = sqlite3.Row
            yield db

    @staticmethod
    def _recover(db):
        db.execute(
            """UPDATE downloads SET state = 'interrupted', stage = 'Status Unavailable', error = ?
               WHERE state = 'running' AND heartbeat < ?""",
            ("The workspace stopped tracking this download. Ollama may retain downloaded layers. Recheck installed models before retrying.",
             time.time() - STALE_SECONDS),
        )

    def current(self) -> str | None:
        with self._db() as db:
            self._recover(db)
            row = db.execute("SELECT id FROM downloads WHERE state = 'running'").fetchone()
        return row["id"] if row else None

    def recent(self) -> dict | None:
        with self._db() as db:
            self._recover(db)
            row = db.execute("SELECT * FROM downloads ORDER BY rowid DESC LIMIT 1").fetchone()
        return dict(row) if row else None

    def state(self, key: str) -> dict | None:
        with self._db() as db:
            self._recover(db)
            row = db.execute("SELECT * FROM downloads WHERE id = ?", (key,)).fetchone()
        return dict(row) if row else None

    def start(self, model: Model) -> str:
        available = model_disk_free()
        if available is not None and available < model.download_bytes + 256 * MIB:
            raise ValueError("The estimated model drive lacks space for this download and its working files.")
        with self._lock:
            if self._active:
                raise ValueError("A download is already active.")
            key = uuid4().hex
            with self._db() as db:
                self._recover(db)
                if db.execute("SELECT 1 FROM downloads WHERE state = 'running'").fetchone():
                    raise ValueError("A download is already active.")
                db.execute(
                    """INSERT INTO downloads(id,model,state,stage,completed,total,heartbeat)
                       VALUES (?,?,'running','Checking Registry',0,?,?)""",
                    (key, model.tag, model.download_bytes, time.time()),
                )
            cancel = Event()
            self._active = key, cancel
            thread = Thread(target=self._run, args=(key, model, cancel), daemon=True)
            try:
                thread.start()
            except RuntimeError:
                self._active = None
                self._finish(key, "failed", "The workspace could not start a download. Retry.")
            return key

    def cancel(self, key: str) -> None:
        with self._db() as db:
            changed = db.execute("UPDATE downloads SET cancel_requested=1 WHERE id=? AND state='running'", (key,))
            if changed.rowcount != 1:
                raise ValueError("There is no active download with that ID.")
        with self._lock:
            if self._active and self._active[0] == key:
                self._active[1].set()

    def _finish(self, key: str, state: str, error: str | None) -> None:
        stages = {"complete": "Installed", "stopped": "Stopped Waiting", "failed": "Download Failed"}
        with self._db() as db:
            db.execute(
                "UPDATE downloads SET state=?,stage=?,error=? WHERE id=? AND state='running'",
                (state, stages[state], error, key),
            )

    def _run(self, key: str, model: Model, cancel: Event) -> None:
        done = Event()

        def lease() -> None:
            while not done.wait(4):
                try:
                    with self._db() as db:
                        updated = db.execute(
                            "UPDATE downloads SET heartbeat=? WHERE id=? AND state='running'", (time.time(), key),
                        )
                        row = db.execute("SELECT cancel_requested FROM downloads WHERE id=?", (key,)).fetchone()
                    if not row or not updated.rowcount or row["cancel_requested"]:
                        cancel.set()
                except sqlite3.Error:
                    cancel.set()
                    return

        last = 0.0

        def progress(stage: str, completed: int):
            nonlocal last
            now = time.monotonic()
            if now - last < .2:
                return
            last = now
            with self._db() as db:
                db.execute(
                    "UPDATE downloads SET stage=?,completed=? WHERE id=? AND state='running'",
                    (stage, completed, key),
                )

        heartbeat = Thread(target=lease, daemon=True)
        heartbeat.start()
        state, error = "failed", "Download failed. Check Ollama and try again."
        try:
            verify_manifest(model)
            pull_model(model.tag, cancel=cancel, progress=progress, maximum_bytes=model.download_bytes)
            installed = installed_models(request("/api/tags", timeout=5)).get(model.tag, {})
            digest = installed.get("digest", "")
            if not isinstance(digest, str) or digest.removeprefix("sha256:") != model.manifest:
                raise RuntimeError("Ollama did not confirm the reviewed model digest. Refresh Finder and verify the installed variant.")
            state, error = "complete", None
        except RunCancelled:
            state, error = "stopped", "The workspace closed its download connection. Ollama may continue briefly or retain downloaded layers."
        except (ValueError, RuntimeError) as exc:
            error = str(exc)
        finally:
            done.set()
            heartbeat.join()
            try:
                self._finish(key, state, error)
            finally:
                with self._lock:
                    self._active = None
