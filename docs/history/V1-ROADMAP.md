# LocalInferenceLab V1 — Product and Engineering Plan

Historical planning record for V1. For supported workflows, use the [current documentation](../INDEX.md).

## 1. Current Implementation

At the initial assessment, the checkout was on `main` at `2143b5f`. The committed baseline contains only the README, MIT licence, and gitignore. The working tree contains a revised README and untracked Python package, docs, tests, and CI workflow. Preserve that work. A clean clone of this commit does not contain the runner yet.

| Area | Verified | Gap or Risk |
| --- | --- | --- |
| CLI and Runtime | Python 3.11+, with no runtime dependencies. CLI lists installed models and runs a single model through Ollama. Help works. | Engine HTTP, runner, and reporting share one module. Fixed temperature and seed. No streaming, model digest, engine version, context control, or hardware detection. |
| Benchmark | One excluded warm-up per prompt, repeated measured calls, input file hash, client elapsed time, Ollama counts and phase timings, overall median. | A warm-up does not verify state or cache reuse. No separate cold trials, TTFT, variability, deterministic evaluation, or failure samples. A failed call aborts the run. |
| Reports | JSON, CSV, and offline HTML exports work against a loopback fixture. HTML escapes dynamic content. | No history or comparison. CSV omits run metadata. HTML omits several raw metrics. JSON stores model output. Output files can be overwritten. |
| Security | No generated code execution. Response reads are bounded. Prompt shape and size are checked. | Prompt file is fully read before the size check. Default HTTP behavior can follow redirects and use environment proxy settings. CSV includes a server-controlled text cell. Output paths can collide with input paths. Treat these as hardening work before the GUI. |
| Tests and Docs | Two unit tests passed. Loopback smoke verified model listing, missing-model error, and JSON, CSV, and HTML exports. README and security and architecture docs exist. | Tests do not prove live Ollama or native Windows behavior. CI is configured for Windows, Linux, and macOS. No hosted CI run was verified. Ollama was unavailable in this workspace. README headline implies built-in comparison, which is still planned. |

Keep the existing CLI commands and options. Preserve existing JSON field meaning and support reading V1 prototype reports with missing fields explicitly labelled. Reuse the working timing, validation, reporting, and test behavior as modules are extracted.

## 2. V1 Product Requirements

**Model Finder.** Detect OS, CPU, RAM, GPU, VRAM, and Ollama service state. Distinguish missing app, stopped service, incompatible version, and an unknown probe result. Guide installation through the official GUI installer and offer a retry without asking for terminal commands. Present installed tags alongside a dated, bundled snapshot of supported downloadable models. Browse by purpose: coding, writing, research, reasoning, everyday help, and general use. Explain fit, context trade-offs, capability evidence, model size, precision, and download size when known. A recommendation opens a prefilled benchmark. Installed models remain usable without a catalogue entry.

**Benchmark Lab.** Start with a versioned Quick Check preset. Add built-in workloads and JSON prompt import. Select one or more installed variants. Advanced controls expose temperature, seed, context, output cap, repetitions, and cold trials where supported. Record settings and raw samples, including errors. Open history, compare runs and settings, and export offline HTML, JSON, or CSV. Include opt-in deterministic, task-specific scoring. CLI and GUI use the same runner and archive.

**Release Boundaries.** Local Ollama execution only. No accounts, mandatory network access after setup, telemetry, execution of model output, remote model APIs, or automated deletion. Keep model weights in Ollama's store. A project update can ship a refreshed catalogue snapshot. Manual catalogue refresh is optional and clearly marked as online. Later scope includes standalone desktop packaging, other inference runtimes, and code execution sandboxes. No claims about ChatGPT models or whole-system energy.

## 3. Technical Architecture

