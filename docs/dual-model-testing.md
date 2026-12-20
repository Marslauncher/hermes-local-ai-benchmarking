# Dual-Mac model testing report

December 10, 2026 · Mac A and Mac B · Central time

**Ornith 1.5 122B in MLX pipeline mode remains the paired Hermes route.** Across the three timed input sizes, it decoded at **30.53–35.78 tok/s**, about **43–45% faster** than tensor sharding of the same checkpoint. Both modes passed a structured API tool-call round trip, exact recall around 9.7K input tokens, and a native Hermes parent-and-child delegation check. The Qwen4 RPC tests separately verified layer placement on both GPUs and transport negotiation over both RDMA and TCP. The split Qwen4 MTP4 run reached **99.84 tok/s**, close to the **100.08 tok/s** solo control on its matched short prompt. [Full Ornith dataset](../results/paired-ornith-benchmark.json) · [Qwen4 solo MTP4 data](../results/rpc/solo-mtp4.json) · [Qwen4 split MTP4 data](../results/rpc/split-rdma-mtp4.json)

## December 18, 2026 dual-link transport follow-up

Two directly connected 80 Gb/s Thunderbolt 5 cables reached 16.46 GB/s forward and 16.36 GB/s reverse at 16 MiB using MLX/JACCL 0.33.0, with three repeats and successful payload checks on both ranks. The test measured data transfer. [Dual-link results and reproduction method](https://marslauncher.github.io/hermes-local-ai-benchmarking/dual-tb5/) · [Raw receipts](../results/dual-tb5-2026-12-18/receipt.json) · [Benchmark script](../benchmarks/dual-tb5-2026-12-18/jaccl-throughput.py).

## Test equipment and checkpoints

| Item | Tested configuration |
| --- | --- |
| Computers | Two Apple M5 Pro MacBook Pros with 48 GiB of unified memory each. Mac A ran the inference API and Hermes, and Mac B supplied the second rank or remote Metal worker. |
| Link | One direct Thunderbolt 5 cable. Both machines used the active `rdma_en1` device. The dedicated physical-port addresses were `10.42.0.1` on Mac A and `10.42.0.2` on Mac B. |
| Ornith 1.5 122B | Official MLX 4-bit weights, revision `06a57aba4fbae218efc9716bcdf7d6b3035331c8`. Full checkpoint on each disk, approximately 69.64 GB per copy. MLX 0.32.4, MLX-LM 0.32.2, strict JACCL and 8-bit KV cache quantization starting at token 1,024. |
| Qwen4-35B-A3B | Unsloth `UD-Q4_K_XL` GGUF, revision `3260a77d6f04ad2a5b227b1915b6a1d148140fad`. Same file for the solo and split cases. `llama.cpp` b13104, commit `60caf033b`, with Metal, Flash Attention, and `q8_0` K and V caches. |

Both GPU allocations count against their respective Macs' memory limits. Each rank still needs room for KV cache, workspace, replicated tensors, and the OS. The pair's combined 96 GiB describes aggregate capacity across two separate budgets. [Pinned model definitions and launch flags](../scripts/mac-local-ai.sh) · [Original setup and revision checks](mac-local-ai-setup.md)

## Methodology and metrics

1. **Confirm the data path.** The strict JACCL collective required both ranks to return the correct elementwise sum of a 4,096-element test vector. The separate link probe initialized exactly two ranks. It performed four warm-up exchanges followed by 40 timed round trips of a 4 KiB payload. For directional goodput, each receiver checked the payload bytes and each direction then sent 24 timed 8 MiB messages. The timer included synchronization barriers. Goodput is decimal GB/s for one direction at a time.
2. **Keep inference modes separate.** The Ornith suite warmed the loaded server with a short request, then ran two samples per workload and sharding mode. Each sample had a unique leading label to defeat prefix reuse. The streaming API used temperature 0, seed 321, and a 128-output-token limit. The generated source contained 8, 65, or 230 similar Python functions. Both modes returned 128 tokens in all timed samples and reported zero prompt-cache hits.
3. **Measure from the client.** Time to first token (TTFT) measures the time from submission to the first streamed content or reasoning token. Decode divides output tokens minus the first by the elapsed time between the first and last content-bearing chunks. End-to-end latency includes the request through the completed stream. Prefill throughput comes from the server's prompt timing or its prefill progress events. The Ornith and Qwen4 API tables use medians. The separate `llama-bench` table uses its reported mean and standard deviation.
4. **Check behavior beyond throughput.** The paired structured API test checked the function name and arguments, submitted a tool result, then verified that the model returned the exact value. The Hermes test required a parent to read one local fixture file and call `delegate_task` so a child could read the other. The parent had to return both expected values. A separate recall prompt placed a random identifier before approximately 9.7K tokens of source and required recovery of the identifier.

The paired suite used an isolated Hermes home and temporary API ports. The historical installed `mac-ai-pair` check separately used Mac A's normal port 8081. The server configured a 65,536-token total window and an 8,192-token output cap. The 9.7K recall runs demonstrate the measured context and the model listing describes the configured limit. [Benchmark and test fixture code](../scripts/mac-ai-bench.py) · [Launch and Hermes routing code](../scripts/mac-local-ai.sh) · [Suite summary](../results/paired-ornith/summary.json)

## Link verification

| Test window | Strict JACCL | 4 KiB round trip | 8 MiB Mac A → Mac B | 8 MiB Mac B → Mac A |
| --- | --- | ---: | ---: | ---: |
| December 9 baseline | Passed both ranks | 43.89 µs | 9.007 GB/s | 9.001 GB/s |
| December 10 reconnect | Passed both ranks | 43.62 µs | 9.052 GB/s | 9.044 GB/s |

During the reconnect, Mac A's physical-port IPv4 alias had disappeared while its port still showed active. Reapplying `10.42.0.1` restored the two-rank collective. The directional figures measure the link through JACCL, while the inference tables measure end-to-end model behavior. [Baseline link log](../results/paired-ornith/summary.json) · [Reconnect record](dual-mac-optimization-research.md#reconnect-verification)

## Ornith 1.5 122B over JACCL

### Inference performance

| Sharding | Workload | Median input tokens | Prefill tok/s | TTFT | Decode tok/s | Total request |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Pipeline | Short | 420.5 | 588.86 | 0.724 s | **35.78** | **4.274 s** |
| Tensor | Short | 419.5 | **870.57** | **0.491 s** | 25.08 | 5.559 s |
| Pipeline | Medium | 2,812.5 | 1,017.18 | 2.822 s | **35.35** | **6.418 s** |
| Tensor | Medium | 2,810 | **1,039.34** | **2.719 s** | 24.70 | 7.861 s |
| Pipeline | Long | 9,743.5 | **1,223.46** | **8.021 s** | **30.53** | **12.192 s** |
| Tensor | Long | 9,742.5 | 1,043.41 | 9.394 s | 20.99 | 15.447 s |

Pipeline sharding gave the shortest full response for all three fixtures and cut total request time by **18–23%** versus tensor mode. Tensor mode had the shortest first-token latency on the short and medium prompts. Pipeline mode had the shortest first-token latency on the long prompt. These are single-request results with two samples per row and small tokenizer differences from each fresh label. [Pipeline samples](../results/paired-ornith/pipeline-throughput.json) · [Tensor samples](../results/paired-ornith/tensor-throughput.json)

### Functional checks

| Check | Pipeline | Tensor |
| --- | --- | --- |
| Two JACCL ranks and API model alias | Pass | Pass |
| Chat, structured tool call and returned tool result | Pass, 22.26 s for check | Pass, 13.26 s for check |
| Exact identifier near 9.7K input | Pass at 9,713 tokens | Pass at 9,712 tokens |
| Hermes parent file read, native child delegation, final answer | Pass, 60.50 s for check | Pass, 44.40 s for check |
| Mac A's installed `mac-ai-pair` profile on port 8081 | Pass in separate check | — |

Functionality check times are single smoke-test wall clocks. They include startup or harness steps where applicable. The historical coverage is limited to the checks listed here. [Pipeline API log](../results/paired-ornith/summary.json) · [Tensor API log](../results/paired-ornith/summary.json) · [Pipeline Hermes log](../results/paired-ornith/summary.json) · [Tensor Hermes log](../results/paired-ornith/summary.json) · [Installed paired profile log](../results/paired-ornith-benchmark.json)

### Pipeline retest after activating Splash on both Macs

The paired launcher paused the two standalone Splash services for the retest. Strict JACCL passed on both ranks and measured **42.14 µs**, **9.073 GB/s** Mac A to Mac B, and **9.024 GB/s** in reverse. The fresh pipeline run delivered **35.955 / 33.775 / 30.270 tok/s** median decode and **0.736 / 2.543 / 8.052 s** to the first token across the three sizes. Exact recall passed at 9,711 tokens. The production paired profile passed API tool round trip, native delegation, and the repository edit with visible and independent acceptance tests. Both standalone services resumed after the paired server exited. [Post-deployment results and timings](local-ai-testing-and-deployment.md#post-deployment-paired-verification) · [Raw retest](../results/deployment/pair/throughput.json)

## Qwen4-35B-A3B over llama.cpp RPC

### No speculation, matched microbenchmarks

The native `llama-bench` cases ran three repetitions with separate 512-token prefill and 128-token generation workloads. Batch and microbatch were both 512, and the layer split assigned weights approximately 1:1. The same worker, physical Thunderbolt path, layer allocation, and load settings were used for the two RPC modes. `GGML_RPC_NO_RDMA=1` forced the TCP control. Mac A's solo control used the default local loading mode, while the two split cases set `--load-mode none`. Logs report the actual negotiated transports and **11,781.05 MiB** of model buffers on Mac A's Metal device and **10,943.24 MiB** on Mac B's Metal worker for each split. Host-side buffers are additional. [Benchmark driver](../benchmarks/rpc/run-split.py) · [RDMA handshake and allocations](../results/rpc/transport-evidence.md) · [TCP handshake and allocations](../results/rpc/transport-evidence.md)

| Qwen4 path | Prefill at 512 tokens, mean ± SD | Decode, 128 tokens, mean ± SD |
| --- | ---: | ---: |
| Mac A Metal | 1,159.15 ± 16.71 tok/s | **55.40 ± 0.27 tok/s** |
| Mac A + Mac B, layer RPC over RDMA | 1,140.12 ± 12.94 tok/s | 50.71 ± 0.06 tok/s |
| Mac A + Mac B, layer RPC over forced TCP | **1,231.36 ± 9.16 tok/s** | 45.96 ± 0.26 tok/s |

RDMA delivered **10.34%** higher split decode throughput than forced TCP. Mac A alone led the RDMA split in this isolated decode benchmark, while TCP led the short prefill microbenchmark. The isolated generation case starts at zero input tokens and measures engine-level decode. [Solo raw samples](../results/rpc/solo.json) · [RDMA raw samples](../results/rpc/rdma.json) · [TCP raw samples](../results/rpc/tcp.json)

### MTP4 through the chat API

The embedded Qwen4 draft head ran with a four-token cap in both cases. The loopback server on Mac A used a **4,096-token** configured context, one sequence, Flash Attention and `q8_0` cache. Each case warmed up once and ran three versions of the same coding-description prompt. Each timed call received exactly 642 input tokens and generated 128, with the same 13-token prefix reused. The client used temperature 0, seed 321, and reasoning off for performance measurement. The draft counters include the warm-up request. [MTP4 test driver](../benchmarks/rpc/run-mtp.py)

| Qwen4 MTP4 path | Prefill tok/s | TTFT | Decode tok/s | Total request | Draft tokens accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac A Metal | 963.67 | **0.659 s** | **100.08** | **1.906 s** | 291 / 358 (81.3%) |
| Mac A + Mac B, layer RPC over RDMA | 847.78 | 0.757 s | 99.84 | 2.060 s | 296 / 341 (86.8%) |

The split added **0.098 s** median TTFT and **0.154 s** total median latency, with less than 1% difference in median decode. The RPC proof covers streaming inference and accepted speculation for a checkpoint that already fits on one Mac. Forced TCP with MTP4, DFlash 2 over RPC, a near-64K Qwen4 RPC request, and Hermes tool, delegation and editing runs on the split Qwen4 path remain unmeasured. The coding-description prompt measures synthetic generation. [Solo MTP4 samples](../results/rpc/solo-mtp4.json) · [Split RDMA MTP4 samples](../results/rpc/split-rdma-mtp4.json) · [MTP4 RDMA server log](../results/rpc/transport-evidence.md)

## Operating choice and unmeasured candidates

| Option | Appropriate use on these Macs |
| --- | --- |
| Ornith 122B JACCL pipeline | The validated larger paired checkpoint. `mac-ai-pair` routes Hermes on Mac A to the API on rank 0 while both ranks process inference. |
| Ornith 122B JACCL tensor | Retained as a comparison for short time to first token. Full-response latency was longer in all three measured fixtures. |
| Splash with Qwen4 and DFlash 2 | The standalone runtime for each Mac. The matched one-Mac benchmark and Hermes functional checks are in the solo report. |
| Qwen4 llama.cpp RPC layer split | A proven two-GPU execution and transport experiment. Qwen4 fits on one Mac, and the solo path matched or exceeded split decode in the measured single-request tests. |
| Qwen3-Coder-Next 80B-A3B, Ornith 122B GGUF, or a different runtime | Researched candidates for further paired benchmarking. |

Cross-model comparisons are useful for deciding what to run. The Ornith and Qwen4 results used different checkpoints, runtimes, prompt lengths and draft strategies. None of these throughput rows measures model quality across a shared coding benchmark. Two shorter separate prompts and three microbenchmark repetitions also leave uncertainty about concurrent throughput, long-context headroom, sustained swap, and thermal effects. [Solo model testing](solo-model-testing.md) · [Paired research and candidate notes](dual-mac-optimization-research.md)

## DeepSeek V4.1 Flash 1214 paired feasibility

December 14, 2026. Two 48 GiB M5 Pro MacBook Pros over Thunderbolt 5 RDMA.

Both Macs reported 48 GiB of unified memory, enabled RDMA, and active Thunderbolt RDMA ports. MLX 0.32.4 initialized JACCL in strict mode with exactly two ranks. Each rank submitted a 4,096-element (16 KiB) vector, then verified that the elementwise sum was correct. The test used CPU streams for the collective and loaded no model weights. Both standalone Qwen4 APIs reported their configured 524,288-token window before and after the check. [Earlier paired transport and inference methodology](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/docs/dual-model-testing.md#methodology-and-metrics) · [MLX JACCL documentation](https://ml-explore.github.io/mlx/build/html/usage/distributed.html)

| Requested package | Smallest relevant complete weights examined (GiB) | Paired model outcome |
| --- | ---: | --- |
| OpenUncensored DeepSeek V4.1 Flash 1214 | 475.25 | 48 safetensors shards. The reference launcher converts and shards the checkpoint for a multi-GPU CUDA system. A compatible Apple Silicon route for this exact checkpoint was unverified. |
| Atomic Chat DeepSeek V4.1 Flash 1214 GSQ-RCO | 207.57 | Compact IQ2_XXS / Q3_K Engram layout. The seven shards contain 128.89 GiB outside the Engram shard. The documented low-memory routes stream expert weights from SSD. Verified support for that route across this Mac pair was unavailable. |

The short link's embedded post metadata points to the OpenUncensored checkpoint at revision `9b1a13fd6656c47aab4b6e0031e504b1db046ad6`. The Atomic Chat post points to a repository whose pinned card says its listed weights use the original 1214 model. Its main card lists IQ1_M at 215.58 GiB, IQ2_XXS at 231.89 GiB, and Q2_K-Fast at 282.85 GiB. The compact 207.57 GiB layout is separately present in the file manifest. Its seven shard sizes match the corresponding layout in the separate stock repository, and three shard hashes differ. The publisher describes the 12 GB desktop procedure in its guide for the older 1017 release. Use these results as a preflight for the exact pinned packages. [OpenUncensored post](https://x.com/OpenUncensored/status/2132473235060998588) · [OpenUncensored pinned weights](https://huggingface.co/OpenUncensored/DeepSeek-V4.1-Flash-1214-Uncensored/tree/9b1a13fd6656c47aab4b6e0031e504b1db046ad6) · [Atomic Chat post](https://x.com/atomic_chat_hq/status/2132524688706543680) · [Atomic Chat pinned weights](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF/tree/fa6c9f4c3e5963f9242eb331b457d9f6e44e0baa) · [Separate stock files](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF/tree/9fbb67c11e44cbc58506c69854b294bb7b890d38/IQ2_XXS-Engram-Q3_K) · [Atomic Chat setup guide](https://atomic.chat/blog/guides/how-to-run-deepseek-v4-1-flash-uncensored-locally)

The Mac pair offers 96 GiB across two separate 48 GiB memory pools. A distributed runtime must keep each rank’s weights, cache, and workspace within that rank’s budget. Even after streaming the Atomic checkpoint’s Engram table, the remaining 128.89 GiB exceeds the aggregate physical memory before any operating-system or inference overhead. Unsloth’s smallest complete checked package is 216.98 GiB on disk. The published 1214 MLX layout needs about 316 GB wired with Engram on SSD on the author’s 512 GB Mac Studio. The smaller Maya-XS listing still lacks three of five numbered shards at the inspected revision. [Unsloth file manifest](https://huggingface.co/unsloth/DeepSeek-V4.1-Flash-1214-GGUF/tree/922f54c3ee10ad1362bc8c233a6f80f0149d34b0/UD-IQ1_S) · [MLX layout and measurement](https://huggingface.co/mlx-community/DeepSeek-V4.1-Flash-1214-oQ4e-ngram-mtp/blob/8dcf1c38117b3cdcc7acbe2602848a732f1af33e/README.md) · [Maya-XS file manifest](https://huggingface.co/peasantsmith/DeepSeek-V4.1-Flash-1214-Maya-GGUF/tree/fc831292f2de1db914235bf9ee4651504b2ccbba/Maya-XS)

MacSeek demonstrates SSD-streamed 1214 inference in the compact Atomic stock layout on a single 64 GB M5 Pro. It recommends at least 240 GB free on the internal SSD and does not document sharding across Macs. Atomic Engine’s 1214 Maya path uses CUDA 13 on x86-64 and has no Metal worker. DwarfStar documents paired resident shards on 128 GB Macs. No reviewed runtime demonstrated the combination of 1214 expert streaming and paired RDMA on these two 48 GiB Macs. [MacSeek requirements and measurements](https://github.com/arnavprabhu/deepseek-v4-flash-mac/blob/17aaec9d2c16bb6872314db585726201823a8b13/README.md) · [Atomic Engine CUDA Maya](https://github.com/AtomicBot-ai/atomic-engine/blob/802cd18a3e75416a691bf270e90bcf616ac25fbb/tools/maya/README.md) · [DwarfStar distributed inference](https://github.com/bell-kevin/dwarfStar/blob/b7e9f0091139999b6c070a57590c447c5741da5c/README.md#distributed-inference)

The December 14 attempts stopped at feasibility screening before any weight download. That check produced no model throughput, context or Hermes quality samples.

### December 15 recovery with SSD-backed weights

The exact Atomic compact GGUF contains 123.00 GiB of routed experts, 78.68 GiB of Engram and 5.88 GiB of other tensors. The existing llama.cpp b13104 loader can keep the routed experts in file-backed CPU mappings and read Engram rows on demand. The allocation planner recognized all seven exact shard headers and split the remaining Metal tensors across both Macs. The worker logged two Apple RDMA connections with zero observed TCP fallback. [DeepSeek loader](https://github.com/ggml-org/llama.cpp/blob/b13104/src/models/deepseek41.cpp) · [Planning receipt](../results/inference-watch/deepseek-1214-rdma-fit.json)

| Planned device | Model tensors (MiB) | Context buffers (MiB) | Compute buffers (MiB) |
| --- | ---: | ---: | ---: |
| Mac A Metal | 2,819 | 17 | 196 |
| Mac B Metal over RDMA | 2,770 | 9 | 194 |

The planner used a 4,096-token context. It read headers without allocating real weights or generating tokens. Its 206,957 MiB host model figure describes logical storage. Actual RAM, SSD reads and throughput require a full-weight smoke test. Exact checksum-verified downloads started on Mac A and Windows 3090 B. The Windows Abyss and standalone MacSeek lanes remain separate from paired inference. [Abyss 1214 release](https://github.com/zephel01/Abyss/releases/tag/v1.3.266) · [MacSeek source](https://github.com/arnavprabhu/MacSeek/tree/cde88d1a8973508be66320bd978d09b2518edcd0)

### Verified paired DeepSeek completion

The exact seven-shard Atomic checkpoint passed a full-weight 4,096-token smoke test on December 15. llama.cpp b13104 placed 2,819.93 MiB of model tensors on Mac A's GPU and 2,770.44 MiB on Mac B's GPU while CPU experts remained SSD-backed. The transport logs recorded 26 Apple RDMA handshakes and no TCP fallback. A 16-token arithmetic prompt produced the expected visible answer and stopped normally after seven generated tokens. [Full-weight configuration and sanitized receipts](../results/inference-watch/deepseek-1214-rdma-4k-smoke.json)

| Context (tokens) | Input (tokens) | Generated (tokens) | First visible token (s) | Engine decode (tok/s) | Total time (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4,096 | 16 | 7 | 13.328 | 1.87 | 16.537 |

This single short completion establishes a working two-Mac inference route for that exact Atomic GGUF. Sustained throughput requires longer completions.

### Verified 64K DeepSeek typed API call

The same b13104 route admitted a verified 65,536-token slot. An initial typed-call attempt reached visible output at 111.200 s and timed out before the final stream event. The repeat completed the stream and returned the expected tool name and integer argument. Its logs recorded only Apple RDMA, with model tensors on both GPUs. Both standalone APIs recovered their 524,288-token limits after teardown. Native Hermes delegation and coding remain pending. [64K runtime, timeout, and typed-call receipts](../results/inference-watch/deepseek-1214-rdma-64k-typed-api.json)

| Context (tokens) | Input (tokens) | Generated (tokens) | First visible output (s) | Engine decode (tok/s) | Total time (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 65,536 | 271 | 47 | 110.064 | 2.33 | 129.838 |

## Reproduce the paired suite

On Mac A, with the two checkpoints and the dedicated link active, run the existing launcher from the workspace. The suite starts and stops its own pair for each sharding mode. Stop any competing inference workload first so each rank has its normal memory budget.

```bash
setup="$PWD/scripts/mac-local-ai.sh"
bash "$setup" pair-check
bash "$setup" rdma-probe
MAC_AI_BENCH_REPEATS=2 bash "$setup" test-pair "$PWD/work/dual-retest-$(date +%Y%m%d-%H%M%S)"
```

Use the sample JSON, reports, server logs, and API and Hermes logs together when reviewing a repeat. [Setup and paired profile instructions](mac-local-ai-setup.md#two-macs-over-thunderbolt-5-rdma) · [Paired test entry point](../scripts/mac-local-ai.sh)
