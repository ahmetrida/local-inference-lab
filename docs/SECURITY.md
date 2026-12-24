# Security

## Trust Boundaries

Prompt files and model responses are untrusted. The CLI sends prompts only to the local Ollama address. It never executes generated text. Reports escape HTML content. The response body is capped at 8 MiB. Prompt files are capped at 1 MiB, 100 prompts, and 16000 characters per prompt.

## Known Limits

Ollama and downloaded models are separate software and assets. Install them from trusted sources and review their licenses. Keep the local Ollama service bound to a trusted interface. Reports may include sensitive prompts or responses. CSV omits response text; JSON includes it. This MVP has no code execution or plugin loading.

## Reporting

Use private vulnerability reporting if available. Avoid posting exploit details in public issues.
