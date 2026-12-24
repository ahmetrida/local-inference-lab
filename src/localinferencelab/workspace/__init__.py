"""Loopback browser workspace built on the shared benchmark and history services."""

from collections import defaultdict
from datetime import date
from hashlib import sha256
from io import StringIO
from pathlib import Path
import re
from secrets import compare_digest, token_urlsafe
import sqlite3
from statistics import median
from threading import Lock

from flask import Flask, Response, abort, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import SecurityError

from ..catalogue import MODELS, PURPOSES, REVIEWED, recommendations
from ..comparison import compare_runs
from ..core import models
from ..hardware import machine_snapshot, size_label
from ..history import History
from ..metrics import summarize
from ..preflight import MAX_PROMPT_FILE_BYTES, check_export_space, parse_prompt_input
from ..presets import PRESETS
from ..reports import FORMATS, shareable_report, write_report
from .downloads import Downloads
from .jobs import Jobs

LOOPBACK = "127.0.0.1"
UPLOAD_LIMIT = MAX_PROMPT_FILE_BYTES + 65536
RUN_ID = re.compile(r"[0-9a-f]{32}")


def _prompt_metrics(samples: list[dict]) -> list[dict]:
    values = defaultdict(list)
    for sample in samples:
        if not sample["warmup"] and sample.get("status", "complete") == "complete" and not sample.get("cold_start") and sample.get("elapsed_ns") is not None:
            values[sample["prompt_index"]].append(sample["elapsed_ns"] / 1e9)
    return [
        {"label": f"Prompt {index + 1}", "min": min(times), "max": max(times), "median": median(times), "count": len(times)}
        for index, times in sorted(values.items())
    ]


def _settings() -> dict:
    form = request.form
    model = form.get("model", "")
    if not model or len(model) > 512 or not model.isprintable():
        raise ValueError("Choose an installed local Ollama model.")
    preset_id = form.get("preset", "")
    if preset_id == "custom":
        upload = request.files.get("prompts")
        if upload is None or not upload.filename:
            raise ValueError("Choose a JSON file containing the prompts.")
        content = upload.stream.read(MAX_PROMPT_FILE_BYTES + 1)
        prompts, digest = parse_prompt_input(content), sha256(content).hexdigest()
        preset_id = None
        default_repeats, default_tokens = 3, 128
    elif preset_id in PRESETS:
        preset = PRESETS[preset_id]
        prompts, digest = preset.workload()
        default_repeats, default_tokens = preset.repeats, preset.output_tokens
    else:
        raise ValueError("Choose a benchmark workload.")
    try:
        repeats = int(form.get("repeats") or default_repeats)
        output_tokens = int(form.get("output_tokens") or default_tokens)
        temperature = float(form.get("temperature") or 0)
        seed = int(form.get("seed") or 0)
        context = form.get("context_length")
        context_length = int(context) if context else None
    except ValueError as exc:
        raise ValueError("Enter valid numbers for the advanced settings.") from exc
    if not 1 <= repeats <= 20:
        raise ValueError("Measured repeats must be between 1 and 20.")
    return {
        "model": model, "prompts": prompts, "prompt_hash": digest, "repeats": repeats,
        "output_tokens": output_tokens, "temperature": temperature, "seed": seed,
        "context_length": context_length, "preset": preset_id, "observe_runtime": form.get("observe_runtime") == "yes",
        "cold_start": form.get("cold_start") == "yes",
    }


