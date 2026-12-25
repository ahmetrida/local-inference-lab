# Graphical Setup and App Lifecycle

## Windows x64 Launcher

1. Download the `lilab-windows-x64` ZIP from a passing Windows launcher workflow. Extract the whole ZIP into a local folder.
2. Double-click **Launch LocalInferenceLab.exe**. If Python is missing, the launcher can open the official installer page. Install Python 3.11 or newer with Tcl/Tk, then reopen the launcher.
3. Confirm app dependency installation on first launch. This installs into the current Windows account and requires internet access. The launcher opens the browser when the local service answers its health check.
4. Open **Guided Setup**. If Ollama is missing, use **Get Ollama**, finish its graphical installer, and start Ollama from Windows. Return to LILab and select **Check Again**.
5. Open **Model Finder**, choose a purpose, and confirm a model download. When Ollama confirms the reviewed digest, select **Run Quick Check**. Results stay in **History**.

The bundle contains the native launcher and app source. It does not contain Python, Ollama, or model weights. The launcher is unsigned during development. Use the bundle from the project or the checked build. Follow Windows and organisation policy if Windows blocks an unsigned executable.

## Offline Use

Before going offline, install a model, disable [Ollama Cloud Features](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features), and restart Ollama. With the local service running, the launcher can run installed models, reopen history, compare results, and export reports. The workspace serves its fonts locally.

## Startup, Shutdown, Recovery

- The launcher uses a per-user runtime. Reopening reuses a healthy service on `127.0.0.1:8765`. It does not attach to an unrelated server that fails the health check. A port conflict produces a startup error.
- Closing the browser tab leaves the local service running. **Stop Workspace** stops a service started by this launcher when no task is active. Cancel an active task in the browser or wait for it, then stop the service.
- Reopening recovers saved experiments through SQLite. Interrupted downloads remain visible in Finder. Ollama may retain layers for a later retry.
- Model downloads need network access and may resume within Ollama. Cancel closes the workspace request. The UI does not claim Ollama stopped all work or deleted downloaded layers.

See the [Windows v1.0 Checklist](release/WINDOWS-CHECKLIST.md) for physical GPU, offline and accessibility checks. The hosted launcher smoke verifies the Windows executable entry point and Win32 dependencies. A separate clean-profile test covers first launch.
