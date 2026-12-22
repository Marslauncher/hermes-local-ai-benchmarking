# December 21 morning inference sweep

Source inventory refreshed at 13:23 UTC. Of 261 canonical sources, 27 had changed, 208 were current, 23 established new tracking baselines and three could not be checked (HTTP 401 on gated model repositories). See the [source tracker](../../docs/assets/source-watch.json) for exact previous/current revisions and check times.

This is a runtime-first cycle on four independent systems: two M5 Pro Macs and two RTX 3090 PCs. Prior qualified production configurations remain available; experimental routes are qualified in isolation and then the best two runtimes per architecture are selected for model comparisons. The following includes external leads, planned tests, and initial measured results. External figures are attributed claims with their own workloads and configurations.

## Tests already started

| System | Runtime | Short decode (tok/s) | Medium decode (tok/s) | Long decode (tok/s) | Recall | Native coding/delegation |
|---|---|---:|---:|---:|---|---|
| Mac A | Splash 1.9.1 + DFlash2 | 193.82 | 204.24 | 191.02 | Pass | 2/2 |
| Mac B | Splash 1.9.1 + DFlash2 | 141.75 | 184.25 | 198.58 | Pass | 2/2 |

Medians across three shared-code samples per workload at approximately 430, 2,800 and 9,700 input tokens, using a 65,536-token window, INT8 KV and a 12 GiB expert budget. Both native Hermes tool round trips passed. The [completed panels](dec21-morning-splash191.md) verify three distinct settings. Splash served Medium requests as High on both Macs.

Both Windows PCs have verified the exact CUDA13.4 Seppia release artifact and matching target, entered the active queue, and will run the same model/draft control before substituting the v2 draft. The final queued stage uses llama.cpp b13569. Prior CUDA12.8 results are retained as the reference.

## Model and quantization leads

Byte counts describe the stated artifact only. PLE tables, draft files, KV cache and runtime allocation can add substantially to the memory requirement. A candidate marked planned or screening has not produced qualified local test measurements in this sweep.

