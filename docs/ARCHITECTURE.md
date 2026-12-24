# Architecture

## Current Flow

The CLI checks the report destination and validates prompt input. The core checks the time and memory budget, resolves a local model and runtime version, runs one warm-up and measured repeats per prompt, then returns a versioned result record. The export is published only after a successful run and report write.

| Module | Responsibility |
| --- | --- |
| `cli` | Commands, options, output policy, and actionable failures. |
| `preflight` | Bounded prompt reads, destination checks, disk reserve, and available RAM detection. |
| `ollama` | Fixed loopback operations and validation of model and response records. |
| `core` | Single-model experiment settings, time and retention budgets, samples, and summary. |
| `reports` | JSON, CSV, and standalone HTML publication. |

## Measurement and Compatibility

The median uses successful measured client elapsed times only. Warm-up samples stay visible. Ollama phase durations come from the engine and stay separate from client time. Missing metrics stay missing. The nonstreaming runner cannot measure first-output timing or preserve partial runs. The preflight RAM snapshot measures available host memory on Windows and Linux when supported. It does not estimate VRAM, model footprint, or fit. macOS memory preflight is unavailable. Real Windows and macOS validation is pending.

The existing CLI commands, defaults for repeats and output tokens, and report metric units are retained. JSON schema version 1 gains optional provenance fields. Read absent fields in prototype files as unavailable. The per-sample `response` field now requires explicit JSON export opt-in. CSV column names are unchanged. File overwrite now requires explicit opt-in.

## Phase 2 Boundary

The next approved phase would introduce streaming timing, versioned presets, partial-run records, and SQLite history. Keep runtime calls, experiment rules, persistence, and reporting behind separate boundaries. [Graphical Setup](GRAPHICAL-SETUP.md) defines the later launcher lifecycle and frontend design gate.
