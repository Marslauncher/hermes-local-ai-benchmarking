# Qwen4 on M5 Pro · what changes when it thinks?

[Compare efforts](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort) · [Hermes task checks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort-tasks) · [All 54 cases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort-cases) · [Timings and version pins](../results/architecture-sweep/dec25-splash-effort.json)

The same two 48 GiB Macs served Qwen4-35B-A3B independently. Each row covers one attempt at every question. Compare settings on the same Mac. Longer reasoning can slow a complete job even at a high generation rate.

| System | Effort | Correct (/54) | Code (/4) | Blank (/54) | At limit (/54) | Median decode (tok/s) | First visible median (s) | Request time (min) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | Off | 43 | 4 | 0 | 1 | 158.55 | 0.170 | 5.14 |
| Mac A | Low | 47 | 4 | 2 | 2 | 153.84 | 0.742 | 9.87 |
| Mac B | Off | 45 | 4 | 0 | 0 | 158.01 | 0.176 | 2.09 |
| Mac B | Low | 47 | 4 | 2 | 2 | 148.77 | 0.894 | 10.19 |

On Mac A, Low needed 4.74 more minutes than Off. It solved 4 additional problems and retained every correct answer from Off.

On Mac B, Low needed 8.10 more minutes than Off. It solved 3 additional problems and lost 1 previously correct answer.

One AIME problem explains most of the time difference between the two Off runs. Mac A spent 182.15 seconds on case 62, hit the 32,768-token ceiling and missed the answer. The response was visible and reported zero reasoning tokens. Both Macs passed all four coding exercises and both live Hermes tasks with reasoning Off and Low.

High is pending. This comparison includes only completed panels and their verified task records.

## What a point means

Each correct answer earns one point on the [fixed 54-case pilot](../benchmarks/intelligence/panel-manifest.json). A missing final answer earns zero. Numeric and option extraction accepts explicit answers under the same grading rules. Strict non-code counts separately check the requested format on 50 items. The other four points require passing isolated HumanEval+ tests. Question-set scores cover the exact subset in this pilot. They carry no population, IQ or professional equivalence.

The [case table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort-cases) pairs grades by dataset and case ID. The download includes elapsed time, generated tokens, reported reasoning tokens, timing source, termination reason and grading results. Dataset text, answer keys and private replies stay outside the public results. Request time sums all 54 calls, including misses. First generated includes reasoning. First visible uses requests with visible text. Decode is the median of recorded per-request generation rates and excludes prompt processing. A dash indicates unavailable telemetry.

## Controlled settings

The target was Unsloth UD-Q4_K_XL with the Inco DFlash2 draft, oMLX 0.8.9 and its external Splash 1.9.1 engine. Each used a 21 GiB expert budget, INT8 KV, BF16 activations, temperature zero and a 65,536-token request cap. The engine reported 73,713 tokens of capacity. The limit per question was 32,768 generated tokens including reasoning and 3,600 seconds. Each request started without a prefix hit. Controller checks covered the engine settings, visible-passage-v1 safeguard, answer grading and restoration.

Off requests reached the engine as none. We sent the same synthetic input to the live template renderer with and without a tool definition. In both forms, Medium produced exactly the High rendering on both systems. Off, Low, High and XHigh were distinct. Medium therefore has no separate score. The 21 GiB [Low control from December 24](dec24-apple.md) used the same pins and workloads. Its engine logs verified Low at the time. Today's rendering check applies to that software version. No low-budget model variants are pooled.

## Separate live Hermes tests

Hermes v1.0.8 was kept at the original isolated control revision for this comparison. Each effort had one delegated read and one code repair per system. Each task allowed 64 turns, 7,200 seconds and up to 32,768 tokens per model call. A delegated read required a real child call and a correct reported result. Repair required an implementation change, preserved fixtures and successful visible and independent checks. These are separate pass/fail tasks and add no points to the 54-question score. The Low workflows used their own fresh instance. The new workflows ran after the direct panel with cache hits checked separately. Treat elapsed differences as observations from single attempts.

| System | Effort | Task | Outcome | Time (s) | Decode (tok/s) | End to end (tok/s) |
|---|---|---|---|---:|---:|---:|
| Mac A | Off | Delegation | Pass | 14.73 | 133.77 | 6.99 |
| Mac A | Off | Code repair | Pass | 19.88 | 157.88 | 23.19 |
| Mac A | Low | Delegation | Pass | 17.98 | 124.80 | 25.76 |
| Mac A | Low | Code repair | Pass | 27.44 | 135.26 | 47.67 |
| Mac B | Off | Delegation | Pass | 12.88 | 129.63 | 8.15 |
| Mac B | Off | Code repair | Pass | 18.57 | 158.43 | 28.33 |
| Mac B | Low | Delegation | Pass | 14.97 | 110.90 | 19.71 |
| Mac B | Low | Code repair | Pass | 42.35 | 131.74 | 57.42 |

Ordinary memory warnings were logged. Repeated samples can belong to a single event. Critical pressure, persistent memory depletion, excessive swap growth, serious thermal conditions and new production work retained their stop rules. Nothing here changes the production recommendation.

## Separate RTX 3090 check · Seppia 0.8.4

[View the three short speed tests](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/seppia-084-probes) · [Runner](../benchmarks/architecture-sweep/run-shared-code-seppia-compatible.py) · [Fixture](../scripts/mac-ai-bench.py)

On Windows 3090 B, the [CUDA 13.4 release](https://github.com/sfumato-ai/seppia/releases/tag/v0.8.4) served Qwen4 UD-IQ4_XS GGUF with RadixArk DFlash2, seven draft positions, a 64,000-token window and INT8 KV. Its 20 GiB GPU budget held 9,922 of 10,240 expert slots. The runtime reported 16.70 GiB of pinned host expert backing, 10.73 GiB of pinned host embedding tables and 2,047 MiB of free VRAM at load. This was a mixed GPU and RAM configuration.

| Median input (tokens) | Repeats (count) | Median decode (tok/s) | Median first token (s) | Median request (s) |
|---:|---:|---:|---:|---:|
| 430 | 3 | 617.67 | 0.161 | 0.366 |
| 2,824 | 3 | 604.22 | 0.334 | 0.562 |
| 9,755 | 3 | 607.57 | 1.071 | 1.274 |

Each request stopped at 128 generated tokens. The runner used one warmup, a distinct fixed identifier for each sample, temperature zero and seed 321. All nine requests reported zero cached input tokens. Off was requested as none and checked in the renderer and warmup. The engine did not expose per-call template markers. The timer starts at the first nonempty chunk and uses 127 token intervals through the last chunk. First token includes reasoning if returned. The separate 9,721-token retrieval check passed.

These short runs measure a specific code continuation. They do not establish program correctness, sustained generation speed or Hermes task performance. The Mac pilot uses different weights, prompts and timing. Compare each section within its own protocol. No placement-matched gain over a previous version is claimed.
