"""Curated Ollama tags with reviewed registry manifests and conservative fit labels."""

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .hardware import MIB

REVIEWED = date(2026, 12, 24)
PURPOSES = {
    "everyday": "Everyday",
    "coding": "Coding",
    "writing": "Writing",
    "research": "Research",
    "reasoning": "Reasoning",
}


@dataclass(frozen=True)
class Model:
    tag: str
    label: str
    uses: tuple[str, ...]
    evidence: str
    download_bytes: int
    weight_bytes: int
    manifest: str

    @property
    def source(self) -> str:
        return "https://ollama.com/library/" + self.tag


MODELS = {
    model.tag: model for model in (
        Model("smollm2:135m", "SmolLM2 135M", ("everyday", "writing"),
              "Compact instruction model for short, simple prompts.", 270898111, 270885952,
              "9077fe9d2ae1a4a41a868836b56b8163731a8fe16621397028c2c76f838c6907"),
        Model("qwen2.5:0.5b", "Qwen 2.5 0.5B", ("everyday", "writing"),
              "General instruction model with a small download.", 397820829, 397807936,
              "a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67"),
        Model("qwen2.5-coder:1.5b", "Qwen 2.5 Coder 1.5B", ("coding",),
              "Code-focused family. Test outputs before reuse.", 986061602, 986048576,
              "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668"),
        Model("gemma3:1b", "Gemma 3 1B", ("everyday", "writing", "research", "reasoning"),
              "Small general model for trying prompts. Verify claims and reasoning independently.", 806067267, 806058400,
              "97558784bdc9175075a72655bf360b15da17df6b3b9e5182af9f8c0c8e58ba7c"),
    )
}


def recommendations(purpose: str, machine: dict) -> list[dict]:
    result = []
    for model in MODELS.values():
        if purpose not in model.uses:
            continue
        # Weight size plus a conservative, non-measured runtime allowance at short context.
        estimate = model.weight_bytes + 384 * MIB
        available = machine["ram_available"]
        gpu_room = max((gpu["free"] for gpu in machine["gpus"]), default=None)
        if gpu_room is not None and gpu_room >= estimate + 512 * MIB:
            label, reason = "Likely fits", "Observed NVIDIA VRAM leaves room for a short-context trial."
        elif available is None:
            label, reason = "Fit unknown", "Available host RAM could not be measured."
        elif available >= estimate + 768 * MIB:
            label, reason = "Try on CPU", "Host RAM looks sufficient. GPU placement and speed are unverified."
        else:
            label, reason = "Limited headroom", "Free memory is below the conservative estimate."
        result.append({"model": model, "estimate": estimate, "fit": label, "reason": reason})
    return result


class RegistryRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, target):
        raise HTTPError(request.full_url, code, "Registry redirect rejected", headers, file)


def verify_manifest(model: Model) -> None:
    """Refuse changed tags before asking Ollama to fetch any model layers."""
    if MODELS.get(model.tag) != model:
        raise ValueError("Choose a reviewed model from the catalogue.")
    repo, tag = model.tag.split(":")
    target = f"https://registry.ollama.ai/v2/library/{repo}/manifests/{tag}"
    request = Request(target, headers={"Accept": "application/vnd.docker.distribution.manifest.v2+json"})
    try:
        with build_opener(RegistryRedirects()).open(request, timeout=8) as response:
            if response.status != 200:
                raise RuntimeError("The Ollama registry could not confirm this tag. Try again while online.")
            manifest = response.read(262145)
    except HTTPError as exc:
        exc.close()
        raise RuntimeError("The Ollama registry could not confirm this tag. Try again while online.") from exc
    except (OSError, HTTPException) as exc:
        raise RuntimeError("The Ollama registry is unavailable. Installed models remain usable offline.") from exc
    if len(manifest) > 262144 or sha256(manifest).hexdigest() != model.manifest:
        raise RuntimeError("This tag changed since catalogue review. Its download needs a catalogue update.")
