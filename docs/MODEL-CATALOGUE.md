# Model Catalogue Policy

The Phase 1 CLI reads installed tags from the local Ollama API. The downloadable catalogue and recommendations are planned Model Finder features.

## Sources and Evidence

Use the official Ollama Library for downloadable names, tags, supported variants, listed download sizes, and distribution status. Use installed Ollama metadata for the exact local digest, installed size, format, quantisation, and reported runtime capabilities. Use an upstream model card from the publishing organisation for architecture, declared use, licences, and limitations. Record a source URL and review date for each capability. Only associate upstream claims with a variant when its lineage is established.

Show capability claims as Published, Runtime Reported, Observed Locally, or Unknown. Publisher guidance may help match a purpose. It does not establish task quality for an Ollama variant. Only a matched local benchmark or evaluation can support local performance or task results. Keep downloadable size, weight size, estimated RAM and VRAM, and measured memory separate.

Sources: [Ollama Library](https://ollama.com/library) · [Installed Models](https://docs.ollama.com/api/tags) · [Model Details](https://docs.ollama.com/api-reference/show-model-details)

## Update Procedure

Bundle a versioned, read-only JSON snapshot with releases. For each record, track the registry tag, known digest if available, source references, date reviewed, expected size or range, licence, compatible runtime features, provenance, and review state. Maintainers verify official registry and publisher records, review the diff, validate the schema and URLs, and publish with release notes. Never include executable code or arbitrary download endpoints in entries.

Support manual online refresh from an official project release endpoint in Finder once implemented. Validate size, schema, version, and source domain before promotion. Keep the last valid snapshot on refresh failure. Pull only a user-selected and confirmed Ollama tag through the local daemon. Reconcile its actual digest and metadata after install.

## Stale and Missing Metadata

Show the last verified date. Mark catalogue entries stale after 30 days from last verification. Stale entries may be browsed offline. Recheck the tag and its available metadata before a new pull. Treat previously listed sizes and capabilities as unverified when the variant changes or sources disagree. Mark missing values Unknown and disable an action if its tag is withdrawn or cannot be verified for download. Installed, locally verified variants remain usable without catalogue data. Local measurements stay attached to their original digest and conditions.
