# December 21 evening qualification results

Snapshot taken 2026-12-22T01:53:25+00:00. These are the first tests from the [evening queue](../../benchmarks/architecture-sweep/dec21-evening-lead-queue.json). The [measurement file](dec21-evening-testing.json) includes sample timings, model and runtime revisions, hardware placement evidence and native checks.

## Qwen4 on two independent Macs

Qwen4 on each Mac used the same target and DFlash2 draft, INT8 KV, a 12 GiB expert budget, a 20 GiB runtime cap and no disk prefix cache. The serving window was 65,536 tokens.

The [54-case pilot](../../docs/intelligence-benchmark-methodology.md) counts correct answers on fixed questions, including independent HumanEval+ tests. Its median decode rate includes reasoning tokens. Native Hermes separately had to call a typed tool, implement an inventory change and delegate a dependency task that passed independent checks. The timing columns for those two tasks include tool use.

| Host | Splash | Low correct (/54) | Pilot median (tok/s) | Typed tool | Coding (s) | Delegation (s) | Recall |
|---|---|---:|---:|---|---|---|---|
| Mac A | 1.9.1 | [45/54](../intelligence/reasoning-mac-a-qwen4-splash191-evening-low.json) | 128.22 | Pass | Pass 22.84 | Pass 65.06 | Pass |
| Mac A | 1.9.0 | [45/54](../intelligence/reasoning-mac-a-qwen4-splash190-evening-low.json) | 120.70 | Pass | Pass 34.35 | Pass 69.65 | Pass |
| Mac B | 1.9.1 | [42/54](../intelligence/reasoning-mac-b-qwen4-splash191-evening-low.json) | 118.47 | Pass | Pass 29.86 | Pass 51.05 | Pass |
| Mac B | 1.9.0 | [45/54](../intelligence/reasoning-mac-b-qwen4-splash190-evening-low.json) | 121.01 | Pass | Pass 34.71 | Pass 72.93 | Pass |

On both Macs, requesting Medium rendered the same prompt as High. The runtime explicitly reported this change. The [corrected morning record](dec21-morning-splash191.md) preserves those measurements as aliases.

## Direct generation on the coding fixture

Each cell is the median of three 128-token generations. Prompts contain about 430, 2,820 and 9,750 tokens. The Macs used the same sequence of prompt identifiers for both releases. The pilot and these short generation trials measure different workloads. Compare versions within the same host and placement.

| Host | Runtime | Short (tok/s) | Medium (tok/s) | Long (tok/s) |
|---|---|---:|---:|---:|
| Mac A | Splash 1.9.1 + DFlash2 + 12GiB experts + INT8 KV | 184.00 | 182.82 | 192.98 |
| Mac A | Splash 1.9.0 + DFlash2 + 12GiB experts + INT8 KV | 165.22 | 183.22 | 184.46 |
| Mac B | Splash 1.9.1 + DFlash2 + 12GiB experts + INT8 KV | 176.38 | 193.44 | 195.37 |
| Mac B | Splash 1.9.0 + DFlash2 + 12GiB experts + INT8 KV | 168.28 | 188.35 | 186.74 |
| Windows 3090 A | llamAmpere v0.9.2 CUDA12 QSA SET_ROWS fallback | 105.16 | 105.51 | 97.92 |
| Windows 3090 B | llamAmpere v0.9.2 CUDA12 QSA SET_ROWS fallback | 101.71 | 100.70 | 95.91 |

On Mac A, Splash 1.9.1 changed the geometric mean of the three coding rates by +5.1% versus 1.9.0. The change in correct answers was +0 out of 54.

On Mac B, Splash 1.9.1 changed the geometric mean of the three coding rates by +4.0% versus 1.9.0. The change in correct answers was -3 out of 54.

## Windows RTX 3090 trials

Both Windows stock llamAmpere v0.9.2 Q4 cache attempts stopped on a QSA assertion. The separate fallback uses LLAMA_QSA_POOL_UPDATE=0, keeping CUDA graph defaults.

The Windows controls use Xylolabs Qwen4 24GB-VRAM-FULL at revision ab0db1d219ad, 64,000 tokens, Q4 KV and no speculative draft. CPU-mapped weight buffers appear in the fallback logs. Layer counts alone do not establish full GPU residency. Only completed sets of three reliable repeats per tier enter the table. GPU qualification and scoring are separate.

## Glimmer 1.5 on Splash 1.9.1

Both Macs used the official INT4 Q4_K GGUF with the BF16 DFlash2 assistant, INT8 KV, 65,536 tokens and a 24 GiB cap. The same coding prompts measured 508–512, 2,619–2,622 and 8,723–8,731 input tokens on Glimmer. Each speed is the median of three 128-token generations. Recall used 8,697 input tokens. The Hermes coding and delegation columns include tool execution and require independent acceptance.

