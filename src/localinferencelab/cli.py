"""Command line entry point."""

import argparse
import json
import sys
from pathlib import Path

from .core import load_prompts, models, run, save_report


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
    args = parser.parse_args()
    try:
        if args.command == "models":
            print("\n".join(models()))
        else:
            prompts, digest = load_prompts(args.prompts)
            report = run(args.model, prompts, digest, args.repeats, args.output_tokens)
            kind = args.output.suffix.lower().lstrip(".")
            save_report(report, args.output, kind)
            print(json.dumps({"output": str(args.output), "median_elapsed_seconds": report["median_elapsed_seconds"]}))
        return 0
    except (ValueError, OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