| Priority | Candidate | Artifact | Systems | Evidence or reason to test | Status |
|---:|---|---|---|---|---|
| 1 | [scoltzero/Qwen4-35B-A3B-DFlash2-v2](https://huggingface.co/scoltzero/Qwen4-35B-A3B-DFlash2-v2) | BF16 draft, model.safetensors · 0.79 GB | Both RTX 3090s; M5 Pro if draft format supported | Training card and a public single-3090 benchmark claim of 538.9 tok/s on R1 and 468.7 tok/s on C1 at a configured 262K. Different input and settings require a matched repeat. | Windows queue started; v2 phase follows the control |
| 2 | [0xref/Qwen4-35B-A3B-FiskQ-GGUF](https://huggingface.co/0xref/Qwen4-35B-A3B-FiskQ-GGUF) | IQ4_XS, Qwen4-35B-A3B-IQ4_XS.gguf · 18.80 GB | Both RTX 3090s; both M5 Pros | Fisher-sensitivity mixed quant; the card reports a GPU-resident trunk and publishes checksums. Separate PLE weights and KV allocation still matter. | Planned |
| 3 | [meta-models/Muse-Glimmer-1.5-30B-INT4-assistant](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4-assistant) | Official INT4 Glimmer assistant; exact compatible target/draft pair required | Both M5 Pros | Splash 1.9.1 includes an explicit Glimmer optimization. Maintainer claims are for a 48GB M5 Pro. | Planned after Splash Qwen4 control |
| 4 | [Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF](https://huggingface.co/Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF) | 30.7G DMix Q2_K GGUF · 30.29 GB | Both M5 Pros; both RTX 3090s in hybrid mode | The quant author reports KL divergence 0.092 and 200-case GSM8K accuracy 96.5% for this variant. Independent checks remain pending. | Planned |
| 5 | [Xylolabs/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF](https://huggingface.co/Xylolabs/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF) | IQ2_XS GGUF · 32.44 GB | Both M5 Pros; both RTX 3090s hybrid | Publisher reports calibration KL 0.1175 on H200; IQ2_XXS variant is 28.21 GB. | Planned |
| 6 | [ServiceNow-AI/Apriel-Agent-26B-A4B-Preview](https://huggingface.co/ServiceNow-AI/Apriel-Agent-26B-A4B-Preview) | 26B sparse agent MoE, 4B active; official BF16 about 51.64 GB | Both M5 Pros and both RTX 3090s if compatible quantized route is verified | MIT enterprise agent model, trained at 64K with a configured 262K limit. Its card includes an AutomationBench comparison. | Compatibility screening |
| 7 | [junmo-k/NemoChonk-Nano-95B-A7B-Preview-oQ2h-mtp](https://huggingface.co/junmo-k/NemoChonk-Nano-95B-A7B-Preview-oQ2h-mtp) | MLX oQ2h-MTP safetensors · 38.64 GB | Both M5 Pros | Model card cites 141 tok/s on M5 Ultra 256GB; M5 Pro performance and fit are unknown. | Memory screening |
| 8 | [banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF) | IQ4_XS trunk GGUF · 19.66 GB | Both M5 Pros; both RTX 3090s after fit checks | Coding-focused community distillation; shared PLE weights add to disk/runtime size. Its model card is insufficient to establish capability or provenance. | Planned |
| 9 | [kaio-compute/qwen4-35b-a3b-tool-calling-lora](https://huggingface.co/kaio-compute/qwen4-35b-a3b-tool-calling-lora) | PEFT LoRA adapter · 0.06 GB | Both platform pairs if adapter and exact base are supported | Small tool-calling adapter with a declared stock Qwen4 base and published training data. | Compatibility screening |
| 10 | [Xylolabs/Qwen4-35B-A3B-GGUF](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF) | 24GB-FULL GGUF · 22.01 GB | Both RTX 3090s | GPU-fit-oriented pack; previous measured binary was a different size. Peak VRAM with KV and draft must be checked. | Planned; verify artifact change |
| 11 | [AtomicChat/Muse-Glimmer-1.5-30B-GGUF](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-GGUF) | Q4_K_M GGUF target · 16.94 GB | Both M5 Pros and RTX 3090s | Source revision updated. Confirm whether the model bytes differ from previously tested weights; card-only changes do not establish a new checkpoint. | Compare artifact hash before rerun |
| 12 | [pragmaticcs/Qwen4-35B-A3B-GSQ-RCO-Pi-Hermes-OpenCode-Codex-OMP-Merged-SuperAdapter-GGUF](https://huggingface.co/pragmaticcs/Qwen4-35B-A3B-GSQ-RCO-Pi-Hermes-OpenCode-Codex-OMP-Merged-SuperAdapter-GGUF) | Q3_K_XL or Q4_K_S trunk plus PLE | Both M5 Pros; RTX 3090s subject to fit | Community merged adapter aimed at agentic harnesses. Independent quality evidence is pending. | Planned |
| 13 | [nokeepai/Qwen4-35B-A3B-Unbound-GGUF](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF) | Unbound v2 Q4_K_M or Q4_K_S | Both M5 Pros; RTX 3090s only if fit/placement is feasible | Publisher offers multiple quant levels; Q4_K_M including PLE is about 34.75 GiB. | Lower priority |

The [public hardware benchmark dataset](https://huggingface.co/datasets/ronburgundyswanson/local-llm-hardware-benchmarks-data) is the lead for the v2 draft comparison. Apriel's two candidate weight packs are [MXFP4](https://huggingface.co/IteraCompute/Apriel-Agent-26B-A4B-Preview-MXFP4) and [NVFP4](https://huggingface.co/IteraCompute/Apriel-Agent-26B-A4B-Preview-NVFP4). Their compatibility and quality need to be established before treating them as viable Ampere or Metal routes.

## Runtime and implementation leads

| Platform | Priority | Runtime | Version | Evidence and test focus | Status |
|---|---:|---|---|---|---|
| macOS | 1 | [incoai/splash](https://github.com/incoai/splash/releases/tag/1.9.1) | 1.9.1 | Maintainer reports 121 vs 105 tok/s at short context and 105 vs 92 tok/s at 128K on Glimmer INT4/48GB M5 Pro; Qwen4 prefill and prefix handling also changed. Same stock Qwen4 control, then Glimmer INT4; measure expert file cache separately. | Running on both Macs |
| macOS | 2 | [magnitudedev/magnitude](https://github.com/magnitudedev/magnitude/releases/tag/%40magnitudedev/cli%400.3.47) | 0.3.47 ICN | Updated runtime binary and Hermes discovery changes; no new measured speed claim assumed. Repeat Nano IQ2_XXS and compare the four reasoning settings. | Planned |
| macOS | 3 | [beamivalice/sushi](https://github.com/beamivalice/sushi/releases/tag/v1.11.2) | 1.11.2 | Adaptive expert caching and prefetch; author reports 7.8% fewer SSD reads in their test. Matched Nano 2-bit configuration; record physical reads, pressure, prefill and decode. | Planned |
| macOS | 4 | [RiccardoTOTI/strata-metal](https://github.com/RiccardoTOTI/strata-metal/releases/tag/v0.3.02-metal.1) | 0.3.02-metal.1 | New Metal standalone Nano and Qwen4 paths. Compare expert streaming and context scaling with the same model weights wherever possible. | Planned |
| macOS | 5 | [youssofal/MTPLX](https://github.com/youssofal/MTPLX/releases/tag/v3.1.0) | 3.1.0 | Metal serving with MTP/DFlash2 and Hermes integration; version 3.1.0 is the current release. Compare Qwen4 DFlash2 on identical prompt cases and verify native calls. | Planned |
| macOS | 6 | [jundot/omlx](https://github.com/jundot/omlx) | 0.8.7 plus current source | Candidate oQ2h-MTP Nano route and updated source revision. 32K safe-fit check and matched 64K if resident allocation is feasible. | Planned |
| macOS | 7 | [vllm-project/vllm-metal](https://github.com/vllm-project/vllm-metal) | 0.35.0.dev20261221101335 | New source includes MPS grouped expert execution and NAX prefill changes; Glimmer DFlash2 support is of interest. Use isolated compatible weights and test long-context prefill, quality and native Hermes. | Planned |
| macOS | 8 | [davide-troiani/moeshift](https://github.com/davide-troiani/moeshift) | 0.1.0-alpha.12 | Maintainer reports 36.03 tok/s with 3.43GB memory on M5 Pro 24GB; different placement/configuration. Test low-memory and SSD trade-offs against the in-memory baseline; verify task completion. | Planned |
| Windows RTX 3090 | 1 | [sfumato-ai/seppia](https://github.com/sfumato-ai/seppia/releases/tag/v0.8.2) | 0.8.2 CUDA 13.4 | Official CUDA13.4 asset with the same model/draft as the prior CUDA12.8 baseline; source HEAD also advances DFlash2, attention and speculative memory planning. First change CUDA build alone; then swap only the draft; qualify latest source build separately. | Running on both PCs; draft-v2 phase queued |
| Windows RTX 3090 and macOS | 2 | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13569) | b13569 | New prerelease CUDA and build changes. CUDA graph and full GPU matched route; record exact compile and graph state; test Metal control where relevant. | Windows matched phase queued |
| Windows RTX 3090 | 3 | [ashalliants/ninfer-3090](https://github.com/ashalliants/ninfer-3090) | source 2122927 | New Glimmer DFlash2 tree verification and wider sparse sampled accept support. Greedy tree vs standard draft; separately verify sampled quality and reasoning. | Planned |
| Windows RTX 3090 | 4 | [penchopenchov/basalt-ampere](https://github.com/penchopenchov/basalt-ampere) | source 0636c6c | Ampere fork with Windows-oriented build guidance; other Basalt variants report single-3090 Linux decode evidence. Build a native single-GPU route and compare against Seppia and llama.cpp. | Build screening |
| Windows RTX 3090 | 5 | [dunkman/Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere) | 0.7.2-ampere.1 | Publisher reports about 220 average, 301 coding and 369 thinking tok/s and 21.9GB VRAM on Linux. Validate single-GPU Windows support and repeat matched prompts rather than transferring Linux figures. | Build screening |
| Windows RTX 3090 | 6 | [whiteh4cker-tr/Basalt-Ampere](https://github.com/whiteh4cker-tr/Basalt-Ampere) | 0.9.0-ampere.6 | New Ampere release; published dual-GPU figures are a separate hardware topology. Only evaluate a verified single-GPU path in this cycle. | Build screening |
| Windows RTX 3090 and macOS | 7 | [unslothai/unsloth](https://github.com/unslothai/unsloth) | 0.1.940-beta | New beta and upstream commit; inspect any changed inference dependency or model packing rather than assuming a speed gain. Use exact inference engine artifact and weight revision that changed. | Review changes |
| Windows RTX 3090 and macOS | 8 | [ashhart/TensorFold](https://github.com/ashhart/TensorFold) | current source | Updated standalone Qwen4 prefix caching and MoE dispatch among other changes. Confirm local serving and native tools; compare cold/warm prefix and GPU placement. | Build screening |

## Qualification and reporting

- Run both systems within each hardware pair with identical model and runtime pins before comparing new configurations. Record the effective reasoning setting for all four requested levels.
- Use the existing 54-case [intelligence benchmark panel](../../docs/intelligence-benchmark-methodology.md), native Hermes task and tool checks, and shared coding fixtures. Report measured grade, decode, first-token latency, wall time, and failed cases together.
- Measure context at 64K and expand through 128K, 256K, 512K and 1M where the checkpoint and placement support it. Check exact recall and actual prompt tokens. Track Windows GPU-only, GPU+RAM, GPU+RAM+SSD and RAM-only separately where feasible.
- Distinguish source/release evidence from verified local performance. A >10% throughput gain should be accompanied by retained quality within the agreed 5–10% tolerance and native Hermes task completion before considering promotion.
- X discovery was attempted using public search and an accessible mirror. Recent directly verifiable X results were limited, so the candidate list relies principally on source repositories, model cards, release metadata and the public benchmark dataset.

See the [machine-readable candidate queue](dec21-morning-candidate-queue.json) for exact source revision pins and individual test actions. Current measurement receipts will be collected by the ongoing daily qualification cycle.
