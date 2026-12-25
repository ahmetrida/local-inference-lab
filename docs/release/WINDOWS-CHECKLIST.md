# Windows v1.0 Release Candidate Test Guide

Use a physical Windows x64 PC with an Ollama-supported GPU. Set aside about an hour, plus download time. Start online and set up once. Use the same extracted folder for the offline test. Save results in the [Windows Results Form](WINDOWS-RESULTS.md).

Before starting, stop any older LILab workspace from its original launcher. The new launcher can reuse a workspace already running on port 8765. Use a fresh standard Windows account for the setup walkthrough. Record the ZIP name and SHA-256 from the supplied checksum file. To check the actual download, open PowerShell in its folder and run `Get-FileHash .\LocalInferenceLab-v1.0.0-rc.1-Windows-x64.zip -Algorithm SHA256`. The hash should match. This optional check is separate from the terminal-free walkthrough.

## A. Install and Open

1. Right-click the ZIP and choose **Extract All**. Open the extracted folder and double-click **Launch LocalInferenceLab.exe**. The launcher is unsigned. If Windows or an organisation policy blocks the trusted candidate, record **Blocked**.
2. If the launcher asks for Python, follow the installer link. Install Python 3.11 or newer with Tcl/Tk, then reopen the launcher. Confirm app dependency installation and wait for the browser to open the workspace on `127.0.0.1:8765`.
3. Open **Guided Setup**. If Ollama is missing, choose **Get Ollama**, install it, and start it from the Windows Start menu. Return to the browser and choose **Check Again**. CPU and memory should appear. An unsupported reading should say **Unavailable** or **Unknown**.
4. Open **Model Finder**. Choose **Everyday** and download a small model such as `smollm2:135m`. Wait for **Installed**. Open **Quick Check** for the model, then choose **Run Benchmark**. In the result, point out one measured value and one Finder memory estimate. Repeat this walkthrough with a second first-time tester using a fresh profile or computer. Keep both walkthroughs terminal-free and uncoached.

## B. Check GPU Use and Measurements

1. Start **Quick Check V1** with the defaults. Expect 3 warm-ups and 9 measured trials across 3 prompts when the run completes without failures. In **Run Detail**, check the Ollama version, settings, model digest if available, units and raw trials. First output should fall between zero and elapsed time where both are available.
2. Open **Benchmark Lab → Advanced Settings**. Set **Measured Repeats** to `12` and start another run so there is time to observe the GPU. Press **Ctrl+Shift+Esc** to open Task Manager. In **Processes**, right-click the table header and enable **GPU** and **GPU Engine** if hidden. Look for an Ollama process using a GPU engine while trials are running. If needed, open a separate PowerShell window and run `ollama ps` during the run. The matching model row should report some GPU use in **PROCESSOR**. A CPU-only run or a hardware inventory reading cannot pass this check. Record only **GPU**, **Mixed**, **CPU Only**, or **Unconfirmed** in the form.
3. Run **Exact Check V1** with one measured repeat. In **Advanced Settings**, enable **Add one unloaded-model trial per prompt** and **Observe Ollama allocations after the trials**. Expect 3 unloaded trials, 3 warm-ups, and 3 measured trials if the run completes. Warm-ups and unloaded trials are separate from regular measurements. The Windows file cache stays intact. A missing runtime snapshot may appear as **Unavailable**.

## C. Work Offline and Export

1. While online, install a second small local model such as `qwen2.5:0.5b`. Disable [Ollama Cloud Features](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features) and restart Ollama. With the workspace idle, choose **Stop Workspace** in the launcher. Turn off Wi-Fi, unplug Ethernet, and disconnect any VPN or hotspot. Leave Ollama running locally.
2. Double-click the same launcher again. There should be no dependency prompt. Run Quick Check against both installed models with the same settings. After both runs, stop the workspace and reopen it while still disconnected. **History** should still show both results.
3. Open **Compare**, choose both runs, and select **Compare**. Confirm that completed repeats pair by prompt. Small samples and different token counts or stop reasons can block deltas. Run one model again with **Context Length** set explicitly to `1024`, then compare with its earlier result. The changed condition should appear and paired deltas should be withheld.
4. Open a saved result. Select each export link in turn: **JSON**, **CSV**, and **HTML**. Open JSON and CSV in Notepad and HTML in the browser while still offline. Match the count of saved trials and a raw elapsed value across the exports. JSON uses `elapsed_ns` and CSV has an `elapsed_ns` column. HTML labels the unit in its Samples table. Default exports should omit device details, exact timestamps, and answer text. Keep raw exports private.

## D. Cancel and Recover

1. Reconnect. In Finder start a download for another reviewed model that is not installed. While it is still active, select **Request Cancellation**. Wait for **Stopped Waiting** and reload. The status should remain visible. Ollama may retain downloaded layers. If the pull finished first, record **Blocked** and try with a different uninstalled model when practical.
2. In **Benchmark Lab → Advanced Settings**, set **Measured Repeats** to `20` and **Output Token Limit** to `512`. Start a Quick Check. After at least one trial is saved, select **Request Cancellation**. Open **History**, reopen the result, and confirm **Cancelled** and the saved trials. Start another run to show the app recovered.
3. While idle, stop Ollama from Windows. Confirm that the workspace explains how to recover. Restart Ollama, then use **Check Again** in Guided Setup. For abrupt interruption, use [Windows CLI Diagnostics](../WINDOWS-VALIDATION.md) if comfortable identifying the test process. Confirm that the interrupted run retains any saved trials after the lease expires.

## E. Use the Keyboard and Narrator

1. Use **Tab**, **Shift+Tab**, **Enter**, and **Space** to move through setup, Finder, Lab, History, Compare and the export links. Check that focus is visible, the skip link jumps to the content, and the comparison table can be reached and scrolled with the keyboard.
2. Use the browser's zoom menu to select **200%**. Repeat the main actions in light and dark themes. Check that labels, errors and controls remain visible. Wide tables may scroll inside their own region.
3. Press **Windows+Ctrl+Enter** to start Narrator. Check that it reads labels, job progress, errors and cancellation status. In a results table, check that it announces column headers. Use the same shortcut to turn Narrator off.

Record each outcome as **Pass**, **Fail**, or **Blocked** with a short note. Include repeated measurement counts and placement evidence in private notes. Share only anonymised outcomes. Keep raw logs, exports, account names, paths, and exact device details private.
