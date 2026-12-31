# Muse Glimmer 1.5 on Mac B · December 30

**Both llama.cpp builds answered the same 49 of 54 questions correctly.** Both also passed all 12 synthetic checks and both native Hermes tasks. The newer build finished the pilot 2.85 seconds sooner over roughly 11½ minutes. This difference gives little reason to change the current local deployment.

[Accuracy and latency](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse30-pilot) · [54 case outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse30-cases) · [12 synthetic checks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse30-probes) · [Hermes workflows](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/muse30-native)

## Accuracy and response time at Low

| Build | Correct (/54) | Strict (/50) | Code (/4) | Visible (/54) | At cap (n) | Decode (tok/s) | First generated (s) | First visible (s) | Median request (s) | Full pilot (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [b13801](../results/architecture-sweep/dec29-muse-pilot.json) | 49 | 45 | 4 | 54 | 0 | 35.25 | 1.182 | 4.954 | 6.289 | 695.35 |
| [b13833](../results/architecture-sweep/dec30-muse-pilot.json) | 49 | 45 | 4 | 54 | 0 | 35.39 | 1.168 | 4.805 | 6.094 | 692.50 |

Each accepted response earns one point. The [pilot rubric](intelligence-benchmark-methodology.md) normalizes explicit options and numbers, checks instructions and uses independent HumanEval+ tests for code. Strict applies the original formatting rules to 50 non-code cases. Both builds missed four MMLU-Pro questions and one AIME problem. All responses were visible. There were no blocked cases or output cutoffs. This selection from seven datasets measures the same specific tasks on both builds. It cannot establish an overall industry rank or a human skill equivalent.

Decode and the two first-token columns report medians. First generated includes reasoning. First visible measures the wait for answer text. Full pilot sums all request times, excluding startup and grading. Median decode rose 0.38% and median time to visible text fell 3.01%. A background application closed during request 6 of the [December 29 control](dec29-muse-pilot.md). All 54 cases remained in each run. Neither timing difference establishes a controlled speed improvement.

The two runs had matching grades and token counts for each question. Each processed 13,632 input tokens and generated 19,633 tokens including reasoning. The server accepted 13,704 of 23,540 draft proposals. Separate reasoning token counts were unavailable. The memory readings cover different intervals. **Do not use them to rank the builds.** Monitoring on b13801 covered only the 54 questions. Its minimum available memory was 16.36 GiB. On b13833 monitoring included both stages, from the 12 synthetic probes and two Hermes tasks through the 54 questions. Its minimum available memory was 15.54 GiB. The peak server resident memory and swap growth in each measurement file use that build’s own interval. Neither interval recorded an increase in swap usage. These readings do not isolate a change caused by the runtime.

## Synthetic checks and native Hermes tasks

| Build | Direct checks (/6) | Exact edits (/3) | JSON records (/3) | Median edit decode (tok/s) | Median JSON wall (s) | Hermes tasks (/2) | Delegation (s) | Code repair (s) | Both tasks (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [b13801](../results/architecture-sweep/dec29-muse.json) | 6 | 3 | 3 | 45.17 | 3.174 | 2 | 81.239 | 107.654 | 188.893 |
| [b13833](../results/architecture-sweep/dec30-muse-pilot.json) | 6 | 3 | 3 | 45.11 | 3.163 | 2 | 81.220 | 104.849 | 186.069 |

The [synthetic checks](dec29-muse.md) cover a literal reply, an independently evaluated Python function, two arithmetic tasks, structured tool arguments and recall. Three additional edits must preserve every character outside the requested renames. Three JSON records must contain the right keys, types and values. All 12 direct request digests and token counts matched across builds. Each example ran once per build. These short probes ran without the visible-passage guard. The pilot and native workflows used the guard.

[Hermes 1.0.8](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) had 64 turns and 7,200 seconds per task. Delegation required a real child assignment and the correct result. Code repair required a change and independent acceptance. Both builds used the verified local provider and each task produced a reasoning stream. The native pair took 1.50% less time on b13833. Native input and output lengths differed. This end-to-end time includes tools and agent work. The 12 synthetic and two native outcomes stay separate from the 54-question grade.

## How the template check was recovered

The first b13833 startup stopped before scoring because its synthetic control rendered a different date from the previous day. The server shut down and released its resources. We recorded the failed setup separately. No grades were repeated.

The comparison fixed the synthetic `current_date` at `2026-12-29` through `--chat-template-kwargs`. The source template remained unchanged with SHA-256 `ea996e9c9830d740c1527fbd51a3dd88ef2633bbfce9a6e969b2d617af5f5be3`. The synthetic checks and the pilot each verified the same 751-character rendered control as b13801, SHA-256 `69034b5e8cd075d69f4aeead2d071f64a239cf6e144295875c69769dfbb04e79`. This verifies the control rendering only. Other inputs, particularly native tool histories, can differ.

## Reproduction and limits

The [December 29 build](https://github.com/ggml-org/llama.cpp/tree/2342220a621866a309498e003a894d5083ec8909) and [December 30 build](https://github.com/ggml-org/llama.cpp/tree/2a9fb59e7bac6e5c4d24c21bd2919214801cc7c5) used the same [Meta Q4_K target and DFlash2 draft](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) on a standalone 48 GiB M5 Pro. The configuration used Metal, up to four draft tokens, 65,536 tokens of context and q8_0 key and value caches. Low rendered as strength 8. Direct requests used temperature zero, seed 42, zero cached tokens and a maximum of 32,768 generated tokens in 3,600 seconds. The [scorecard builder](../benchmarks/intelligence/build-scorecard.py) checks the paired records before displaying them.

Only Low was measured in this comparison. Each build ran once, so the release comparison cannot qualify for a repeatable improvement alert or a production promotion. No result here establishes performance at other reasoning levels or on longer contexts.
