<div align="center">

# LocalInferenceLab

🧪 **Local Model Experiments With Clear Results**

Run controlled Ollama experiments. Compare results. See what was measured.

![Status](https://img.shields.io/badge/Status-Early%20MVP-3b82f6) ![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab) ![License](https://img.shields.io/badge/License-MIT-22c55e)

</div>

## What It Does

LocalInferenceLab runs installed Ollama models against a JSON prompt set. Each prompt gets one warm-up run and measured repeats. Reports contain client-observed elapsed time, Ollama token counts and phase durations, and a measured-run median. Export JSON, CSV, or standalone HTML.

The MVP runs locally. It needs no paid API or cloud service. Ollama and an installed model are required.

## Quick Start

Install [Ollama](https://ollama.com/download) and download a model that fits available memory. Then install this project:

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

## Measurement Rules

Runs use temperature 0, seed 0, and a fixed output token limit. The first run of each prompt is warm-up and is excluded from the median. Results store the prompt file SHA-256 hash, platform, settings, and raw samples. Compare only runs with matching workloads and conditions.

Elapsed time uses a monotonic client clock. Token counts and phase durations come from Ollama. First-token time, verified cold-start time, hardware power, and accuracy are not measured yet. Nonstreaming responses cannot show first-token time.

## Security

The tool connects only to Ollama on `127.0.0.1`. It does not run model output as code. Input and response sizes are bounded. HTML reports escape dynamic text. Treat prompts and model output as untrusted data. Review reports before sharing: JSON can contain model responses and system details.

See [Security](docs/SECURITY.md) and [Architecture](docs/ARCHITECTURE.md).

## Development

```sh
python -m unittest discover -s tests
```

The graphical interface, persistent history, model comparison, and more engine adapters are planned work.

## License

MIT. See [License](LICENSE).