Use Python 3.11+, stdlib SQLite, server-rendered HTML with Jinja2 autoescaping, vanilla JavaScript and CSS, and a small Flask application served by Waitress on loopback. The current stack is a CLI plus a single HTML report template. There is no frontend framework to preserve. This choice adds a small web stack for routing, requests and templates without Node at runtime, an SPA toolchain, or desktop wrappers. Keep the CLI core free of GUI dependencies where practical. Bundle assets and fonts locally, including licence notices.

| Boundary | Responsibility |
| --- | --- |
| Inference | A typed Ollama adapter for version, list, metadata, active models, streamed generation, and pull. Expose runtime capabilities. Keep Ollama field names inside the adapter. |
| Experiments and Metrics | Validate immutable run plans, resolve model variants, schedule trials, score supported tasks, and compute summaries. Keep timing and units independent of presentation. |
| System and Recommendations | Probe OS, hardware and disk with OS-specific providers. NVIDIA measurements use supported driver interfaces where available. Evaluate fit from versioned rules and optional matched local runs. |
| Storage | A user data directory with versioned SQLite tables for experiments, trials, and job status. Commit outcomes per trial. Track a job heartbeat and mark stale jobs interrupted on recovery. Enforce one active inference job across local CLI and GUI for the same data store. |
| Reports | Project the same stored record into HTML, JSON and CSV. Keep schema versions and compatibility tests. Use an explicit opt-in for prompt and output text in shareable exports. |
| Presentation | Shared application services for CLI and browser. Serve routes and status polling from the same origin. A worker handles long jobs. UI navigation and refresh recover job status from storage. |

