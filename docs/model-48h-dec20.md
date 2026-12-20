# Model source changes — rolling 48-hour review

Inventory checked at 2026-12-20 05:41 UTC. Cutoff 2026-12-18 05:40:50 UTC. The 216-source inventory now has 2,835 references, 19 updated since the preceding check, 194 current and three access failures with previously verified digests preserved. Additional model-component and benchmark/dataset sources bring the final tracked inventory to 230 identities and 2,908 references (14 newly established baselines, 19 updated, 194 current and three access failures), without replacing the original observations. The model table filters current Hub revision timestamps over the rolling window (23 repositories). The manifests compare each distinct referenced evidence pin and the latest commit at or before the cutoff when available. New releases can have no earlier commit in the window. Source changes do not imply an altered checkpoint or measured improvement. Hardware eligibility below is an admission plan; measured outcomes appear in individual raw benchmark receipts.

| Model repository | Latest immutable revision (UTC) | Change | Standalone admission |
|---|---|---|---|
| [AtomicChat/Muse-Glimmer-1.5-30B-GGUF](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-GGUF/tree/b9bf6175d25bc2cbdda2bb2965ea1f9acb428845) | `b9bf6175d25b` · 2026-12-19 19:19:34Z | Previously tested tensors identical | Reuse tested weights; repeat latest compatible runtime and matched tasks; current revision changes card only. |
| [AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/8ef2a4b676103e8541a885c86f28203a9b0e49d4) | `8ef2a4b67610` · 2026-12-19 19:19:33Z | Changed targets + LoRA | Q4_K_M 15.77 GiB, full GPU or M5 with runtime headroom. Test only reviewed template, ordinary capability suite. |
| [Xylolabs/Qwen4-35B-A3B-GGUF](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF/tree/ab0db1d219ad7c6b5cc2893de2182edabf336d58) | `ab0db1d219ad` · 2026-12-20 04:20:13Z | Documentation / NOTICE only | 24GB-FULL existing target unchanged; Windows matched rerun; do not download identical weights. |
| [YTan2000/Muse-Glimmer-1.5-30B-TQ](https://huggingface.co/YTan2000/Muse-Glimmer-1.5-30B-TQ/tree/75d3cb97f547d0ef5c77f651de86edc5b1770e2f) | `75d3cb97f547` · 2026-12-19 15:16:58Z | New model packaging | 14.08 GiB TQ_L + 2.74 GiB Q8 draft. tqLLM 3.5.0 platform/loader proof first; no official Windows wheel verified. |
| [beamster/NemoChonk-Flash-422B-A24B-Preview-Sushi-STQ-2.4bpw](https://huggingface.co/beamster/NemoChonk-Flash-422B-A24B-Preview-Sushi-STQ-2.4bpw/tree/be5115d636d72e4d6d0404ac1fae4bd3a18835b6) | `be5115d636d7` · 2026-12-19 23:26:32Z | New repo; expert metadata after known pin | 111.73 GiB target alone; no single tested host can demonstrate sufficient headroom; only reviewed SSD mode if proven. |
| [beamster/NemoChonk-Nano-95B-A7B-Preview-Sushi-STQ-2bpw](https://huggingface.co/beamster/NemoChonk-Nano-95B-A7B-Preview-Sushi-STQ-2bpw/tree/78ded7744544c0573905e73121c1a80661106d46) | `78ded7744544` · 2026-12-19 23:26:32Z | New repo; expert metadata after known pin | 26.95 GiB target; supported Sushi loader, M5/host-RAM offload only when safe headroom. |
| [ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF](https://huggingface.co/ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/f3fb9c7ea5b4f026692ac12c81666e7692a6ed2b) | `f3fb9c7ea5b4` · 2026-12-19 10:50:10Z | New/revised target + MTP | Q2_K 41.19 GiB + MTP3.29 GiB; M5 too tight normally, Windows mixed placement/SSD only with proven runtime. |
| [harness-hub/Qwen4-35B-A3B-pi-adapted](https://huggingface.co/harness-hub/Qwen4-35B-A3B-pi-adapted/tree/a611deb0aa902252cea5898bdbef556713887fed) | `a611deb0aa90` · 2026-12-19 13:27:59Z | README/figure only | Original adapter tensors identical; compare independently to converted GGUF where applicable. |
| [harness-hub/Qwen4-35B-A3B-pi-adapted-GGUF](https://huggingface.co/harness-hub/Qwen4-35B-A3B-pi-adapted-GGUF/tree/116267717257bdf6e771d005fe033cba0e4fcf7b) | `116267717257` · 2026-12-19 13:27:48Z | Added standalone F16 adapter | 13,768,288 bytes; requires Qwen4 base and LoRA-compatible engine. Q8_0 full 60 GB not a single full-GPU route. |
| [joshuaswarren/SelfForge-35B](https://huggingface.co/joshuaswarren/SelfForge-35B/tree/96259d20f8aeee94ae5694587c353a9c1cbf81fc) | `96259d20f8ae` · 2026-12-20 02:44:06Z | Gen6 merged checkpoints + specialist adapter | 33.08 GiB Q4_K_M, ~29.1 GiB MLX, 55 GiB Q8_0. The [Gen6 specialist adapter source card](https://huggingface.co/joshuaswarren/SelfForge-35B-Gen6-AppleSilicon-LoRA/tree/6fc8ec684122fa9eb0f393331b6e3cf4e0147bf8) declares the Gen6 merged MLX base; qualify that base first. |
| [magnitudedev/DeepSeek-V4.1-Flash-1214-GGUF](https://huggingface.co/magnitudedev/DeepSeek-V4.1-Flash-1214-GGUF/tree/4af51a45a574c17eff8f0565aa6d512eb5e05334) | `4af51a45a574` · 2026-12-19 01:16:32Z | IQ2_XXS and IQ3_XXS shards changed | Very large full model; only explicit supported SSD expert route and sufficient disk; do not conflate with old MoE weights. |
| [magnitudedev/NemoChonk-Nano-95B-A7B-Preview-GGUF](https://huggingface.co/magnitudedev/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/b99721efdfe499cb2bd82ef70085ea26277194a2) | `b99721efdfe4` · 2026-12-18 18:15:49Z | IQ2_XXS and IQ3_XXS changed | 27.68 / 38.18 GiB targets + 1.68 GiB MTP if used; Apple SSD-backed route or Windows GPU + RAM when safe. |
| [meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/tree/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa) | `4bc2b4050e6e` · 2026-12-18 21:19:44Z | New base release | BF16 target 54 GiB, no single full-GPU/48 GiB fully resident; use exact quant artifact below or verified host offload. |
| [meta-models/Muse-Glimmer-1.5-30B-ExecuTorch](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-ExecuTorch/tree/e290bb1556dce9ffc4d90b19ee819ea3b5ad89f9) | `e290bb1556dc` · 2026-12-19 00:46:28Z | New release/restored byte-identical tested pin | 15.12 GiB metal text PTE; RC7 verified release; initial native CUDA backend may require compatible kernels; check actual architecture fit. |
| [meta-models/Muse-Glimmer-1.5-30B-GGUF](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) | `916bf4e6737f` · 2026-12-18 21:19:48Z | New release, latest README | 14.61 GiB INT4 target +1.75 GiB DFlash draft; Apple and CUDA where engine supports format. |
| [mistralai/NemoChonk-Nano-95B-A7B-Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/8b1fcd46eae2d962c3ccdab0d1dc929990ac2a07) | `8b1fcd46eae2` · 2026-12-18 17:04:27Z | README only | Prior source tensor bytes unchanged; 58.96 GiB consolidated weight; favor compatible quants for fleet. |
| [mlx-community/NemoChonk-Nano-95B-A7B-Preview-oQ4e-mtp](https://huggingface.co/mlx-community/NemoChonk-Nano-95B-A7B-Preview-oQ4e-mtp/tree/764746fac552478b10594a3bd6989e3b6e26b608) | `764746fac552` · 2026-12-18 13:04:07Z | README only | Card requires oMLX v0.8.6+. ~54 GiB weights; no 48 GiB full-memory route proven. |
| [ukisai/Swift-Inkling-2-Mini](https://huggingface.co/ukisai/Swift-Inkling-2-Mini/tree/2ac3c8d55072b6d6f0870c1a03b1d157f0e29e60) | `2ac3c8d55072` · 2026-12-18 12:15:47Z | README only | Existing ~18.19 GiB model +0.59 GiB MTP; reuse if compatible loader and headroom. |
| [ukisai/Swift-Inkling-2-Mini-GGUF](https://huggingface.co/ukisai/Swift-Inkling-2-Mini-GGUF/tree/e5ebfb571e094cf85b17a3be3831eea33d1d5679) | `e5ebfb571e09` · 2026-12-18 12:15:44Z | README only | Same weights as previous pin; use prior verified compatible quant. |
| [ukisai/Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/tree/1b5a2e9eaf9d57d36a89038e9dfcf17cf603e10f) | `1b5a2e9eaf9d` · 2026-12-18 12:15:54Z | README only | Full-precision source checkpoint exceeds 48 GiB fully resident; reuse supported quant variants. |
| [ukisai/Swift-Qwen4-35B-A3B-GGUF](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/tree/13978aa0c053a7fc10fd10b8e68daf6bb4627f10) | `13978aa0c053` · 2026-12-18 12:15:51Z | README only | Existing same quant bytes; rerun compatible runtime if headroom. |
| [ukisai/Swift-Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-MLX-4bit/tree/cf1fc96742a78e5728aa379c913ef8c5f2830595) | `cf1fc96742a7` · 2026-12-18 12:15:51Z | README only | Existing ~36 GiB MLX package, Apple-only native with headroom. |
| [verycoololiver/Qwen4-35B-A3B-Agent-LoRA-GGUF](https://huggingface.co/verycoololiver/Qwen4-35B-A3B-Agent-LoRA-GGUF/tree/69f4b632f49f1852e3074751c27ad5ad3949f5be) | `69f4b632f49f` · 2026-12-18 21:48:40Z | PI all-efforts F16 adapter changed | 13,768,768 bytes; card explicitly supports stock Qwen4 GGUF including Unsloth; compare exact bare base and reviewed adapter. |

## Scope and repeat policy

Metadata-only changes preserve previously measured tensor identities. Reuse checksum-confirmed weights rather than creating duplicate downloads. Whenever a runtime or harness changes, retain the earlier pinned control and rerun the matched native and direct workloads where the actual hardware supports the model. Keep zero-provider admissions and model accuracy failures distinct. The user-directed [model exclusion list](../benchmarks/source-watch/model-blacklist.json) remains enforced. Runtime histories retain every previous observation. No score is assigned to an inaccessible candidate or an unrun case.

The full current and prior version record is published in the [source tracker](source-watch/).

## Published runtime and tooling releases in the same window

31 authenticated GitHub release responses returned exact revision and asset metadata with no access failures. The list is the latest published release for each tracked repository and includes supporting benchmark/framework releases. A release is a candidate for testing only when its loader, operating system, driver and target model have a reviewed compatible route.

| Source | Published release | Release UTC | Revision |
|---|---|---|---|
| [ashhart/TensorFold](https://github.com/ashhart/TensorFold/releases/tag/v1.4.7) | `v1.4.7` | 2026-12-19T23:14:56Z | `beb7f1f4e40e` |
| [AtomicBot-ai/atomic-engine](https://github.com/AtomicBot-ai/atomic-engine/releases/tag/atomic-v0.1.66-r9) | `atomic-v0.1.66-r9` | 2026-12-20T04:00:24Z | `d277d266335a` |
| [beamivalice/sushi](https://github.com/beamivalice/sushi/releases/tag/v1.11.1) | `v1.11.1` | 2026-12-19T13:28:02Z | `be18c55e83f0` |
| [bpx03/QEngine](https://github.com/bpx03/QEngine/releases/tag/v2.5.0) | `v2.5.0` | 2026-12-19T13:21:23Z | `2cfbac789904` |
| [catonooka/nefon](https://github.com/catonooka/nefon/releases/tag/v0.5.0) | `v0.5.0` | 2026-12-19T03:13:31Z | `c408da3dc213` |
| [ddalcu/mlx-serve](https://github.com/ddalcu/mlx-serve/releases/tag/v26.12.6) | `v26.12.6` | 2026-12-18T19:53:36Z | `a00efdb9d1a6` |
| [ewhacc/tandem.cpp](https://github.com/ewhacc/tandem.cpp/releases/tag/v0.7.3) | `v0.7.3` | 2026-12-18T06:47:56Z | `24fcb784f1d6` |
| [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13526) | `b13526` | 2026-12-19T22:41:55Z | `d2413cefa046` |
| [harbor-framework/harbor](https://github.com/harbor-framework/harbor/releases/tag/v0.30.0) | `v0.30.0` | 2026-12-18T19:13:19Z | `90994b2f24c3` |
| [Incept5-AI/inferd](https://github.com/Incept5-AI/inferd/releases/tag/v0.8.0) | `v0.8.0` | 2026-12-18T14:01:47Z | `ebc8c3b18e8b` |
| [incoai/splash](https://github.com/incoai/splash/releases/tag/1.9.0) | `1.9.0` | 2026-12-20T00:46:47Z | `5ec5eb710e54` |
| [JakeATX/llamAmpere](https://github.com/JakeATX/llamAmpere/releases/tag/v0.9.1.2) | `v0.9.1.2` | 2026-12-19T04:37:37Z | `b28b4a0899f2` |
| [jundot/omlx](https://github.com/jundot/omlx/releases/tag/v0.8.7) | `v0.8.7` | 2026-12-18T17:20:52Z | `70b48f6a0232` |
| [magnitudedev/magnitude](https://github.com/magnitudedev/magnitude/releases/tag/%40magnitudedev/cli%400.3.43) | `@magnitudedev/cli@0.3.43` | 2026-12-20T01:39:55Z | `f951716cbf30` |
| [meta-models/muse-inference](https://github.com/meta-models/muse-inference/releases/tag/v0.1.0rc7) | `v0.1.0rc7` | 2026-12-19T16:30:05Z | `0cad95b10701` |
| [ml-explore/mlx](https://github.com/ml-explore/mlx/releases/tag/v0.33.0) | `v0.33.0` | 2026-12-18T07:28:54Z | `e3bfb83227c5` |
| [mw00/project-maya](https://github.com/mw00/project-maya/releases/tag/v1.2.32) | `v1.2.32` | 2026-12-19T15:22:43Z | `83f43b71fd85` |
| [Niko1221/Strata](https://github.com/Niko1221/Strata/releases/tag/v0.2.35) | `v0.2.35` | 2026-12-19T13:57:21Z | `1503ce9f3b2b` |
| [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent/releases/tag/canary.20261219T064340Z-v1.0.7) | `canary.20261219T064340Z-v1.0.7` | 2026-12-19T07:24:10Z | `62d8d8523fc0` |
| [paperniuk/splash](https://github.com/paperniuk/splash/releases/tag/1.8.2-m1.1) | `1.8.2-m1.1` | 2026-12-19T19:09:23Z | `4e1b206cf26b` |
| [qwegnai/qwegn](https://github.com/qwegnai/qwegn/releases/tag/v0.55.2) | `v0.55.2` | 2026-12-19T02:15:53Z | `537ae4cdb994` |
| [raspy135/SmallTide](https://github.com/raspy135/SmallTide/releases/tag/v0.4.2) | `v0.4.2` | 2026-12-19T16:55:22Z | `9019b914437c` |
| [RiccardoTOTI/strata-metal](https://github.com/RiccardoTOTI/strata-metal/releases/tag/v0.3.01-metal.1) | `v0.3.01-metal.1` | 2026-12-19T17:53:36Z | `a884b69bd921` |
| [sfumato-ai/seppia](https://github.com/sfumato-ai/seppia/releases/tag/v0.8.1) | `v0.8.1` | 2026-12-20T02:12:41Z | `ea46446f1e23` |
| [turbo-tan/tqllm](https://github.com/turbo-tan/tqllm/releases/tag/v3.5.0) | `v3.5.0` | 2026-12-19T15:13:57Z | `257ca7e19b81` |
| [turboderp-org/exllamav3](https://github.com/turboderp-org/exllamav3/releases/tag/v1.7.5) | `v1.7.5` | 2026-12-19T23:00:03Z | `030a1bd4e710` |
| [unslothai/llama.cpp](https://github.com/unslothai/llama.cpp/releases/tag/b13171-mix-036ab38) | `b13171-mix-036ab38` | 2026-12-19T10:21:24Z | `247713b8dbb0` |
| [unslothai/unsloth](https://github.com/unslothai/unsloth/releases/tag/v0.1.939-beta) | `v0.1.939-beta` | 2026-12-19T09:13:39Z | `f1476d3006c1` |
| [vllm-project/vllm-metal](https://github.com/vllm-project/vllm-metal/releases/tag/v0.35.0.dev20261220053301) | `v0.35.0.dev20261220053301` | 2026-12-20T05:37:09Z | `c0ecf7c7b5c2` |
| [zach0028/oxil](https://github.com/zach0028/oxil/releases/tag/v0.1.10) | `v0.1.10` | 2026-12-19T12:33:21Z | `11419090bdf7` |
| [zephel01/Abyss](https://github.com/zephel01/Abyss/releases/tag/v1.3.282) | `v1.3.282` | 2026-12-19T20:36:13Z | `6f95742eb0e2` |

Splash 1.9.0 and Muse Inference RC7 remain tested/staged candidate runtimes on M5 Pro. The new Seppia 0.8.1 publication provides Windows CUDA 12.8 and 13.4 archives with declared SHA-256 digests. Atomic Engine r9 reuses byte-identical r8 archives; it extends the Linux CUDA 13 compatibility list. Magnitude CLI 0.3.43 also contains a Metal attention output fix and additional Ergo model support. The current vLLM-Metal prerelease changes NAX prefill tiling. These release facts do not imply measured fleet gains. Preserve exact artifacts and run a same-host control before interpreting speed and accuracy.

## Current fleet benchmark coverage

The [per-repository and per-host coverage ledger](../results/architecture-sweep/dec20-model-update-coverage.json) tracks all 23 updated model sources across five independent systems. The [intelligence scorecard](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/fleet-model-update-coverage) displays each host's status, with separate masks for direct shared-code throughput, intelligence panel, native acceptance, the full native capability suite, filled-context tiers, reasoning comparisons and Windows placement. Staging, blocked or in-progress cells remain visible. No throughput or quality numbers are imputed to an untested route. This is an incremental publication while the fleet sweep continues.

## Mac A PI PEFT versus bare Qwen4 at 64K

Mac A tested the same pinned Unsloth Qwen4 target `3260a77d6f04ad2a5b227b1915b6a1d148140fad`, Inco DFlash2 draft `c5a9152602aa9af9165e518f1df3aa09688217fe` and Splash 1.9.0 `5ec5eb710e54bbb0e46b0c96bffb87dfad9258bd`. One arm applies the exact [harness-hub PI PEFT revision](https://huggingface.co/harness-hub/Qwen4-35B-A3B-pi-adapted/tree/a611deb0aa902252cea5898bdbef556713887fed), adapter tensor SHA-256 `5f061474dc444496764d8f69412aba779024b3918b0a2ac1412547e28c6cf482`. The other uses no adapter. Identical 65,536-token cap, INT8 KV, 12 GiB routed expert budget and standalone host. The distinct GGUF adapter packaging is a different pending route. Both arms were torn down and original production restored. [Measured configuration, native acceptance and all direct samples](../results/architecture-sweep/dec20-mac-a-pi-splash-matched.json).

| Direct shared-code fixture | Bare decode (tok/s) | PI PEFT decode (tok/s) | Bare first token (s) | PI PEFT first token (s) |
|---|---:|---:|---:|---:|
| Short (~430 input) | 182.91 | 178.47 | 0.605 | 0.618 |
| Medium (~2,824 input) | 189.70 | 184.40 | 1.054 | 1.063 |
| Long (~9,754 input) | 200.22 | 200.32 | 3.075 | 3.131 |

Three matched fresh repeats per input tier, 128 output tokens. Both typed tool round trips and independent native Hermes inventory/dependency-stages coding cases passed at Low, including one verified delegated child workflow. Native singleton inventory took 29.976 s bare / 18.105 s PI, dependency-stages 58.421 s bare / 69.379 s PI. No general native speed superiority follows from these two different workflows; repeat independently with the same fixture. The 54-case direct public intelligence pilot used temperature 0, Off, response cap 1,024, the same panel digest and uniform explicit-answer v2 offline grade.

| Intelligence pilot | Bare normalized | PI PEFT normalized | Bare strict | PI PEFT strict |
|---|---:|---:|---:|---:|
| MMLU-Pro | 8/14 | 8/14 | 6/14 | 6/14 |
| ARC Challenge | 8/8 | 8/8 | 6/8 | 4/8 |
| AIME 2024 | 1/6 | 2/6 | 1/6 | 1/6 |
| MATH-500 integer subset | 5/6 | 5/6 | 4/6 | 3/6 |
| GSM8K | 7/8 | 7/8 | 7/8 | 7/8 |
| IFEval single-instruction | 7/8 | 8/8 | 7/8 | 8/8 |
| HumanEval+ independent tests | 3/4 | 3/4 | — | — |
| GPQA Diamond | Blocked | Blocked | — | — |
| Pilot aggregate | **39/54 (72.22%)** | **41/54 (75.93%)** | 31/50 | 29/50 |

The normalized pilot improves by two answers for the adapter, while the strict-format score decreases by two answers on the 50 eligible checks. This small fixed pilot is insufficient to establish a full intelligence score or sustained improvement on a large standardized test. The 10-category weighted intelligence score stays unmeasured. No default recommendation change. [Bare pilot receipt](../results/intelligence/dec20-mac-a-qwen4-base-pilot.json) · [PI PEFT pilot receipt](../results/intelligence/dec20-mac-a-qwen4-pi-pilot.json) · [Pinned intelligence methodology](intelligence-benchmark-methodology.md).

## Atomic Muse header-only loader admission

Both current Atomic standard and uncensored Q4_K_M GGUF headers were read within a strictly bounded 16 MiB range for each target. Splash 1.9.0 parsed `muse-glimmer`, 52 layers, 202,048 vocabulary, embedded gpt2/llama4 tokenizer, and derived the configuration and tokenizer without loading weights. Their embedded chat template digests match exactly: `ea996e9c9830d740c1527fbd51a3dd88ef2633bbfce9a6e969b2d617af5f5be3`. The template explicitly supports learned reasoning strengths Low 8, Medium 32, High 256 and XHigh 512; Off is not supported. The actual engine header-only model-check also accepted both with the official BF16 assistant config at [revision f8417c127ef8](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/tree/f8417c127ef82fd30337acd210ea2a89c9f9f65c). Its assistant is 5,544,328,424 bytes and must be staged as a BF16 Safetensors/config directory for this Splash path, distinct from the llama.cpp GGUF draft. The loader derived both target memory plans; those plans are not proof of runtime free-memory fit. No model was loaded and no throughput or quality was measured in the header-only check. [Immutable file digests, template metadata and engine outputs](../results/architecture-sweep/dec20-atomic-muse-splash-header-admission.json).

## Mac B Muse Inference RC7 public intelligence pilot

The same fixed 54-case direct API pilot completed on the official Muse Glimmer 1.5 30B ExecuTorch INT4 text target at RC7 with 65,536-token context, requested Medium and verified published template mapping to learned strength 32. Token budgets, temperature and offline extraction were the same across the fixed pilot; reasoning differs from the Mac A Off arms. Results must therefore remain in a separate matched effort cohort. Normalized scores were MMLU-Pro 8/14, ARC Challenge 8/8, AIME 2/6, MATH-500 integer subset 5/6, GSM8K 7/8, IFEval 8/8 and independently graded HumanEval+ 3/4, for **41/54 (75.93%)**; strict-format outcome **38/50 (76%)** for the eligible tasks. GPQA remained gated. One generated code case had no valid answer and three passed the sandboxed grading. Native typed tool smoke succeeded; the independently graded native coding case completed at 100/100 with 42.626 provider-reported-window decode tok/s, 34.392 end-to-end tok/s, 89.468 seconds total, 689 reasoning tokens, and seven completed provider requests. All seven native cases have subsequently executed; the complete independent grades and recovery details are below. [Sanitized direct pilot receipt](../results/intelligence/dec20-mac-b-muse-rc7-pilot.json) · [Native coding receipt](../results/intelligence/dec20-mac-b-muse-rc7-native-coding.json).

## Windows PI GGUF adapter recovery and direct pilot

Both Windows hosts used llama.cpp b13526 CUDA 12.4, the exact PI F16 GGUF adapter at revision `116267717257bdf6e771d005fe033cba0e4fcf7b` and the pinned GGML Q4_K_M target `3491e7cd686ae33d406931faf76db98fc6cb9c06`, with 65,536-token slot and Q8 KV. Mixed placement requested host PLE and 26 CPU MoE layers. Host A completed all nine fresh shared-code requests. Host B completed six short/medium requests, then encountered a CUDA illegal-memory-access error before long-prefill completion. Its isolated benchmark and owned gateway processes were stopped and earlier resource state restored. The two available mixed-route tiers and B's remaining tier are recorded without treating the infrastructure failure as model quality.

| Shared-code median (three repeats) | Windows 3090 A mixed (tok/s) | Windows 3090 B mixed (tok/s) | Windows 3090 B alternate (tok/s) |
|---|---:|---:|---:|
| Short | 26.86 | 16.52 | 27.13 |
| Medium | 26.71 | 16.17 | 26.53 |
| Long | 29.64 | Blocked CUDA error | 26.29 |

B's alternate run used the byte-identical updated Xylolabs 24GB-VRAM-FULL target at `ab0db1d219ad7c6b5cc2893de2182edabf336d58`, the same PI F16 adapter, Q4 KV, 64,000 context and explicit full-GPU placement request. Its measured GPU headroom and memory were recorded, but strict per-buffer placement proof was unavailable in this run. The different quant and KV make the alternate a separate cohort. [A shared-code](../results/architecture-sweep/dec20-windows-a-pi-harness-shared.json) · [B mixed partial](../results/architecture-sweep/dec20-windows-b-pi-harness-partial.json) · [B alternate shared-code](../results/architecture-sweep/dec20-windows-b-pi-harness-full-gpu-shared.json).

The initial A installed native CLI launch exited before any provider request and no quality grade was assigned. B's independently verified foreground gateway recovered native coding acceptance and achieved 100/100, 12/12 hidden tests, eight provider requests, 26.644 decode tok/s, 21.196 end-to-end tok/s and 224.523 s inclusive task duration (17.921 s foreground gateway startup). Measured on its alternate Xylolabs requested full-GPU configuration; A recovery remains separate. [A initial native admission](../results/intelligence/dec20-windows-a-pi-harness-native-admission.json) · [B coding receipt](../results/intelligence/dec20-windows-b-pi-harness-native-coding.json).

Windows A also completed all 54 selected direct pilot questions at Off (GPQA remains blocked). Normalized and strict results are 38/54 and 30/50, respectively. This is the same 54-case semantic panel as Mac A and Mac B. Raw panel bytes differ solely in Windows CRLF versus Mac LF: Mac raw SHA-256 `75cbe1f11415aa47d9343ccdbcaaf12084782ce4a07358d5e8053adaf946f26e`; Windows raw SHA-256 `538ab746e6971d059302764ac7620355949e7424e4eadf084e26bcd36ef7ba39`. Both Windows panels and the Mac panel have identical canonical semantic JSON SHA-256 `f73d5f35560b0518c2c27991bf7b632bf48c4ae93742ba40bb4cceae8fcfa351`, and all 54 ordered case structures, IDs, prompts, answers and tests match. The same semantic panel is necessary but not sufficient for comparing different model, reasoning or placement settings. [Windows A public pilot receipt](../results/intelligence/dec20-windows-a-pi-harness-pilot.json).

## Windows 3090 B direct pilot

Windows B completed the same semantic panel on the alternate Xylolabs 24GB-VRAM-FULL target at 64,000 context with Q4 KV and explicit CUDA placement request. Normalized results were MMLU-Pro 10/14, ARC 8/8, AIME 2/6, MATH integer 6/6, GSM8K 8/8, IFEval 7/8 and HumanEval+ 3/4: **44/54 (81.48%)**, strict-format 32/50. Both Windows panels requested Off, but A and B target quant, context and KV differ; no matched placement or quant-quality causal conclusion follows. [Windows B pilot receipt](../results/intelligence/dec20-windows-b-pi-xylolabs-pilot.json).

Windows B also completed independently graded native agentic and websearch cases on its isolated Xylolabs route, both 100/100, at 26.701 and 26.525 decode tok/s respectively. The earlier native coding case scored 100/100. [Agentic receipt](../results/intelligence/dec20-windows-b-pi-harness-native-agentic.json) · [Websearch receipt](../results/intelligence/dec20-windows-b-pi-harness-native-websearch.json). Remaining native grades are updated in the coverage ledger as they complete.

## Mac B RC7 complete seven-workload native Hermes suite

All seven actual native runs completed. Initial Chrome grading for the dashboard could not produce browser evidence; the independent browser grader subsequently verified filter, graph, detail, scan, hide-offline and count functionality, recording 100/100 on the same generated artifact. The original partial infrastructure attempt is preserved in the dashboard receipt. SVG vector generation is the measured image task. The shared [lifecycle receipt](../results/architecture-sweep/dec20-mac-b-muse-rc7-lifecycle.json) records the initial memory admission block, successful retry, typed tool smoke and final restoration to the original 524,288-token production service with normal pressure. Benchmark context was configured and advertised at 65,536; the native worker context argument was not independently observed. The official template maps Medium to strength32 and the actual Medium native requests were verified.

| Native workload | Score (/100) | Decode (tok/s) | End-to-end (tok/s) | Wall (s) |
|---|---:|---:|---:|---:|
| [Coding](../results/intelligence/dec20-mac-b-muse-rc7-native-coding.json) | 100 | 42.626 | 34.392 | 89.468 |
| [Agentic](../results/intelligence/dec20-mac-b-muse-rc7-native-agentic.json) | 100 | 57.663 | 25.063 | 82.790 |
| [Websearch](../results/intelligence/dec20-mac-b-muse-rc7-native-websearch.json) | 100 | 48.843 | 28.657 | 83.086 |
| [Troubleshooting](../results/intelligence/dec20-mac-b-muse-rc7-native-troubleshooting.json) | 95 | 46.161 | 34.808 | 104.661 |
| [Image generation (SVG)](../results/intelligence/dec20-mac-b-muse-rc7-native-image_generation.json) | 100 | 52.075 | 43.770 | 167.216 |
| [Dashboards](../results/intelligence/dec20-mac-b-muse-rc7-native-dashboards.json) | 100 | 52.759 | 42.300 | 160.971 |
| [Object design](../results/intelligence/dec20-mac-b-muse-rc7-native-object_design.json) | 100 | 39.921 | 33.781 | 146.681 |

The seven-case native rubric mean is **99.29/100**. It measures the fixed applied workflow suite; the ten-category weighted intelligence score remains incomplete because full standardized coverage has yet to be gathered.

## Equivalent PI GGUF adapters

The harness-hub `116267717257bdf6e771d005fe033cba0e4fcf7b` and verycoololiver `69f4b632f49f1852e3074751c27ad5ad3949f5be` F16 GGUF packages have different file SHA-256 signatures and identical adapter tensors. The [complete tensor equivalence proof](../results/architecture-sweep/dec20-pi-f16-gguf-tensor-equivalence.json), reproducible with the [GGUF F16 comparison script](../benchmarks/architecture-sweep/compare-pi-lora.py), compares all 80 names, shapes, GGML types and raw tensor hashes, with common manifest SHA-256 `5bc90b0852862a48fecbcdc95ffcb4ccb392e541f0fa86e389ca9b147049013a`, the same `qwen4exp` architecture and alpha 64.0. The queue preserves both provenance pins and uses the harness-hub representative for identical Windows host, base, runtime, precision and protocol. Pending placement and effort tests remain queued on the representative. The original PEFT and merged checkpoint routes retain their independent requirements.

[Portable Mac staging, exact launcher flags and benchmark reproduction](dec20-mac-runner-methodology.md).

## Resume the outstanding test matrix

The [immutable model revision manifests](../benchmarks/architecture-sweep/dec20-model-revision-manifests.json) preserve current file names, sizes, SHA-256 signatures where declared upstream, and verified comparisons against earlier revisions for all 23 tracked model sources reviewed in this window. A source repository revision can change independently of its checkpoint bytes.

The [resumable fleet update queue](../benchmarks/architecture-sweep/dec20-model-update-queue.json) records all 115 source/host combinations, their admission reasons, remaining test families and published evidence. Rebuild it with `python3 benchmarks/architecture-sweep/build-dec20-update-queue.py` after updating the coverage ledger. Refresh upstream sources and both exclusion lists before each scheduled pass, resolve immutable target, quant, adapter, draft and runtime revisions, confirm bytes against the file manifests, then select eligible unfinished cases per host. Reuse completed results only for identical effective artifacts, runtime, hardware and test protocol. If two source packages contain equivalent tensors, retain both source revisions and the tensor equivalence evidence.

Run one admitted candidate at a time on each independently available host. Preserve typed tool acceptance, matched three-repeat shared-code throughput, the fixed 54-case intelligence pilot, full standardized benchmark coverage, and the seven native Hermes capability cases as independent test families. Extend filled contexts through the supported 16K, 64K, 128K, 256K, 512K and 1M tiers. Verify rendered Off, Low, Medium, High and XHigh controls individually where supported. On Windows verify full GPU, GPU plus RAM, GPU plus RAM plus SSD and RAM-only placement when the runtime provides a compatible execution path. Record actual context, cold/warm recall, first-token latency, decode, task quality, memory headroom and tensor/KV placement. Recheck blocked admission when conditions change, retaining the original blocker and any recoverable failures. The matrix distinguishes pilots from full benchmark runs and marks each unmeasured tier pending or explicitly unsupported. No paired RDMA tests are included in this standalone sweep.

## Mac A Atomic uncensored Muse at 64K

The exact changed [AtomicChat uncensored Q4_K_M revision](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/8ef2a4b676103e8541a885c86f28203a9b0e49d4) was loaded with verified 16,935,316,192-byte target SHA-256 `8550cacbb313e343263de526873a3b2300da712b92e7600be4e3b1301c7381a3`, Splash 1.9.0, the official BF16 DFlash2 assistant at `f8417c127ef82fd30337acd210ea2a89c9f9f65c`, INT8 KV, language-only serving, Medium strength32 and 65,536-token context. The memory gate measured 30,512,545,792 bytes available after idle suspension. The direct shared-code fixture completed three repeats at every input tier. The separate short-output recall probe failed at 8,697 input tokens; cause is not established. The dedicated ledger subsequently recovered at larger actual inputs using the mandatory Medium setting and 1,024-output cap. The standard matched control subsequently completed on the same host and runtime (see comparison below).

| Shared-code tier | Median input (tokens) | Median decode (tok/s) | First token (s) |
|---|---:|---:|---:|
| Short | 507 | 109.48 | 0.749 |
| Medium | 2,617 | 83.79 | 3.552 |
| Long | 8,723 | 77.48 | 11.770 |

The 54-case public direct pilot at Medium32 achieved **41/54 (75.93%)** normalized and 37/50 strict-format eligible checks. It scored MMLU-Pro 8/14, ARC 8/8, AIME 1/6, MATH-500 selected integer answers 5/6, GSM8K 8/8, IFEval 7/8 and HumanEval+ 4/4 with independent sandboxed tests. GPQA remains gated. Native typed Low smoke and two Medium inventory/dependency-stages independent acceptance cases passed; wall durations 29.997 and 51.972 seconds. Production was restored. This run remains a separate cohort from the official RC7 implementation on Mac B and the Off Qwen4 PI panel. [Direct, lifecycle and native acceptance](../results/architecture-sweep/dec20-mac-a-atomic-muse-uncensored.json) · [Per-case sanitized intelligence pilot](../results/intelligence/dec20-mac-a-atomic-muse-uncensored-pilot.json).

### Windows A actual mixed placement

The [verbose recovery placement proof](../results/architecture-sweep/dec20-windows-a-pi-harness-mixed-placement-proof.json) used the same pinned model, PI GGUF adapter and context/KV configuration as Windows A's measured direct cohort. It identified 8,629.46 MiB CUDA0 weights, 11,747.31 MiB CUDA_Host weights, and 10,986.57 MiB CPU weights including the PLE tensor, 850 MiB CUDA KV, and 13.12 MiB CUDA LoRA. The nominal 41/41 layer offload label alone would have been misleading. This is a verified GPU-plus-resident-RAM configuration; SSD-backed and RAM-only routes remain pending where compatible. No larger-model throughput or other placement inference is assigned from this startup proof.

### Atomic uncensored filled-context recovery

| Window | Actual input (tokens), cold / warm | Cached input (tokens), cold / warm | First visible token (s), cold / warm | Provider decode (tok/s), cold / warm | Exact recall, cold / warm |
|---|---:|---:|---:|---:|---:|
| 16K | 15,556 / 15,555 | 0 / 12,288 | 31.483 / 19.445 | 63.684 / 57.322 | 3/3 / 3/3 |
| 64K | 62,232 / 62,231 | 0 / 62,208 | 108.719 / 14.713 | 52.608 / 57.325 | 3/3 / 3/3 |

The original 8,697-input 48-output recall failure remains recorded. The dedicated fresh 16K and64K ledger uses the model's mandatory Medium32 and 1,024-output limit, with complete recall at both cold and warm conditions. Decode uses provider predicted-generation timing, including generated reasoning, with first visible token separately recorded. Other filled tiers remain pending. The original standalone Qwen4 production service was restored and the temporary uncensored weights were removed after measurement to preserve safe disk headroom for the matched standard arm. [Ledger and lifecycle receipt](../results/architecture-sweep/dec20-mac-a-atomic-muse-uncensored-ledger.json).

### Mac B TQ_M Metal loader admission

Mac B staged and SHA-256-verified TQllm 3.5.0, MLX 0.32.4, the exact updated YTan2000 Muse TQ_M target and Q4_0 assistant. The memory gate measured 27,276,181,504 safe available bytes after suspension. The loader exited before readiness with `MLX dense forward requires qwen3 or qwen35 architecture`. Reviewed pinned source shows a distinct Muse backend expects HF safetensor folders; the tested target and assistant were GGUF. The production service was restored at its original context. This is an incompatible artifact/Metal loader route with no inference or accuracy measurement. A compatible CUDA route remains a separate admission question. [Model, wheel and source-pin proof](../results/architecture-sweep/dec20-mac-b-tq-m-loader-admission.json).

### Windows A native coding recovery

Windows A's mixed Q8 route recovered a successful native coding final event after the post-turn SQLite telemetry collector raised an OperationalError. Independent grading verified all acceptance checks, 100/100. Engine telemetry scoped to the final event measured 28.72 decode tok/s across 12 scoped requests. The native final event duration was 322.221 seconds; process-wrapper wall and reasoning token count remain unavailable after the collector exception. There was no second inference fabricated for the recovery. [Native receipt and independent grade](../results/intelligence/dec20-windows-a-pi-harness-native-coding-recovered.json).

The expanded [15,079-case panel plan](../benchmarks/intelligence/expanded-panel-manifest.json) and [bounded batch and resume instructions](intelligence-benchmark-methodology.md#expanded-dataset-plan-and-measured-aime-family) are now available for outstanding full standardized testing. The full AIME family has since completed on the matched bare and PI routes; the other expanded families remain planned or gated. The fixed 54-case pilots remain separate.

### Mac B Nano Magnitude SSD planner admission

The exact source-pinned Nano IQ2_XXS candidate was assessed by Magnitude 0.3.43 at a conservative 18 GiB unified-memory cap with an additional 8 GiB reserve. Its metadata-only planner reported the following before model load. The 512K and 1M forecasts have very little slack, so actual memory admission and measured quality and throughput remain required. These are computed placements and no inference rates are assigned.

| Context (tokens) | Predicted resident expert slots (/512) | Predicted cold expert disk placement (bytes) | Model-plan remaining (bytes) |
|---|---:|---:|---:|
| 65,536 | 222 | 13,170,769,920 | 3,511,321,061 |
| 131,072 | 222 | 13,170,769,920 | 2,615,604,165 |
| 262,144 | 222 | 13,170,769,920 | 816,727,897 |
| 524,288 | 162 | 15,895,756,800 | 17,983,653 |
| 1,048,576 | 6 | 22,980,722,688 | 38,060,024 |

[Source-pinned metadata planner and lifecycle evidence](../results/architecture-sweep/dec20-mac-b-nano-magnitude-planner.json). Exact weight download was hash verified. An initial load-plan HTTP 409 prices_pending was recorded, then runtime calibration recovered and the exact model reached readiness. The first actual load placed 28/512 expert slots in Metal memory with 22,799,056,896 cold expert bytes on SSD and 5,517,876,086 bytes total runtime claim. A later actual active-panel snapshot measured 201/512 slots, 14,126,137,344 cold SSD bytes and 16,464,827,366 bytes total claim. Low direct 20-token smoke decoded at 25.107 tok/s and native typed read-file smoke passed at 33.706 tok/s. These are measured admission/short probes, not sustained performance or filled 64K recall. The standardized direct panel subsequently completed; latest independent native results appear below. [First loader recovery](../results/architecture-sweep/dec20-mac-b-nano-first-load-plan.json) · [Actual admission, dynamic placement and typed smoke](../results/architecture-sweep/dec20-mac-b-nano-ssd-live-admission.json). Over 60.239 seconds of active panel generation, Darwin process-attributed I/O reported 150,441,459,712 additional read bytes from the same inference worker (2.497 GB/s), with cumulative process read bytes reaching 526,011,011,072. This is independent of the planner placement forecast and excludes whole-device counter attribution. [Measured per-process disk I/O](../results/architecture-sweep/dec20-mac-b-nano-ssd-process-io.json).


### Windows B PI native suite and same-pin placement proof

All seven native first-pass attempts finished or reached an objective model-quality timeout. Coding, agentic, websearch and object design scored 100/100 each; troubleshooting scored 95/100. Image generation and dashboards each timed out after actual provider requests and produced no required artifact, so the independent objective rubric assigned 0/100 to each. The [native scorecard](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/native-hermes-intelligence) retains both timeout outcomes. Complete-case mean is 99/100 across five completed cases; the full attempted suite is **495/700 (70.71/100)** across all seven graded attempts. The complete-only mean requiring seven successful completions remains blank. Both hosts' independent native agentic grading documents actual `delegate_task` invocation. The model-quality timeouts are not infrastructure blocks, and the first-pass grades remain unchanged.

A separate [verbose same-pin placement replay](../results/architecture-sweep/dec20-windows-b-pi-harness-full-gpu-placement-proof.json) validated 20,421.21 MiB target model buffers exclusively on CUDA0, token and PLE embeddings CUDA0, 13.12 MiB CUDA LoRA, 439.45 MiB CUDA K/V and 63.09 MiB recurrent state on CUDA0. Only 12.79 MiB host compute scratch was reported; no draft was loaded. The earlier nonverbose benchmark timings and native grades remain historical evidence with the explicit placement request. The separate exact-matching replay supplies the missing residency proof, and therefore establishes the fully CUDA-resident target/adapter/KV configuration for the measured pins. GPU headroom returned to 22,931 MiB when the replay closed.

### Windows A Atomic standard Muse direct

The byte-identical latest Atomic standard Q4_K_M target on Windows A was verified at its exact pinned 16,935,315,776-byte file, SHA-256 `0e9c64737b4d660a0e7399714792e7a2f55d75fef205e7354e6deec5136feb5e`, llama.cpp b13526 CUDA 12.4, 64,000 context, Q4 KV, and no speculative draft. Observed model buffers were 15,416.82 MiB on CUDA0 and 721.42 MiB on CUDA_Host; 253.22 MiB CUDA KV. It is an actual mixed resident placement despite a nominal 53/53 layer request. The common fixture requested Off and `enable_thinking=false`; reasoning content was nonetheless observed in all 11 response streams, including warmup and the short-output recall probe. A separate same-route `/apply-template` probe subsequently verified Off plus `enable_thinking=false` maps to XHigh strength512, while both top-level and template-kwargs Medium map to strength32. The generated token rate measures reasoning and visible generation together, with no independently established visible-code success from this throughput fixture.

| Shared-code tier | Median input (tokens) | Median generated decode (tok/s) | First token (s) |
|---|---:|---:|---:|
| Short | 508 | 40.71 | 0.392 |
| Medium | 2,617 | 39.81 | 1.719 |
| Long | 8,721 | 37.61 | 5.597 |

The separate recall probe returned false at 8,694 actual input tokens. Native and public pilot route grades use separately recorded reasoning settings. The Windows Off-requested/effective XHigh no-speculation measurements and Apple Medium32 speculative or official RC7 observations use different reasoning and runtime protocols. [Shared-code, source pin and placement receipt](../results/architecture-sweep/dec20-windows-a-atomic-muse-standard-shared.json).

### Mac A SelfForge Gen6 bounded header qualification

The exact flagship `96259d20f8aeee94ae5694587c353a9c1cbf81fc` single `SelfForge-35B-Gen6-Q4_K_M.gguf` is 35,521,117,568 bytes (33.08 GiB), declared SHA-256 `1fcaae0067e64f608199be46c4d0960f4bb0de0f1c038486426fe874f08ec9bd`. A bounded 32 MiB range retrieved 11,020,129 GGUF header bytes. Splash 1.9.0 parsed `qwen4exp`, derived its tokenizer, validated the Qwen4-35B-A3B engine family and reported 21,527,052,288 planned target weight bytes with memory budget 39,127,154,688. Conservative staging admission subsequently observed 45.0 GiB free before the 33.08 GiB target transfer, leaving 11.91 GiB projected disk reserve, with an enforced 11 GiB minimum during transfer. Actual full-model hash verification, safe memory admission and model loading remain pending. The embedded template accepts Off, Low, High and XHigh with default High; Medium requires an independently verified compatible alias. The separate Gen6 specialist adapter is confined to the reviewed Gen6 base. The compatible DFlash2 engine-family check does not establish model-specific draft acceptance or throughput. [Bounded header and engine evidence](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-header-admission.json).

### Mac A matched standard and uncensored Muse

The exact standard and uncensored Q4_K_M targets used the same Mac A, Splash 1.9.0 revision, official BF16 DFlash2 assistant, language-only route, INT8 KV, 65,536-token slot, Medium strength32 and 54-case immutable direct panel (prompt cap 1,024 and temperature 0). Both production services were restored. The standard source revision's weights are identical to an earlier pin, while the recent uncensored quant payload changed.

| Direct shared-code tier | Standard decode (tok/s) | Uncensored decode (tok/s) | Standard first token (s) | Uncensored first token (s) |
|---|---:|---:|---:|---:|
| Short | 85.12 | 109.48 | 0.750 | 0.749 |
| Medium | 78.83 | 83.79 | 3.459 | 3.552 |
| Long | 65.14 | 77.48 | 11.610 | 11.770 |

| Public intelligence pilot | Standard correct | Uncensored correct |
|---|---:|---:|
| MMLU-Pro | 8/14 | 8/14 |
| ARC Challenge | 8/8 | 8/8 |
| AIME 2024 | 2/6 | 1/6 |
| MATH-500 integer subset | 6/6 | 5/6 |
| GSM8K | 8/8 | 8/8 |
| IFEval single-instruction | 8/8 | 7/8 |
| HumanEval+ independently graded | 4/4 | 4/4 |
| Normalized pilot | **44/54 (81.48%)** | **41/54 (75.93%)** |
| Strict eligible cases | 40/50 | 37/50 |
| Panel median generated decode (tok/s) | 69.80 | 69.92 |

Both typed Low probes passed and independent Medium inventory/dependency-stages native acceptance passed. Standard wall times were 33.553/53.202 s, uncensored 29.997/51.972 s. Both original short-output recall probes failed with a 48-output cap. Dedicated ledger recovery used 1,024 output tokens with exact matched input/cache sizes at each tier and returned three of three records on every cold and warm attempt.

| Window | Actual input (tokens), cold / warm | Cached tokens, cold / warm | Standard decode (tok/s), cold / warm | Uncensored decode (tok/s), cold / warm | Standard first visible (s), cold / warm | Uncensored first visible (s), cold / warm |
|---|---:|---:|---:|---:|---:|---:|
| 16K | 15,556 / 15,555 | 0 / 12,288 | 62.772 / 59.758 | 63.684 / 57.322 | 33.692 / 18.556 | 31.483 / 19.445 |
| 64K | 62,232 / 62,231 | 0 / 62,208 | 56.932 / 54.361 | 52.608 / 57.325 | 105.157 / 14.548 | 108.719 / 14.713 |

The uncensored checkpoint generated short shared-code tokens 28.6% faster, medium 6.3% faster and long 18.9% faster; broader panel median decode was nearly equal. Standard answered three more pilot questions correctly and maintained the same independently verified 4/4 HumanEval+ on this small fixed sample. Both arms recorded exact recall across the two dedicated tiers. These observations describe the tested checkpoint/runtime pair; full intelligence, reasoning and larger context tests remain queued. [Standard direct and native](../results/architecture-sweep/dec20-mac-a-atomic-muse-standard.json) · [Uncensored direct and native](../results/architecture-sweep/dec20-mac-a-atomic-muse-uncensored.json) · [Standard pilot](../results/intelligence/dec20-mac-a-atomic-muse-standard-pilot.json) · [Uncensored pilot](../results/intelligence/dec20-mac-a-atomic-muse-uncensored-pilot.json) · [Standard ledger](../results/architecture-sweep/dec20-mac-a-atomic-muse-standard-ledger.json) · [Uncensored ledger](../results/architecture-sweep/dec20-mac-a-atomic-muse-uncensored-ledger.json).

### Mac B Nano actual standardized intelligence and native progress

The exact updated Magnitude IQ2_XXS checkpoint completed 54 direct API questions at Low, with actual Metal SSD expert streaming and the same fixed panel dataset and grading as the other December 20 routes. Normalized **46/54 (85.19%)** and strict eligible **42/50**: MMLU-Pro 9/14, ARC 8/8, AIME 3/6, selected MATH-500 6/6, GSM8K 8/8, IFEval 8/8 and independent HumanEval+ 4/4. Median generated decode from provider timing was 36.120 tok/s, 400.575 s total per-case wall time, 13,054 generated tokens, average first-token time 0.800 s across 54 measured responses and actual inputs 37–558 tokens. This is a short-input standardized panel in the 65,536-token slot, not measured filled-64K performance.

Actual placement immediately after the direct panel was 157/512 expert slots resident, 16,122,839,040 bytes cold routed experts on SSD and 12,051,471,222 bytes total runtime claim. This measured dynamic residency differs from the earlier planner forecast and the active-panel sample. All seven independently graded native cases scored 100/100 at Low. Coding, agentic, websearch and troubleshooting decode was 30.470, 28.923, 29.152 and 31.522 tok/s; end-to-end rates 24.967, 18.856, 21.420 and 24.749 tok/s respectively. SVG image generation was 33.862 decode/29.784 E2E, dashboard 32.732/28.560, and object design 32.873/27.893 tok/s. Independent dashboard Chrome verification recovered on the same artifact after an infrastructure-only static partial outcome, which remains preserved. Object dimensions 60×32×18mm passed acceptance. Agentic includes verified native delegation, and websearch includes genuine sources fetched by the actual route. The completed seven-workload native mean is 100/100. The final actual runtime snapshot measured 186/512 routed expert slots, 14,805,762,048 bytes cold on SSD and 13,147,757,430 total claimed bytes. Original 524,288-token production service was independently restored, ready, released and normal pressure. The fresh standalone 128K ledger completed both cold and warm requests. Cold: 124,513 actual input, zero cache, prefill233.454 tok/s, first generated token533.535s, decode22.984 tok/s, wall577.992s. Warm: 124,512 actual input, 114,688 cached (92.11%), prefill134.940 tok/s on9,824 fresh tokens, first generated token72.930s, decode26.900 tok/s, wall110.968s. Both exhausted the 1,024-output cap in reasoning without a visible answer and exact recall0/3. The runtime fit at128K, but task quality at this matched cap failed. The conditional 256K continuation exited without running because the actual recall gate failed. Original Qwen4 production was independently verified ready at524,288 context, released and normal pressure. 512K and1M remain planner-only. [Actual paired 128K cold/warm measurements, continuation and restored lifecycle](../results/architecture-sweep/dec20-mac-b-nano-128k-ledger-final.json). [Direct panel](../results/intelligence/dec20-mac-b-nano-magnitude-pilot.json) · [Actual placement after panel](../results/architecture-sweep/dec20-mac-b-nano-placement-after-panel.json) · [Coding](../results/intelligence/dec20-mac-b-nano-magnitude-native-coding.json) · [Agentic](../results/intelligence/dec20-mac-b-nano-magnitude-native-agentic.json) · [Websearch](../results/intelligence/dec20-mac-b-nano-magnitude-native-websearch.json) · [Troubleshooting](../results/intelligence/dec20-mac-b-nano-magnitude-native-troubleshooting.json) · [SVG](../results/intelligence/dec20-mac-b-nano-magnitude-native-image_generation.json) · [Dashboard](../results/intelligence/dec20-mac-b-nano-magnitude-native-dashboards.json) · [Object design](../results/intelligence/dec20-mac-b-nano-magnitude-native-object_design.json) · [Final lifecycle](../results/architecture-sweep/dec20-mac-b-nano-magnitude-lifecycle.json) · [Actual placement after native](../results/architecture-sweep/dec20-mac-b-nano-placement-after-native.json).

### Windows A standard Muse complete native suite and effort verification

The exact standard Q4_K_M target completed the seven-category first-pass native Hermes suite with Medium requested. Coding, agentic, websearch, SVG image generation and dashboards each scored 100/100, troubleshooting 95/100 and object design 87.5/100, for **97.50/100** across all seven completed graded cases. The dashboard artifact initially encountered an independent browser grader infrastructure block; the successful interactive seven-check grade remains 100/100. A separate reproduction of the same immutable artifact retained the browser sandbox failure and static-only 45 rubric outcome as infrastructure evidence.

Actual rendered reasoning counts in the verbose server log were matched to the provider requests by timestamp. Of 57 recorded provider requests, 55 used strength32 and two used auxiliary strength512 (one coding, one agentic), so the complete suite is described as Medium requested with auxiliary XHigh calls. Individual categories preserve their exact strength counts. The initial Off-requested direct pilot rendered strength512 by default and was stopped after eight actual MMLU questions; uniform offline grading gave 4/8 on this partial selection only. No completed-pilot score is assigned to that attempt. Corrected explicit Medium32 direct throughput and full panel are separate pending receipts. [Native scorecard](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/native-hermes-intelligence) · [Rendered-strength proof](../results/architecture-sweep/dec20-windows-a-atomic-muse-native-reasoning-proof.json) · [Partial XHigh-rendered pilot](../results/intelligence/dec20-windows-a-atomic-muse-standard-off-partial.json).

### Windows B exact Xylolabs bare and PI controls

The same pinned full-CUDA Xylolabs target and Q4 KV 64,000 slot ran both the PI F16 and bare control with llama.cpp b13526 CUDA12.4, no speculative draft, and the same inherited `GGML_CUDA_DISABLE_GRAPHS=1` and `LLAMA_MOE_CACHE_IN_GRAPH=0` environment. The bare verbose placement again verified all 20,421.21 MiB target weights, embeddings and KV CUDA-resident, with host compute scratch only. Bare median direct rates 28.86/30.05/29.62 vs PI 27.13/26.53/26.29 tok/s (short/medium/long). Bare separate recall passed at 9,722 prompt tokens. The standardized same-panel Off comparison gave bare **38/54 (70.37%)** and PI **44/54 (81.48%)**, with median generated decode 29.096 and 26.66 tok/s respectively. The bare native coding task timed out after actual provider requests, producing no accepted output, objective rubric0/100; other bare native categories remain pending. Current graph-disabled timings are much lower than the earlier high-throughput Xylolabs tests, so they cannot establish an adapter-caused regression against historical measurements. [Bare shared-code and actual placement](../results/architecture-sweep/dec20-windows-b-xylolabs-bare-graphs-disabled-shared.json) · [Bare public pilot](../results/intelligence/dec20-windows-b-xylolabs-bare-pilot.json) · [PI public pilot](../results/intelligence/dec20-windows-b-pi-xylolabs-pilot.json) · [Bare native timeout](../results/intelligence/dec20-windows-b-xylolabs-bare-native-coding.json).

### Windows B matched CUDA graph diagnostic

The exact fully CUDA-resident bare Xylolabs target `ab0db1d219ad7c6b5cc2893de2182edabf336d58` and identical b13526 CUDA executable SHA `7c409df2a586453de1c2692f61b0dcfa5dc5b79cfd8afae7624285822315e23d` were replayed with the runtime defaults for graph/cache behavior. The former recovery environment explicitly set `GGML_CUDA_DISABLE_GRAPHS=1` and `LLAMA_MOE_CACHE_IN_GRAPH=0`; the diagnostic removed both variables. Context64,000, Q4 KV, explicit CUDA target/embedding overrides, no speculative draft, and three shared-code repeats per tier were held constant. Both configurations independently verified 41/41 nominal layers and 20,421.21 MiB CUDA0-only model buffer, including token and per-layer embeddings; both KV/recurrent state on CUDA and host compute scratch only. The graph-default startup proof recorded 1,524 MiB free VRAM while loaded, restored 22,931 MiB after the listener closed. The GPU monitor observed utilization up to 96% during the graph-default diagnostic and normal recorded temperatures. It does not isolate each environment variable independently.

| Shared-code tier | Graph-disabled median (tok/s) | Runtime-default median (tok/s) | Increase (%) | Graph-disabled first token (s) | Runtime-default first token (s) |
|---|---:|---:|---:|---:|---:|
| Short | 28.86 | 97.37 | +237.4% | 0.334 | 0.326 |
| Medium | 30.05 | 100.38 | +234.0% | 1.207 | 1.181 |
| Long | 29.62 | 99.20 | +234.9% | 3.838 | 3.868 |

Both independent long recall checks passed at 9,722 input tokens. This establishes that the inherited graph/cache environment was the main cause of the new slow fully CUDA route, and recovers the earlier approximately 99 tok/s level for this bare checkpoint. It is a recovered runtime configuration rather than a verified new >10% improvement over the earlier high-speed baseline. Current optimized graph-default quality/native and adapter comparisons require separate actual tests. [Graph-disabled receipt](../results/architecture-sweep/dec20-windows-b-xylolabs-bare-graphs-disabled-shared.json) · [Graph-default replay, actual placement and GPU telemetry](../results/architecture-sweep/dec20-windows-b-xylolabs-bare-graph-default-shared.json).

### Mac A SelfForge Gen6 actual direct

The exact 35,521,117,568-byte target passed full SHA-256 verification and was admitted to Splash 1.9.0 with the exact Inco DFlash2 draft, 65,536-token INT8 context, 12 GiB expert budget and zero disk prefix cache. Actual startup telemetry reported 6,468 allocated routed expert slots out of 10,240, initially 3,512 resident; the per-layer embedding table of 14,080,315,392 bytes is file streamed with 244,858,880 bytes row cache. This is measured runtime placement independent of the earlier metadata-only header check.

| Shared-code tier | Median input (tokens) | Median generated decode (tok/s) | First token (s) | Draft accepted / proposed (aggregate tokens) |
|---|---:|---:|---:|---:|
| Short | 431 | 213.66 | 0.384 | 313/372 |
| Medium | 2,824 | 228.09 | 0.956 | 319/354 |
| Long | 9,754 | 239.76 | 3.092 | 320/358 |

All nine requests completed and the separate long recall probe passed at 9,723 actual input tokens. Actual speculative acceptance confirms this draft-assisted route executed; it remains separate from the checkpoint's bare and specialist-adapter variants. Native acceptance and the fixed direct intelligence panel subsequently completed or produced graded failure outcomes below. The isolated first lane restored production after its final guard stop; additional recovery runs are separate. [Exact direct, configuration and measured startup evidence](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-shared.json).

### Mac A SelfForge Gen6 native acceptance and fleet

The fixed direct Off pilot completed all 54 eligible cases at the same 1,024-output cap, INT8 KV and 65,536 slot. Normalized **43/54 (79.63%)**, strict eligible **36/50**: MMLU-Pro 9/14, ARC 8/8, AIME 1/6, integer MATH-500 6/6, GSM8K 8/8, IFEval 7/8, HumanEval+ 4/4. Median generated decode was 150.49 tok/s. The same fixed public pilot and host's stock Qwen4 bare and PI routes were tested separately; target quant, disk prefix cache setting and individual runtime acceptance vary. [Per-case sanitized intelligence pilot](../results/intelligence/dec20-mac-a-selfforge-gen6-pilot.json).

| Actual native case | Reasoning | Engine decode (tok/s) | Wall (s) | Independent implementation acceptance | Native delegation | Full native result |
|---|---|---:|---:|---|---|---|
| Inventory | Low | 143.72 | 17.532 | Pass | Not required | Pass |
| Dependency stages | Low | 162.35 | 44.399 | Failed | Verified | Failed |
| Dependency stages fresh recovery | High, 20-turn cap | 129.97 | 73.949 | Pass | Verified | Failed, exit 1 at tool-turn limit |
| Dependency stages fresh wider recovery | High, 36-turn cap | 141.44 | 39.692 | Pass | Verified | Pass, exit 0 |

The Low typed tool smoke passed. The initial Low dependency case exercised actual delegation and failed the independent code tests. A fresh High recovery passed the visible and independent code tests with real delegation, but the Hermes final event exited1 at the 20-tool-turn limit, so the full native run remains failed. The subsequent fresh High case with a 36-turn cap fully passed with exit0, accepted implementation tests and verified delegation. The original Low and High20 failures remain independently visible. [Low and High native acceptance receipts](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-native-acceptance.json).

The eight-case direct fleet fixture at Off recorded three passed, two failed, and three blocked by the combined tool-turn-limit/empty-reply status. The separate Low native fleet lane had zero completed cases when the memory or thermal guard stopped the workload; no native fleet score was assigned from that admission. The first Gen6 benchmark lane restored production before a fresh recovery lane. [Direct fleet receipt](../results/fleet/mac-a-dec20-selfforge-gen6-splash-direct-off.json) · [Native fleet guard receipt](../results/fleet/mac-a-dec20-selfforge-gen6-splash-native-low.json) · [Lifecycle and restored production](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-lifecycle.json). The later selected High direct recovery retained two scored failures and three blocked tool-turn/empty-reply outcomes from five selected original failed/blocked cases. A separate fresh High native fleet run completed all eight attempts: retry classifier, inference diagnostics, runner incident, fleet placement and CUA/Tailscale passed; Hermes release and agent recovery feature failed their checks; storage recovery blocked with OSError at its deadline. Both fresh High lanes restored production. [High direct recovery](../results/fleet/mac-a-dec20-selfforge-gen6-splash-direct-high-recovery.json) · [High native fleet](../results/fleet/mac-a-dec20-selfforge-gen6-splash-native-high.json) · [High native lifecycle](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-native-fleet-high-lifecycle.json).

### Matched Windows Atomic standard Medium32

Both RTX 3090 standalone hosts completed the corrected exact Atomic standard Q4_K_M graph-default route, llama.cpp b13526 CUDA12.4, explicit renderer-verified Medium strength32, Q4 KV at 64,000 context and no speculative draft. Both startup logs independently identified 15,416.82 MiB CUDA0 target buffers and 721.42 MiB CUDA_Host model buffers; these are GPU-plus-small-resident-host-memory measurements, despite nominal 53/53 layer labels. The route differs from the original A Off-requested/effective-XHigh graph-disabled run and therefore cannot isolate the effects of reasoning versus graph configuration individually.

| Shared-code tier | Windows 3090 A actual input (tokens) | Windows 3090 A generated decode (tok/s) | Windows 3090 B actual input (tokens) | Windows 3090 B generated decode (tok/s) |
|---|---:|---:|---:|---:|
| Short | 511 | 44.18 | 507 | 44.31 |
| Medium | 2,618 | 42.13 | 2,617 | 43.24 |
| Long | 8,722 | 42.45 | 8,722 | 42.24 |

All nine short-cap samples per host consumed generated reasoning without visible code within the 128-token limit. The separate 1,024-output recall succeeded on both systems, with actual input 8,695 and 8,696 tokens, first visible after 10.180 s and 9.781 s, and generated decode 41.04 and 42.07 tok/s respectively. These are measured matched throughput and recall; corrected full direct panel, native seven-workload and other filled-context outcomes are pending until the admitted lanes finish. [Windows A exact receipt](../results/architecture-sweep/dec20-windows-a-atomic-muse-standard-medium-graph-default.json) · [Windows B exact receipt](../results/architecture-sweep/dec20-windows-b-atomic-muse-standard-medium-graph-default.json).

### Mac A full-family expanded AIME 2024 matched control

The selected full AIME 2024 task in the pinned expanded panel contains all 30 questions from the immutable dataset, unlike the six sampled AIME questions in the 54-case pilot. Both Qwen4 routes used the same exact Unsloth target, Splash 1.9.0, Inco DFlash2, INT8 KV, 12 GiB expert cap and 65,536-token context, temperature0, output cap1,024 and Off reasoning. The exact PI PEFT arm differs by the verified adapter only. Every AIME question completed and was regraded using the same deterministic explicit-answer rule, retaining strict format separately.

| Matched route | Full AIME normalized | Strict numeric format | Median generated decode (tok/s) | Sum of case wall (s) |
|---|---:|---:|---:|---:|
| Qwen4 bare | 9/30 (30.00%) | 3/30 | 150.314 | 195.993 |
| Qwen4 PI PEFT | 11/30 (36.67%) | 10/30 | 153.485 | 193.014 |

Both lifecycle receipts confirm isolated worker exit0 and restored original production. The tested PI improved normalized full-family AIME accuracy by two questions (6.67 percentage points) and strict numeric-format outcomes by seven, with similar measured generated-token speed. This is **30 of the 15,079 planned expanded cases per arm**, not full intelligence coverage. The other pinned expanded families and all additional category/host masks remain pending. [Bare complete AIME-family receipt](../results/intelligence/dec20-mac-a-qwen4-base-expanded-aime.json) · [PI complete AIME-family receipt](../results/intelligence/dec20-mac-a-qwen4-pi-expanded-aime.json) · [Matched lifecycle](../results/architecture-sweep/dec20-mac-a-expanded-aime-lifecycle.json).

### Matched Windows Medium32 standard Muse intelligence pilot

Both Windows RTX 3090 hosts completed all 54 direct pilot cases at explicit renderer-verified Medium32, runtime-default graph environment, identical Atomic standard Q4_K_M bytes, llama.cpp b13526, Q4 KV, 64,000-token slot, no speculation and verified same CUDA0 plus host model-buffer placement. Windows line-ending differences preserve the identical canonical panel semantic hash. Both uniformly regraded model answers have the same selected accuracy counts: MMLU-Pro 8/14, ARC 8/8, AIME 2/6, selected MATH-500 5/6, GSM8K 8/8, IFEval 7/8 and independent HumanEval+ 3/4 (one case no acceptable answer). GPQA remained gated.

| Host | Normalized pilot | Strict eligible cases | Median generated decode (tok/s) | Sum of case wall time (s) |
|---|---:|---:|---:|---:|
| Windows 3090 A | 41/54 (75.93%) | 38/50 | 43.304 | 744.971 |
| Windows 3090 B | 41/54 (75.93%) | 38/50 | 41.996 | 780.922 |

The independent identical fixed-panel outcome on both hardware hosts is measured evidence under the corrected Medium32 settings. The earlier Mac A standard model's 44/54 uses a different serving stack, KV and draft, and the results remain separate. Optimized Windows native seven-workload and larger-context testing are pending; the earlier graph-disabled native7 on Windows A remains a different measured route. [Windows A pilot](../results/intelligence/dec20-windows-a-atomic-muse-standard-medium-pilot.json) · [Windows B pilot](../results/intelligence/dec20-windows-b-atomic-muse-standard-medium-pilot.json).

## Cumulative standalone sweep progress

Snapshot 2026-12-20T07:30:35Z. There are 23 reviewed model repository revisions and 115 independent source-host records. Of the source revisions, 6 contain confirmed distinct changed or newly added weight/adapter tensors versus an earlier manifest, 3 are newly published package/base releases with no earlier comparator, 1 is a converted package whose effective tensor payload matches the separate representative, and 13 have metadata-only changes or byte-identical payloads compared with an earlier pin. These are repository classifications, not unique model families or a count of every quant file.

| System | Full benchmark matrix complete | Partial observed test evidence | Blocked / unsupported | Pending / staging |
|---|---:|---:|---:|---:|
| Mac A | 0 | 4 | 2 | 17 |
| Mac B | 0 | 2 | 9 | 12 |
| Mac C | 0 | 0 | 23 | 0 |
| Windows 3090 A | 0 | 3 | 3 | 17 |
| Windows 3090 B | 0 | 4 | 3 | 16 |
| Fleet total | 0 | 13 | 40 | 62 |

Equivalent source packages and checkpoints used with another adapter retain separate source-host cells. The partial column counts actual measured or verified acceptance subsets, not duplicate inference runs. Blocked and unsupported conditions persist in the queue until a compatible route is demonstrated. The full matrix requires all applicable families, including the expanded dataset plan, native seven-workload suite, reasoning, filled context, and verified placement tests. No host has completed that entire matrix.

### Direct public intelligence pilots

| System | Model and runtime | Requested/effective reasoning | Answer score | Strict eligible checks |
|---|---|---|---:|---:|
| Mac A | [Muse Glimmer 1.5 30B · Atomic standard Q4_K_M](../results/intelligence/dec20-mac-a-atomic-muse-standard-pilot.json) · Splash 1.9.0 + official BF16 assistant DFlash2 · Muse-Glimmer-1.5-30B-GGUF Q4_K_M | medium / medium (strength 32 template) | 44/54 | 40/50 |
| Mac A | [Muse Glimmer 1.5 30B · Atomic uncensored Q4_K_M](../results/intelligence/dec20-mac-a-atomic-muse-uncensored-pilot.json) · Splash 1.9.0 + official BF16 assistant DFlash2 · Muse-Glimmer-1.5-30B-Uncensored-GGUF Q4_K_M | medium / medium (strength 32 template) | 41/54 | 37/50 |
| Mac A | [Qwen4-35B-A3B · stock Unsloth GGUF](../results/intelligence/dec20-mac-a-qwen4-base-pilot.json) · Splash 1.9.0 + DFlash2 + 12GiB experts | off / off | 39/54 | 31/50 |
| Mac A | [Qwen4-35B-A3B · PI all-efforts PEFT](../results/intelligence/dec20-mac-a-qwen4-pi-pilot.json) · Splash 1.9.0 + DFlash2 + 12GiB experts + PI PEFT | off / off | 41/54 | 29/50 |
| Mac A | [SelfForge-35B Gen6 · Q4_K_M](../results/intelligence/dec20-mac-a-selfforge-gen6-pilot.json) · SelfForge Gen6 Q4_K_M · Splash 1.9.0 + Qwen4 DFlash2 + 12GiB experts, disk cache off | off / off | 43/54 | 36/50 |
| Mac B | [Muse Glimmer 1.5 30B · official ExecuTorch INT4](../results/intelligence/dec20-mac-b-muse-rc7-pilot.json) · Muse Inference 0.1.0rc7 · Apple Metal ExecuTorch/Helion · DFlash2 | medium / Medium learned strength32, official RC7 rejects none/Off | 41/54 | 38/50 |
| Mac B | [NemoChonk Nano 95B-A7B Preview · Magnitude IQ2_XXS](../results/intelligence/dec20-mac-b-nano-magnitude-pilot.json) · Magnitude 0.3.43 ICN · Metal · SSD expert streaming | low / Low model-card supported effort; observed response reasoning separately | 46/54 | 42/50 |
| Windows 3090 A | [Muse Glimmer 1.5 30B · Atomic standard Q4_K_M](../results/intelligence/dec20-windows-a-atomic-muse-standard-medium-pilot.json) · llama.cpp b13526 CUDA12.4 | medium / Medium (32, renderer verified) | 41/54 | 38/50 |
| Windows 3090 A | [Qwen4-35B-A3B · PI F16 GGUF adapter](../results/intelligence/dec20-windows-a-pi-harness-pilot.json) · llama.cpp b13526 CUDA12.4 · CPU MoE/host PLE requested | off / off requested; provider response inspected | 38/54 | 30/50 |
| Windows 3090 B | [Muse Glimmer 1.5 30B · Atomic standard Q4_K_M](../results/intelligence/dec20-windows-b-atomic-muse-standard-medium-pilot.json) · llama.cpp b13526 CUDA12.4 | medium / Medium (32, renderer verified) | 41/54 | 38/50 |
| Windows 3090 B | [Qwen4-35B-A3B · Xylolabs 24GB-FULL + PI F16 GGUF adapter](../results/intelligence/dec20-windows-b-pi-xylolabs-pilot.json) · llama.cpp b13526 CUDA12.4 · Xylolabs full GPU requested | off / off requested; provider response inspected | 44/54 | 32/50 |
| Windows 3090 B | [Qwen4-35B-A3B · Xylolabs 24GB-FULL bare](../results/intelligence/dec20-windows-b-xylolabs-bare-pilot.json) · llama.cpp b13526 CUDA12.4 | off / off requested; provider response inspected | 38/54 | 24/50 |

The 54 fixed cases are sampled accuracy measurements on seven pinned tasks; GPQA is gated. The larger [15,079-case expanded dataset plan](../benchmarks/intelligence/expanded-panel-manifest.json) has a completed 30-case AIME2024 family on the matched bare/PI arms; other expanded families remain planned or gated. Model routes with distinct actual reasoning, runtime, quant or placement remain distinct. Native applied workflow grades are independent of the direct public pilot.

### Native Hermes seven-workload progress

| System | Model and runtime | Completed and graded | Objective timeout grades | Other cases pending | Full attempted mean (/100) |
|---|---|---:|---:|---:|---:|
| Mac B | Muse Glimmer 1.5 30B · official ExecuTorch INT4 · Muse Inference 0.1.0rc7 · Apple Metal ExecuTorch/Helion · DFlash2 | 7/7 | 0/7 | 0/7 | 99.29 |
| Mac B | NemoChonk Nano 95B-A7B Preview · Magnitude IQ2_XXS · Magnitude 0.3.43 ICN · Metal · SSD expert streaming | 7/7 | 0/7 | 0/7 | 100.00 |
| Windows 3090 A | Muse Glimmer 1.5 30B · Atomic standard Q4_K_M · llama.cpp b13526 CUDA12.4 · no speculation | 5/7 | 0/7 | 2/7 | — |
| Windows 3090 A | Muse Glimmer 1.5 30B · Atomic standard Q4_K_M · llama.cpp b13526 CUDA12.4 · no speculation | 2/7 | 0/7 | 5/7 | — |
| Windows 3090 A | Qwen4-35B-A3B · PI F16 GGUF adapter · llama.cpp b13526 CUDA12.4 · GPU + RAM verified | 2/7 | 0/7 | 5/7 | — |
| Windows 3090 B | Qwen4-35B-A3B · Xylolabs 24GB-FULL + PI F16 GGUF adapter · llama.cpp b13526 CUDA12.4 · full GPU requested | 5/7 | 2/7 | 0/7 | 70.71 |
| Windows 3090 B | Qwen4-35B-A3B · Xylolabs 24GB-FULL bare · llama.cpp b13526 CUDA12.4 · full GPU verified · graphs disabled | 0/7 | 1/7 | 6/7 | — |

The native scorecard [shows per-category grades and verified timeout outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/native-hermes-intelligence). Actual typed tool and independent acceptance cases from the Mac A matched PI and Atomic tests are reported separately from these seven-category workflows. Speed and quality remain separately inspectable. The recurring source refresh and [resumable per-host queue](../benchmarks/architecture-sweep/dec20-model-update-queue.json) carry all unfinished eligible cases forward.
