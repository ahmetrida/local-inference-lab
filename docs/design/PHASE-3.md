# Phase 3 GUI Review

Status: The final Petrol Teal designs were approved and merged in [PR 1](https://github.com/ahmetrida/local-inference-lab/pull/1).

[Final Review Designs](phase-3-screens.html) · [Design Tokens](../../src/localinferencelab/workspace/static/tokens.css) · [Component Styles](../../src/localinferencelab/workspace/static/screens.css) · [Rejected First Draft](phase-3-v1-rejected.html)

The review contains Overview, Model Finder, Benchmark Lab and Run Detail in light and dark themes. The prior high-fidelity version remains in Git at `0ae6ef1`. It is a standalone design study with local font assets. It does not execute jobs, connect to Ollama, or store data. Run Detail uses sanitised observations from the [Linux CPU run](../validation/BENCHMARK-VARIABILITY.md). Recommendations and setup readiness are labelled examples.

## Review Decisions

- Keep the approved navigation and user flows. Use a 220 px desktop rail, a title bar with breadcrumbs and theme controls, and a calm main workspace. Open Run Detail from a recent or completed run.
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

Instrument Serif is reserved for page and feature headings. Manrope is used for navigation, body copy, controls and tabular metrics. Both are bundled as Latin WOFF2 with their [Instrument Serif](../../src/localinferencelab/workspace/static/instrument-serif-OFL.txt) and [Manrope](../../src/localinferencelab/workspace/static/manrope-OFL.txt) licences. Asset sources are Google Fonts.

Use neutral canvas and surface tokens with Petrol Teal (`#176B70` light, `#79D5CE` dark). The CSS uses a four-pixel spacing base, 12–14 px corners for primary controls, and 20 px corners for grouped surfaces. The component vocabulary is rail entry, toolbar, icon tile, primary and secondary buttons, status chip, grouped row, segmented purpose control, field, evidence disclosure, run summary, metric strip, and chart with a data table.

Keep a visible focus indicator, labelled controls and regions, accessible chart data, and keyboard-operable tabs. Below 880 px, the rail becomes a compact top row. At narrow widths, sections reflow and scale labels simplify. The final frontend still requires the approved WCAG AA, zoom, keyboard and runtime gates.

## Implemented Workspace

The loopback browser workspace shares the runner, lease, history, comparison service and reports. [Run the Workspace](../WORKSPACE.md). Phase 4 extends the same Model Finder with [catalogue recommendations](../MODEL-CATALOGUE.md) and a [Windows launcher](../GRAPHICAL-SETUP.md). Windows GPU and offline validation remain separate release gates.

## Review Validation

Chromium rendered all four screens in both themes at 1440 × 940. Its platform font inspection confirmed that the headings use the bundled Instrument Serif and that selected navigation and metrics use the bundled Manrope. Browser checks exercised theme switching, result tabs by keyboard, purpose and repeat controls, and 360 px layouts. The preview requested only its bundled assets. These checks validate the design study. Full accessibility and live-runtime validation belong to the implemented app.

For the final Petrol Teal pass, the tested text pairs reached at least 5.34:1 in Light and 6.99:1 in Dark. The translucent chart range reached 4.50:1 and 7.38:1. Chromium also checked that Run Detail opened from both Overview and Lab while staying out of permanent navigation.
