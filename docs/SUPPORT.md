# Support and Release Validation

| Area | Evidence | Release Status |
| --- | --- | --- |
| Python CLI and browser workflow | Fixture suite on Linux, macOS, and hosted Windows. | Automated coverage. |
| Local Ollama on Linux CPU | Live run, downloads, cancellation, persisted history, comparison, and browser export. | Verified for the tested workflows. |
| Windows x64 launcher | Native executable check and installation from the extracted bundle on hosted Windows. | Clean-profile graphical walkthrough pending. |
| Windows NVIDIA inference | OS-specific inventory and runtime fixtures. | Physical device test pending. |
| Reuse with external networking disconnected | Live Ollama inference and all run export formats on Linux with loopback as the only network interface. | Physical Windows disconnected-network test pending. |
| Accessibility | Keyboard navigation, contrast checks, and narrow browser layouts. | Windows screen-reader and complete zoom and usability checks pending. |

A concurrent process can change available memory, runtime residency, or device load. Unloaded-model timings leave the OS file cache in place. Ollama allocation snapshots cannot establish placement for every trial. Power measurements and vendor-independent GPU sensing are unavailable. Exact Check V1 measures only its fixed prompts.

Use the [Windows v1.0 Checklist](release/WINDOWS-CHECKLIST.md) for the open device checks. Keep identifiable device and account data out of public reports.
