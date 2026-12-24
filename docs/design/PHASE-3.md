# Phase 3 GUI Review

Status: Revised high-fidelity designs awaiting approval. Major frontend work is paused.

[Revised Designs](phase-3-screens.html) · [Design Tokens](assets/tokens.css) · [Component Styles](assets/screens.css) · [Rejected First Draft](phase-3-v1-rejected.html)

The revised review contains Overview, Model Finder, Benchmark Lab and Run Detail in light and dark themes. It is a standalone design study with local font assets. It does not execute jobs, connect to Ollama, or store data. Run Detail uses sanitised observations from the [Linux CPU run](../validation/BENCHMARK-VARIABILITY.md). Recommendations and setup readiness are labelled examples.

## Review Decisions

- Keep the approved navigation and user flows. Use a 220 px desktop rail, a title bar with breadcrumbs and theme controls, and a calm main workspace.
- Overview opens with task selection and recent work. Finder uses purpose controls, fit evidence, and one next action for each recommendation. Lab pairs configuration with a legible trial plan. Run Detail gives measured metrics room, then reveals the raw evidence and conditions.
- Prefer grouped rows, restrained borders, and a small set of icon treatments. Keep actions labelled. Use consistent dark and light spacing and scale.
- Put per-prompt distributions ahead of leaderboard-style summaries. A shared baseline shows observed range and median. An equivalent data table and the individual trials remain available. Unknown causes and unavailable metrics are disclosed.

## Flow Map

| Screen | Primary Path | Recovery or Detail |
| --- | --- | --- |
| Overview | Continue setup, open Finder, or reopen a result. | Runtime and system readiness. |
| Setup | Verify Ollama, then choose a purpose in Finder. | Missing dependency, stopped service and retry. |
| Model Finder | Choose a purpose, inspect fit and open Lab. | Evidence, uncertainty, and later download states. |
| Benchmark Lab | Select model and workload, then run. | Advanced settings and an explicit trial count. |
| Active Run | See completed trials and cancel if needed. | Interrupted or failed trials remain in History. |
| Run Detail | Interpret results, compare or export. | Raw rows, requested settings, provenance and limits. |
| Compare | Bring two runs together by prompt and repeat. | Show why metrics or deltas are unavailable. |
| History | Reopen or compare a saved run. | Filters, empty state, and confirmed deletion. |
| Settings | Set theme and review privacy. | Local runtime diagnostics and redaction. |

The first four visual targets are the approval scope. Setup, active run, Compare, History and Settings retain the flow map and will adopt the approved system. Downloader and native launcher work remain in later phases.

## Tokens and Components

Instrument Serif is reserved for page and feature headings. Manrope is used for navigation, body copy, controls and tabular metrics. Both are bundled as Latin WOFF2 with their [Instrument Serif](assets/instrument-serif-OFL.txt) and [Manrope](assets/manrope-OFL.txt) licences. Asset sources are Google Fonts.

Use the approved canvas, surface, text and indigo accent tokens. The CSS adds semantic success and caution colors, a four-pixel spacing base, 8 px controls and 12 px grouped surfaces. The component vocabulary is rail entry, toolbar, icon tile, primary and secondary buttons, status chip, grouped row, segmented purpose control, field, evidence disclosure, run summary, metric strip, and chart with a data table.

Keep a visible focus indicator, labelled controls and regions, accessible chart data, and keyboard-operable tabs. Below 880 px, the rail becomes a compact top row. At narrow widths, sections reflow and scale labels simplify. The final frontend still requires the approved WCAG AA, zoom, keyboard and runtime gates.

## After Design Approval

Connect the approved system to the loopback browser shell in slices. Use the existing runner, lease, history, comparison service and reports. Complete mutation and origin checks before running the server. Verify keyboard and responsive paths, compare two actual runs, and record Windows hardware and offline checks separately.

## Review Validation

Chromium rendered all four screens in both themes at 1440 × 940. Its platform font inspection confirmed that the headings use the bundled Instrument Serif and that selected navigation and metrics use the bundled Manrope. Browser checks exercised theme switching, result tabs by keyboard, purpose and repeat controls, and 360 px layouts. The preview requested only its bundled assets. These checks validate the design study. Full accessibility and live-runtime validation belong to the implemented app.
