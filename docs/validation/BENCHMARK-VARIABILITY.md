# Benchmark Variability and Open Limits

## Observed Linux CPU Run

This was real inference against Ollama 0.40.25, with cloud inference disabled. Network isolation was not tested. The fixture suite is separate from these measurements. The cloud Linux x86-64 machine exposed three logical CPUs in a shared cloud environment. Ollama reported 100% CPU placement. No Windows or GPU result has been collected.

Phase 2 source `54f864e` ran `smollm2:135m`, F16, digest `9077fe9d2ae1a4a41a868836b56b8163731a8fe16621397028c2c76f838c6907`. Quick Check V1 used one warm-up and three measured repeats per prompt, context 2048, output cap 128, temperature 0 and seed 0. Each prompt repeated in place. The model digest matched before and after. Measurements below exclude warm-ups. They contain no prompt text, answer text, local paths, or database.

| Prompt | Output Tokens per Trial | Elapsed per Measured Trial (s) | Median (s) | Generation Range (Tokens/s) | First Output Range (ms) |
| --- | ---: | --- | ---: | --- | --- |
| 1 | 52 | 1.628, 2.378, 2.459 | 2.378 | 22.14–33.12 | 52–89 |
| 2 | 21 | 0.612, 0.780, 0.869 | 0.780 | 29.40–35.81 | 21–216 |
| 3 | 128 | 41.964, 16.408, 15.083 | 16.408 | 3.06–8.57 | 63–263 |

The pooled elapsed median was 2.378 s and the inclusive IQR was 14.214 s. The pooled IQR mixes three workloads and output lengths. Use it only as a description of this exact run. Do not treat it as repeat noise for one prompt.

Prompt 3 shows within-prompt variability despite identical token counts. Its first measured trial had 41.887 s of backend generation out of 41.964 s elapsed, with first output at 63 ms. The slow trial is visible in the engine's generation phase. Load or time to first output does not explain it. All three trials hit the 128-token cap. CPU quota, shared host scheduling, frequency, temperature, and runner contention were not sampled. Cause remains open. Keep all samples and avoid attributing the result to a particular hardware limit without evidence.

## Phase Breakdown of the Slow Prompt

This is a second analysis of the same captured run. Each row holds the prompt, cap, model and output count constant.

| Prompt 3 Trial | Elapsed (s) | Backend Generation (s) | Elapsed Less Generation (ms) | Generation Share | First Output (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 41.964 | 41.887 | 76.8 | 99.82% | 62.6 |
| 2 | 16.408 | 16.146 | 262.1 | 98.40% | 262.9 |
| 3 | 15.083 | 14.942 | 141.3 | 99.06% | 131.8 |

The slowest trial finished 26.881 s after the fastest. Its reported generation phase was 26.945 s longer, while the remaining elapsed time was about 64.5 ms shorter. It also had the earliest first output. This supports reporting elapsed and first output separately. The remainder is simple subtraction across timing sources. It does not measure network or scheduling overhead independently.

## Follow-Up Protocol

1. Start with the [Windows Live Run](../WINDOWS-VALIDATION.md). Record model digest, Ollama version, device placement, driver, power plan and whether other tasks were active. Repeat with networking disconnected after setup.
2. Repeat the same preset three times in stable conditions with at least five measured trials per prompt. Keep context, seed, caps, placement and model digest fixed. Retain per-prompt order, output counts, stop reasons and timing phases. Use per-prompt median, range and IQR. Track cached and newly loaded states separately when residency support exists.
3. If investigating the cloud spike, repeat the workload on the same Linux class and capture available scheduling or CPU telemetry before attributing it. A dedicated local CPU repeat is useful context. It cannot isolate the cause of a different host's earlier result.
4. Compare only matched workloads and report unmatched and failed trials. Use first visible answer separately from reasoning output. When returned token counts differ, present latency as an observed outcome without a same-work percentage. Report generation rates with denominators and stop counts.

## Release Validation Gates

- **Windows GPU.** Record a real Windows run on the GPU reference system. Save driver and Ollama versions, observed device placement, completion and provenance.
- **Offline.** After dependencies and model weights are installed, disconnect external networking and complete the same local benchmark, history read and export. Record the method and outcome.
- Both gates remain open. A Windows CI fixture or a CPU-only cloud run does not close either gate.

## Open Measurement Limits

| Limit | Current Handling | Follow-Up |
| --- | --- | --- |
| Windows, supported NVIDIA GPU, network isolation | Pending. Cloud CPU and CI results are separate evidence. | Run the Windows guide and capture observed placement and no-network result. |
| Repeated prompt cache and device residency | Cache may be reused. Warm-up denotes trial order. Effective placement is external evidence. | Record residency, placement and cache state before claiming verified warm or cold results. |
| First output timing | Client sees complete stream frames. Thinking and first answer can arrive separately. | Say First Output or First Answer in the UI. Keep token-level timing unavailable. |
| Context and sampling | Requested settings are recorded. Runtime verification of effective settings is unavailable. | Surface requested versus observed values as backend data becomes available. |
| Cloud variability | Tail event retained. CPU quota, clock, contention and thermal data were unavailable. | Collect telemetry during repeat tests. Keep causes unconfirmed. |
| Sensors and energy | Host RAM at preflight only. GPU memory, thermal sampling and reliable energy are unavailable in the runner. | Add independently validated sensors. V1 excludes power and energy estimates. |
| Model identity | Start and end match where digest is available. State between checks is unknown. | Invalidate on detectable drift and show the evidence scope in comparisons. |
| Workload-level pooling | An aggregate can mix output lengths and prompt classes. | Show per-prompt results first and make all aggregate scopes explicit. |
