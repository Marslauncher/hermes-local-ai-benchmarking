# December 21 evening local inference lead sweep

Source refresh completed across **292** canonical repositories and model stores: 36 updated, 31 newly tracked, 221 current and 4 incomplete. The [sortable source inventory](https://marslauncher.github.io/hermes-local-ai-benchmarking/source-watch/) retains old/current versions and timestamps. Exact repository commits and file-level SHA-256 pins are recorded in the [machine-readable test queue](../benchmarks/architecture-sweep/dec21-evening-lead-queue.json).

## Scope and decisions

Test each Mac independently with Qwen4-35B-A3B or Muse Glimmer 1.5 only. Windows uses Excalibur and Guinevere equivalent standalone RTX 3090 systems (24 GiB VRAM, differing host RAM capacities and memory generations). Preserve the existing Windows inventory. All other Mac checkpoint families remain historical; no new model testing on Mac C and no RDMA. This is a source-first qualification queue. Source claims remain prospective until measured on the fleet.

### Current matched local controls

| Host | Runtime | Model / effort | Pilot correct / 54 | Median generated tokens/s |
|---|---|---|---:|---:|
| Mac A | Splash 1.9.1, DFlash2 | Qwen4 stock · Low | 46/54 | 134.98 |
| Mac B | Splash 1.9.1, DFlash2 | Qwen4 stock · Low | 44/54 | 116.50 |
| Mac B | Official Muse inference rc7 | Glimmer INT4 · Low | 45/54 | 55.46 |
| Windows 3090 A | Seppia 0.8.2 CUDA13.4 | Qwen4 IQ4_XS · Low | 45/54 | 501.55 |
| Windows 3090 B | Seppia 0.8.2 CUDA13.4 | Qwen4 IQ4_XS · Low | 45/54 | 500.41 |

These are prior measured 54-case pilot values, not peak coding or concurrency figures. Mac A/B contexts are 65,536; Windows contexts are 64,000. See the [matched reasoning ledger](../benchmarks/intelligence/reasoning-matrix.json) and [latest measurement receipt](../results/architecture-sweep/dec21-runtime-continuation.md).

## Ranked runtime and model leads

### Apple Silicon

| Priority | Candidate | Evidence / opportunity | First test and prerequisite |
|---:|---|---|---|
| 1 | Splash 1.9.1 · official Glimmer INT4 + DFlash2 | Developer measured 121 tok/s after a 300-token input and 105 tok/s at 128K on a 48 GB M5 Pro (Neural Engine enabled); previous build 105/92. Hardware match makes this the most direct lead. [source 1](https://github.com/incoai/splash/releases/tag/1.9.1) | Use the retained official target and GGUF draft; compare 1.9.0 and 1.9.1 with the same actual cache setting and 64K/128K input, three repeats; verify 4-bit global KV and 256K/512K/1M recall separately. Explicit draft loader proof, isolated local serving, memory admission and actual Neural Engine status; no implicit model downloads. |
| 2 | Splash 1.9.1 · retained Qwen4 UD-Q4_K_XL | Current local 54-case Low score is 46/54 and 44/54 with median 134.98 and 116.50 tok/s; compare same-cache 1.9.0. A separate Dec 18 author report reached 345 tok/s on a 64 GB M5 Max, peak only. [source 1](https://github.com/incoai/splash/releases/tag/1.9.1) · [source 2](https://www.petefinnigan.com/weblog/archives/00001651.htm) | Same immutable stock weights and draft, fixed memory budget, cache disabled, prefill and steady decode at 4K/16K/64K, then 512K retained context. Model files already retained on both Macs; first matched same-cache reproduction only. |
| 3 | Strata 0.2.37 / engine 0.1.89 · Qwen4 | Release reports structured/edited-code improvement of 46%/34% on M5 Max with GSQ-RCO Q4_K_S and BF16 PLE. Same-hardware M5 Pro result is missing. [source 1](https://github.com/Niko1221/Strata/releases/tag/v0.2.37) | Test retained GGUF first if supported; compare DFlash off/on and 16K/64K prefill, normal task quality; only then consider isolated same-family native format. Loader and draft format checks; no acquisition of a second Qwen checkpoint until it is needed for a bounded trial. |
| 4 | Strata Metal 0.3.11-metal.1 · Glimmer | Prebuilt standalone strata-muse engine with explicit Metal 4 and DFlash2 support. [source 1](https://github.com/RiccardoTOTI/strata-metal/releases/tag/v0.3.11-metal.1) | Native standalone Glimmer 64K direct/agent workload on both Macs, then 128K/256K if accepted. Verify exact GGUF target and draft loader plus OpenAI tool round-trip; release asset checksum available. |
| 5 | oMLX 0.8.8 · Glimmer MLX INT8 activation prefill | PR #6672 reports 34–54% faster prefill on an M5 Max; release separately reports 45% faster code decode on M5 Ultra, only 7% chat. [source 1](https://github.com/jundot/omlx/releases/tag/v0.8.8) · [source 2](https://github.com/jundot/omlx/pull/6672) | Check compatible MLX conversion then A8 off/on with unchanged weights and deterministic output; use no-draft control first; test supported DFlash2 separately. 18.17 GiB third-party MLX target is only a candidate; verify model provenance/template and matching MLX DFlash2 assistant before downloading; remove rejected trial weights. |
| 6 | gmlx 0.5.14 · direct official Glimmer GGUF | Release added Glimmer 1.5 text/vision/video, NVFP4 and DFlash2 support. Sampled speculative verify and decode improvements are reported without matched M5 Pro data. [source 1](https://github.com/asher/gmlx/releases/tag/v0.5.14) | Verify official GGUF and DFlash support, compare 64K and actual 128K workload with Splash; preserve strict verification. Review source/package lock and use isolated environment; check typed tools. |
| 7 | llama.cpp b13586 · official Glimmer | Current prerelease refactors reasoning effort capability parsing, with explicit Muse dialect tests; earlier Apple cache fix addresses spec-page accounting. Independent 4-bit/SWA cache PR #35154 remains open. [source 1](https://github.com/ggml-org/llama.cpp/releases/tag/b13586) · [source 2](https://github.com/ggml-org/llama.cpp/pull/35332) · [source 3](https://github.com/ggml-org/llama.cpp/pull/35154) | Same target/DFlash, requested and rendered Off/Low/Medium/High support, memory and recall. Test merged build first; unmerged hybrid cache isolated later if reviewed. Publish prerelease status, no assumption of supported Medium; retain exact known previous baseline. |
| 8 | oMLX 0.8.8 · Qwen4 oQ4e-MTP | Latest release reports reduced concurrent Qwen4 KV memory and faster affine8 long-context decoding. Prior public X-linked #6203 vectorizes batched speculative verification. [source 1](https://github.com/jundot/omlx/releases/tag/v0.8.8) · [source 2](https://github.com/jundot/omlx/pull/6203) · [source 3](https://x.com/bebuu_ai/status/2132377554426138797) | Use exact reviewed MLX package, c=1 then c=2/4 separately, affine8 with MTP and compatible DFlash2, full quality panel. Only bounded same-family acquisition after memory and format verification. Batched rates never used as single-stream values. |
| 9 | MLX-VLM 0.8.6 · Glimmer MLX | Merged PR #3022 implements Glimmer 1.5 images, video and DFlash2 assistant; #3026 fixes duplicate start token. [source 1](https://github.com/Neywa-Labs/mlx-vlm/releases/tag/v0.8.6) · [source 2](https://github.com/Neywa-Labs/mlx-vlm/pull/3022) | Test native text tools/coding first then synthetic screenshot input and true multi-turn prompt rendering from retained family. Use identical MLX target as oMLX only after validating assistant and native template. |
| 10 | tqLLM 3.6.1 · Glimmer TQ_L | New release corrects older Glimmer draft layer selection; prior release documents matching RTX 3090 results and Metal support. [source 1](https://github.com/turbo-tan/tqllm/releases/tag/v3.6.1) · [source 2](https://huggingface.co/YTan2000/Muse-Glimmer-1.5-30B-TQ) | Compare same TQ_L on the two Macs only after runtime-only opportunities, verify quality against official INT4 and report effective reasoning. Build/format and matching draft verification; experimental target removed unless selected. |

### RTX 3090

| Priority | Candidate | Evidence / opportunity | First test and prerequisite |
|---:|---|---|---|
| 1 | glimmer-turbo · official Glimmer INT4 + DFlash2 | Dec 19 single RTX 3090 public fixture: 192 vs 113 tok/s pooled, 214 vs 128 median answer; public code edit 253, prose 133 tok/s. Linux tuned card, not stock Windows. Source also reports lower VRAM. [source 1](https://github.com/NevermindNilas/glimmer-turbo) | Reproduce pinned upstream and patch on each PC, same official target/drafter, 64K and 256K context, plain and DFlash; run native tools and accuracy. Review patch; prove native Windows compilation or a clean WSL2 GPU path; no driver/power changes. |
| 2 | vLLM Ampere W4A16 · official Glimmer QAD conversion | Independent single 3090 recipe reports median 395 tok/s short coding (9 runs), 340.4 on LRU coding and 131.5 at 129K. Lulakien separately reports 191/203 code tok/s and 103/100 prose with single GPU greedy/sampled. [source 1](https://github.com/Cesar7220/Muse-Glimmer-1.5-30B-RTX3090) · [source 2](https://github.com/lulakien/muse-glimmer-1.5-30b-rtx3090) | Validate exact lossless conversion and pinned vLLM overlays, 1 GPU per system; replicate 128K and matched native suite, version both recipe commits. WSL2/Linux CUDA runtime isolation and exact dependencies; no multi-GPU, no GPU-unlock or firmware changes. |
| 3 | Nemotron Cascade-3 30B-A3B · llama.cpp b13586 | NVIDIA reports 75.7 SWE Verified, 85.3 Terminal-Bench 2.1, 55.6 NL2Repo; only six attention layers and 1M architecture context. Mixed 17.60 GiB quant may allow full residency; 22.83 GiB control leaves little headroom. [source 1](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B) · [source 2](https://huggingface.co/Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF) · [source 3](https://huggingface.co/PatriotOSS/Patriot-Nemotron-Cascade-3-30B-A3B-GGUF) | Start on mixed file and 64K basic native Hermes acceptance, compare 54 pilot and real-work tasks to Qwen4/Glimmer. Test Q4_K_M hybrid and alternate quant after first measured success. Verify Nemotron H MoE chat template, Mamba cache, and actual GPU placement; no Cascade downloads to Macs. |
| 4 | Strata 0.2.37 / engine 0.1.89 · Qwen4 | Release reports Ampere RTX A4000 16GB 4K prefill +46.8%, DFlash decode +21.7% on Compact-v3 (Linux); RTX 3060 prefill +30.5%. Exact 3090 Windows proof still pending. [source 1](https://github.com/Niko1221/Strata/releases/tag/v0.2.37) | Use existing Qwen4 stock IQ4_XS control and matching draft if accepted; compare 16K/64K prompt cost and placement with Seppia then Compact-v3 separately. Verify Ampere build and actual PLE/draft/expert placement; CUDA12 release archive checksum verified by metadata. |
| 5 | Seppia latest source · Glimmer Tree-DFlash2 | Merged PR #511 adds native Glimmer architecture and sliding-window attention; preceding tree change allows 64-node DFlash2. Existing released v0.8.2 does not include this merged commit. [source 1](https://github.com/sfumato-ai/seppia/pull/511) · [source 2](https://github.com/sfumato-ai/seppia/releases/tag/v0.8.2) | Isolated reviewed Windows build or verified release containing PR; same GGUF target, no draft and Tree-DFlash2, then native quality and context sweep. No presumption that v0.8.2 supports it; keep current Qwen4 Seppia baseline intact. |
| 6 | llamAmpere 0.9.2 · Qwen4 matched CUDA graphs | Release specifically targets sm_86 with cross-model lossless kernel defaults, host-offload prefetch and layer-major long prefill. Claimed improvement is up to 190% for particular offloaded prefill, not general decode. [source 1](https://github.com/JakeATX/llamAmpere/releases/tag/v0.9.2) · [source 2](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF) | Test former pinned Xylolabs FULL control unchanged for runtime A/B, then latest 20.50 GiB file separately; full GPU and hybrid at 64K and larger. Verify full residency of PLE, weights and KV; compare prior working build + CUDA runtime defaults. |
| 7 | NInfer · Glimmer packed native target | Merged Dec 20 PR #804 reports 48 tok/s plain on 3090 and 0.0008 KLD vs FP32. New 18.25 GiB .ninfer artifact includes native converted drafter. [source 1](https://github.com/ashalliants/ninfer-3090/pull/804) · [source 2](https://huggingface.co/WarlaxZ/Muse-Glimmer-1.5-30B-NInfer-3090) | Build reviewed exact source including Glimmer + draft, validate target and all parser controls, compare no-draft and DFlash2. Latest published v0.27.0 predates the Glimmer merge; wait for compatible prebuilt or isolated source build. |
| 8 | FLYX 0.4.1 · Glimmer / FP8 KV | Native Windows CUDA13 release includes Glimmer DFlash2, pre-sm90 kernels and host-capable drafter buffers. Measured A100 (not GeForce 3090) official INT4 62.6→176.5 code tok/s. [source 1](https://github.com/enwove/flyx/releases/tag/v0.4.1) | Check supported sm_86 native loader and official target first; isolate DFlash and FP8 KV with quality parity before compressed KV. Use portable ZIP, verify CUDA driver and actual graph/weight placement; no global installation. |
| 9 | tqLLM 3.6.1 · Glimmer TQ_L + Q8 drafter | 3.5.0 author claim on a single 3090: 273.88 short-code tok/s and 202.85 reasoning tok/s, 19,865 MiB peak for 32K; newer 3.6.1 fixes draft layers. Prior 1M allocation does not establish 1M recall. [source 1](https://github.com/turbo-tan/tqllm/releases/tag/v3.5.0) · [source 2](https://github.com/turbo-tan/tqllm/releases/tag/v3.6.1) · [source 3](https://huggingface.co/YTan2000/Muse-Glimmer-1.5-30B-TQ) | Run three matched code/prose/agent repetitions; compare actual effective reasoning and full 54-pilot quality to official INT4. TQ engine-specific format and source/wheel review; fixed same runtime and quant on both systems. |
| 10 | Sluice · Cascade-3 sm_86 custom engine | RTX 3070 8GB author measures 103.86 tok/s at 4K vs 68.58 stock, 89.27 vs 59.22 at 128K; original Phase 3 speed gate failed before newer optimization slices. [source 1](https://github.com/thehun927/cascade-sm86) | Only after stock Cascade baseline. Validate exact required checkpoint/format and default decode; test n-gram and INT8 KV as separate modes. Experimental source, Linux/Ampere setup and exact artifacts must be reviewed; no inferred 3090 throughput. |
| 11 | Atomic engine r11 · NemoChonk Nano 95B-A7B | New experimental CUDA Nano worker supports IQ2_M, MXFP4 and Q4_K_M, max 32K; Me-Daniel 36.3G DMix GGUF actually changed bytes. No native 64K claim. [source 1](https://github.com/AtomicBot-ai/atomic-engine/releases/tag/atomic-v0.1.66-r11) · [source 2](https://huggingface.co/Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF) | Compare documented IQ2_M format first on both RTX 3090s, with GPU/host RAM and 32K fixed context; only admit DMix if the loader explicitly supports its tensors. Memory capacity differs by host; require actual measured placement and distinct unsupported modes. |
| 12 | Flashbang 0.17.0 · Nano hybrid prefill | Maintainer reports RTX 3090 31.9K prompt prefill 66→12 s and one-stream decode 47→64 tok/s with hybrid expert promotion at Q4. Independent exact same quant control is required. [source 1](https://github.com/StuartRiffle/Flashbang/releases/tag/v0.17.0) | Discover and pin the documented engine-compatible Q4 retained Windows Nano package first, then higher precision only if fit and exact format verified. Compare same 32K and 64K context and real task. No broad installer unless necessary; 50 GiB-class Q6 model may be disallowed by 64 GiB PC headroom. |
| 13 | Abyss 1.3.287 · Nano imatrix Q6/MXFP4 | New Q6_K imatrix revision retains native MXFP4 experts and improved fidelity; maintainer tested RTX 5090 with large host RAM. Q4 reduces fidelity for modest speed. [source 1](https://github.com/zephel01/Abyss/releases/tag/v1.3.287) · [source 2](https://huggingface.co/zephel01/NemoChonk-Nano-95B-A7B-Preview-GGUF) | Evaluate Q6 on GPU+RAM or GPU+RAM+SSD where supported; compare both PCs with same model/context and physical reads. Verify compatible Windows/WSL path and placement; 64 GiB DDR5 may require SSD tier, 128 GiB DDR4 allows resident controls. |
| 14 | nefon 0.5.1 · Glimmer EXL3 4bpw or official GGUF | Release introduced native Glimmer engine, DFlash2, 4-bit global KV and EXL3 loads. Release validation is primarily ROCm/gfx1100. [source 1](https://github.com/catonooka/nefon/releases/tag/v0.5.1) · [source 2](https://huggingface.co/Honkware/Muse-Glimmer-1.5-30B-exl3-4.0bpw) | Try official GGUF before EXL3; compare separate model formats with verified CUDA backend, 32K/64K and native tool parsing. CUDA compile/loader verification required; AMD results cannot be treated as 3090 performance. |

## Checkpoint changes and measured file sizes

| Artifact | Target size (GiB) | Revision | Eligibility |
|---|---:|---|---|
| [Official INT4/Q4_K dense Glimmer 1.5 target](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) | 14.61 | 916bf4e6737f | Apple Silicon, RTX 3090 |
| [Official DFlash2 GGUF drafter](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) | 1.75 | 916bf4e6737f | Apple Silicon, RTX 3090 |
| [Qwen4 35B-A3B sparse MoE; retained exact UD-Q4_K_XL target](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) | 33.75 | 3260a77d6f04 | Apple Silicon |
| [Retained Splash-compatible DFlash2 draft](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe) | 0.74 | c5a9152602aa | Apple Silicon |
| [Community MLX 4-bit conversion; verify provenance, tokenizer and exact compatible drafter before acquisition](https://huggingface.co/nativ-community/Muse-Glimmer-1.5-30B-4bit/tree/50d9c14a4559d7b034fa27a1a5eaf306c9e8adb8) | 18.17 | 50d9c14a4559 | Apple Silicon |
| [Previously catalogued Qwen4 oQ4e MTP MLX format; fresh bounded same-family trial only](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp/tree/b2ba2a33a33b9885ec2795ad418bcf54735499d1) | 32.80 | b2ba2a33a33b | Apple Silicon |
| [TQ_L rotated quant](https://huggingface.co/YTan2000/Muse-Glimmer-1.5-30B-TQ/tree/75d3cb97f547d0ef5c77f651de86edc5b1770e2f) | 14.08 | 75d3cb97f547 | Apple Silicon, RTX 3090 |
| [Matched TQ DFlash2 Q8_0 draft](https://huggingface.co/YTan2000/Muse-Glimmer-1.5-30B-TQ/tree/75d3cb97f547d0ef5c77f651de86edc5b1770e2f) | 2.74 | 75d3cb97f547 | Apple Silicon, RTX 3090 |
| [Official QAD INT4 source for isolated vLLM W4A16 conversion](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/tree/a40eef960bfbb0afd41ced4ba1fc168f46d968bf) | 14.92 | a40eef960bfb | RTX 3090 |
| [Official assistant INT4 source for vLLM](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4-assistant/tree/1966a87abdb368b106ae19d1382667ecf6d0b928) | 1.63 | 1966a87abdb3 | RTX 3090 |
| [Cascade-3 mixed Q4 expert quant, 17.60 GiB](https://huggingface.co/Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/9f05e941b64ea074ffef4bc4db71739ec5228a4d) | 17.60 | 9f05e941b64e | RTX 3090 |
| [Cascade-3 high-residency control; 22.83 GiB weights, may require host offload](https://huggingface.co/Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/9f05e941b64ea074ffef4bc4db71739ec5228a4d) | 22.83 | 9f05e941b64e | RTX 3090 |
| [Alternate 17.60 GiB IQ4_NL; test quality independently](https://huggingface.co/PatriotOSS/Patriot-Nemotron-Cascade-3-30B-A3B-GGUF/tree/9ef754b41df550f6d2c766ad7388b62e4aa642f4) | 17.60 | 9ef754b41df5 | RTX 3090 |
| [Stock Unsloth UD-IQ4_XS; mixed residency on RTX 3090](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) | 29.84 | 3260a77d6f04 | RTX 3090 |
| [Verified original DFlash2 control](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8) | 0.74 | 162f0a55c9d0 | RTX 3090 |
| [Current full-VRAM mixed quant; verify actual placement and compare earlier exact weights](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF/tree/55298193ff22cfdd3f769f7be14fe8fdb1f5446b) | 20.50 | 55298193ff22 | RTX 3090 |
| [NInfer native packed target and quantized draft artifact](https://huggingface.co/WarlaxZ/Muse-Glimmer-1.5-30B-NInfer-3090/tree/2ad5eb18337e89e8c040477a2befa406fdc64278) | 18.25 | 2ad5eb18337e | RTX 3090 |
| [Unsloth conversion of official QAT; separate exact checkpoint](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF/tree/3fd47b689ebdc2e160b537717cae869a85e1811a) | 14.61 | 3fd47b689ebd | RTX 3090 |
| [Atomic Nano compatible IQ2_M 32.33 GiB weights](https://huggingface.co/AtomicChat/NemoChonk-Nano-95B-A7B-GGUF/tree/2c976a2ae843a4847bb681f62ece2e378c495f6e) | 32.33 | 2c976a2ae843 | RTX 3090 |
| [New changed 36.3G mixed quant; hybrid GPU/host RAM only](https://huggingface.co/Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/ae9edce8531f4e5d086a6a738e76035883ab0d46) | 33.26 | ae9edce8531f | RTX 3090 |
| [Revised imatrix Q6_K/MXFP4; 50.44 GiB weights](https://huggingface.co/zephel01/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/c2e03b4b32e5abfb926410e0c8f0521dc0de7cf8) | 50.44 | c2e03b4b32e5 | RTX 3090 |
| [EXL3 4.0bpw; loader support is a dependency](https://huggingface.co/Honkware/Muse-Glimmer-1.5-30B-exl3-4.0bpw/tree/046a98ce51fd992cd4de7a667da1ae1d8f6cb1fb) | 16.84 | 046a98ce51fd | RTX 3090 |

The source inventory identifies new model repository revisions, but a file-level comparison determines whether they are changed checkpoints.

| Repository | Previous revision | Current revision | Changed weight files | Result |
|---|---|---|---:|---|
| [AtomicChat/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF) | b2a70d8f8909 | 9186e7a54f02 | 0 | README only |
| [AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF) | e16033bb865f | 53ad6e0c5b74 | 0 | README only |
| [AtomicChat/Muse-Glimmer-1.5-30B-GGUF](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-GGUF) | 619390072127 | 3ec0864baaf8 | 0 | README only |
| [AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF) | f20fac750666 | e7a89419e5ef | 0 | README only |
| [Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF](https://huggingface.co/Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF) | 60c33e2941a0 | ae9edce8531f | 1 | checkpoint changed |

AtomicChat’s four updated entries only changed README.md. Reuse existing exact-weight results; recheck new runtime builds separately. Me-Daniel Nano’s 36.3G DMix IQ3_XXS file genuinely changed, making it a Windows-only candidate under the retention order.

### Additional quants after runtime selection

| Candidate | Weight size (GiB) | Reason |
|---|---:|---|
| [Third-party IQ3_M quant; compare to official QAT target using same draft](https://huggingface.co/InterpreticAI/Muse-Glimmer-1.5-30B-imatrix-GGUF/tree/3c44bffc762352cd2a44f628ea14641d807c8f32) | 11.94 | Converter reports held-out PPL 3.99 versus 4.18 reference; 11.93 GiB target. Does it preserve task correctness against official QAT while improving context headroom? |
| [Unsloth conversion of official QAT; separate exact checkpoint](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF/tree/3fd47b689ebdc2e160b537717cae869a85e1811a) | 14.61 | Unsloth describes near-lossless QAT conversion. Compare as alternate exact checkpoint, not a weight-identical assumption. |
| [27.51 GiB experimental expert re-quant; independent accuracy qualification](https://huggingface.co/nanashix74/Qwen4-35B-A3B-UD-IQ3_XXS-Kquant-experts-GGUF/tree/259da92b91d66075d671bb608587088f08485a08) | 27.51 | 27.51 GiB target claims mixed K-quant expert layout. Investigate read bandwidth and quality only after runtime qualification. |
| [Current full-VRAM mixed quant; verify actual placement and compare earlier exact weights](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF/tree/55298193ff22cfdd3f769f7be14fe8fdb1f5446b) | 20.50 | Latest 22,013,585,952-byte file differs from earlier 21,424,199,264-byte full-residency control. Reverify actual GPU/host placement. |
| [Alternate 17.60 GiB IQ4_NL; test quality independently](https://huggingface.co/PatriotOSS/Patriot-Nemotron-Cascade-3-30B-A3B-GGUF/tree/9ef754b41df550f6d2c766ad7388b62e4aa642f4) | 17.60 | Same new Cascade-3 family alternative 17.60 GiB quant; compare to mixed expert and 22.83 GiB Q4_K_M controls. |
| [New changed 36.3G mixed quant; hybrid GPU/host RAM only](https://huggingface.co/Me-Daniel/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/ae9edce8531f4e5d086a6a738e76035883ab0d46) | 33.26 | Changed one actual 36.3G DMix checkpoint; needs compatibility and independent model quality checks. |

## Source and X corroboration

Public X searches surfaced claims about batched oMLX verification and REXL3 on DGX Spark. Those are useful leads for separate throughput and format checks, with no assumption that aggregate or other-device rates will transfer. A Dec 20 indexed TechMDAI profile described M5 Ultra comparisons; an exact original status link was unavailable. The strongest recent evidence came from the primary releases and reproducible single-GPU repositories listed above.

- [Original X status](https://x.com/bebuu_ai/status/2132377554426138797)
- [Original X status](https://x.com/CerebralCoding_/status/2132458253413937347)
- [Original X status](https://x.com/AIFlow_ML/status/2133786343184441710)

Additional methodology and independent benchmark collections:
- [muse-glimmer-1.5-30b-benchmarks](https://github.com/lifeidle/muse-glimmer-1.5-30b-benchmarks)
- [llm-quant-benchmarks](https://github.com/lifeidle/llm-quant-benchmarks)
- [35333](https://github.com/ggml-org/llama.cpp/discussions/35333)
- [sovereign-bench](https://github.com/andrewfallan-alt/sovereign-bench)
- [Qwen4-35B-A3B-1x-RTX3090](https://github.com/bonellisystems/Qwen4-35B-A3B-1x-RTX3090)
- [decodrs](https://github.com/lingster/decodrs)
- [qwen4-35b-a3b-lab](https://github.com/sayomiyori/qwen4-35b-a3b-lab)
- [3851](https://github.com/jesdga95/basalt/issues/3851)

## Qualification order

1. Verify same-current-runtime controls on both members of each architecture and complete actual 64K admission, structured calls, delegation and coding. Start with retained Glimmer on Splash 1.9.1 and same-cache Qwen4. On Windows prioritize Glimmer Turbo/vLLM source review and portable latest llama.cpp Cascade-3 admission; run Strata and llamAmpere exact-runtime comparisons independently.
2. Execute the fixed 54-case intelligence panel at every independently verified effort, the native seven-category workload rubric and fleet fixtures. Record actual rendered reasoning, output limits, generated and visible latency, temperature and cold/warm cache state.
3. Advance 128K to 1M filled-context tiers only where capacity, recall and quality hold. Windows tests retain full GPU, GPU+host RAM, SSD-backed and CPU-only controls when supported. No extrapolated performance.
4. Choose the two qualified runtime routes on both machines for each architecture using accuracy and native acceptance first, then latency, speed and memory. Use prior same-host control runs and three matched repetitions before any >10% notification. Candidate research does not change production defaults.

## Lower-priority or deferred items

- **QEngine 2.6.1** — New long-context figures use three GPUs on Linux; single-GPU Windows improvement remains unmeasured.
- **Magnitude 0.3.48** — Latest patch highlights Vulkan/Adreno work; previously measured Nano was retired on Macs.
- **Rapid-MLX 1.2.3 / source disk cache** — Stable release primarily Flash 1214; Mac retention excludes it. New prefix disk tier can be reviewed separately.
- **TensorFold 1.4.8** — Latest performance highlights are DeepSeek/NemoChonk Flash and Blackwell; retain tracked security/compatibility release, avoid speculative promotion.
- **VQ64 experimental Qwen4 GGUF** — Newly accessible alternative repository with custom format; verify exact loader and artifact provenance before testing.

See [the full pinned candidate queue](../benchmarks/architecture-sweep/dec21-evening-lead-queue.json) for exact runtime releases, file sizes, digests, checkpoints, initial tests and admission status.
