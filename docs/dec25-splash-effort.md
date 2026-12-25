# Qwen4 on M5 Pro and RTX 3090 · what did reasoning change?

[RTX 3090 scores](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/seppia-084-effort) · [Seven native tasks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/seppia-084-hermes) · [Windows method](#windows-3090-b--seppia-084)

Low matched or exceeded High on the 54-question pilot on all three machines. The question IDs and grading rules match. The quant, engine, context, memory layout and timing methods differ across platforms. Use these results to select an effort on each machine. They cannot isolate a hardware effect.

## M5 Pro with Splash 1.9.1 and oMLX 0.8.9

[Compare efforts](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort) · [Hermes task checks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort-tasks) · [All 54 cases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort-cases) · [Timings and version pins](../results/architecture-sweep/dec25-splash-effort.json)

**Low gave the best balance on both Macs.** It scored 47/54 on each. High generated tokens faster, yet took longer to finish and earned no extra points. For the two small Hermes checks, Off finished fastest on each Mac.

The same two 48 GiB Macs served Qwen4-35B-A3B independently. Each row covers one attempt at every question. Compare settings on the same Mac. Longer reasoning can slow a complete job even at a high generation rate.

| System | Effort | Correct (/54) | Code (/4) | Blank (/54) | At limit (/54) | Median decode (tok/s) | First visible median (s) | Request time (min) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | Off | 43 | 4 | 0 | 1 | 158.55 | 0.170 | 5.14 |
| Mac A | Low | 47 | 4 | 2 | 2 | 153.84 | 0.742 | 9.87 |
| Mac A | High | 46 | 4 | 3 | 3 | 170.08 | 0.918 | 11.97 |
| Mac B | Off | 45 | 4 | 0 | 0 | 158.01 | 0.176 | 2.09 |
| Mac B | Low | 47 | 4 | 2 | 2 | 148.77 | 0.894 | 10.19 |
| Mac B | High | 47 | 4 | 2 | 2 | 165.00 | 1.096 | 11.60 |

On Mac A, Low needed 4.74 more minutes than Off. It solved 4 additional problems and retained every correct answer from Off.

On Mac A, High needed 6.83 more minutes than Off. It solved 3 additional problems and retained every correct answer from Off.

On Mac B, Low needed 8.10 more minutes than Off. It solved 3 additional problems and lost 1 previously correct answer.

On Mac B, High needed 9.51 more minutes than Off. It solved 3 additional problems and lost 1 previously correct answer.

Low and High tied on all 54 case grades on Mac B. On Mac A the only grade that changed from Low to High was an IFEval item that High missed. High took 2.09 extra minutes on A and 1.40 extra minutes on B compared with Low. Each Mac passed the four isolated code exercises at every effort.

One AIME problem explains most of the time difference between the two Off runs. Mac A spent 182.15 seconds on case 62, hit the 32,768-token ceiling and missed the answer. The response was visible and reported zero reasoning tokens. Both Macs passed all four coding exercises and both live Hermes tasks with reasoning Off and Low.

## What a point means

Each correct answer earns one point on the [fixed 54-case pilot](../benchmarks/intelligence/panel-manifest.json). A missing final answer earns zero. Numeric and option extraction accepts explicit answers under the same grading rules. Strict non-code counts separately check the requested format on 50 items. The other four points require passing isolated HumanEval+ tests. Question-set scores cover the exact subset in this pilot. They carry no population, IQ or professional equivalence.

The [case table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-effort-cases) pairs grades by dataset and case ID. The download includes elapsed time, generated tokens, reported reasoning tokens, timing source, termination reason and grading results. Dataset text, answer keys and private replies stay outside the public results. Request time sums all 54 calls, including misses. First generated includes reasoning. First visible uses requests with visible text. Decode is the median of recorded per-request generation rates and excludes prompt processing. A dash indicates unavailable telemetry.

## Controlled settings

The target was Unsloth UD-Q4_K_XL with the Inco DFlash2 draft, oMLX 0.8.9 and its external Splash 1.9.1 engine. Each used a 21 GiB expert budget, INT8 KV, BF16 activations, temperature zero and a 65,536-token request cap. The engine reported 73,713 tokens of capacity. The limit per question was 32,768 generated tokens including reasoning and 3,600 seconds. Each request started without a prefix hit. Controller checks covered the engine settings, visible-passage-v1 safeguard, answer grading and restoration.

Off requests reached the engine as none. We sent the same synthetic input to the live template renderer with and without a tool definition. In both forms, Medium produced exactly the High rendering on both systems. Off, Low, High and XHigh were distinct. Medium therefore has no separate score. The 21 GiB [Low control from December 24](dec24-apple.md) used the same pins and workloads. Its engine logs verified Low at the time. Today's rendering check applies to that software version. No low-budget model variants are pooled.

## Separate live Hermes tests

Hermes v1.0.8 was kept at the original isolated control revision for this comparison. Each effort scheduled one delegated read followed by one code repair per system. Each task allowed 64 turns, 7,200 seconds and up to 32,768 tokens per model call. A delegated read required a real child call and a correct reported result. Repair required an implementation change, preserved fixtures and successful visible and independent checks. These are separate pass/fail tasks and add no points to the 54-question score. The Low workflows used their own fresh instance. The new workflows ran after the direct panel with cache hits checked separately. Treat elapsed differences as observations from single attempts.

| System | Effort | Task | Outcome | Time (s) | Decode (tok/s) | End to end (tok/s) |
|---|---|---|---|---:|---:|---:|
| Mac A | Off | Delegation | Pass | 14.73 | 133.77 | 6.99 |
| Mac A | Off | Code repair | Pass | 19.88 | 157.88 | 23.19 |
| Mac A | Low | Delegation | Pass | 17.98 | 124.80 | 25.76 |
| Mac A | Low | Code repair | Pass | 27.44 | 135.26 | 47.67 |
| Mac A | High | Delegation | Pass | 19.28 | 130.81 | 37.66 |
| Mac A | High | Code repair | Pass | 31.82 | 152.93 | 45.12 |
| Mac B | Off | Delegation | Pass | 12.88 | 129.63 | 8.15 |
| Mac B | Off | Code repair | Pass | 18.57 | 158.43 | 28.33 |
| Mac B | Low | Delegation | Pass | 14.97 | 110.90 | 19.71 |
| Mac B | Low | Code repair | Pass | 42.35 | 131.74 | 57.42 |
| Mac B | High | Delegation | Failed · reasoning loop | 28.01 | — | — |
| Mac B | High | Code repair | Not run | — | — | — |

On Mac B at High, Hermes read the requested file. During the second parent call its built-in reasoning repetition check stopped the response. Two Hermes logs confirmed the cause. The engine reported 4,818 partial output tokens and a stream disconnect after 19.80 seconds. No child started. The visible-answer repetition check, time limits and output cap did not trigger. The original delegation failed acceptance and code repair remained untested.

A separate diagnostic started a fresh engine with the same settings and both safeguards. Delegation passed in 15.90 seconds and code repair passed in 38.07 seconds. All 12 calls verified High and zero cached tokens. This test shows the failure was intermittent. It contributes no points and does not replace the original attempt.

Ordinary memory warnings were logged. Repeated samples can belong to a single event. Critical pressure, persistent memory depletion, excessive swap growth, serious thermal conditions and new production work retained their stop rules. Nothing here changes the production recommendation.

## Splash 1.9.2 admission

Both Macs stopped before the first scored question on [1.9.2](https://github.com/incoai/splash/releases/tag/1.9.2) with automatic expert allocation. The engine reported 65,521 usable tokens, 15 short of the 65,536 required. Setting a fixed 13 GiB expert cache inside the same 21 GiB total budget raised the reported capacity to 311,281 on both Macs. The tests still request 65,536. Startup capacity alone gives no evidence of recall or speed at the larger size. The scores above use 1.9.1.

## Windows 3090 B · Seppia 0.8.4

**Low and High solved the same 48 of 54 questions.** Low finished 51.81 seconds sooner. It also returned all 48 correct answers in the required format, compared with 41 on High. Off finished in 64.74 seconds and passed three of four programming problems. For a coding subtask where correctness matters, Low is the better starting point among these settings. The evidence covers one machine and one run per setting.

| Reasoning | Correct (/54) | Strict format plus tested code (/54) | Code (/4) | Request time (s) | Sustained decode (tok/s) | Decode excluding capped replies (tok/s) | Median first visible (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Off | 46 | 38 | 3 | 64.74 | 465.66 | 465.66 | 0.084 |
| Low | 48 | 48 | 4 | 186.31 | 458.89 | 457.75 | 0.262 |
| High | 48 | 41 | 4 | 238.12 | 503.01 | 451.14 | 0.399 |

Each correct response earns one point on the same 54 fixed pilot cases. We applied the same option and numeric extraction rules to all 50 non-code answers. The strict column requires the requested format. Both columns use independent isolated HumanEval+ tests for the four programs. Low gained two AIME questions and one coding case over Off and lost one instruction-following case. All 162 responses contained visible text. Medium mapped to High in the renderer and has no independent score.

### Why the fastest rate needs context

Low and High both missed AIME case 24 after generating the full 32,768 tokens. High reported 715.50 tok/s on that one request. An offline check of all 162 saved visible answers found five consecutive copies of a 1,647-character passage in that response by character 13,824. It was the only response flagged by `visible-passage-v1`. The detector ran after generation. Neither answer was retried or replaced.

Sustained decode divides total generated tokens by total estimated decode seconds. We estimate each request’s decode seconds by dividing its output tokens by its provider rate. Generated tokens include reasoning. The sensitivity column removes only capped replies for a separate timing view, leaving 53 cases each on Low and High and all 54 on Off. All grades and full-run rates retain every reply. Output per elapsed second uses the sum of request wall times, including prompt processing. Median first token includes reasoning, while median first visible measures the delay to displayed text. The earlier three short code probes used a 128-token cap and a separate workload.

### Native Hermes checks

Hermes 1.1.1 earned **687 of 700 task points**. Coding, native delegation, offline search, SVG illustration, the offline interactive dashboard and printable design each earned 100. Troubleshooting earned 87, losing eight points for incomplete evidence supporting the diagnosis and ruling out alternatives, and five for unnecessary network or driver changes. Each rubric is worth 100 points. The dashboard includes browser interaction checks, and code runs only in the isolated evaluator.

Across 82 provider calls the runtime decoded at 337.64 tok/s pooled across all tasks. We summed the timed token counts after first-token adjustment and divided by summed provider decode seconds. The median of the seven task rates was 330.91 tok/s. Including tool use and other overhead, 70,010 generated tokens over 573.06 seconds gives 122.17 tok/s. The total includes 27,111 reasoning tokens. The harness recorded 16 tool errors and completed all seven tasks. Native first-visible latency was unavailable.

Every native call requested Low. The renderer verified its default before the session, but individual calls lacked rendered effort markers. The last nine of 21 illustration calls exceeded 31,232 input tokens. The longest held 35,591 input tokens, leaving at most 28,409 tokens for generation. Keep the illustration grade separate from any full-budget speed comparison. Native work allowed 64 turns and 7,200 seconds per task. Direct panels ran at temperature zero with 3,600 seconds per case. Both used a 64,000-token context and requested up to 32,768 generated tokens per call.

### Version and memory controls

The trial used Seppia 0.8.4 CUDA 13.4 (`6aad20fa3034`), Qwen4-35B-A3B Unsloth UD-IQ4_XS GGUF (`3260a77d6f04`), RadixArk DFlash2 (`162f0a55c9d0`, seven draft tokens), INT8 KV and Hermes (`4f19896848cf`). GPU cache capacity was 9,922 of 10,240 expert slots under a 20 GiB budget. Host RAM backed all 40 expert layers with 16.70 GiB pinned and held a further 10.73 GiB for PLE. Free GPU memory after load was 2,047 MiB. Full GPU residency, physical SSD streaming and CPU-only execution remain unverified.

The earlier 0.8.3 run on this host stopped at the memory guard with 486 MiB free. Both the runtime and GPU budget changed. This result establishes a working mixed-memory configuration. It cannot isolate the benefit of the release or establish a fleet-wide speed improvement.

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


### Checking the 0.8.5 update

The [new Seppia build](https://github.com/sfumato-ai/seppia/releases/tag/v0.8.5) ran the same three prompts, three fresh samples per tier. Both versions passed the 9,721-token retrieval check. The 20 GiB budget fit 9,842 expert slots in 0.8.5 and 9,922 in 0.8.4. Host KV was disabled in 0.8.5. The allocation changed, so the table measures each configuration as a whole.

| Median input (tokens) | 0.8.4 decode (tok/s) | 0.8.5 decode (tok/s) | 0.8.4 first token (s) | 0.8.5 first token (s) |
|---:|---:|---:|---:|---:|
| 430 | 617.67 | 548.30 | 0.161 | 0.162 |
| 2,824 | 604.22 | 620.75 | 0.334 | 0.341 |
| 9,755 | 607.57 | 594.44 | 1.071 | 1.090 |
