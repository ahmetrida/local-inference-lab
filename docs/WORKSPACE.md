# Browser Workspace

Install Ollama and at least one local model. In a Python environment for this checkout, install the optional web dependencies and start the app:

```sh
python -m pip install ".[web]"
localinferencelab serve
```

Open [LocalInferenceLab](http://127.0.0.1:8765/) in a browser. Use Ctrl+C in the server terminal to stop it. This phase provides a local browser workspace. The graphical dependency setup and native launcher remain planned.

- **Overview and Model Finder.** See the Ollama connection and installed models. Start a benchmark from a model. Catalogue recommendations and downloads are Phase 4 features.
- **Benchmark Lab.** Run Quick Check V1 or import a JSON array of prompts. Expand Advanced Settings for context, caps and repeats. Inspect saved trial progress and request cancellation.
- **History and Run Detail.** Reopen a run. Inspect metrics, raw trials, settings and limits. Download HTML, JSON or CSV. Deletion needs explicit confirmation.
- **Compare.** Pair saved runs by prompt and repeat. Cases with incompatible conditions display the reason a delta is unavailable.
- **Settings.** Switch themes in the toolbar. The browser stores only the theme choice. SQLite history omits raw prompt and answer text.

The service binds to IPv4 loopback and checks the exact Host. Mutations require a same-origin request and a session token. The CLI and browser share the default database and job lease. A separate database can be selected with `localinferencelab --history-db PATH serve`. Do not expose the loopback service through a reverse proxy or remote port forward.

See the [Live CPU Validation](validation/WORKSPACE-VALIDATION.md). Use the [Windows Validation Steps](WINDOWS-VALIDATION.md) to validate an actual RTX run and external network isolation. CI and cloud CPU results do not satisfy either release gate.
