<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/branding/meridian-readme-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/branding/meridian-readme-light.svg">
    <img alt="Meridian Inference Lab" src="docs/assets/branding/meridian-readme-light.svg" width="720">
  </picture>

  <h1>Navigate intelligence.</h1>
  <p>Discover, evaluate and compare AI with confidence.</p>
  <p><strong>Free &amp; open source · Local inference · Account-free · MIT</strong></p>
  <p>
    <a href="#get-started">Get started</a> ·
    <a href="#local-ai">Local AI</a> ·
    <a href="#benchmark-methodology">Methodology</a> ·
    <a href="#roadmap">Roadmap</a> ·
    <a href="docs/INDEX.md">Documentation</a>
  </p>
</div>

---

**Meridian Inference Lab (MILab)** is an open-source AI discovery and evaluation platform designed to help people choose the right AI for their tasks, hardware and needs. It brings accessible guidance and reproducible experimentation together, so both first-time users and experienced practitioners can make informed decisions.

Local AI is the first milestone: discover models, run them on your own computer, measure their performance and understand the results.

> [!NOTE]
> Meridian is under active development toward v1.0. The local benchmark engine and browser workspace are available for development and testing. The redesigned desktop experience and final release validation are in progress. See [release readiness](docs/release/READINESS.md) for verified capabilities and outstanding checks.

## Local AI

| Capability | Description |
| --- | --- |
| Model discovery | Browse reviewed Ollama models, discover installed models and estimate hardware suitability. |
| Model downloads | Confirm reviewed downloads, monitor observed progress and request cancellation. |
| Benchmarking | Run fixed Quick Check and Exact Check workloads or import custom prompts with supported settings. |
| Results | Inspect saved trials, timing, throughput, experiment conditions and available runtime observations. |
| Comparison | Compare two saved runs, including repetitions of the same model, with metric-specific compatibility checks. |
| Exports | Save standalone HTML, JSON and CSV reports for offline review and further analysis. |

Hardware-fit estimates are advisory, not quality rankings or guarantees of performance. The reviewed download catalogue is intentionally limited; other installed local models can be evaluated when supported by the runtime and safety checks.

## Get started

### Windows x64

