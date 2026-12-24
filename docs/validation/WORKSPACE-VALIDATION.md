# Browser Workspace Validation

## Automated Checks

The local suite passed 35 tests, including workspace fixtures for exact host validation, origin and session-token enforcement, confirmed deletion, escaped report content, all export formats, job submission, and active-run polling. Fixtures are not hardware measurements.

## Live CPU Checks

Chromium drove the loopback Waitress workspace against Ollama 0.40.25 on the Linux cloud CPU. Ollama reported 100% CPU placement and context 2048. The model was `smollm2:135m`, F16, digest prefix `9077fe9d2ae1`. The model identity matched before and after each run.

- Ran Quick Check V1 twice with context 2048 and an 8-token cap. Both runs saved twelve trials, nine measured. Reopened them from History and observed three matched repeat pairs for each prompt on Compare.
- Ran a separate short Quick Check with one measured repeat and a 2-token cap. Observed progress polling and automatic navigation to the saved result after six trials.
- Downloaded JSON from a saved run and confirmed that generated text was absent. Checked dark theme and a 360 px viewport. The browser requested no external assets.

The shortened settings support a workflow check. Do not use these runs as performance reference results. The [variability study](BENCHMARK-VARIABILITY.md) uses a different run with the standard output cap.

## Release Gates

The service was exercised on loopback with Ollama cloud inference disabled. Browser network requests remained local. The daemon was not tested with external networking disabled, and the Windows RTX hardware was not available. Follow the [Windows Validation Steps](../WINDOWS-VALIDATION.md) for both release gates.

## Recovery Regression Coverage

Browser submissions reserve a stable SQLite run ID before work starts. The targeted workspace tests simulate a lost Ollama connection before generation and after a completed trial, cancellation from an active job, navigation during a run, and a workspace restart with an expired lease. Saved trials and terminal explanations remain reachable from the original job URL. No Windows or GPU behavior is inferred from these fixtures.
