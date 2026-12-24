"""Summaries and rates derived from successful trial measurements."""

import statistics


def phase_rate(tokens: int | None, duration_ns: int | None) -> float | None:
    if tokens is None or not duration_ns:
        return None
    return tokens * 1_000_000_000 / duration_ns


def summarize(report: dict) -> dict:
    samples = report["samples"]
    successful = [sample for sample in samples if sample.get("status", "complete") == "complete"
                  and not sample["warmup"] and not sample.get("cold_start") and sample.get("elapsed_ns") is not None]
    elapsed = [] if report.get("model_identity") == "changed" else [
        sample["elapsed_ns"] / 1_000_000_000 for sample in successful
    ]
    if len(elapsed) >= 5:
        quartiles = statistics.quantiles(elapsed, n=4, method="inclusive")
        iqr = quartiles[2] - quartiles[0]
    else:
        iqr = None
    evaluation = None
    if report.get("evaluation") and report.get("model_identity") != "changed":
        outcomes = [sample["exact_result"] for sample in successful if sample.get("exact_result")]
        evaluation = {
            "correct": outcomes.count("correct"), "scored": len(outcomes),
            "planned": report["prompt_count"] * report["repeats"],
            "truncated": outcomes.count("truncated"), "no_answer": outcomes.count("no_answer"),
        }
    cold = [
        sample["elapsed_ns"] / 1_000_000_000 for sample in samples
        if sample.get("cold_start") and sample.get("status") == "complete" and sample.get("elapsed_ns") is not None
    ] if report.get("model_identity") != "changed" else []
    return {
        **report,
        "verified_unloaded_trials": len(cold),
        "unloaded_median_elapsed_seconds": statistics.median(cold) if cold else None,
        "evaluation_summary": evaluation,
        "median_elapsed_seconds": statistics.median(elapsed) if elapsed else None,
        "elapsed_range_seconds": [min(elapsed), max(elapsed)] if elapsed else None,
        "elapsed_iqr_seconds": iqr,
        "successful_measured_trials": len(successful),
        "failed_trials": sum(sample.get("status") == "failed" for sample in samples),
    }