Use the [Windows setup guide](docs/GRAPHICAL-SETUP.md) to obtain the current development bundle from a passing [GitHub Actions workflow](https://github.com/ahmetrida/milab/actions). Extract the entire ZIP and follow the graphical setup instructions.

The bundle requires Python 3.11 or later with Tcl/Tk, Ollama and a local model. First-time dependency installation and model downloads require internet access. The development launcher is unsigned; keep security protections enabled and follow the documented recovery guidance if Windows blocks it.

### Browser workspace

Install Python 3.11 or later and [Ollama](https://ollama.com/download), then download a local model suited to your hardware. From a checkout of this repository:

```sh
python -m pip install ".[web]"
localinferencelab serve
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/) in your browser. Stop the service with `Ctrl+C` in the server terminal. Keep the workspace on loopback; do not expose it through a public proxy or port forward.

[Browser workspace guide](docs/WORKSPACE.md) · [Platform support](docs/SUPPORT.md) · [Releases](https://github.com/ahmetrida/milab/releases)

### Command-line interface

For direct, repeatable experiments:

```sh
python -m pip install .
localinferencelab models
localinferencelab presets
```

Replace `MODEL` with an installed local model tag:

```sh
localinferencelab run --model MODEL --preset quick-check-v1
localinferencelab run --model MODEL --preset exact-check-v1
localinferencelab history list
localinferencelab history show RUN_ID
localinferencelab history compare FIRST_ID SECOND_ID
localinferencelab history export RUN_ID --output result.html
```

<details>
<summary>Custom workloads and advanced options</summary>

Create a JSON array in `prompts.json`:

```json
[
  "Explain a hash function in one sentence.",
  "Write a short Python function that adds two integers."
]
```

```sh
localinferencelab run --model MODEL --prompts prompts.json --repeats 3 --output result.json
```

Use a `.csv` or `.html` filename for other export formats. Override supported settings with `--repeats`, `--output-tokens`, `--temperature`, `--seed` and `--context-length`.

- Request timeout defaults to 300 seconds; experiment timeout defaults to 1,800 seconds.
- Use `--history-db PATH` before a command to select another database and `--overwrite` to replace an existing report.
- Request cancellation with `Ctrl+C` or `localinferencelab history cancel RUN_ID`. Committed trials remain in history; Ollama may continue briefly.
- Delete a saved run with `localinferencelab history delete RUN_ID --yes`.
- Use `--include-output` only for an explicitly private JSON export containing generated text.

The CLI and browser workspace share local SQLite history by default.

</details>

## Benchmark methodology

Meridian prioritises reproducible evidence over universal model rankings.

| Workload | Purpose |
| --- | --- |
| Quick Check V1 | Measure performance on three fixed prompts. |
| Exact Check V1 | Measure performance and evaluate a narrow set of fixed expected answers. |
| Custom | Evaluate user-supplied prompts under explicitly selected conditions. |

The default V1 plan uses one warm-up and three measured repetitions per prompt, giving 12 trials, of which nine are measured. Warm-ups are excluded from measured summaries; optional unloaded-model trials are reported separately.

- Elapsed time and first streamed output use a monotonic client clock. A streamed frame is not a verified token boundary, and first output can be thinking rather than a visible answer.
- Throughput depends on runtime-reported token counts and phase durations. Allocation snapshots do not establish continuous GPU placement, utilisation or power consumption.
- Compare matching workloads and compatible conditions. A faster incomplete response does not establish a quality advantage.
- Successful execution is not necessarily a completed answer. Thinking-only output and truncated responses require careful interpretation. Improved outcome classification and score eligibility are part of the v1.0 correction work.

[Architecture](docs/ARCHITECTURE.md) · [Model catalogue policy](docs/MODEL-CATALOGUE.md) · [Validation and limitations](docs/release/READINESS.md)

## Privacy and offline use

Local AI is free and does not require a Meridian account, subscription or advertising. Benchmark history remains on the device. Raw prompt and answer text are excluded from default saved history, and shared exports omit selected private details. Review reports before sharing.

After setup and model downloads, installed models, history, comparison and reports can be used offline. Configure [Ollama's local-only settings](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features) and restart it before relying on offline inference. Ollama is separate software with its own settings and records.

See [Security and Privacy](docs/SECURITY.md) for trust boundaries, resource limits, retention and export behaviour.

## Roadmap

Meridian's vision is a unified AI decision platform built around accuracy, transparency, accessibility, precision and sustainability.

| Module | Purpose | Status |
| --- | --- | --- |
| **Local AI** | Discover, download, evaluate and compare local models. | v1.0 in development |
| **Cloud AI** | Explore hosted models, capabilities, performance and costs. | Coming soon |
| **AI Advisor** | Task-specific guidance on AI tools, models and settings. | Coming soon |
| **Energy Insights** | Understand energy consumption, electricity costs and environmental impact. | Coming soon |

The immediate focus is Local AI: trustworthy benchmark interpretation, a shared task-first and direct user experience, reliable Windows delivery, accessibility and full regression testing. The planned native desktop experience includes direct startup, integrated setup and safe lifecycle controls. These changes are not yet shipped.

## Technology

Python · Ollama · SQLite · Flask · Waitress · HTML · CSS · JavaScript

The Windows development launcher uses Go and a Python/Tk bootstrap. The CLI and graphical workspace share the same experiment engine.

## Documentation and contributing

| Guide | Purpose |
| --- | --- |
| [Documentation](docs/INDEX.md) | Setup, architecture and validation guides. |
| [Platform support](docs/SUPPORT.md) | Tested platforms and remaining release checks. |
| [Windows checklist](docs/release/WINDOWS-CHECKLIST.md) | Physical Windows validation requirements. |
| [Contributing](docs/CONTRIBUTING.md) | Development, testing and reporting issues. |
| [Security and privacy](docs/SECURITY.md) | Trust boundaries and responsible reporting. |

Run the fixture-based test suite from the repository root:

```sh
python -m pip install -e ".[web]"
python -m unittest discover -s tests
```

For benchmark contributions, record workload, settings, runtime version, repeat counts, units and limitations. Distinguish fixture results from real inference. Keep private prompts, answers, device identifiers, paths and logs out of public issues.

## Licence

Released under the [MIT Licence](LICENSE). Third-party software, fonts and model weights may have separate licences and conditions.

---

<div align="center">
  <strong>Meridian Inference Lab</strong><br>
  Navigate intelligence.
</div>
