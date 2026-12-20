# Model source changes — rolling 48-hour review

Inventory checked at 2026-12-20 05:41 UTC. Cutoff 2026-12-18 05:40:50 UTC. The 216-source inventory now has 2,835 references, 19 updated since the preceding check, 194 current and three access failures with previously verified digests preserved. The later focused intelligence registration added 13 successfully checked sources without replacing these existing observations. The model table filters current Hub revision timestamps over the rolling window (23 repositories). The manifests compare each distinct referenced evidence pin and the latest commit at or before the cutoff when available. New releases can have no earlier commit in the window. Source changes do not imply an altered checkpoint or measured improvement. Hardware eligibility below is an admission plan; measured outcomes appear in individual raw benchmark receipts.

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

The same fixed 54-case direct API pilot completed on the official Muse Glimmer 1.5 30B ExecuTorch INT4 text target at RC7 with 65,536-token context, requested Medium and verified published template mapping to learned strength 32. Token budgets, temperature and offline extraction were the same across the fixed pilot; reasoning differs from the Mac A Off arms. Results must therefore remain in a separate matched effort cohort. Normalized scores were MMLU-Pro 8/14, ARC Challenge 8/8, AIME 2/6, MATH-500 integer subset 5/6, GSM8K 7/8, IFEval 8/8 and independently graded HumanEval+ 3/4, for **41/54 (75.93%)**; strict-format outcome **38/50 (76%)** for the eligible tasks. GPQA remained gated. One generated code case had no valid answer and three passed the sandboxed grading. Native typed tool smoke succeeded; the independently graded native coding case completed at 100/100 with 42.626 provider-reported-window decode tok/s, 34.392 end-to-end tok/s, 89.468 seconds total, 689 reasoning tokens, and seven completed provider requests. Six additional native cases remain in progress at this snapshot. [Sanitized direct pilot receipt](../results/intelligence/dec20-mac-b-muse-rc7-pilot.json) · [Native coding receipt](../results/intelligence/dec20-mac-b-muse-rc7-native-coding.json).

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

## Mac B current native Hermes RC7 progress

Windows B completed the same semantic panel on the alternate Xylolabs 24GB-VRAM-FULL target at 64,000 context with Q4 KV and explicit CUDA placement request. Normalized results were MMLU-Pro 10/14, ARC 8/8, AIME 2/6, MATH integer 6/6, GSM8K 8/8, IFEval 7/8 and HumanEval+ 3/4: **44/54 (81.48%)**, strict-format 32/50. Both Windows panels requested Off, but A and B target quant, context and KV differ; no matched placement or quant-quality causal conclusion follows. [Windows B pilot receipt](../results/intelligence/dec20-windows-b-pi-xylolabs-pilot.json).

The additional independently assessed native capability cases on this exact RC7 route remain separate from the direct intelligence pilot. The first completed cases are coding 100/100, agentic 100/100, websearch 100/100 and troubleshooting 95/100. The other cases remain pending until their real receipts are collected. [Current native grades](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/native-hermes-intelligence). No incomplete native suite mean or weighted intelligence score is imputed.
