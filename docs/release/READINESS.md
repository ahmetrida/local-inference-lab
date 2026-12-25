# v1.0 Release Candidate Readiness

Physical Windows validation is pending for `v1.0.0-rc.1`. Record outcomes in the [Windows Results Form](WINDOWS-RESULTS.md).

## Passed Checks

- The candidate passed 49 local tests. Hosted CI ran fixture tests on Windows, Linux, and macOS. The Windows job ran the native launcher self-test and installed the extracted app.
- Real Ollama 0.40.25 ran on a Linux CPU with loopback as its only network interface. Chromium completed Exact Check V1 and saved three unloaded trials, three warm-ups and three scored repeats. The keyboard skip link and 320 px dark layout passed. No external browser requests were observed.
- The CLI reopened a legacy run and a new run from SQLite. JSON kept schema version 1. CSV retained the existing column order and nanosecond values. Standalone HTML contained run conditions and a restrictive content policy. Default exports omitted host details and answer text.
- Offline CLI comparison used two real models and three measured repeats per prompt. Matching first-answer timings paired. Changing the requested context suppressed elapsed-time deltas. Output token counts and stop reasons still constrain elapsed-time comparisons.
- The Windows ZIP passed file inventory, integrity and native x64 executable checks. The extracted app installed in a fresh Linux Python environment with its templates, scripts and fonts intact. Hosted Windows installation and the physical first-run walkthrough are separate checks.
- The tested Python dependencies passed `pip check`. The advisory scan found no known vulnerabilities in those versions. Export fixtures cover private model identities, unknown fields, CSV formula neutralisation, and escaped HTML.
- Chromium checked eight views in both themes at a 640 CSS-pixel viewport, equivalent in width to a 1,280-pixel window at 200% zoom. Keyboard focus, skip links, and keyboard access to the comparison table passed. Windows zoom and Narrator checks remain open.

## Remaining Release Gates

- Run the full [Windows v1.0 Checklist](WINDOWS-CHECKLIST.md). It covers clean-profile, terminal-free setup by two first-time testers, real GPU placement, download and benchmark cancellation, recovery, history and report exports with Windows disconnected.
- Complete Windows keyboard, 200% zoom, contrast and Narrator checks in both themes. Save anonymised results and address any blocking defects.
- Capture repeated Windows measurements under stable conditions. Report trial counts, placement evidence, variance and unavailable observations. Keep exact device details and raw diagnostics private.

## Known Limits

First output is a client-side stream observation that can include reasoning text. It is a proxy for first-token latency. The unloaded trial clears Ollama residency for the selected model while leaving OS file caches in place. Allocation snapshots are sampled after the run. Continuous device placement, per-trial resource sampling and energy measurements are unavailable. Model Finder estimates memory fit. Exact Check V1 scores its fixed prompts only.

The GUI runs one model per experiment and compares saved runs. Run each variant in a separate experiment. Real macOS inference remains unverified. Windows launcher builds are unsigned during development. Dependency installation and first model download require internet access. Stop an older workspace before opening this candidate because the launcher can reuse a running workspace. See [Security and Privacy](../SECURITY.md) for the local trust boundary and export rules.
