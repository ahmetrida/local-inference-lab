# Contributing

## Set Up the Project

Use Python 3.11 or later. From the repository root, install the app with its browser dependencies and run the test suite.

```sh
python -m pip install -e ".[web]"
python -m unittest discover -s tests
```

The test suite uses local fixtures and needs no model weights. To check a change with real inference, install Ollama and a local model. See [Graphical Setup](GRAPHICAL-SETUP.md) or [Browser Workspace](WORKSPACE.md).

## Report a Problem

Include the affected feature, a short set of steps, and the expected and observed result. Give the app and Ollama versions if known. Share only anonymised examples. Keep raw prompts, answers, logs, local paths and device details private. See [Security and Privacy](SECURITY.md) for private vulnerability reporting.

## Submit a Change

Describe the user-visible change and the checks that ran. Update relevant guides when a command, option, or limit changes. Check the [Architecture](ARCHITECTURE.md) before changing shared CLI and browser behaviour. Review [Model Catalogue Policy](MODEL-CATALOGUE.md) for catalogue changes.

For benchmark changes, record the workload, settings, runtime version, repeat count, and timing units. Separate fixture results from real inference. Report failed and missing trials. Include the tested conditions with any comparison and disclose what the test did not control. See [Benchmark Variability](validation/BENCHMARK-VARIABILITY.md) and the [Windows v1.0 Checklist](release/WINDOWS-CHECKLIST.md).

## Release Versions

Documentation uses v1.0, v2.0, or v3.0 as release names. Tags and download filenames use all three Semantic Versioning fields, such as `v1.0.0`, `v1.0.1`, or `v1.0.0-rc.1`. Increment the patch for compatible fixes, the minor version for compatible features, and the major version for breaking changes. Python normalises the first v1.0 candidate to `1.0.0rc1`. Benchmark preset IDs and report schema versions track their own compatibility.
