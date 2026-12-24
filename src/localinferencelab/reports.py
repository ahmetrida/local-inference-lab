"""Safe publication of standalone experiment reports."""

import csv
import html
import json
import os
import tempfile
from pathlib import Path
from typing import TextIO

from .catalogue import MODELS
from .presets import PRESETS
from .preflight import check_output_path

FORMATS = frozenset({"json", "csv", "html"})
CSV_FIELDS = (
    "prompt_index", "repeat", "warmup", "elapsed_ns", "prompt_tokens",
    "output_tokens", "load_ns", "prompt_eval_ns", "generation_ns", "done_reason",
    "status", "error", "first_output_ns", "first_output_kind", "first_answer_ns",
    "prompt_tokens_per_second", "generation_tokens_per_second",
)
SHARED_REPORT_FIELDS = (
    "schema_version", "application_version", "protocol_version", "engine", "engine_version",
    "model", "model_digest", "model_identity", "quantization", "platform", "preset",
    "evaluation", "load_policy", "prompt_sha256", "prompt_count", "repeats", "output_token_limit",
    "request_timeout_seconds", "run_timeout_seconds", "limits", "run_id", "status", "error",
    "includes_output_text", "verified_unloaded_trials", "unloaded_median_elapsed_seconds",
    "median_elapsed_seconds", "elapsed_range_seconds", "elapsed_iqr_seconds",
    "successful_measured_trials", "failed_trials",
)
SHARED_TRIAL_FIELDS = (*CSV_FIELDS, "exact_result", "cold_start")
SHARED_DETAILS = {
    "generation_options": ("temperature", "seed", "num_predict", "num_ctx"),
    "runtime_observation": ("source", "context_length", "vram_reported"),
    "evaluation_summary": ("correct", "scored", "planned", "truncated", "no_answer"),
}
HTML_COLUMNS = (
    ("prompt_index", "Prompt"), ("repeat", "Repeat"), ("warmup", "Warm-Up"),
    ("elapsed_ns", "Elapsed (ns)"), ("prompt_tokens", "Input Tokens"),
    ("output_tokens", "Output Tokens"), ("load_ns", "Load (ns)"),
    ("prompt_eval_ns", "Prompt Processing (ns)"), ("generation_ns", "Generation (ns)"),
    ("first_output_ns", "First Output (ns)"), ("first_output_kind", "First Output Kind"),
    ("first_answer_ns", "First Answer (ns)"), ("prompt_tokens_per_second", "Prompt (Tokens/s)"),
    ("generation_tokens_per_second", "Generation (Tokens/s)"), ("done_reason", "Stop Reason"),
    ("status", "Status"), ("error", "Error"),
)


def _csv_cell(value: object) -> object:
    if isinstance(value, str) and (
        value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))
    ):
        return "'" + value
    return value


def shareable_report(report: dict) -> dict:
    """Strip machine identifiers and custom workload fingerprints from export copies."""
    public = {key: report[key] for key in SHARED_REPORT_FIELDS if key in report}
    for key, fields in SHARED_DETAILS.items():
        if key in report:
            data = report[key]
            public[key] = None if data is None else {field: data[field] for field in fields if field in data}
    platform = str(public.get("platform") or "").split("-", 1)[0].casefold()
    public["platform"] = {"linux": "Linux", "windows": "Windows", "macos": "macOS", "darwin": "macOS"}.get(platform)
    model = MODELS.get(public.get("model"))
    digest = str(public.get("model_digest") or "").removeprefix("sha256:").lower()
    if model is None or digest != model.manifest or public.get("model_identity") == "changed":
        public["model"] = "Custom local model"
        public.pop("model_digest", None)
    preset = PRESETS.get(public.get("preset"))
    if preset is None or public.get("prompt_sha256") != preset.workload()[1]:
        public.pop("prompt_sha256", None)
    if public.get("error"):
        public["error"] = "See local history for the failure details."
    include_answers = public.get("includes_output_text") is True
    fields = (*SHARED_TRIAL_FIELDS, "response") if include_answers else SHARED_TRIAL_FIELDS
    public["samples"] = []
    for sample in report["samples"]:
        row = {key: sample[key] for key in fields if key in sample}
        if row.get("error"):
            row["error"] = "See local history for the trial error."
        if row.get("done_reason") not in (None, "stop", "length", "load", "unload"):
            row["done_reason"] = "other"
        public["samples"].append(row)
    public["export_privacy"] = "contains_opted_in_answer_text" if include_answers else "hardware_and_prompt_details_redacted"
    return public


def shareable_comparison(comparison: dict) -> dict:
    sides = {}
    for side in ("left", "right"):
        public = shareable_report({**comparison[side], "samples": []})
        sides[side] = {key: value for key, value in public.items() if key not in {"samples", "export_privacy"}}
    private_fields = {"hardware", "platform", "model", "model_digest", "prompt_sha256"}
    differences = []
    for item in comparison["condition_differences"]:
        field = item["field"]
        if field in private_fields:
            differences.append({"field": field, "left": sides["left"].get(field),
                                "right": sides["right"].get(field), "details_redacted": True})
        elif field == "generation_options":
            differences.append({"field": field, "left": sides["left"].get(field),
                                "right": sides["right"].get(field)})
        elif field in SHARED_REPORT_FIELDS or field in {"observed_context_length", "observed_vram_reported"}:
            differences.append({key: item[key] for key in ("field", "left", "right")})
    public = {key: comparison[key] for key in ("delta_blockers", "prompts", "limits") if key in comparison}
    return {**public, **sides, "condition_differences": differences}


