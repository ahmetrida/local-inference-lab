"""Pair saved trials and disclose the conditions behind descriptive deltas."""

from statistics import median

METRICS = {
    "elapsed_ns": "ns",
    "first_output_ns": "ns",
    "first_answer_ns": "ns",
    "prompt_tokens_per_second": "tokens/s",
    "generation_tokens_per_second": "tokens/s",
}
CONDITIONS = ("engine", "engine_version", "protocol_version", "platform", "hardware", "generation_options")
PRESENTATION_FIELDS = (
    "run_id", "model", "model_digest", "model_identity", "quantization", "status",
    "preset", "prompt_sha256", "prompt_count", "repeats", *CONDITIONS,
)


def _successful(report: dict) -> dict[int, dict[int, dict]]:
    prompts: dict[int, dict[int, dict]] = {}
    for sample in report["samples"]:
        if not sample["warmup"] and not sample.get("cold_start") and sample.get("status", "complete") == "complete":
            prompts.setdefault(sample["prompt_index"], {})[sample["repeat"]] = sample
    return prompts


def _summary(values: list[float]) -> dict:
    return {"count": len(values), "median": median(values) if values else None,
            "range": [min(values), max(values)] if values else None}


def _matching_values(pairs: list[tuple[dict, dict]], field: str) -> bool:
    return all(left.get(field) is not None and left[field] == right.get(field) for left, right in pairs)


def _metric(field: str, unit: str, left: dict, right: dict, blockade: str | None) -> dict:
    left_values = [sample[field] for sample in left.values() if sample.get(field) is not None]
    right_values = [sample[field] for sample in right.values() if sample.get(field) is not None]
    pairs = [(left[key], right[key]) for key in sorted(left.keys() & right.keys())
             if left[key].get(field) is not None and right[key].get(field) is not None]
    reason = blockade
    if reason is None:
        if len(pairs) < 3:
            reason = "Fewer than three paired measurements"
        elif field == "first_output_ns" and not _matching_values(pairs, "first_output_kind"):
            reason = "First output kinds differ or are unknown"
        elif field == "prompt_tokens_per_second" and not _matching_values(pairs, "prompt_tokens"):
            reason = "Prompt token counts differ or are unknown"
        elif field in ("elapsed_ns", "generation_tokens_per_second") and not _matching_values(pairs, "output_tokens"):
            reason = "Output token counts differ or are unknown"
        elif field in ("elapsed_ns", "generation_tokens_per_second") and not _matching_values(pairs, "done_reason"):
            reason = "Stop reasons differ or are unknown"

    differences = None
    if reason is None:
        differences = median(second[field] - first[field] for first, second in pairs)
    return {
        "unit": unit, "left": _summary(left_values), "right": _summary(right_values),
        "paired_left": _summary([first[field] for first, _ in pairs]),
        "paired_right": _summary([second[field] for _, second in pairs]),
        "paired_measurements": len(pairs), "median_paired_delta_right_minus_left": differences,
        "delta_unavailable_reason": reason,
    }


def compare_runs(left: dict, right: dict) -> dict:
    """Return per-prompt observations, retaining blockers instead of producing a winner."""
    if left.get("run_id") is not None and left.get("run_id") == right.get("run_id"):
        raise ValueError("Select two different runs")

    differences = [
        {"field": field, "left": left.get(field), "right": right.get(field)}
        for field in (*CONDITIONS, "model", "model_digest", "quantization", "preset", "repeats",
                      "prompt_sha256", "prompt_count", "status")
        if left.get(field) != right.get(field)
    ]
    shared_workload = bool(
        left.get("prompt_sha256") and left.get("prompt_sha256") == right.get("prompt_sha256")
        and left.get("prompt_count") == right.get("prompt_count")
    )
    blockers = []
    if not shared_workload:
        blockers.append("Prompt fingerprints or counts do not match")
    if any(row["field"] in CONDITIONS for row in differences):
        blockers.append("Recorded runtime, hardware or generation settings differ")
    if any(side.get(field) is None for side in (left, right) for field in CONDITIONS):
        blockers.append("Required run conditions are unavailable")
    observations = [side.get("runtime_observation") or {} for side in (left, right)]
    for field in ("context_length", "vram_reported"):
        first, second = (item.get(field) for item in observations)
        if first is not None and second is not None and first != second:
            differences.append({"field": "observed_" + field, "left": first, "right": second})
            blockers.append("Reported runtime " + field.replace("_", " ") + " differs")
    first_policy = left.get("load_policy", "warmup_and_repeat")
    second_policy = right.get("load_policy", "warmup_and_repeat")
    if first_policy != second_policy:
        differences.append({"field": "load_policy", "left": first_policy, "right": second_policy})
        blockers.append("Model load policies differ")
    if any(side.get("model_identity") != "matched_at_start_and_end" for side in (left, right)):
        blockers.append("Model identity was not matched at both checks")
    if any(side.get("status") != "complete" for side in (left, right)):
        blockers.append("At least one run is incomplete")

    groups = []
    left_trials, right_trials = _successful(left), _successful(right)
    if shared_workload:
        for prompt in sorted(left_trials.keys() | right_trials.keys()):
            first, second = left_trials.get(prompt, {}), right_trials.get(prompt, {})
            paired = first.keys() & second.keys()
            groups.append({
                "prompt_index": prompt, "paired_trials": len(paired),
                "unpaired_trials": {"left": len(first) - len(paired), "right": len(second) - len(paired)},
                "metrics": {
                    field: _metric(field, unit, first, second, blockers[0] if blockers else None)
                    for field, unit in METRICS.items()
                },
            })

    return {
        "left": {field: left.get(field) for field in PRESENTATION_FIELDS},
        "right": {field: right.get(field) for field in PRESENTATION_FIELDS},
        "condition_differences": differences,
        "delta_blockers": blockers,
        "prompts": groups,
        "limits": [
            "Deltas are descriptive medians of paired differences. They are not significance estimates.",
            "Paired medians use the same usable repeats as the delta. All-trial medians may use different repeats.",
            "Recorded host fields do not establish identical GPU placement, cache, load, or thermal conditions.",
            "First-output observations are stream frames. They are not verified token boundaries.",
        ],
    }
