<div align="center">

# LocalInferenceLab - Find the right AI model for your machine.

🧪 An open-source local AI discovery, benchmarking and comparison platform for everyone.

The current CLI runs controlled Ollama experiments and exports reports.

![Status](https://img.shields.io/badge/Status-Early%20MVP-3b82f6) ![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab) ![License](https://img.shields.io/badge/License-MIT-22c55e)

</div>

## What It Does

LocalInferenceLab runs installed Ollama models against a JSON prompt set. Each prompt gets one warm-up run and measured repeats. Reports contain client-observed elapsed time, Ollama token counts and phase durations, and a measured-run median. Export JSON, CSV, or standalone HTML.

The MVP runs locally. It needs no paid API or cloud service. Ollama and an installed model are required.

## Quick Start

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

Runs use temperature 0, seed 0, and a fixed output token limit. The first run of each prompt is warm-up and is excluded from the median. Results store the prompt file SHA-256 hash, platform, runtime version, model digest and quantisation when supplied, settings, and raw samples. Compare only runs with matching workloads and conditions.

Elapsed time uses a monotonic client clock. Token counts and phase durations come from Ollama. First-token time, verified cold-start time, hardware power, and accuracy are not measured yet. Nonstreaming responses cannot show first-token time.

## Security

The CLI connects directly to Ollama on `127.0.0.1` and filters models marked as remote. It treats model output as data. Input, requests, and retention have limits. Reports omit prompt and generated text by default. Review metadata before sharing. Exports may include system details and a prompt fingerprint.

See [Security and Privacy](docs/SECURITY.md), [Architecture](docs/ARCHITECTURE.md), [Model Catalogue Policy](docs/MODEL-CATALOGUE.md), and [Graphical Setup Plan](docs/GRAPHICAL-SETUP.md).

## Development

```sh
python -m unittest discover -s tests
```

The graphical interface, persistent history, model comparison, and more engine adapters are planned work.

## License

MIT. See [License](LICENSE).