def create_app(database: Path, port: int = 8765) -> Flask:
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    host = LOOPBACK if port == 80 else f"{LOOPBACK}:{port}"
    origin = f"http://{host}"
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=token_urlsafe(32), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
        MAX_CONTENT_LENGTH=UPLOAD_LIMIT, MAX_FORM_PARTS=24, TRUSTED_HOSTS=[LOOPBACK],
    )
    history = History(database)
    jobs = Jobs(history)
    downloads = Downloads(database)
    task_lock = Lock()
    app.jinja_env.filters["storage_size"] = size_label

    def saved_run(run_id: str) -> dict:
        if not RUN_ID.fullmatch(run_id):
            abort(404)
        try:
            return history.get(run_id)
        except ValueError:
            abort(404)

    def availability() -> tuple[list[str], str | None]:
        try:
            return models(timeout=3), None
        except RuntimeError:
            return [], "Ollama is unavailable. Start the local Ollama app and refresh."

    def page(screen: str, **data):
        return render_template(screen + ".html", screen=screen, active_job=jobs.current(),
                               active_download=downloads.current(), **data)

    @app.before_request
    def verify_browser():
        if request.host != host:
            abort(400)
        if request.method == "POST":
            token = session.get("csrf", "")
            submitted = request.form.get("csrf", "") if request.headers.get("Origin") == origin else ""
            if not token or not submitted.isascii() or not compare_digest(token, submitted):
                abort(403)

    @app.after_request
    def local_response(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; "
            "connect-src 'self'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.context_processor
    def browser_token():
        def csrf():
            if "csrf" not in session:
                session["csrf"] = token_urlsafe(32)
            return session["csrf"]
        return {"csrf": csrf}

    @app.get("/launch-health")
    def launch_health():
        return jsonify(app="LocalInferenceLab", busy=bool(jobs.current() or downloads.current()))

    @app.get("/setup")
    def setup():
        installed, unavailable = availability()
        return page("setup", installed=installed, unavailable=unavailable, machine=machine_snapshot())

    @app.get("/")
    def overview():
        installed, unavailable = availability()
        return page("overview", installed=installed, unavailable=unavailable, runs=history.list(3))

    @app.get("/finder")
    def finder():
        installed, unavailable = availability()
        purpose = request.args.get("purpose", "everyday")
        if purpose not in PURPOSES:
            purpose = "everyday"
        return page(
            "finder", installed=installed, unavailable=unavailable, purpose=purpose, purposes=PURPOSES,
            recommendations=recommendations(purpose, machine_snapshot()), reviewed=REVIEWED,
            stale=(date.today() - REVIEWED).days >= 30, last_download=downloads.recent(),
        )

    @app.post("/downloads")
    def start_download():
        model = MODELS.get(request.form.get("model", ""))
        if model is None or request.form.get("confirm") != "yes":
            abort(400)
        installed, unavailable = availability()
        if unavailable:
            return page("error", title="Ollama Unavailable", message=unavailable), 503
        if model.tag in installed:
            return redirect(url_for("lab", model=model.tag), code=303)
        try:
            with task_lock:
                if jobs.current():
                    raise ValueError("Wait for the benchmark to finish before downloading.")
                key = downloads.start(model)
        except (ValueError, RuntimeError) as exc:
            return page("error", title="Download Unavailable", message=str(exc)), 409
        return redirect(url_for("download_page", key=key), code=303)

    @app.get("/downloads/<key>")
    def download_page(key):
        state = downloads.state(key)
        if state is None:
            abort(404)
        return page("download", download=state)

    @app.get("/downloads/<key>/status")
    def download_status(key):
        state = downloads.state(key)
        if state is None:
            abort(404)
        return jsonify(stage=state["stage"], state=state["state"], completed=state["completed"],
                       total=state["total"], cancel_requested=bool(state["cancel_requested"]))

    @app.post("/downloads/<key>/cancel")
    def cancel_download(key):
        try:
            downloads.cancel(key)
        except ValueError:
            pass
        return redirect(url_for("download_page", key=key), code=303)

    @app.get("/lab")
    def lab():
        installed, unavailable = availability()
        return page(
            "lab", installed=installed, unavailable=unavailable, presets=PRESETS,
            selected=request.args.get("model", ""), error=None,
        )

    @app.post("/lab")
    def start_run():
        try:
            if jobs.current():
                raise ValueError("A workspace run is already active.")
            settings = _settings()
            check_export_space(database, len(settings["prompts"]) * (settings["repeats"] + 1 + settings["cold_start"]), include_output=False)
            with task_lock:
                if downloads.current():
                    raise ValueError("Wait for the model download to finish before benchmarking.")
                key = jobs.start(**settings)
            return redirect(url_for("job", key=key), code=303)
        except (ValueError, RuntimeError) as exc:
            installed, unavailable = availability()
            return page("lab", installed=installed, unavailable=unavailable,
                        selected=request.form.get("model", ""), presets=PRESETS, error=str(exc)), 422
        except OSError:
            return page("error", title="Unable to Check Disk Space", message="Check the history destination."), 503

    @app.get("/jobs/<key>")
    def job(key):
        state = jobs.state(key)
        if state is None:
            return page("error", title="Run Unavailable", message="This run was deleted or never saved. Open History to find saved trials."), 404
        if state["finished"]:
            return redirect(url_for("run_detail", run_id=state["run_id"]), code=303)
        return page("job", state=state)

    @app.get("/jobs/<key>/status")
    def job_status(key):
        state = jobs.state(key)
        if state is None:
            abort(404)
        return jsonify(state)

    @app.post("/jobs/<key>/cancel")
    def cancel_job(key):
        try:
            jobs.cancel(key)
        except ValueError:
            return redirect(url_for("runs"), code=303)
        return redirect(url_for("job", key=key), code=303)

    @app.get("/history")
    def runs():
        status = request.args.get("status", "")
        entries = history.list(100)
        return page("history", runs=[run for run in entries if not status or run["status"] == status], status=status)

    @app.get("/history/<run_id>")
    def run_detail(run_id):
        report = summarize(saved_run(run_id))
        groups = _prompt_metrics(report["samples"])
        scale = max(1.0, max((group["max"] for group in groups), default=0))
        preset = PRESETS.get(report.get("preset"))
        return page("result", report=report, groups=groups, scale=scale,
                    workload=preset.label if preset else "Custom Workload")

    @app.get("/history/<run_id>/export/<kind>")
    def export(run_id, kind):
        if kind not in FORMATS:
            abort(404)
        report = summarize(saved_run(run_id))
        stream = StringIO(newline="")
        write_report(shareable_report(report), stream, kind)
        types = {"json": "application/json", "csv": "text/csv", "html": "text/html"}
        return Response(stream.getvalue(), mimetype=types[kind],
                        headers={"Content-Disposition": f'attachment; filename="lilab-{run_id}.{kind}"'})

    @app.post("/history/<run_id>/delete")
    def delete_run(run_id):
        saved_run(run_id)
        if request.form.get("confirm") != "yes":
            abort(400)
        try:
            history.delete(run_id)
        except ValueError as exc:
            return page("error", title="Unable to Delete Run", message=str(exc)), 409
        return redirect(url_for("runs"), code=303)

    @app.get("/compare")
    def compare_view():
        left, right = request.args.get("left", ""), request.args.get("right", "")
        comparison, error = None, None
        if left and right:
            try:
                comparison = compare_runs(saved_run(left), saved_run(right))
            except ValueError as exc:
                error = str(exc)
        return page("compare", runs=history.list(100), left=left, right=right,
                    comparison=comparison, error=error)

    @app.get("/settings")
    def settings():
        return page("settings")

    @app.errorhandler(SecurityError)
    def untrusted_host(_error):
        return Response("The local request was invalid.", status=400, mimetype="text/plain")

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(sqlite3.Error)
    def request_error(exc):
        code = getattr(exc, "code", 503)
        messages = {
            400: "The local request was invalid.", 403: "Reload the local page before trying again.",
            404: "This page or saved run is unavailable.", 413: "The request exceeds the prompt upload limit.",
            503: "The history database is temporarily unavailable.",
        }
        return render_template("error.html", screen="error", active_job=None, active_download=None, title="Request Unavailable",
                               message=messages[code]), code

    return app


def serve_local(database: Path, port: int) -> None:
    from waitress import serve

    app = create_app(database, port)
    print(f"LocalInferenceLab: http://{LOOPBACK}:{port}/", flush=True)
    serve(app, host=LOOPBACK, port=port, threads=4, max_request_body_size=UPLOAD_LIMIT)
