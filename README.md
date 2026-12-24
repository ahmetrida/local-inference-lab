<div align="center">

# LocalInferenceLab - Find the right AI model for your machine.

🧪 An open-source local AI discovery, benchmarking and comparison platform for everyone.

Run controlled Ollama experiments, reopen local history, and export reports.

![Status](https://img.shields.io/badge/Status-Early%20MVP-3b82f6) ![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab) ![License](https://img.shields.io/badge/License-MIT-22c55e)

</div>

## What It Does

LocalInferenceLab runs installed Ollama models against a JSON prompt set. Each prompt gets one warm-up run and measured repeats. Reports contain client-observed elapsed time, Ollama token counts and phase durations, and a measured-run median. Export JSON, CSV, or standalone HTML.

Benchmarking runs locally and needs no paid API or cloud service. Ollama and an installed model are required.

## Quick Start

On Windows x64, see [Graphical Setup](docs/GRAPHICAL-SETUP.md) to start with the launcher and choose a model in the browser.

Install [Ollama](https://ollama.com/download) and download a model that fits available memory. For offline inference, [disable Ollama cloud features](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features) and restart it. Then install this project:

```sh
python -m pip install .
localinferencelab models
```

Create `prompts.json`:

```json
["Explain a hash function in one sentence.", "Write a short Python function that adds two integers."]
```

Replace `MODEL` with an installed model name:

```sh
localinferencelab run --model MODEL --prompts prompts.json --repeats 3 --output result.json
```

Choose `result.csv` or `result.html` for another format. HTML reports open offline.

`--request-timeout` defaults to 300 seconds per request. `--run-timeout` defaults to 1800 seconds for the experiment. The CLI checks available RAM where supported and checks free disk at the report destination. Use `--overwrite` to replace an existing report. Use `--include-output` to retain generated text in JSON.

## Measurement Rules

Runs use temperature 0, seed 0, and a fixed output token limit. The first run of each prompt is warm-up and is excluded from successful-trial summaries. Results store the prompt file SHA-256 hash, platform, runtime version, model digest and quantisation when supplied, settings, and raw samples. Compare only runs with matching workloads and conditions.

Elapsed time and first streamed output use a monotonic client clock. First output can be reasoning or an answer. A stream frame is not a verified token boundary. Ollama supplies token counts and phase durations for throughput. Use `--cold-start` to add trials after Ollama confirms model unload. The OS file cache remains uncontrolled. `--observe-runtime` records Ollama’s allocation snapshot. It does not measure per-token placement or power.

## Presets and History

```sh
localinferencelab presets
localinferencelab run --model MODEL --preset quick-check-v1
localinferencelab run --model MODEL --preset exact-check-v1
localinferencelab history list
localinferencelab history show RUN_ID
localinferencelab history compare FIRST_ID SECOND_ID
localinferencelab history export RUN_ID --output result.html
```

Exact Check V1 scores fixed short answers with case and whitespace normalisation. It is not a general model quality score.

Override preset settings with `--repeats`, `--output-tokens`, `--temperature`, `--seed`, and `--context-length`. Runs share a local SQLite database. Pass `--history-db PATH` before a command to use another database. Closing a run with Ctrl+C, or requesting cancellation from another terminal with `history cancel RUN_ID`, preserves completed trials. Reopen failed or interrupted runs through history. Deletion requires `history delete RUN_ID --yes`.

## Security

The CLI connects directly to Ollama on `127.0.0.1` and filters models marked as remote. It treats model output as data. Input, requests, and retention have limits. Exports omit detailed host information and custom prompt fingerprints. Answer text is excluded unless explicitly requested for a private JSON report. Review reports before sharing.

See [Security and Privacy](docs/SECURITY.md), [Architecture](docs/ARCHITECTURE.md), [Model Catalogue Policy](docs/MODEL-CATALOGUE.md), and the [Windows V1 Checklist](docs/release/WINDOWS-CHECKLIST.md).

## Development

```sh
python -m unittest discover -s tests
```

The [Browser Workspace](docs/WORKSPACE.md) is available with the web extra. See [Project Records](docs/INDEX.md) for designs and validation evidence. Other inference engines remain outside V1.

## License

MIT. See [License](LICENSE).
