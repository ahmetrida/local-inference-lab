# v1.0 Validation Record

## Automated Tests

The local suite passed 47 tests on the build used for this run. Regression cases covered cancellation and recovery, reviewed downloads, unloaded-model trials, exact-answer scoring, paired comparisons, runtime observations, and export redaction. Hosted CI runs fixtures on Windows, Linux, and macOS. Its Windows launcher job also checks the executable and installs the extracted app.

## Live Linux Browser Run

A Chromium session used the loopback workspace and a local Ollama daemon on an anonymised Linux CPU host. Exact Check V1 ran with one measured repeat per prompt, a requested context of 512, and a 12-token cap. The run saved three unloaded-model trials, three warm-ups, and three measured repeats. It scored one of three exact answers correctly. Ollama reported context 512 and no VRAM allocation in the after-trial snapshot. The OS file cache was not cleared. These results validate the workflow and scoring path, not general model quality or latency stability.

The browser exported JSON without machine details or answer text. The keyboard skip link reached the main content, and the result page fit a 320 px viewport in dark mode. The browser contacted only the local workspace. The host network was not disconnected.

The [Release Candidate Readiness Record](../release/READINESS.md) adds an isolated Linux test with loopback as its only network interface, alongside export compatibility and comparison checks.

## Remaining Release Checks

- A clean-profile Windows launcher walkthrough with first-time users, including graphical setup and recovery.
- Physical Windows GPU inference with observed placement and private reproducibility notes.
- A disconnected-network run after setup, including local model execution, history, and export.
- Screen-reader, zoom, and usability validation on Windows.

See [Support](../SUPPORT.md) and the [Windows v1.0 Checklist](../release/WINDOWS-CHECKLIST.md). Publish anonymised evidence and keep device details, raw exports, and logs in private storage.
