# Security and Privacy

## Trust Boundaries

The CLI uses fixed HTTP routes on IPv4 loopback. It ignores environment proxies, rejects redirects and rejects cloud tags and entries with remote metadata. It cannot attest to the daemon's cloud settings or outbound traffic. Configure the daemon for local-only mode before relying on offline inference. Keep it on loopback. Validate the release with an actual daemon and external network blocked. [Ollama Cloud Settings](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)

Prompts and responses are untrusted. They never trigger commands, plugins, downloads, or filesystem operations. Prompt injection may change the generated answer. HTML escapes dynamic data and restricts content to inline styles and local markup. CSV quotes formula-like strings with a leading apostrophe. Responses and error bodies are excluded from error messages.

## Resource and File Limits

- Prompt input must be a regular file. Reads stop at 1 MiB plus one detection byte. A workload accepts up to 100 nonempty prompts of up to 16,000 characters, 20 measured repeats per prompt, and a 2,048 token output cap per request.
- Metadata and complete generation streams are capped at 8 MiB each. Each stream frame is capped at 256 KiB. Explicitly retained output text is capped at 8 MiB per experiment. The runner rejects malformed or incomplete responses.
- The request deadline defaults to 300 seconds and accepts 1–600. The experiment deadline defaults to 1,800 seconds and accepts 1–7,200. When either budget expires, the CLI stops waiting. Ollama may still be completing work. Failed and interrupted runs preserve recorded trials in SQLite. Use the run status to distinguish partial records.
- Preflight rejects available host RAM below 256 MiB where a reliable probe exists. Export preflight reserves disk space for trial data and optional output. These checks are safeguards. Available resources can change once a run starts, and this phase does not establish model fit.
- Reports are written to a temporary file in the destination folder, then published when complete. Existing files require `--overwrite`. Reject output symlinks and paths that identify the input. On POSIX the no-overwrite publication uses filesystem hard-link support. If the destination filesystem lacks it, use a supported local volume. Destination folders must be trusted.

## Retention, Deletion, and Export

SQLite history stores metadata, status, and trial metrics in the OS app data folder by default. Use `--history-db` to set a different private location. Input files stay where selected. Raw prompts are processed in memory and are not written to reports. Without `--include-output`, generated text is held only while processing the response and omitted from every report. With opt-in, generated answer text from each trial appears in JSON. HTML and CSV never contain prompt or output text. The opted-in file stays until manually deleted. Reports may expose platform, model identifiers, timings, and a prompt hash that can identify a known prompt set. Prototype JSON reports may contain generated text by default.

History retains metadata, results, preset identifiers, and hashes on-device until explicit deletion. Built-in presets are identifiable by version. A later release may offer separate opt-ins for locally retaining prompt and output text. Otherwise require the original file for reruns and verify its fingerprint. Future text retention defaults off. When enabled, default to 30 days with an explicit override. Purge expired text on startup and scheduled cleanup. Allow text deletion without deleting metrics. Current CLI run deletion requires `--yes`. Deleting a run removes its records from LILab. SQLite files, backups, crash remnants, exported files, Ollama logs, and OS caches may have separate lifecycles. Do not promise forensic erasure. All shareable reports omit text unless there is a separate export opt-in and provide a metadata review.

## Reporting

Use private vulnerability reporting if available. Keep sensitive prompts and diagnostic data out of public reports.
