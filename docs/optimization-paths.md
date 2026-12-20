# Standalone inference optimization sweep · December 16, 2026

The initial inventory checked 92 GitHub and Hugging Face sources across 818 published references. It recorded 12 updates, including this benchmark repository, 78 current entries, one new baseline, and one unresolved access error for GetAwen VQ64. The checker kept the last verified version for that entry. X search and the public embed endpoint yielded the text of 23 posts. Upstream releases, source changes, and model cards provide the technical evidence in the table. The follow-up scan recorded 10 new source baselines, bringing the inventory to 102 sources. [Initial version snapshot](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/4565753/docs/assets/source-watch.json) · [Live source tracker](https://marslauncher.github.io/hermes-local-ai-benchmarking/source-watch/) · [Source checker](../benchmarks/source-watch/check-sources.py)

## Ranked optimization paths

Priority reflects hardware fit, reproducibility, and likely value for Hermes. Use direct API tests to qualify a runtime, then compare native Hermes with the same fixtures, reasoning setting, output budget, and independent acceptance tests. Record cold and warm first-token time, decode, end-to-end wall time, peak memory, and correctness. Where the API supplies counts, record reasoning and visible answer tokens separately. Use three same-host repeats per condition before promotion. Aim for ≤5% relative accuracy loss and reject a >10% loss or a regression in required tools, delegation, coding, or recall. A notification requires a strictly greater than 10% improvement over the current matched fleet best and passage of those gates. [Fleet workloads and acceptance](fleet-benchmarks.md#workloads-and-acceptance) · [Existing inference benchmarks](inference-watch.md)

| Priority | Path | First eligible host | Matched experiment | Evidence |
| ---: | --- | --- | --- | --- |
| 1 | Qwegn DSpine proposal depth | Mac A | Hold the QAT QWP4 target and DSpine pack fixed. Compare five and seven proposals at 16K, then run native Hermes and longer prompts if memory allows. | [Pinned draft](https://huggingface.co/qwegnai/Qwen4-35B-A3B-QAT-DSpine-QWP_4/tree/7fa75ba4818a321f6ddc11723b48233c8d71c257) · [Draft depth research on X](https://x.com/wei_wang/status/2129414532053213476) |
| 2 | Current Strata CUDA engine | Windows 3090 B | Compare engines 0.1.79 and 0.1.83 on Compact v3 and the same HTTP adapter. Hold draft, context, quant, KV format, and workload constant. | [Strata 0.2.33 assets](https://github.com/Niko1221/Strata/releases/tag/v0.2.33) · [Prior Strata release on X](https://x.com/uctive/status/2132431004547645592) |
| 3 | Splash INT8 vs NVFP4 KV | Mac B | Hold the stock Qwen4 checkpoint, Splash 1.8.2, DFlash 2 draft, and expert/cache budgets fixed. Compare cold and warm exact recall at 128K and 256K, including first-token latency. | [Prior NVFP4 results](qwen4-nvfp4-and-swift.md) · [Quantization lead on X](https://x.com/Oluwaphilemon1/status/2131561425831174148) |
| 4 | Corrected llama.cpp DFlash 2 conversion | Mac B, then an eligible RTX 3090 | Reconvert the same draft. Verify the `attn_input` target tap and active speculation in b13407, then compare the two draft conversions on the same runtime and target at 64K and 128K. | [Conversion patch](https://github.com/ggml-org/llama.cpp/pull/33695) · [b13407](https://github.com/ggml-org/llama.cpp/releases/tag/b13407) · [Draft weights](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) |
| 5 | GSQ-RCO scalar Qwen4 quants | Mac B, then Windows 3090 B | Hold the runtime fixed and compare Q3_K and Q4_K_S with the incumbent quant. Measure residency and single-slot latency before testing concurrency. The larger download with its n-gram is about 43.6 GB. | [Quant publisher on X](https://x.com/mhelcig/status/2132935101671420193) · [Pinned weights](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/38e9fe264223145a2c0b52e77d569da0a1161e9f) |
| 6 | Seppia CUDA on SM86 | Windows 3090 B or A | Use stock clocks and the same UD-IQ4_XS weights. Verify the serving API, DFlash 2 activation, and Hermes tools at 16K/64K before extending to 256K. Independent 3090 results include single-sample cells and a failed 1M configuration. | [Engine](https://github.com/sfumato-ai/seppia) · [Independent single-3090 measurements](https://github.com/sayomiyori/qwen4-35b-a3b-lab/blob/main/docs/single-rtx-3090-benchmarks.md) |
| 7 | Imprint mixed 3-/4-bit MLX | Mac B | Stage the 27.0 GB pack. Hold Splash, DFlash 2, and KV settings fixed, then compare code quality and recall against stock at 64K through 512K. Publisher measurements use an M4 Air and a different baseline quant. | [Pinned model, files and recipe](https://huggingface.co/imprintlabs/Qwen4-35B-A3B-MLX-Imprint/tree/df76519d11b4c2e7c5bc0ad974330f363bb8d2e5) |
| 8 | oMLX native DFlash 2 | Mac B | Compare 0.8.6rc2 and rc1 with the same oQ4e target and draft. Check n-gram residency, tool parsing, and 32K/64K before extending to 128K. | [Early run on X](https://x.com/hqmank/status/2129815692631503000) · [Maintainer release](https://github.com/jundot/omlx/releases/tag/v0.8.6rc2) · [Pinned target](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp/tree/b2ba2a33a33b9885ec2795ad418bcf54735499d1) |
| 9 | vLLM-Metal paged QSA | M5 Pro with compatible MLX weights | Pin the nightly wheel. Verify exact retrieval at 16K and 32K, then measure warm prefix reuse and cold prefill. Qualify 64K with separate recall and memory checks. | [Maintainer nightly](https://github.com/vllm-project/vllm-metal/releases/tag/v0.35.0.dev20261217034708) · [QSA tests and fix](https://github.com/vllm-project/vllm-metal/pull/1585) |
| 10 | MLX-LM hybrid prefix anchors | Standalone M5 Pro | Run matched 16K and 32K shared prefixes plus cold controls. Verify returned identifiers and effective reused tokens. Preserve the native Hermes system and tool prefix between requests. | [X disclosure](https://x.com/crazyMLguy/status/2131256497795645702) · [Candidate change](https://github.com/ml-explore/mlx-lm/pull/2154) |
| 11 | Strata-Metal expert residency and SSD KV | Mac B | Compare 12.7 GB and 9.5 GB expert arenas with the same IQ3_XXS weights. Toggle SSD KV as a separate experiment, capture I/O and RSS, and grade 512K/1M recall. | [Metal fork release](https://github.com/RiccardoTOTI/strata-metal/releases/tag/v0.2.32-metal.1) · [Author measurements](https://macchinazero.com/item/1965/ho_specializzato_un_inference_engine_in_metal_strata_metal_per_far_girare_qwen4) |
| 12 | Merc SSD-backed KV | Mac B | Hold the checkpoint and available wired allocation fixed, compare RAM and SSD KV, and record cold/warm first-token latency, recall, and SSD writes on the same host. | [X demonstration](https://x.com/chasers24k/status/2131184692569489573) · [Technical report](https://github.com/ayaangazali/merc/blob/main/docs/TECHNICAL_REPORT.md) |
| 13 | Rapid-MLX fused kernel update | M5 Pro with compatible MLX weights | Compare the preceding release and current release with the same Qwen4 checkpoint and speculation disabled first. Repeat with the same draft and check all tool output boundaries. | [Vendor announcement on X](https://x.com/rapidmlx/status/2129304014483607705) · [Release history](https://github.com/raullenchai/Rapid-MLX/releases) |
| 14 | Adaptive-looped Qwen4 | Mac B | Compare loop disabled and loop 3 on the same compatible checkpoint. Use diagnostics, coding, and dashboard design to measure time to a passing result and reasoning-token cost. | [X configuration](https://x.com/rapidmlx/status/2130780341887733813) · [Model](https://huggingface.co/rapid-mlx/Adaptive-Looped-Qwen4-35B-A3B) |
| 15 | Selective EXL3 V2 quantization | Mac B and eligible RTX 3090 | Compare V1 and V2 with the same MTP setting, then extend 16K to 64K. Verify accuracy when the router and dense projections use higher precision than many of the experts. | [Quant design on X](https://x.com/WescheNex1q/status/2131925068754399623) · [MLX loader](https://github.com/Weschera/mlx-exl3) · [Prior fleet tests](mlx-exl3-testing.md) |
| 16 | ThinkingCap shorter reasoning | Mac B | Compare stock, Swift, and ThinkingCap with the same reasoning policy and fixture checks. Measure visible completion, reasoning token count when reported, and end-to-end time on independently passing code. | [Publisher on X](https://x.com/BottleCapAI/status/2131865387335602466) · [Model card and claims](https://huggingface.co/bottlecapai/ThinkingCap-Qwen4-35B-A3B) · [GGUF files](https://huggingface.co/bottlecapai/ThinkingCap-Qwen4-35B-A3B-GGUF) |
| 17 | Bounded native Hermes reasoning | Windows 3090 B | Repeat Off and 128/256/512-token thinking budgets on the same DeepSeek quant. Use held-out diagnostics and agent recovery fixtures and require final answers. | [X lead](https://x.com/analogalok/status/2131745808743805367) · [Prior bounded Low receipt](https://marslauncher.github.io/hermes-local-ai-benchmarking/#standalone/deepseek-native-hermes-completion-with-bounded-low-reasoning) |
| 18 | Coastline 2.41-bit Qwen4 | M2 Pro once reachable | Check the reduced resident model with SSD-streamed n-grams against the incumbent constrained-memory route. Grade tools and coding before testing long context. | [X discussion](https://x.com/ashxhart/status/2130651959514591652) · [Files and publisher checksums](https://huggingface.co/inductiveML/Coastline-Qwen4-35B-A3B-2.41bit) |
| 19 | QEngine A-KF and DFlash 2 | Eligible RTX 3090 | Screen the official Windows build and stock-clock settings on the same B-tree and tool workloads. Check code compilation before comparing rates. The independent faster INT4 case failed that check. | [Windows release](https://github.com/bpx03/QEngine/releases/tag/v2.4.0) · [Independent single-3090 comparison](https://github.com/sayomiyori/qwen4-35b-a3b-lab/blob/main/docs/single-rtx-3090-benchmarks.md) |
| 20 | Compact ternary Qwen3.8 in Abyss | Eligible RTX 3090 | Verify the new CUDA path with the published 6 GB checkpoint, then compare resource use and reasoning quality against the established smaller-window route. The publisher's demonstration used an RTX 5090. | [Abyss release](https://github.com/zephel01/Abyss/releases/tag/v1.3.270) · [Exact engine changes](https://github.com/zephel01/Abyss/compare/v1.3.269...v1.3.270) |

## DSpine proposal depth on Mac A

Qwegn 0.54.2 ran the pinned QAT QWP4 target and DSpine draft at 16,384 actual context tokens, Q4 KV, one slot, and the same cache settings. Each row has three cold 128-output-token samples per arm with reasoning Off. The server confirmed full prefill for each sample. Both arms passed an API structured tool round trip. [Per-request results and version pins](../results/inference-watch/2026-12-16-mac-a-dspine-depth.json) · [Fixture runner](../benchmarks/inference-watch/bench-dspine-depth.py) · [Runtime release](https://github.com/qwegnai/qwegn/releases/tag/v0.54.2)

| Prompt | Input, five / seven (tokens) | Five proposals decode (tok/s) | Seven proposals decode (tok/s) | Decode change (%) | Five first token (s) | Seven first token (s) | Five request (s) | Seven request (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 428 / 429 | 171.98 | 194.66 | +13.2% | 0.204 | 0.200 | 0.953 | 0.843 |
| Medium | 2,823 / 2,823 | 176.37 | 184.34 | +4.5% | 1.001 | 1.017 | 1.716 | 1.696 |
| Long | 9,753 / 9,755 | 165.07 | 180.91 | +9.6% | 3.476 | 3.421 | 4.321 | 4.165 |

Seven proposals initially failed memory admission. A retry after memory settled finished the shared-code samples. The resource guard stopped both arms before the repository and native Hermes checks completed. Each arm ran in a separate session, and the fastest result still needs a matched comparison against the current recommended Splash stack. The normal Splash endpoint returned to ready with its 524,288-token window.

Use one isolated server at a time. Set `depth` to `5` for the first arm and `7` for the second, with a fresh `cache_dir` each time. Use the strictly signature-verified CLI from the read-only, digest-verified disk image. Supply the pinned QWP4 target and its matching DSpine draft. [Target](https://huggingface.co/qwegnai/Qwen4-35B-A3B-QAT-QWP_4/tree/1e3bda5f02e5efe4645a625b1db63d1ecedbf918) · [Draft](https://huggingface.co/qwegnai/Qwen4-35B-A3B-QAT-DSpine-QWP_4/tree/7fa75ba4818a321f6ddc11723b48233c8d71c257)

```bash
qwg serve "$target_dir" --host 127.0.0.1 --port "$bench_port" \
  --model-name mac-ai-qwen4 --model-alias mac-ai-qwen4 --pin-model \
  --no-profile --no-lazy --cache-dir "$cache_dir" \
  --ssd-cache-limit 4 --warm-cache-limit 1 --context-tokens 16384 \
  --max-concurrent-sessions 1 --kv-mode q4 --memory-policy safe \
  --stream-ngrams --no-load-vision --dflash-draft-pack "$draft_dir" \
  --mtp-backend dspine --mtp-drafts "$depth"
```

From a second shell with the same `bench_port` and `depth`, run the fixture. Check server logs for full prefill of the input token counts in the receipt.

```bash
python3 benchmarks/inference-watch/bench-dspine-depth.py \
  --endpoint "http://127.0.0.1:$bench_port" --proposals "$depth" \
  --out "dspine-$depth.json"
```

## Strata CUDA engine upgrade on Windows 3090 B

The existing Compact v3 route used engine 0.1.79, a 65,536-token slot, Q4_0 KV, reasoning Off, speculation disabled, and the pinned HTTP fixture. The table reports medians from two repeats. Both diagnostics runs passed. Agent recovery missed one of four accuracy checks in both repeats. [Run receipts and exact artifacts](../results/inference-watch/2026-12-16-windows-b-strata-0183-admission.json) · [Fleet fixture runner](../benchmarks/fleet/run-fleet.py)

| Fixture | Trials passed | First token (s) | Decode (tok/s) | End-to-end throughput (tok/s) | Wall time (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| System diagnostics | 2/2 | 0.252 | 115.70 | 93.55 | 4.478 |
| Agentic recovery | 0/2 | 0.221 | 118.83 | 101.52 | 6.405 |

The checksum-verified 0.1.83 binary reported CUDA 13 and SM86 support, then rejected the legacy `--model` argument before inference. The maintainer's migration guide calls for extracting a dense GGUF trunk while reusing the existing routed expert pack. That changes the storage layout and serving path. Measure the migrated runtime as a deployment comparison with its own verified receipt. The blocked invocation produced zero tokens, and the private listener closed. [Maintainer migration instructions](https://github.com/Niko1221/Strata/blob/4f07a6b1821ddb9f367ed113d68341d7761b1ceb/docs/QWEN4_35B.md#0-one-engine-release-0232)

### Migrated Strata deployment on Windows 3090 B

The migrated launch verified the 65,536-token cap. Conversion produced a 3,586,473,984-byte dense GGUF, reused the original expert weights, and generated a v6 index for 10,240 expert entries. The new cache placed all 10,240 experts in 11.34 GiB of GPU memory, with 7,189 MiB VRAM free after loading. The conversion reported rounding for 323 dense tensors. The engine logged automatic suffix speculation and conversation-cache reuse with external drafting configured Off. Each row has two direct HTTP repeats at reasoning Off on the same fixtures. [Direct and native receipts, including artifact checksums](../results/inference-watch/2026-12-16-windows-b-strata-0183-migrated.json) · [Pinned source model](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata/tree/7075570aadec5c33168c9295521d032bc2b83c48) · [Engine release](https://github.com/Niko1221/Strata/releases/tag/v0.2.33)

| Fixture | Direct trials passed, control / migrated | Control decode (tok/s) | Migrated decode (tok/s) | Control first token (s) | Migrated first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| System diagnostics | 2/2 · 2/2 | 115.70 | 132.14 | 0.252 | 0.629 |
| Agentic recovery | 0/2 · 0/2 | 118.83 | 113.28 | 0.221 | 0.503 |

The migrated diagnostics results varied from 103.96 to 160.32 tok/s. Both migrated recovery replies again scored 3/4 on accuracy and passed all function checks. The newer deployment had a longer first-token wait on both fixtures. The changed model layout and residency make these deployment-level measurements.

Native Hermes Low passed the dependency-stages fixture in 89.678 seconds with 4,609 generated tokens, including 2,305 reported reasoning tokens, across 10 provider calls. End-to-end throughput was 51.40 tok/s. The run returned the independent delegation marker, preserved protected files, made the expected code changes, and passed visible tests and independent acceptance. The agent recovered from a terminal tool error before finishing. After teardown, the private listener was closed and 23,524 MiB VRAM was free. This run qualifies that workflow on the migrated route. Promotion requires broader matched tests.

## Splash 1.8.2 KV precision on Mac B

Both arms used the same stock Qwen4 UD-Q4_K_XL checkpoint, Inco DFlash 2 draft, one 262,144-token slot, 16 GiB expert budget, 4 GiB disk cache, 192 generated-token cap, and reasoning Off. The runtime page size was 353,280 bytes with INT8 and 204,800 bytes with NVFP4, a 42.0% reduction per KV page. Both arms passed the typed API tool round trip. The 128K rows use identical input and cached-token counts with one repeat per cell. The 256K rows show actual NVFP4 counts. [Per-request measurements](../results/inference-watch/2026-12-16-mac-b-splash-182-kv-precision.json) · [KV flags](https://github.com/incoai/splash/blob/dc47951c3e2b778f3acae00dfd598eaa1be59c1b/docs/server.md#kv-cache-precision) · [Ledger fixture](../benchmarks/long-context/splash-context-bench.py)

| Prompt | Input (tokens) | Cached (tokens) | INT8 decode (tok/s) | NVFP4 decode (tok/s) | INT8 first token (s) | NVFP4 first token (s) | INT8 wall (s) | NVFP4 wall (s) | Recall, INT8 / NVFP4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128K cold | 124,490 | 0 | 94.95 | 105.34 | 58.286 | 60.527 | 60.298 | 62.340 | 3/3 · 3/3 |
| 128K warm | 124,489 | 118,784 | 117.26 | 120.45 | 2.894 | 3.006 | 4.523 | 4.592 | 3/3 · 3/3 |
| 256K cold | 249,007 | 0 | — | 107.99 | — | 126.717 | — | 128.486 | — · 3/3 |
| 256K warm | 249,006 | 248,992 | — | 109.60 | — | 0.208 | — | 1.951 | — · 3/3 |

At 128K, NVFP4 improved cold decode by 10.9% and warm decode by 2.7%. Cold wall time grew 3.4% and warm wall time grew 1.5%. NVFP4 also completed both 256K requests. The 256K INT8 cold request stopped at the sustained-memory-pressure guard before a complete response, leaving the warm cell unmeasured. Both benchmark processes ended and the production 524,288-token endpoint returned ready. The single observations and incomplete INT8 pair leave the 256K speed comparison and native Hermes qualification open. [Prior successful 256K INT8 run](inference-watch.md#splash-256k-ledger-with-16-gib-experts)

Mac B also qualified the Strata 0.2.33 Metal disk image and its embedded CLI and engine under strict signature verification. The vendor's preparation scripts can reuse the two existing verified Qwen4 shards, generating a dense trunk and expert-layout data in scratch. The verified engine exposes the block-input DFlash 2 path and quantized selector for the pinned draft. macOS still reported warning pressure after Splash restoration, so Strata inference remains pending. [Metal release assets](https://github.com/Niko1221/Strata/releases/tag/v0.2.33) · [Pinned RadixArk draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/e2d573467f835d61d460885e34eb2b0fdd52f187)
