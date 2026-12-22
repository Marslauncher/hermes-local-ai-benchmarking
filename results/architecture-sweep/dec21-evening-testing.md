# December 21 evening qualification results

Snapshot taken 2026-12-22T01:44:12+00:00. These are the first tests from the [evening queue](../../benchmarks/architecture-sweep/dec21-evening-lead-queue.json). The [measurement file](dec21-evening-testing.json) includes sample timings, model and runtime revisions, hardware placement evidence and native checks.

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

## Reproduction

Use the [Mac replay script](../../benchmarks/architecture-sweep/run-splash-evening.py) or [Windows control script](../../benchmarks/architecture-sweep/run-shared-code-matched.py) with the [coding fixture](../../scripts/mac-ai-bench.py), [pilot runner](../../benchmarks/intelligence/run-panel.py), [independent grader](../../benchmarks/intelligence/grade-code.py) and [qualification policy](../../benchmarks/intelligence/daily-runtime-policy.json). The pilot fixes temperature at zero and permits 1,024 generated tokens per response. The shared coding fixture disables thinking. The Mac acceptance trials use the isolated Hermes Agent 1.0.8 harness at Low. Windows native scores are pending separate verification.

For the Glimmer trials, Splash requires the [official BF16 draft](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/tree/f8417c127ef82fd30337acd210ea2a89c9f9f65c) alongside the retained GGUF target. The original draft GGUF is reserved for compatible engines.
