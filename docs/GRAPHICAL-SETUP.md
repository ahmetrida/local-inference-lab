# Graphical Setup and App Lifecycle

This defines the later GUI acceptance path. Phase 1 remains a CLI release milestone. Present screen designs covering setup, main navigation, Finder, Lab, results, compare, history, settings, and recovery for approval before major frontend work.

| State | Windows V1 Flow |
| --- | --- |
| First Launch | Double-click a launcher in the release folder. Check prerequisites and show status in a window. If Python or Ollama is missing, open the official graphical installer on request. Recheck after installation. |
| Dependencies | Install app dependencies into an app-owned environment from pinned release requirements. Explain any first-time download and ask before starting it. Show progress and retry. Run offline after setup. |
| Startup | Start or reuse a healthy local LILab instance and open the browser to the exact loopback URL. If Ollama is stopped, offer to open the installed app and recheck. A second launch opens the existing session. |
| In Use | Show live job state. Closing the browser tab leaves the job and server running. An explicit Quit action remains easy to find. |
| Shutdown | If work is active, offer to keep running or request cancellation and quit. Persist completed trials and the final status before closing the server. Leave Ollama running for other applications. |
| Recovery | Detect a stale LILab instance and reopen the latest saved state. Mark abandoned jobs Interrupted. Offer Retry or View Diagnostics for startup failures. Redact prompt and output text from diagnostics. |

A Windows-native bootstrap must work before Python is present. Prototype the installer handoff, dependency recovery, and single-instance behavior before locking in its implementation. Test from a clean Windows profile without terminal entry. The launcher stays separate from the Python runtime services, so supported macOS and Linux launch paths can reuse the app.
