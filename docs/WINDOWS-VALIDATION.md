# Windows Phase 2 Validation

Reference system: a Windows x64 test system with a supported NVIDIA GPU. These are manual acceptance steps. Fixture tests do not verify the GPU, hardware performance, or the Windows runtime.

## Setup

Open PowerShell in the repository. Use a new history database so existing data stays untouched. Install Python 3.11+ and Ollama, disable Ollama cloud features, and restart Ollama. Download a small local model before testing offline.

```powershell
git status --short --branch
git rev-parse HEAD
py -3 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install .
& $python -m unittest discover -s tests -v
ollama --version
ollama pull smollm2:135m
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
$lab = ".\.venv\Scripts\localinferencelab.exe"
$validation = Join-Path $env:TEMP ("lilab-validation-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $validation | Out-Null
$db = Join-Path $validation "history.sqlite3"
& $lab models
```

## Live Run and Provenance

Disconnect Wi-Fi or Ethernet after setup, leaving loopback available. Run the preset, reopen it from a new process, inspect GPU placement independently, and export again.

```powershell
$json = Join-Path $validation "run.json"
$run = & $lab --history-db $db run --model smollm2:135m --preset quick-check-v1 --context-length 2048 --output $json | ConvertFrom-Json
$run
if ($run.status -ne "complete") { throw "Benchmark did not complete" }
$result = & $lab --history-db $db history show $run.run_id | ConvertFrom-Json
$result | Select-Object platform, hardware, application_version, protocol_version, engine_version, model, model_digest, model_identity, quantization, preset, median_elapsed_seconds, successful_measured_trials
$result.samples | Format-Table prompt_index, repeat, warmup, status, first_output_ns, first_answer_ns, elapsed_ns, generation_tokens_per_second
ollama ps
& $lab --history-db $db history export $run.run_id --output (Join-Path $validation "reopened.html")
```

Expect twelve trial rows and nine measured successes. Confirm the Windows platform, Ollama version, digest, exact preset and requested context. Where first output and answer timing are present, check that the values are nonnegative and no later than elapsed time. Open the exported HTML offline. Use the `PROCESSOR` column of `ollama ps` as observed placement evidence. Keep driver, hardware, and other identifying details in private lab notes. Publish only pass/fail results and anonymised conditions. Phase 2 does not record device placement in a run.

## Cancellation and Recovery

Run `& $lab --history-db $db run --model smollm2:135m --preset quick-check-v1 --repeats 20` in one terminal. While it is running, list the newest run from another terminal using the same paths, then request cancellation:

```powershell
$active = (& $lab --history-db $db history list --limit 1 | ConvertFrom-Json)[0]
& $lab --history-db $db history cancel $active.run_id
& $lab --history-db $db history show $active.run_id
```

Wait for the first terminal to exit, then confirm status `cancelled` and check that any completed trials remain. If the model finished first, rerun with a longer output cap or a slower local model. Retry after the daemon has settled if it is still completing a cancelled request.

To test abrupt recovery, use the same test database and stop only the child created here.

```powershell
$dbArg = '"{0}"' -f $db
$child = Start-Process -FilePath (Resolve-Path $lab).Path -ArgumentList @(
    "--history-db", $dbArg, "run", "--model", "smollm2:135m",
    "--preset", "quick-check-v1", "--repeats", "20", "--output-tokens", "2048"
) -NoNewWindow -PassThru
$until = [DateTime]::UtcNow.AddSeconds(30)
do {
    Start-Sleep -Milliseconds 250
    $crashRun = & $lab --history-db $db history list --limit 1 | ConvertFrom-Json | Select-Object -First 1
    $child.Refresh()
} until ($crashRun.status -eq "running" -or $child.HasExited -or [DateTime]::UtcNow -ge $until)
if ($child.HasExited -or $crashRun.status -ne "running") { throw "No active validation run" }
Stop-Process -InputObject $child
Start-Sleep -Seconds 46
& $lab --history-db $db history show $crashRun.run_id
```

Expect `interrupted` with any previously committed trials. Start another Quick Check to confirm the lease is free. Record observed statuses, hardware, and Git commit.

## Terminal-Free Phase 4 Release Check

1. In a clean Windows x64 user profile, use the [Windows Launcher](GRAPHICAL-SETUP.md). Install missing dependencies graphically. Verify setup can detect CPU, system memory and the NVIDIA VRAM reading where available.
2. Pick a catalogue model, observe a real download, then run Quick Check from Finder. In the separate terminal validation above, record driver and observed GPU placement. A reported GPU sensor alone does not establish GPU inference.
3. Start another download and cancel while it is active. Check that the browser shows Stop Requested or Stopped Waiting and explains Ollama's remaining work or retained layers. Reload Finder to see the saved outcome.
4. Finish setup, close the app, disable Wi-Fi and Ethernet, and double-click the launcher again. Open an installed model, benchmark, reopen history and export. Record the actual networking conditions. The launcher executable smoke on hosted Windows does not satisfy the GPU or disconnected-network release checks.


## Reproducibility Checks

- Run **Exact Check V1** with at least one measured repeat. Warm-ups do not count toward the exact-answer score. Inspect the correctness counts and verify that exports omit hardware detail and, by default, answer text.
- Enable the unloaded-model trial and runtime observation in Advanced Settings. Confirm unloaded trials are separate from regular repeats and that a missing backend observation is shown as unavailable. Do not infer a system cold start or continuous GPU placement.
- Reopen two saved runs and inspect their matched repeat counts. Changing context or the load policy should withhold the comparison delta.
