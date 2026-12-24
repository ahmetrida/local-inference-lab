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
}
