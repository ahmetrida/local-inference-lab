# Architecture

## Current Flow

The CLI validates a preset or custom workload and checks resource limits. The shared runner resolves the model and Ollama version, streams each trial, and persists outcomes. One experiment runs at a time per history database. The CLI and loopback browser workspace use the same runner and history services.

| Module | Responsibility |
| --- | --- |
| `cli` | Command options, workload choice, history actions, export policy, and actionable failures. |
| `preflight` | Bounded prompt reads, destination checks, disk reserve, and available RAM detection. |
| `ollama` | Fixed loopback operations, bounded streaming, first output timing, and validation of runtime data. |
| `core` | Model provenance, experiment budgets, trial state and durable orchestration. |
| `presets` and `metrics` | Immutable prompt sets with versioned IDs and fingerprints. Summaries and backend throughput. |
| `history` | Versioned SQLite records, active job lease, cancellation requests, recovery and deletion. |
| `reports` | JSON, CSV, and standalone HTML publication. |
| `comparison` | Per-prompt matched observations and descriptive deltas with explicit blockers. |

## Measurement and Compatibility

A monotonic client clock measures from the start of each request to frame observation. First output may be reasoning text or an answer. First answer has its own timestamp. Client frame timestamps include transport and parsing boundaries and do not establish individual token timing. Backend rates divide each phase's token count by its positive duration. Cache reuse can affect those counters.

The median and range use successful measured trials. IQR appears with at least five successful measured samples. Warm-ups and failed trials remain visible. The runner stops on the first failed trial or cancellation. Timeout and cancellation can leave the daemon doing work briefly. Unloaded-model trials are optional and summarised separately. LILab asks Ollama to unload, verifies that the model is absent, then starts the timed request. The operating system file cache is uncontrolled. The optional after-trial snapshot reports context and allocation when Ollama provides them. It does not establish placement for every trial. A digest mismatch at the final check invalidates the aggregate. Matching start and end digests do not prove immutability between checks.

Existing `models` and `run --prompts` syntax works. JSON report schema version 1 gains optional fields. Read missing Phase 1 fields as unavailable. CSV appends columns after the original columns. No importer is needed for the Phase 1 prototype because it never wrote a SQLite database.

## Jobs and History

SQLite stores run metadata and each completed or failed trial in short transactions. A heartbeat renews the active lease while requests run. On history activity, a lease older than 45 seconds is marked Interrupted. Existing trials remain visible. The one-job guard applies to users of the same database. Separate databases and apps can still contend for Ollama. The timeout bounds client waiting, not daemon compute.

History never stores raw prompts or generated text in this phase. Output opt-in applies to the immediate JSON export only.

## Comparison and Discovery

The CLI can compare two saved runs with `history compare FIRST_ID SECOND_ID`. It aligns workloads by fingerprint and successful trials by prompt and repeat. Paired medians and descriptive deltas use the same usable repeat indices. A delta needs at least three pairs. Different load policies, incompatible requested conditions, or conflicting runtime observations withhold the delta. See [Benchmark Variability](validation/BENCHMARK-VARIABILITY.md) for limits. The [browser workspace](WORKSPACE.md) uses the shared design system. Finder uses local hardware probes and a [bundled catalogue](MODEL-CATALOGUE.md). Download jobs store progress separately from benchmark history. [Graphical Setup](GRAPHICAL-SETUP.md) covers launcher setup, startup, and recovery.
