"""Versioned local SQLite history and a shared lease for experiment jobs."""

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
from threading import Event, Thread
import time
from uuid import uuid4

SCHEMA_VERSION = 1
HEARTBEAT_SECONDS = 2
STALE_SECONDS = 45


def default_history_path() -> Path:
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return base / "LocalInferenceLab" / "history.sqlite3"


class History:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Create a new database with owner-only permissions where the OS supports them.
        try:
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError("History database must be a regular file")
        else:
            os.close(descriptor)
        with self._connect(write=True) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                db.execute("""
                    CREATE TABLE runs (
                        id TEXT PRIMARY KEY, created_at TEXT NOT NULL, status TEXT NOT NULL,
                        heartbeat REAL NOT NULL, cancel_requested INTEGER NOT NULL DEFAULT 0,
                        report TEXT NOT NULL, error TEXT
                    )
                """)
                db.execute("CREATE UNIQUE INDEX one_active_run ON runs(status) WHERE status = 'running'")
                db.execute("""
                    CREATE TABLE trials (
                        run_id TEXT REFERENCES runs(id) ON DELETE CASCADE, sequence INTEGER NOT NULL,
                        sample TEXT NOT NULL, PRIMARY KEY (run_id, sequence)
                    )
                """)
                db.execute("PRAGMA user_version = 1")
            elif version != SCHEMA_VERSION:
                raise RuntimeError(f"Unsupported history schema version {version}")

    @contextmanager
    def _connect(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db

    @staticmethod
    def _recover(db) -> None:
        db.execute(
            "UPDATE runs SET status = 'interrupted', error = ? WHERE status = 'running' AND heartbeat < ?",
            ("The workspace or runner stopped reporting progress. Saved trials remain available.", time.time() - STALE_SECONDS),
        )

    def start(self, report: dict) -> str:
        run_id = uuid4().hex
        with self._connect(write=True) as db:
            self._recover(db)
            if db.execute("SELECT 1 FROM runs WHERE status = 'running'").fetchone():
                raise RuntimeError("Another experiment is active in this history database")
            db.execute(
                "INSERT INTO runs(id, created_at, status, heartbeat, report) VALUES (?, ?, 'running', ?, ?)",
                (run_id, report["created_at"], time.time(), json.dumps(report, allow_nan=False)),
            )
        return run_id

    def update(self, run_id: str, report: dict) -> None:
        with self._connect(write=True) as db:
            updated = db.execute(
                "UPDATE runs SET report = ? WHERE id = ? AND status = 'running'",
                (json.dumps(report, allow_nan=False), run_id),
            )
            if updated.rowcount != 1:
                raise RuntimeError("Experiment no longer owns its history lease")

    def add_trial(self, run_id: str, sequence: int, sample: dict) -> None:
        # Explicit export permission never grants history retention.
        public = {field: value for field, value in sample.items() if field != "response"}
        with self._connect(write=True) as db:
            result = db.execute(
                """INSERT INTO trials(run_id, sequence, sample)
                   SELECT id, ?, ? FROM runs WHERE id = ? AND status = 'running'""",
                (sequence, json.dumps(public, allow_nan=False), run_id),
            )
            if result.rowcount != 1:
                raise RuntimeError("Experiment no longer owns its history lease")

    def finish(self, run_id: str, status: str, error: str | None) -> tuple[str, str | None]:
        with self._connect(write=True) as db:
            row = db.execute("SELECT status, cancel_requested FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None or row[0] != "running":
                raise RuntimeError("Experiment no longer owns its history lease")
            if status == "complete" and row[1]:
                status, error = "cancelled", "Experiment cancelled."
            db.execute(
                "UPDATE runs SET status = ?, error = ?, heartbeat = ? WHERE id = ?",
                (status, error, time.time(), run_id),
            )
        return status, error

    @contextmanager
    def monitor(self, run_id: str, cancel: Event):
        stopped = Event()
        failures = []

        def renew() -> None:
            while not stopped.wait(HEARTBEAT_SECONDS):
                try:
                    with self._connect(write=True) as db:
                        changed = db.execute(
                            "UPDATE runs SET heartbeat = ? WHERE id = ? AND status = 'running'",
                            (time.time(), run_id),
                        )
                        if changed.rowcount != 1:
                            raise RuntimeError("Experiment no longer owns its history lease")
                        requested = db.execute("SELECT cancel_requested FROM runs WHERE id = ?", (run_id,)).fetchone()
                    if requested[0]:
                        cancel.set()
                except (sqlite3.Error, RuntimeError) as exc:
                    failures.append(exc)
                    cancel.set()
                    return

        worker = Thread(target=renew, daemon=True)
        worker.start()
        try:
            yield
        finally:
            stopped.set()
            worker.join()
            if failures:
                raise RuntimeError("Unable to maintain experiment history") from failures[0]

    def cancel(self, run_id: str) -> None:
        with self._connect(write=True) as db:
            self._recover(db)
            changed = db.execute(
                "UPDATE runs SET cancel_requested = 1 WHERE id = ? AND status = 'running'", (run_id,)
            )
            if changed.rowcount != 1:
                raise ValueError("No active experiment with that ID")

    def active_run_id(self) -> str | None:
        with self._connect(write=True) as db:
            self._recover(db)
            row = db.execute("SELECT id FROM runs WHERE status = 'running'").fetchone()
        return row[0] if row else None

    def job_state(self, run_id: str) -> dict | None:
        with self._connect(write=True) as db:
            self._recover(db)
            row = db.execute(
                """SELECT status, error, cancel_requested, report,
                          (SELECT COUNT(*) FROM trials WHERE run_id = runs.id)
                   FROM runs WHERE id = ?""", (run_id,),
            ).fetchone()
        if row is None:
            return None
        status, error, cancel_requested, data, count = row
        report = json.loads(data)
        return {
            "id": run_id, "run_id": run_id, "status": status, "finished": status != "running",
            "error": error, "cancel_requested": bool(cancel_requested),
            "total": report["prompt_count"] * (report["repeats"] + 1 + (report.get("load_policy") == "unloaded_then_warmup")), "saved": count,
        }

    def list(self, limit: int = 50) -> list[dict]:
        if not 1 <= limit <= 1000:
            raise ValueError("History limit must be between 1 and 1000")
        with self._connect(write=True) as db:
            self._recover(db)
            rows = db.execute(
                "SELECT id, created_at, status, report FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            {"run_id": run_id, "created_at": created_at, "status": status, "model": json.loads(report)["model"]}
            for run_id, created_at, status, report in rows
        ]

    def get(self, run_id: str) -> dict:
        with self._connect(write=True) as db:
            self._recover(db)
            row = db.execute("SELECT status, report, error FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                raise ValueError("No experiment with that ID")
            trials = db.execute("SELECT sample FROM trials WHERE run_id = ? ORDER BY sequence", (run_id,)).fetchall()
        status, data, error = row
        return {
            **json.loads(data), "run_id": run_id, "status": status, "error": error,
            "includes_output_text": False, "samples": [json.loads(trial[0]) for trial in trials],
        }

    def delete(self, run_id: str) -> None:
        with self._connect(write=True) as db:
            self._recover(db)
            deleted = db.execute("DELETE FROM runs WHERE id = ? AND status != 'running'", (run_id,))
            if deleted.rowcount != 1:
                raise ValueError("Run does not exist or is still active")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