Use the supported Ollama API for generation streams, pulls, residency, and model metadata. Treat backend behavior as version dependent and validate it with an actual daemon before promising support. [Streaming](https://docs.ollama.com/api/streaming) · [Pull](https://docs.ollama.com/api/pull) · [Residency](https://docs.ollama.com/api/ps) · [Model Details](https://docs.ollama.com/api-reference/show-model-details)

For V1 launch, distribute a release folder with a double-click Windows launcher and a browser app on loopback. Python remains a prerequisite installed through its graphical installer. Design the launcher to check dependencies, show first-run errors in a window, and open or reuse the app. If the first install needs downloads, show that explicitly and support offline launch after setup. Test the fresh Windows flow with no terminal entry. This gives V1 a usable launch path with standalone packaging deferred. Linux and macOS use the same server and get documented launch paths at their verified support level.

**Security Design.** Loopback only. Enforce exact Host and same-origin mutation checks, a per-session CSRF token, and no permissive CORS. Reject proxy and redirect handling in the Ollama adapter. Permit only fixed Ollama operations and local model variants. Enforce local-only Ollama configuration, validate actual cloud-off behavior before declaring offline support, and fail closed for inference on ambiguous remote variants. Expose no shell or filesystem API to model text or the browser. Use bounded reads and job budgets, typed inputs, parameterized SQL, safe asset paths, output escaping, restrictive CSP, and safe CSV cells. Treat prompt injection as a trust-boundary issue: it can affect what a model says, but prompts and responses have no authority to run tools, change settings, or issue actions. Require confirmation for history deletion and export overwrite. Review the design and dependencies before release.

**Job Recovery.** Inference and pulls have distinct job states. Preview disk needs and confirm a download before contacting the registry. Show real bytes and total when provided. When cancelled, close the pull stream and check daemon state. Distinguish cancellation confirmed, stop requested with unknown daemon state, and completion before cancellation. Preserve resumable data where Ollama does so. Never delete cache files to force a stop. Explain disk, network, model, driver, and inference failures with a next action. Preserve completed trials on cancellation or interruption.

## 4. Information Architecture and User Flows

| Screen | Default View | Details on Request |
| --- | --- | --- |
| Overview | Setup status, hardware summary, installed models, recent runs, next action. First visit opens guided setup when needed. | Driver and runtime details, probe source, and timestamps. |
| Model Finder | Purpose selector and fit-ordered list. Each row has one plain-language reason and a primary Download or Run action. | Model digest when installed, quantisation, capabilities, memory assumptions, source, download details, and matching local evidence. |
| Benchmark Lab | Model picker, preset, estimated work as trial count, and Run. Active jobs show stage, completed trials, and Cancel. | Context, caps, seed, temperature, repeat count, prompt import, cold mode, and scoring options. |
| Run Detail | Completion state, median latency, generation speed, trial counts, and a short interpretation. | Per-trial data, conditions, sensor coverage, errors, scoring evidence, and exports. Linked from Lab and History. |
| Compare | Select saved results, see comparability banner and aligned per-model metrics. | Per-workload breakdown, differences in settings, raw observations, and a shared-scale dot plot with median. |
| History | Recent complete and partial runs with filter, open, compare, and repeat actions. | Search by model or preset, status, storage info, and confirmed deletion. |
| Settings | Theme, runtime status, storage, catalogue refresh, and privacy settings. | Diagnostics with redaction, version information, and sensor support. |

Beginner: Launch → setup checklist → hardware detected → choose purpose → inspect fit → download → run Quick Check → read plain-language result → compare another model if needed.

Technical: Open Lab → select variants and preset → expand Advanced or import workload → review plan → run → inspect samples → pin comparable runs → export. Opening from Finder or rerunning a historical experiment sets up the same Lab screen.

If offline after setup, installed models and saved results remain navigable. Download-required actions explain when they need network access. Empty pages lead to a single relevant next action. Unknown hardware leaves the feature usable with conservative guidance.

## 5. UI Design System and Screen Plan

Use the local browser as one desktop-style window. At desktop width, a 220 px navigation rail and a quiet main column carry the shell. Below 900 px, collapse navigation into a labelled menu and stack supporting panes. At 320 px, allow wide metric tables to scroll inside their own region. Keep visible labels and a single primary action per screen state.

| Token | Light | Dark |
| --- | --- | --- |
| Page / Surface | `#F7F7F5` / `#FFFFFF` | `#151618` / `#1C1E21` |
| Text / Muted | `#202124` / `#555D66` | `#F2F3F5` / `#ADB4BE` |
| Accent | `#176B70` | `#79D5CE` |
| Divider | `#DDDFE2` | `#363A42` |

Use Manrope at 15–16 px for body and controls, tabular figures for metrics, and Instrument Serif sparingly for page titles at 28–36 px. Bundle only required font files and use system fallbacks. Use a 4 px spacing base, 12–24 px internal padding, 12–14 px primary control radius and 20 px grouped surfaces, and restrained shadows on floating layers. Follow OS theme by default with Light and Dark overrides. Verify text and chart contrast in both themes. Use meaningful status text with icons or shapes as secondary cues.

Components: navigation, status row, setup checklist, model list, form fields, disclosure, progress row, result summary, metric table, sample plot, error callout, and confirmation dialog. Favor native controls and semantic tables. Give charts an equivalent data table. Support keyboard navigation, skip link, focus return, screen reader progress messages at meaningful milestones, and reduced motion. Keep job state visible during navigation; show status changes inline.

Interaction states cover loading, empty, available, unavailable, blocked, queued, running, cancel requested, cancelled, success, interrupted, and failed with recovery. Use determinate progress only with a known total. Show explanatory text beside unavailable metrics. Add only a short transition for panel changes and respect reduced motion.

## 6. Benchmark and Recommendation Methodology

**Protocol.** Version prompt sets and scoring rules. Record actual prompt order and content hash, template or model metadata, model tag and digest, quantisation, runtime and app versions, machine capability and sensor snapshots, requested and effective settings, seed support, load state, thermal and concurrency notes, native timing fields, and stop reason. Warn on context truncation where detectable. Flag unknown values. If a tag changes digest mid-experiment, flag the run and exclude affected trials from comparable summaries. Re-run by resolving the recorded digest where possible or asking to accept a changed variant.

Predefine prompt order, output limits, warm-up policy and run categories. Pair comparisons by prompt and repetition. Alternate model order by planned block when appropriate to reduce drift. Rewarm after switches and report the ordering. Serialise LILab jobs and flag detectable external work without claiming system isolation. Quick Check uses one warm-up and three measured trials per prompt. Report all samples with median and range; show IQR when at least five valid trials are available. Failed trials remain visible and have no latency contribution to successful-trial summaries. Make small samples and missing pairs explicit. Never infer statistical significance from an exploratory run.

**Load States.** Warm-up trials prepare the model and appear separately. For warm trials, confirm residency and state whether prompt cache reuse is possible. If reuse cannot be isolated, describe the result as observed repeat-prompt performance. For cold trials, request unload, verify absence with the running-models API, then run and record residency evidence. Label this as model cold with OS cache uncontrolled. Use Unknown when the check fails. Exclude verification calls from timed inference.

**Metric Definitions.** Record monotonic time from request start to stream completion for elapsed latency. Time first non-empty streamed output separately and identify whether it was reasoning or visible answer. Present it as first output observed; label a TTFT proxy if the stream cannot prove token boundaries. Record first visible answer time separately where applicable. Keep client times apart from backend load, prompt processing and generation timings. Divide reported phase token counts by matching nonzero engine duration to show throughput; document cache semantics and disable rates when counters are ambiguous. Count output caps, early stops and failures. Record units, timing source, scope, sample count, and missing reason. GPU, CPU, RAM, VRAM and temperature are best-effort sampled measurements. Disclose scope and cadence, distinguish system and process sensors, and label peaks as observed samples. Measure collector overhead with telemetry on and off. Show Unavailable for unsupported sensors and omit power and energy claims in V1.

**Evaluation.** Use versioned exact-match and structured checks as named tasks, with explicit normalization, a score numerator and denominator, and failure examples. Show task-specific performance beside timing. Keep coding evaluation to safe checks of text or structured responses. Do not execute generated code. Add dataset origin and licence to each preset. Never fold unrelated tasks into one intelligence score.

**Recommendation Rules.** Estimate memory from weight size plus context-dependent KV cache and runtime overhead, with a reserve for OS and other apps. Use architecture data when available. With missing metadata, prefer a conservative range or unknown. Keep storage size and runtime memory separate. Assess available RAM and VRAM and plausible CPU or GPU placement. Full GPU fit, partial offload, and CPU fallback have different trade-offs. A variant is Compatible when the supported runtime, capabilities and conservative budget agree; Potentially Limited when fit is uncertain, requires lower context, or relies on fallback; Unsuitable when a known requirement cannot be met. Explain each reason. Show measured local results only when digest, hardware, workload and settings match or differences are clearly disclosed. Use estimates to order candidates by suitability for the chosen purpose, never as measured speed or task quality.

**Comparison Rules.** Compare like units and paired successful samples. Mark differences in task, model artefact, context, token cap, sampling, cache state, device placement, backend, and driver. Allow intended differences such as quantisation, but name them. Show deltas for interpretable paired metrics. Suppress them when settings, units, or missing data make the metric incomparable. Use a same-axis plot and accessible table. Distinguish observed metrics, estimates, and unavailable data throughout.

## 7. Phased Roadmap

1. **Preserve and Harden the Baseline.** Keep CLI behavior, fix bounded reads and transport, add schema validation and safe exports, document supported conditions. Gate on regression tests and fixture smoke.
2. **Build the Shared Runner and History.** Extract boundaries, add streaming metrics, preset versioning, failures, cancellation and SQLite. Gate on fixtures plus a live Ollama run, history recovery, and Windows timing and provenance checks.
3. **Build the App Shell and Benchmark Flow.** Apply the design tokens, wire Overview, Lab, Run Detail, History, Compare, Settings, and exports to the same runner. Gate on keyboard and responsive operation, persistence, and real-device comparison.
4. **Build Model Finder and Guided Setup.** Add probes, catalogue and fit rules, pull lifecycle, deep links into Lab, and launch flow. Gate on a terminal-free Windows walkthrough, real pull and interruption behavior, then offline reuse.
5. **Validate and Prepare V1.** Add task scoring and telemetry refinements, verify comparisons and exports, complete security and usability checks, then update README and support matrix with evidence.

The validation records document changes, test results, and outstanding risks.

## 8. Measurable Acceptance Criteria

| Area | Release Gate |
| --- | --- |
| Beginner Workflow | Two first-time users complete launch, GUI setup, purpose selection, local download, Quick Check, and result interpretation on the Windows reference machine without terminal entry or coaching. They can identify an estimate versus an observed measurement. |
| Technical Workflow | Run two installed model variants against the same versioned preset. Change context or output cap in a second run. Reopen results after restart and distinguish intentional changes from comparison limits. CLI and GUI share history. |
| Measurement Integrity | Controlled stream fixtures prove first-output timing, warm-up exclusion, unit conversion, and missing-value handling. Live Windows results show provenance and raw samples. Trial counts reconcile across history and exports. |
| Hardware and Fit | Windows reference system reports OS, CPU, RAM and detectable GPU and VRAM with sources. A missing driver or sensor shows Unknown or Unavailable. Fixture cases cover all three fit labels and the three placement modes without invented speeds. |
| Resilience | Missing model, stopped Ollama, low disk, failed pull, interrupted run, and uncertain cancellation each preserve a clear state and next action. An existing report is preserved unless the overwrite is confirmed. |
| Offline and Security | With external network blocked after setup, run installed models, compare, and export. Verify inputs and model output remain inert in UI and reports. Defensive checks cover loopback origin rules, transport, bounds, CSV safety, and explicitly confirmed destructive actions. |
| Accessibility | WCAG 2.2 AA target. Verify keyboard-only completion, focus and contrast in both themes, Windows screen reader checks, 200% zoom, and usable layouts from 320 px through desktop widths. |
| Reports and Platforms | JSON, CSV, and offline HTML contain compatible run metadata, measurement units, limits and raw samples. Hosted CI passes on Windows, Linux and macOS. Publish runtime and hardware support based on smoke results for each OS. |

## 9. Testing and Validation Strategy

Use existing `unittest` and the current CI matrix as the base. Add specific tests for settings, metric formulas, recommendation boundaries, database migration and recovery, and report contracts. Drive app integration and CLI through a deterministic loopback service with stream fragments, state transitions, error responses, and cancellation. Keep generated fixture timings out of example benchmark results. Add a small browser flow suite for setup, keyboard interaction, Finder-to-Lab handoff, history and comparison in both themes. Use the actual Windows reference machine for Ollama install, GPU behaviour, cold/warm semantics, download cancellation, and disconnect tests. Test Linux and macOS with real smoke runs when access exists and publish exactly what was verified. A mock or a green CI matrix does not establish real GPU support.

Capacity and privacy validation: test large permitted prompt sets and partial jobs, check resource limits, measure sampler impact, review shareable exports for unnecessary identifiers, and verify that online activity is limited to explicit setup, pull, or refresh. Use the existing Codifier pattern of a quick start, offline reports, actionable errors and an explicit support page.

## Development Checkpoints

The prototype was recorded at `e718557`. Phase 1 hardened local execution. Phase 2 added persistent trial history and verified the runner against a real Linux CPU service. Phase 3 added the browser workspace and recovered partial runs after interruption. Phase 4 extended the workflow with guided setup, model downloads, and a Windows launcher. Windows device and disconnected-network verification remain separate release checks.

## Related Records

- [Browser Design Record](../design/PHASE-3.md)
- [Benchmark Variability and Open Limits](../validation/BENCHMARK-VARIABILITY.md)
- [Windows Validation](../WINDOWS-VALIDATION.md)
- [Product Records Index](../INDEX.md)