| Host | Short (tok/s) | Medium (tok/s) | Long (tok/s) | Typed tool | Coding (s) | Delegation (s) | Recall |
|---|---:|---:|---:|---|---:|---:|---|
| Mac A | 102.41 | 110.17 | 101.55 | Pass | Pass 24.18 | Pass 37.36 | Pass |
| Mac B | 113.57 | 116.41 | 106.96 | Pass | Pass 20.78 | Pass 34.21 | Pass |

Glimmer finished the delegated dependency task in 37.36 s on Mac A and 34.21 s on Mac B. On the same Splash release, Qwen4 took 65.06 s and 51.05 s respectively. Both completed the acceptance checks. These are single task runs including tool calls. Repeat them before selecting a default.

Low, Medium and High probes showed distinct reasoning strengths of 8, 32 and 256. Off prefills the answer with a Low template marker. Its separate check requires runtime confirmation and zero observed reasoning on every case. Low results below use the same 54 cases and independent grading as Qwen4. A one-case difference in this pilot does not establish an overall winner.

| Host | Low correct (/54) | Low pilot median (tok/s) |
|---|---:|---:|
| Mac A | [44/54](../intelligence/reasoning-mac-a-muse-splash191-evening-low.json) | 80.20 |
| Mac B | [46/54](../intelligence/reasoning-mac-b-muse-splash191-evening-low.json) | 84.77 |

## Windows reasoning pilots

Each score counts correct answers out of the same 54 selected questions. Median decode includes reasoning. Compare only the same host, model, placement and reasoning effort. A missing row is pending or unverified. Windows task acceptance is tracked separately.

| Host | Effort | Correct (/54) | Median decode (tok/s) | Identical answers vs 0.9.1.2 (/54) |
|---|---|---:|---:|---:|
| Windows 3090 A | Off | [41/54](../intelligence/reasoning-win-a-llamampere092-qsa-evening-off.json) | 109.80 | [54/54](../intelligence/reasoning-win-a-xylolabs-stock-llamampere-v0912-qsa-fallback-off.json) |
| Windows 3090 A | Low | [45/54](../intelligence/reasoning-win-a-llamampere092-qsa-evening-low.json) | 109.95 | [54/54](../intelligence/reasoning-win-a-xylolabs-stock-llamampere-v0912-qsa-fallback-low.json) |
| Windows 3090 B | Low | [45/54](../intelligence/reasoning-win-b-llamampere092-qsa-evening-low.json) | 104.22 | [54/54](../intelligence/reasoning-win-b-xylolabs-stock-llamampere-v0912-qsa-fallback-low.json) |
| Windows 3090 B | High | [42/54](../intelligence/reasoning-win-b-llamampere092-qsa-evening-high.json) | 108.39 | [54/54](../intelligence/reasoning-win-b-xylolabs-stock-llamampere-v0912-qsa-fallback-high.json) |

On Low, both 3090s matched the previous release on all 54 answers. A moved from 109.49 to 109.95 tok/s and B from 106.09 to 104.22 tok/s. A single pass cannot establish a small speed advantage. On both PCs, the runtime rendered Medium as High for this checkpoint.

The earlier Windows 3090 A Off result stays at its published 40/54. The same answers scored 41/54 on regrading under Python 3.15.3. HumanEval/22 passed three repeats. The answer references an unimported type annotation, which fails to load in a minimal Python 3.12.16 check. The old receipt omits the interpreter version, so the original cause remains uncertain. No model improvement is inferred. See the [grading control](dec21-evening-testing.json) for the repeat checks.

## Reproduction

Use the [Mac replay script](../../benchmarks/architecture-sweep/run-splash-evening.py) or [Windows control script](../../benchmarks/architecture-sweep/run-shared-code-matched.py) with the [coding fixture](../../scripts/mac-ai-bench.py), [pilot runner](../../benchmarks/intelligence/run-panel.py), [independent grader](../../benchmarks/intelligence/grade-code.py) and [qualification policy](../../benchmarks/intelligence/daily-runtime-policy.json). The pilot fixes temperature at zero and permits 1,024 generated tokens per response. The shared coding fixture disables thinking. The Mac acceptance trials use the isolated Hermes Agent 1.0.8 harness at Low. Windows native scores are pending separate verification.

For the Glimmer trials, Splash requires the [official BF16 draft](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/tree/f8417c127ef82fd30337acd210ea2a89c9f9f65c) alongside the retained GGUF target. The original draft GGUF is reserved for compatible engines.
