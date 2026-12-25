# Model Download and Launcher Validation

## Automated Coverage

The test suite passed 41 tests on the build used for this record. Fixtures covered partial runs, missing sensors, changed manifests, download consent, cancellation, recovery, and benchmarks requested during a download.

## Real Linux Browser and Ollama

Chromium used the loopback workspace with Ollama 0.40.25. It opened Guided Setup and Model Finder, confirmed a real download of `qwen2.5:0.5b`, and observed the reviewed digest registered locally. A Quick Check from that download completed six trials, three measured, and the JSON export omitted answer text. The shortened workload was a functional check, not a benchmark for comparing model speed.

A second real pull reached observed layer progress. The browser requested cancellation, showed **Stopped Waiting**, and displayed the same state on reload. This confirms that LILab closed its request and preserved the outcome. It does not establish when Ollama stopped work.

## Windows Bundle and Release Gates

The checked bundle contained an x64 Windows GUI executable, app source and setup instructions. It excluded model weights, databases and private keys. The hosted Windows launcher job checks the native entry point and Win32 dependencies separately.

The Linux download checks ran with network access. The [Windows v1.0 Checklist](../release/WINDOWS-CHECKLIST.md) covers a clean-profile first launch, actual GPU inference, and offline operation after setup.
