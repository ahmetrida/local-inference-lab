"""Command line entry point."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .comparison import compare_runs
from .core import DEFAULT_REQUEST_TIMEOUT, DEFAULT_RUN_TIMEOUT, load_prompts, models, run
from .history import History, default_history_path
from .metrics import summarize
from .preflight import check_export_space, check_output_path
from .presets import PRESETS
from .reports import FORMATS, save_report, shareable_comparison, shareable_report


def _output_args(parser, *, required=False):
    parser.add_argument("--output", required=required, type=Path)
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing report")


def _check_destination(args, database: Path, input_path: Path | None = None) -> str:
    kind = args.output.suffix.lower().lstrip(".")
    if kind not in FORMATS:
        raise ValueError("Unsupported report format. Use .json, .csv, or .html.")
    resolved = database.resolve()
    reserved = {resolved, *(resolved.with_name(resolved.name + suffix) for suffix in ("-journal", "-wal", "-shm"))}
    if args.output.resolve() in reserved:
        raise ValueError("Report destination is reserved for experiment history")
    if database.exists():
        check_output_path(args.output, overwrite=args.overwrite, input_path=database)
    check_output_path(args.output, overwrite=args.overwrite, input_path=input_path)
    return kind


def _handle_history(args, path: Path) -> None:
    kind = _check_destination(args, path) if args.history_command == "export" else None
    store = History(path)
    if args.history_command == "list":
        print(json.dumps(store.list(args.limit), indent=2))
    elif args.history_command == "compare":
        print(json.dumps(shareable_comparison(compare_runs(store.get(args.left_id), store.get(args.right_id))), indent=2))
    elif args.history_command == "cancel":
        store.cancel(args.run_id)
        print("Cancellation requested.")
    elif args.history_command == "delete":
        if not args.yes:
            raise ValueError("Review the run, then pass --yes to confirm deletion.")
        store.delete(args.run_id)
    else:
        report = summarize(store.get(args.run_id))
        if kind is None:
            print(json.dumps(report, indent=2))
        else:
            check_export_space(args.output, len(report["samples"]), include_output=False)
            save_report(shareable_report(report), args.output, kind, overwrite=args.overwrite, input_path=path)


def _run_experiment(args, path: Path) -> int:
    kind = _check_destination(args, path, args.prompts) if args.output is not None else None
    if args.include_output and kind != "json":
        raise ValueError("--include-output requires a JSON report")
    if args.preset:
        preset = PRESETS[args.preset]
        prompts, digest = preset.workload()
        default_repeats, default_output_tokens = preset.repeats, preset.output_tokens
    else:
        prompts, digest = load_prompts(args.prompts)
        default_repeats, default_output_tokens = 3, 128
    repeats = args.repeats if args.repeats is not None else default_repeats
    output_tokens = args.output_tokens if args.output_tokens is not None else default_output_tokens
    if not 1 <= repeats <= 20:
        raise ValueError("Repeats must be between 1 and 20")
    trial_count = len(prompts) * (repeats + 1 + args.cold_start)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    check_export_space(path, trial_count, include_output=False)
    if kind is not None:
        check_export_space(args.output, trial_count, include_output=args.include_output)
    report = run(
        args.model, prompts, digest, repeats, output_tokens,
        request_timeout=args.request_timeout, run_timeout=args.run_timeout,
        include_output=args.include_output, temperature=args.temperature, seed=args.seed,
        context_length=args.context_length, preset=args.preset, history=History(path),
        observe_runtime=args.observe_runtime, cold_start=args.cold_start,
    )
    if kind is not None:
        _check_destination(args, path, args.prompts)
        save_report(shareable_report(report), args.output, kind, overwrite=args.overwrite, input_path=args.prompts)
    print(json.dumps({
        "output": str(args.output) if args.output is not None else None,
        "run_id": report["run_id"], "status": report["status"],
        "median_elapsed_seconds": report["median_elapsed_seconds"],
    }))
    if report["status"] != "complete":
        print(f"Error: {report['error']}", file=sys.stderr)
        return 130 if report["status"] == "cancelled" else 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="localinferencelab")
    parser.add_argument("--history-db", type=Path, help="Use a separate local SQLite history database")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("models", help="List installed local Ollama models")
    commands.add_parser("presets", help="List built-in benchmark presets")
    serve = commands.add_parser("serve", help="Start the loopback browser workspace")
    serve.add_argument("--port", type=int, default=8765)

    experiment = commands.add_parser("run", help="Run a controlled experiment")
    experiment.add_argument("--model", required=True)
    workload = experiment.add_mutually_exclusive_group(required=True)
    workload.add_argument("--prompts", type=Path)
    workload.add_argument("--preset", choices=PRESETS)
    experiment.add_argument("--repeats", type=int)
    experiment.add_argument("--output-tokens", type=int)
    experiment.add_argument("--temperature", type=float, default=0)
    experiment.add_argument("--seed", type=int, default=0)
    experiment.add_argument("--context-length", type=int)
    experiment.add_argument("--cold-start", action="store_true", help="Add one verified unloaded-model trial per prompt")
    experiment.add_argument("--observe-runtime", action="store_true", help="Record a local Ollama allocation snapshot after the trials")
    experiment.add_argument("--request-timeout", type=float, default=DEFAULT_REQUEST_TIMEOUT, metavar="SECONDS")
    experiment.add_argument("--run-timeout", type=float, default=DEFAULT_RUN_TIMEOUT, metavar="SECONDS")
    experiment.add_argument("--include-output", action="store_true", help="Include generated text in a JSON report")
    _output_args(experiment)

    history = commands.add_parser("history", help="Inspect, compare, export, cancel, or delete experiments")
    actions = history.add_subparsers(dest="history_command", required=True)
    actions.add_parser("list").add_argument("--limit", type=int, default=50)
    comparison = actions.add_parser("compare", help="Compare two saved runs by prompt")
    comparison.add_argument("left_id")
    comparison.add_argument("right_id")
    for operation in ("show", "export", "cancel", "delete"):
        action = actions.add_parser(operation)
        action.add_argument("run_id")
        if operation == "export":
            _output_args(action, required=True)
        elif operation == "delete":
            action.add_argument("--yes", action="store_true", help="Confirm deletion")

    args = parser.parse_args()
    try:
        if args.command == "models":
            print("\n".join(models()))
        elif args.command == "serve":
            try:
                from .workspace import serve_local
            except ModuleNotFoundError as exc:
                if exc.name not in ("flask", "waitress"):
                    raise
                raise RuntimeError("From the checkout, install the web extra with: python -m pip install '.[web]'") from exc
            serve_local(args.history_db or default_history_path(), args.port)
        elif args.command == "presets":
            for key, preset in PRESETS.items():
                print(f"{key}\t{preset.label}")
        elif args.command == "history":
            _handle_history(args, args.history_db or default_history_path())
        else:
            return _run_experiment(args, args.history_db or default_history_path())
        return 0
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Experiment interrupted. Ollama may still be completing an active request.", file=sys.stderr)
        return 130
