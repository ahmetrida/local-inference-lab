# Phase 4 Validation

## Automated Coverage

The local suite passed 41 tests. Targeted fixtures covered browser recovery and partial-run handling, local hardware fit with missing sensors, a changed manifest, explicit download confirmation, cancellation, persistence after restart, and blocking a browser benchmark during a download. Fixtures do not establish GPU performance or network isolation.

## Real Linux Browser and Ollama

Chromium used the loopback workspace with Ollama 0.40.25. It opened Guided Setup and Model Finder, confirmed a real download of `qwen2.5:0.5b`, and observed the reviewed digest registered locally. A Quick Check from that download completed six trials, three measured, and the JSON export omitted answer text. The shortened workload was a functional check, not a benchmark for comparing model speed.

A second real pull reached observed layer progress. The browser requested cancellation, showed **Stopped Waiting**, and displayed the same state on reload. This confirms that LILab closed its request and preserved the outcome. It does not establish when Ollama stopped work.

## Windows Bundle and Release Gates

The checked bundle contained an x64 Windows GUI executable, app source and setup instructions. It excluded model weights, databases and private keys. The hosted Windows launcher job checks the native entry point and Win32 dependencies separately.

A clean-profile first launch, physical Windows RTX inference, and an end-to-end run with external networking disconnected remain release checks. Follow [Graphical Setup](../GRAPHICAL-SETUP.md) and [Windows Validation](../WINDOWS-VALIDATION.md). The Linux checks used a real daemon but did not disconnect the host's network.