def _write_csv(report: dict, file: TextIO) -> None:
    fields = (*CSV_FIELDS, "exact_result", "cold_start", "model", "preset", "engine_version", "run_status")
    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()
    for sample in report["samples"]:
        row = {**sample, "model": report.get("model"), "preset": report.get("preset"),
               "engine_version": report.get("engine_version"), "run_status": report.get("status")}
        writer.writerow({field: _csv_cell(row.get(field)) for field in fields})


def _display(value: object) -> str:
    return "Unavailable" if value is None else html.escape(str(value))


def _write_html(report: dict, file: TextIO) -> None:
    columns = "".join(f"<th scope=\"col\">{label}</th>" for _, label in HTML_COLUMNS)
    rows = []
    for sample in report["samples"]:
        cells = "".join(f"<td>{_display(sample.get(field))}</td>" for field, _ in HTML_COLUMNS)
        rows.append(f"<tr>{cells}</tr>")
    notes = "".join(f"<li>{_display(note)}</li>" for note in report["limits"])
    model = _display(report["model"])
    median = report["median_elapsed_seconds"]
    median_label = "Unavailable" if median is None else f"{median:.3f} s"
    status = _display(report.get("status", "complete"))
    conditions = {
        "Run": report.get("run_id"),
        "Ollama Version": report.get("engine_version"),
        "Model Digest": report.get("model_digest"),
        "Quantisation": report.get("quantization"),
        "Model Identity": report.get("model_identity"),
        "Preset": report.get("preset"),
        "Prompt Fingerprint": report.get("prompt_sha256"),
        "Platform": report.get("platform"),
        "Requested Settings": report.get("generation_options"),
        "Successful Measured Trials": report.get("successful_measured_trials"),
        "Failed Trials": report.get("failed_trials"),
        "Load Policy": report.get("load_policy"),
        "Verified Unloaded Trials": report.get("verified_unloaded_trials"),
        "Unloaded Median (s)": report.get("unloaded_median_elapsed_seconds"),
    }
    evaluation = report.get("evaluation_summary")
    if evaluation is not None:
        conditions["Exact Answers"] = (
            f"{evaluation['correct']} correct of {evaluation['scored']} scored "
            f"({evaluation['planned']} planned)"
        )
    observation = report.get("runtime_observation")
    if observation:
        conditions["Reported Context After Trials"] = observation.get("context_length")
    details = "".join(f"<dt>{key}</dt><dd>{_display(value)}</dd>" for key, value in conditions.items())
    error = f"<p>{_display(report['error'])}</p>" if report.get("error") else ""
    file.write(f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
  <title>LocalInferenceLab Report</title>
  <style>
    body {{ font: 16px system-ui; max-width: 1000px; margin: 3rem auto; padding: 0 1rem;
           color: #172033; background: #f7f9fc; }}
    main {{ background: white; padding: 2rem; border-radius: 14px; box-shadow: 0 2px 18px #dce2ec; }}
    table {{ border-collapse: collapse; width: 100%; }}
    td, th {{ padding: .7rem; border-bottom: 1px solid #ddd; text-align: left; }}
    th {{ background: #edf3fb; }}
    .scroll {{ overflow: auto; }}
  </style>
</head>
<body>
  <main>
    <h1>LocalInferenceLab Report</h1>
    <p>Model: {model}</p>
    <p>Run Status: {status}</p>
    {error}
    <p>Median Elapsed Time: {median_label}</p>
    <details><summary>Run Conditions</summary><dl>{details}</dl></details>
    <h2>Measurement Limits</h2>
    <ul>{notes}</ul>
    <h2>Samples</h2>
    <div class="scroll" role="region" tabindex="0" aria-label="Samples">
      <table><thead><tr>{columns}</tr></thead><tbody>{"".join(rows)}</tbody></table>
    </div>
  </main>
</body>
</html>
""")


def write_report(report: dict, file: TextIO, kind: str) -> None:
    if kind == "json":
        json.dump(report, file, indent=2, ensure_ascii=True, allow_nan=False)
        file.write("\n")
    elif kind == "csv":
        _write_csv(report, file)
    elif kind == "html":
        _write_html(report, file)
    else:
        raise ValueError("Unsupported report format")


def save_report(
    report: dict, path: Path, kind: str, *, overwrite: bool = False, input_path: Path | None = None
) -> None:
    if kind not in FORMATS:
        raise ValueError("Unsupported report format. Use .json, .csv, or .html.")
    check_output_path(path, overwrite=overwrite, input_path=input_path)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", newline="", encoding="utf-8", dir=path.parent, prefix=".lilab-", delete=False
        ) as file:
            temporary_path = Path(file.name)
            write_report(report, file, kind)
        check_output_path(path, overwrite=overwrite, input_path=input_path)
        if overwrite:
            os.replace(temporary_path, path)
        elif os.name == "nt":
            # Windows rename fails when the destination already exists.
            os.rename(temporary_path, path)
        else:
            # Link publishes the finished file and fails if another process created the destination.
            os.link(temporary_path, path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
