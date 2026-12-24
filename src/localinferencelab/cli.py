"""Command line entry point."""

import argparse
import json
import sys
from pathlib import Path

from .core import DEFAULT_REQUEST_TIMEOUT, DEFAULT_RUN_TIMEOUT, load_prompts, models, run
from .preflight import check_export_space, check_output_path
from .reports import FORMATS, save_report


def main() -> int:
    parser = argparse.ArgumentParser(prog="localinferencelab")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("models", help="List installed local Ollama models")
    experiment = commands.add_parser("run", help="Run a controlled experiment")
    experiment.add_argument("--model", required=True)
    experiment.add_argument("--prompts", required=True, type=Path)
    experiment.add_argument("--repeats", type=int, default=3)
    experiment.add_argument("--output-tokens", type=int, default=128)
    experiment.add_argument("--output", required=True, type=Path)
    experiment.add_argument("--request-timeout", type=float, default=DEFAULT_REQUEST_TIMEOUT, metavar="SECONDS")
    experiment.add_argument("--run-timeout", type=float, default=DEFAULT_RUN_TIMEOUT, metavar="SECONDS")
    experiment.add_argument("--include-output", action="store_true", help="Include generated text in a JSON report")
    experiment.add_argument("--overwrite", action="store_true", help="Replace an existing report")
    args = parser.parse_args()
    try:
        if args.command == "models":
            print("\n".join(models()))
        else:
            kind = args.output.suffix.lower().lstrip(".")
            if kind not in FORMATS:
                raise ValueError("Unsupported report format. Use .json, .csv, or .html.")
            if args.include_output and kind != "json":
                raise ValueError("--include-output requires a JSON report")
            if not 1 <= args.repeats <= 20:
                raise ValueError("Repeats must be between 1 and 20")
            check_output_path(args.output, overwrite=args.overwrite, input_path=args.prompts)
            prompts, digest = load_prompts(args.prompts)
            check_export_space(args.output, len(prompts) * (args.repeats + 1), include_output=args.include_output)
            report = run(
                args.model, prompts, digest, args.repeats, args.output_tokens,
                request_timeout=args.request_timeout, run_timeout=args.run_timeout,
                include_output=args.include_output,
            )
            save_report(report, args.output, kind, overwrite=args.overwrite, input_path=args.prompts)
            print(json.dumps({"output": str(args.output), "median_elapsed_seconds": report["median_elapsed_seconds"]}))
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Experiment interrupted. Ollama may still be completing an active request.", file=sys.stderr)
        return 130
