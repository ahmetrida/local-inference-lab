# Architecture

## Current Flow

The CLI validates input, lists installed models from local Ollama, runs one warm-up and measured repeats per prompt, then writes a versioned result record. The report writer exports JSON, CSV, or offline HTML.

## Planned Boundaries

Keep engine adapters, experiment rules, measurements, persistence, and reports independent. Add SQLite history and a loopback-only graphical interface after the runner and result format are stable. Add other engines only after defining how their metrics map to shared fields.

## Result Semantics

The median uses measured client elapsed times only. Warm-up samples stay visible. Ollama phase durations use Ollama's own clock and are not added to client elapsed time. Missing metrics stay missing. A model response is data, never an instruction to the tool.
