# Windows V1 Release Candidate Checklist

Use a physical Windows x64 computer with an Ollama-supported GPU. Start with a fresh standard Windows user profile and the Windows ZIP from passing CI. Keep logs, account and device names, paths, exact hardware details and raw exports in private notes. Record the bundle checksum, source commit, tester code, Pass or Fail for each check, and one short observation. Mark unavailable checks as Blocked.

## Install and Recover

- [ ] Extract the whole ZIP. Double-click **Launch LocalInferenceLab.exe**. Follow the graphical Python prompt and confirm dependency setup. Expect the browser to open the local workspace. Use no terminal commands for this walkthrough.
- [ ] Open **Guided Setup** before Ollama is running. Install or start Ollama through Windows. Select **Check Again**. Confirm that CPU and memory are detected and that missing GPU or VRAM readings say **Unavailable** or **Unknown**.
- [ ] Pick a purpose in **Model Finder**. Explain in plain words why one model is suggested and identify a memory estimate. Watch a real download reach completion and launch **Quick Check** from its result. Repeat the walkthrough with a second first-time tester without coaching.
- [ ] Close the tab and reopen the launcher. Confirm it reuses the service. When work is idle, select **Stop Workspace** in the launcher and reopen it. The history must still be visible. Stop Ollama from Windows, verify a clear next action in LILab, then restart Ollama and repeat **Check Again**.

## Verify GPU and Measurements

- [ ] During a measured run, find the active Ollama GPU engine in Windows Task Manager. Use `ollama ps` in a separate optional diagnostic terminal to confirm the model and its CPU/GPU placement while active. Record placement and driver privately. GPU detection or a single VRAM snapshot cannot prove inference placement.
- [ ] Run **Quick Check** at its defaults. Expect 3 warm-ups and 9 measured trials across 3 prompts when the run completes without failure. Check that first-output time, where available, is between zero and elapsed time. Inspect the units, model digest, quantisation, Ollama version, and requested settings.
- [ ] Run **Exact Check V1** with at least one measured repeat. Enable the unloaded-model and runtime observation options in **Advanced Settings**. Verify that unloaded trials and warm-ups are counted separately from measured repeats. An unloaded trial keeps the Windows file cache intact. An unavailable snapshot is expected when Ollama cannot report it.

## Benchmark Offline, Compare and Export

- [ ] After installing two small models, stop the workspace. Disconnect Wi-Fi, Ethernet and VPN. Keep loopback available. Reopen using the launcher. Run both installed models with the same preset and settings. The workspace must load without external assets.
- [ ] Restart the app while still offline. Reopen the saved results. Compare matching runs and check the number of paired repeats. Timing deltas require at least three eligible pairs per prompt. Different token counts or stop reasons may also block a delta. Repeat with a changed context length. Expect a clear condition difference and no paired delta.
- [ ] Export JSON, CSV and HTML from **Run Detail**. Check status and trial counts in all formats. Check raw timings and their units. Open HTML offline. Default exports should omit device details, exact timestamps, private model digests, custom prompt fingerprints and answer text. Keep raw local history private.

## Cancel and Resume

- [ ] While online, start another download and cancel before it completes. Confirm the status remains visible after reload. **Stopped Waiting** may mean Ollama retained layers or continued work. Retry when Ollama is ready.
- [ ] Start a long benchmark with more repeats. Wait for a completed trial, then cancel. Reopen the result after navigation and restart. Confirm a clear **Cancelled** result and retained trials. Start another benchmark to confirm recovery.
- [ ] On the clean test profile, end only the LILab workspace process during a separate test run. Wait about 45 seconds for the run lease to expire. Reopen the launcher and confirm **Interrupted**, prior committed trials and a clear retry path.

## Keyboard, Zoom and Narrator

- [ ] Complete setup, Finder, Lab and report access using Tab, Shift+Tab, Enter and Space. Check visible focus, the skip link and logical focus order. Check that comparison tables can be reached and scrolled with the keyboard.
- [ ] Repeat key actions in light and dark themes at 200% zoom. Check labels, errors, focus visibility and access to tables and controls. Colour alone must not convey status.
- [ ] With Windows Narrator, check labels, live job progress, errors, cancellation status and table headers. Record where a status or control cannot be understood or reached.

Keep the bundle checksum and the anonymised outcomes in the release evidence. Record any failure with its workflow step and a recovery result. See [Windows CLI Diagnostics](../WINDOWS-VALIDATION.md) for controlled timing and interruption checks.
