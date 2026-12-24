# Model Catalogue

Finder opens installed tags and a small bundled catalogue without network access. A catalogue entry records an exact reviewed tag, registry manifest SHA-256, download and weight sizes, and an Ollama library link. The source date is shown in Finder. A stale catalogue remains useful as an estimate and is marked for review.

## Recommendations

Purpose filters reflect the model family description. They do not assert task quality or measured performance. Fit uses reported available NVIDIA VRAM or system RAM, the weight layer size, a 384 MiB runtime allowance for short context, and a separate memory reserve. It is a conservative guide, not a memory allocation guarantee. Non-NVIDIA GPU memory and unmeasured safeguards stay unavailable. On confined Linux hosts, system memory readings may differ from an executor quota. Measure speed separately in Lab.

## Download and Update

- Download is limited to bundled tags. Confirm the internet use first. The workspace estimates free space on the configured Ollama model path or the local default. That estimate cannot establish free space for a daemon using a different path.
- The explicit download checks the manifest over HTTPS and refuses an unavailable or changed tag. Ollama pulls the model through its loopback API. LILab confirms the reported digest after completion. The byte indicator counts observed layer progress and may differ from the actual network bytes if Ollama reuses cached layers.
- Review the official Ollama library entry and registry `/v2/library/<name>/manifests/<tag>` before updating an entry. Record the manifest hash and sum the published layer sizes. Check family notes, model licence, and expected use. Update the review date and regression fixtures in the same PR.
- Catalogue changes require a reviewed app update. Installed models and offline work remain available if the registry is unreachable.

[Ollama Model Library](https://ollama.com/library) · [Ollama Pull API](https://docs.ollama.com/api/pull)
