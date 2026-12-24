"""Immutable, versioned benchmark presets."""

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Preset:
    label: str
    prompts: tuple[str, ...]
    repeats: int
    output_tokens: int
    expected_answers: tuple[str, ...] = ()

    def workload(self) -> tuple[list[str], str]:
        contents = json.dumps(self.prompts, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        return list(self.prompts), hashlib.sha256(contents).hexdigest()


PRESETS = {
    "quick-check-v1": Preset(
        label="Quick Check V1",
        prompts=(
            "Explain in two sentences why leaves change colour in autumn.",
            "Sort these words alphabetically: pear, plum, apple, cherry. Return only the list.",
            "Explain the difference between a list and a set in Python in three sentences.",
        ),
        repeats=3,
        output_tokens=128,
    ),
    "exact-check-v1": Preset(
        label="Exact Check V1",
        prompts=(
            "What is 17 plus 26? Reply with only the integer.",
            "Alphabetise pear, apple, kiwi. Reply with the words separated by commas and no other text.",
            "How many items are in the list [2, 4, 8, 16]? Reply with only the integer.",
        ),
        repeats=3,
        output_tokens=128,
        expected_answers=("43", "apple, kiwi, pear", "4"),
    ),
}



def evaluation_answers(preset_id: str | None, prompts: list[str], prompt_hash: str) -> tuple[str, ...]:
    preset = PRESETS.get(preset_id)
    if preset is not None and tuple(prompts) == preset.prompts and prompt_hash == preset.workload()[1]:
        return preset.expected_answers
    return ()


def exact_result(answer: str, expected: str, stop_reason: str | None) -> str:
    """Normalise case and whitespace while requiring a complete exact answer."""
    if stop_reason == "length":
        return "truncated"
    if not answer.strip():
        return "no_answer"
    pieces = [" ".join(part.split()).casefold() for part in answer.split(",")]
    return "correct" if ", ".join(pieces) == expected else "incorrect"
