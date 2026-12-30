# Muse Glimmer 1.5 on Mac B · December 29

**Muse answered 49 of 54 questions correctly.** Qwen4 XL answered 46 correctly at its own Low setting. Both passed the same 46 cases and missed the same five. Muse passed the three remaining cases, including two where Qwen4 used the entire token allowance without returning an answer.

[Overview](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse29-pilot) · [Dataset breakdown](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse29-datasets) · [Case outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse29-cases) · [Muse measurements](../results/architecture-sweep/dec29-muse-pilot.json) · [Qwen4 measurements](../results/architecture-sweep/dec29-llama-matched.json)

## What this means for local work

Muse returned visible text for every request. Qwen4 usually finished sooner, but its three empty replies consumed 1,769.17 seconds in total. Those replies explain why the full Qwen4 pilot took longer despite its higher decode rate. For a short interactive request, compare first visible text and typical request time. For an unattended batch, consider the chance of receiving a usable answer within budget and the cumulative time spent on failures.

| Model at Low | Correct (/54) | Strict (/50) | Code (/4) | Visible (/54) | At cap (n) | Decode (tok/s) | First generated (s) | First visible (s) | Median request (s) | Full pilot (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse Glimmer 1.5 Q4_K | 49 | 45 | 4 | 54 | 0 | 35.25 | 1.182 | 4.954 | 6.289 | 695.35 |
| Qwen4 XL | 46 | 40 | 4 | 51 | 3 | 56.91 | 0.233 | 1.549 | 3.055 | 2,014.40 |

Decode and first-token times are medians. First generated includes reasoning. First visible covers 54 Muse and 51 Qwen4 responses. The full pilot sums all 54 request times, including failures, and excludes startup and grading. A background application closed during Muse request 6. All cases stayed in the sample. Timing is descriptive only. The models use different tokenizers, chat templates, reasoning controls and draft settings. This single run cannot isolate a speed gain or establish a new default.

## Which cases changed

| Dataset | Selected (n) | Muse correct (n) | Qwen4 correct (n) | Both missed (n) | Muse median decode (tok/s) | Muse total (s) |
|---|---:|---:|---:|---:|---:|---:|
| MMLU-Pro | 14 | 10 | 9 | 4 | 31.58 | 186.04 |
| ARC Challenge | 8 | 8 | 8 | 0 | 37.30 | 23.62 |
| AIME 2024 | 6 | 5 | 4 | 1 | 34.62 | 292.96 |
| GSM8K | 8 | 8 | 8 | 0 | 36.24 | 46.33 |
| MATH-500 integer subset | 6 | 6 | 6 | 0 | 38.76 | 41.53 |
| IFEval strict subset | 8 | 8 | 7 | 0 | 28.50 | 72.79 |
| HumanEval+ | 4 | 4 | 4 | 0 | 34.23 | 32.08 |

Qwen4 reached the cap without visible text on MMLU-Pro 11910 and AIME 62, both of which Muse passed. Both missed AIME 63. Muse returned an incorrect response there, while Qwen4 reached the cap without a visible answer. IFEval 2662 accounted for the third extra Muse pass. All four shared MMLU-Pro misses returned visible answers. At [Qwen4 High](dec29-llama-matched.md), Qwen4 passed 48 cases, all of which Muse also passed at Low. That separate comparison uses different requested efforts.

The [pilot rubric](intelligence-benchmark-methodology.md) awards one point per accepted answer. It normalizes explicit options and numeric answers, checks instruction compliance and uses independent HumanEval+ tests for the four coding cases. Strict scoring retains the original format rules across 50 non-code cases. Empty replies count as misses. This small selection from seven datasets cannot establish full benchmark rankings, an IQ score or a human skill equivalent.

## Run details

Both direct tests used one standalone M5 Pro, [llama.cpp b13801](https://github.com/ggml-org/llama.cpp/tree/2342220a621866a309498e003a894d5083ec8909), a 65,536-token context, q8_0 key and value caches, temperature zero, seed 42 and disabled prompt caching. Each question had 3,600 seconds and 32,768 generated tokens including reasoning. Both used the same ordered [pilot](../benchmarks/intelligence) and visible-passage guard.

The [Meta Q4_K target and DFlash2 draft](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) used Metal with up to four draft tokens. The renderer mapped Low to strength 8 on all 54 prompts. The server accepted 13,704 of 23,540 proposed draft tokens (58.22%). The Muse responses used 19,633 generated tokens. All 54 had a reasoning stream, but separate reasoning token counts were unavailable. Minimum available memory was 16.36 GiB and peak swap growth was 0 MiB. Qwen4 used [the preserved UD-Q4_K_XL checkpoint](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL) without a draft and with a distinct Low template. Equivalent internal reasoning effort is unverified.

The [separate Muse workflow checks](dec29-muse.md) on b13801 passed 12 of 12 synthetic checks and both native Hermes tasks, delegation and code repair. Those outcomes do not contribute to the 49/54 score. This pilot covers only Muse Low. No other effort, longer context or cross-host qualification follows from this result. The [scorecard builder](../benchmarks/intelligence/build-scorecard.py) verifies the cases, configuration and totals before generating the tables.
