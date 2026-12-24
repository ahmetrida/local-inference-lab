# Browser Design Record

The browser workspace uses the Petrol Teal design system.

[Design Study](phase-3-screens.html) · [Design Tokens](../../src/localinferencelab/workspace/static/tokens.css) · [Component Styles](../../src/localinferencelab/workspace/static/screens.css) · [Early Design Study](../history/DESIGN-STUDY-01.html)

The standalone design study shows Overview, Model Finder, Benchmark Lab, and Run Detail in both themes. It uses bundled fonts and sample states. Run Detail uses sanitised observations from the [Linux CPU Run](../validation/BENCHMARK-VARIABILITY.md).

## Interface Decisions

- A 220 px desktop rail holds shared navigation. The title bar contains breadcrumbs and theme controls. Run Detail opens from recent or completed runs.
- Overview opens with task selection and recent work. Finder uses purpose controls, fit evidence, and one next action for each recommendation. Lab pairs configuration with a legible trial plan. Run Detail gives measured metrics room, then reveals the raw evidence and conditions.
- Both themes use grouped rows, labelled actions, and the same spacing and type scale.
- Per-prompt charts show observed range and median on a shared baseline. Data tables and individual trials provide the underlying values. Missing results are labelled.

## Flow Map

| Screen | Primary Path | Recovery or Detail |
| --- | --- | --- |
| Overview | Continue setup, open Finder, or reopen a result. | Runtime and system readiness. |
| Setup | Verify Ollama, then choose a purpose in Finder. | Missing dependency, stopped service and retry. |
| Model Finder | Choose a purpose, inspect fit and open Lab. | Fit evidence, uncertainty, and download progress. |
| Benchmark Lab | Select model and workload, then run. | Advanced settings and an explicit trial count. |
| Active Run | See completed trials and cancel if needed. | Interrupted or failed trials remain in History. |
| Run Detail | Interpret results, compare or export. | Raw rows, requested settings, provenance and limits. |
| Compare | Bring two runs together by prompt and repeat. | Show why metrics or deltas are unavailable. |
| History | Reopen or compare a saved run. | Filters, empty state, and confirmed deletion. |
| Settings | Set theme and review privacy. | Local runtime diagnostics and redaction. |

## Tokens and Components

Instrument Serif is reserved for page and feature headings. Manrope is used for navigation, body copy, controls and tabular metrics. Both are bundled as Latin WOFF2 with their [Instrument Serif](../../src/localinferencelab/workspace/static/instrument-serif-OFL.txt) and [Manrope](../../src/localinferencelab/workspace/static/manrope-OFL.txt) licences. Asset sources are Google Fonts.

Use neutral canvas and surface tokens with Petrol Teal (`#176B70` light, `#79D5CE` dark). The CSS uses a four-pixel spacing base, 12–14 px corners for primary controls, and 20 px corners for grouped surfaces. The component vocabulary is rail entry, toolbar, icon tile, primary and secondary buttons, status chip, grouped row, segmented purpose control, field, evidence disclosure, run summary, metric strip, and chart with a data table.

Keep a visible focus indicator, labelled controls and regions, accessible chart data, and keyboard-operable tabs. Below 880 px, the rail becomes a compact top row. At narrow widths, sections reflow and scale labels simplify. Release validation checks keyboard interaction, zoom, and WCAG AA contrast.

## Implemented Workspace

The [Browser Workspace](../WORKSPACE.md) shares the runner, lease, history, comparison service, and reports with the CLI. Finder uses a [Bundled Catalogue](../MODEL-CATALOGUE.md). The [Windows Launcher](../GRAPHICAL-SETUP.md) opens the workspace on loopback.

## Design Study Checks

Chromium rendered all four screens in both themes at 1440 × 940. Its platform font inspection confirmed that the headings use the bundled Instrument Serif and that selected navigation and metrics use the bundled Manrope. Browser checks exercised theme switching, result tabs by keyboard, purpose and repeat controls, and 360 px layouts. The preview requested only its bundled assets. These checks validate the design study. Full accessibility and live-runtime validation belong to the implemented app.

For the final Petrol Teal pass, the tested text pairs reached at least 5.34:1 in Light and 6.99:1 in Dark. The translucent chart range reached 4.50:1 and 7.38:1. Chromium also checked that Run Detail opened from both Overview and Lab while staying out of permanent navigation.
