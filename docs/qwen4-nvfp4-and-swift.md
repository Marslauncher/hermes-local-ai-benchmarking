# Qwen4 NVFP4 context and Swift Hermes coding

**512K was the largest tested tier with full recall on both Macs in all three serving configurations.** NVFP4 made each target KV page 42.0% smaller. MLX further reduced planned fixed runtime memory from 25.17 to 22.29 GiB. All four NVFP4 runs at 996,109 input tokens recovered four of six markers.

## Context benchmark method

The two 48 GiB M5 Pro Macs each ran the same Splash 1.8.0 build and the pinned Inco DFlash 2 draft, with one inference lane, a 24 GiB SSD cache quota, automatic expert and n-gram memory placement, and a 1,048,576-token serving window. The first comparison changes only the GGUF target's KV format. The second changes the target to the MLX oQ4e conversion under NVFP4. That second comparison includes differences in the weights' quantization and runtime loading. [Original INT8 method and results](large-context-testing-and-hermes.md#standalone-context-sweep) · [Reproduction commands](../benchmarks/README.md#qwen4-int8-and-nvfp4)

| Target | Snapshot | KV formats in this comparison |
|---|---|---|
| Unsloth Qwen4-35B-A3B UD-Q4_K_XL GGUF | `3260a77d6f04ad2a5b227b1915b6a1d148140fad` | INT8 baseline and NVFP4 |
| MLX Community Qwen4-35B-A3B oQ4e MTP | `b2ba2a33a33b9885ec2795ad418bcf54735499d1` | NVFP4 |

Splash loaded both targets with the external Inco draft at `c5a9152602aa9af9165e518f1df3aa09688217fe`. The MLX directory also contains the data-only compatibility tokenizer and chat template from the official Qwen snapshot `c93e56b88723044caa5fb44d752795e41f7a0cc8`. The checkpoint files and their digests are pinned in the manifest. [Model manifest](../benchmarks/model-manifest.json) · [MLX model card](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp) · [Splash tokenizer behavior](https://github.com/incoai/splash/blob/1.8.0/docs/models.md#tokenizer-and-chat-templates)

At each tier the driver grows a synthetic project ledger, asks for three exact identifiers from different positions, and requests a 192-token handoff checklist with thinking disabled. A second request changes the final instruction on the same ledger. Decode is the median for the growing and warm requests after the first content token. Recall counts both requests. The 1M tier exercises a 996K-class input with room for output. The growing requests may reuse different amounts of prefix cache depending on runtime memory pressure and the available recurrent checkpoints. The raw files record cached input tokens, KV spill counters, and system-wide swap and memory snapshots. [Benchmark driver](../benchmarks/long-context/splash-context-bench.py)

## GGUF results

| Mac | Window tier (tokens) | Actual input (tokens) | INT8 decode (tok/s) | NVFP4 decode (tok/s) | NVFP4 change (%) | INT8 recall (found/total) | NVFP4 recall (found/total) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | 61,760 | 114.91 | 121.56 | +5.8 | 6/6 | 6/6 |
| Mac A | 128K | 124,490 | 123.55 | 120.34 | −2.6 | 6/6 | 6/6 |
| Mac A | 256K | 249,007 | 123.68 | 108.35 | −12.4 | 6/6 | 6/6 |
| Mac A | 512K | 498,041 | 112.34 | 111.22 | −1.0 | 6/6 | 6/6 |
| Mac A | 1M | 996,109 | 112.22 | 109.92 | −2.0 | 5/6 | 4/6 |
| Mac B | 64K | 61,760 | 113.81 | 118.06 | +3.7 | 6/6 | 6/6 |
| Mac B | 128K | 124,490 | 110.99 | 121.37 | +9.3 | 6/6 | 6/6 |
| Mac B | 256K | 249,007 | 114.37 | 111.60 | −2.4 | 6/6 | 6/6 |
| Mac B | 512K | 498,041 | 116.49 | 106.12 | −8.9 | 6/6 | 6/6 |
| Mac B | 1M | 996,109 | 99.23 | 108.14 | +9.0 | 3/6 | 4/6 |

[Mac A INT8](../results/long-context/primary-int8.json) · [Mac B INT8](../results/long-context/worker-int8.json) · [Mac A NVFP4](../results/long-context/primary-gguf-nvfp4.json) · [Mac B NVFP4](../results/long-context/worker-gguf-nvfp4.json)

Splash reported 204,800 bytes per 32-token NVFP4 target KV page and 353,280 bytes for INT8, a 42.0% reduction. Both GGUF formats recovered all six markers at 512K on both Macs. At 1M, NVFP4 retained comparable decode throughput and missed two markers on each Mac. The Mac A 1M growing request reused 248,928 tokens with NVFP4 versus 495,616 with INT8, which contributed to the difference in time to first token. The warm 1M requests took 0.948 s and 1.007 s to first token with NVFP4 on Mac A and Mac B. [Splash KV formats](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#kv-cache-precision)

| Mac | KV format | 1M prefill cache hits (tokens) | 1M growing TTFT (s) | 1M warm TTFT (s) | System free memory at 1M (%) | Swap growth since start (MiB) |
|---|---|---:|---:|---:|---:|---:|
| Mac A | INT8 | 495,616 | 346.75 | 1.033 | 9 | +96.93 |
| Mac A | NVFP4 | 248,928 | 491.82 | 0.948 | 10 | +2,007.06 |
| Mac B | INT8 | 248,928 | 514.45 | 1.299 | 8 | +3,456.00 |
| Mac B | NVFP4 | 248,928 | 523.53 | 1.007 | 12 | +813.69 |

System free memory and swap include activity from other processes. The historical INT8 controls and NVFP4 sweeps started with different levels of OS memory pressure. A model download overlapped the early Mac A GGUF run and was paused during the sweep. Splash recorded zero active KV spills in the four GGUF runs shown here.

## MLX results

| Mac | Window tier (tokens) | Actual input (tokens) | Decode (tok/s) | Change from INT8 GGUF (%) | Growing TTFT (s) | Warm TTFT (s) | Recall (found/total) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | 61,760 | 114.57 | −0.3 | 24.74 | 0.086 | 6/6 |
| Mac A | 128K | 124,490 | 131.31 | +6.3 | 29.48 | 2.668 | 6/6 |
| Mac A | 256K | 249,007 | 101.42 | −18.0 | 88.66 | 0.258 | 6/6 |
| Mac A | 512K | 498,041 | 97.53 | −13.2 | 147.18 | 0.441 | 6/6 |
| Mac A | 1M | 996,109 | 85.17 | −24.1 | 367.86 | 1.018 | 4/6 |
| Mac B | 64K | 61,760 | 115.41 | +1.4 | 27.02 | 0.094 | 6/6 |
| Mac B | 128K | 124,490 | 125.71 | +13.3 | 32.02 | 2.838 | 6/6 |
| Mac B | 256K | 249,007 | 114.08 | −0.3 | 93.99 | 0.207 | 6/6 |
| Mac B | 512K | 498,041 | 100.94 | −13.4 | 147.52 | 0.482 | 6/6 |
| Mac B | 1M | 996,109 | 95.81 | −3.4 | 367.48 | 0.941 | 4/6 |

[Mac A MLX NVFP4 samples](../results/long-context/primary-mlx-nvfp4.json) · [Mac B MLX NVFP4 samples](../results/long-context/worker-mlx-nvfp4.json)

At 1M, both MLX runs reused 495,616 input tokens during the growing request, compared with 248,928 on GGUF NVFP4. The extra reuse contributed to the shorter time to first token. At the last sample, system free memory was 21% on Mac A and 18% on Mac B, with swap down 64 MiB and 16 MiB respectively from the start of the MLX arm. The runtime recorded zero active KV spills. At 512K, MLX decode was 12.3% slower than GGUF NVFP4 on Mac A and 4.9% slower on Mac B. The MLX option trades some long-context decode speed for about 2.9 GiB of fixed-memory headroom. The tested production Splash endpoints resumed at 524,288 tokens.

## Swift Hermes coding results

On Mac B, **both targets passed all eight Hermes coding trials**. Swift completed the fixture set in **214.80 s** versus **234.55 s** for stock Qwen4, an **8.4% reduction in wall time**. It generated **10.8% fewer tokens overall** and **8.2% more reasoning tokens**. The dependency-planning fixture with native delegation took slightly longer with Swift by median wall time. [Per-trial measurements](../results/swift/worker-coding.json)

| Metric | Stock Qwen4 | Swift Qwen4 |
|---|---:|---:|
| Passing coding trials (passed/attempted) | 8/8 | 8/8 |
| Native delegation receipts (passed/attempted) | 2/2 | 2/2 |
| Total agent wall time (s) | 234.55 | 214.80 |
| Median task wall time (s) | 26.03 | 23.77 |
| Generated tokens (tokens) | 22,747 | 20,282 |
| Reasoning subset (tokens) | 6,767 | 7,319 |
| Hermes model requests (count) | 74 | 65 |
| Splash engine decode (tok/s) | 162.70 | 158.34 |
| Draft acceptance (%) | 40.87 | 40.61 |

| Fixture | Stock median wall time (s) | Swift median wall time (s) |
|---|---:|---:|
| SKU normalization and aggregation | 22.94 | 16.20 |
| TTL and LRU cache | 26.52 | 24.40 |
| Dependency stages and native delegation | 41.78 | 43.04 |
| Release event deduplication | 26.03 | 23.77 |

The benchmark ran stock `UD-Q4_K_XL` at `3260a77d6f04ad2a5b227b1915b6a1d148140fad` and Swift `Q4_K_M` at `660ec6cb76afef682697c24d03c331ee2d9c0d05` through the same Splash 1.8.0 and Inco DFlash 2 binaries. Both runs used INT8 KV, a 524,288-token window, one lane, and Hermes `low` reasoning. The GGUF headers describe the same architecture and tokenizer, including the chat template. The n-gram shard is byte-identical. The target shard uses a different quantization recipe, with 50 of 911 stored tensor types changed. The timings compare these two deployable variants. [Swift GGUF](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/tree/660ec6cb76afef682697c24d03c331ee2d9c0d05) · [Asset digests](../benchmarks/model-manifest.json)

Each model ran two repeats of four small, synthetic Python tasks. Each trial used a fresh fixture directory and isolated Hermes home, with file and terminal tools plus native delegation for the dependency-stage task. The runner checked the supplied tests and ran separate acceptance assertions after the agent returned, then confirmed that the fixture files were preserved. The delegation task required one child to read and return an acceptance tag. The runner verified the child's receipt and the parent's final response. Each task allowed 20 tool iterations and a 150-second agent budget. Wall time covers the Hermes invocation through exit. The independent tests run afterward. Token counts come from Hermes session records, including child usage. Engine decode and acceptance aggregate the Splash counters measured during those same trials. [Fixtures](../benchmarks/swift/swift_coding_fixtures.py) · [Runner](../benchmarks/swift/bench-swift-hermes.py)

These measurements describe four low-reasoning fixtures on one 48 GiB Mac. UkisAI's reported thinking-token reduction used BF16 vLLM with `xhigh` reasoning on Terminal-Bench 2.1. The 512K standalone Splash service resumed after the benchmark, and the live Hermes gateway returned HTTP 200. [Swift's benchmark settings](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B#benchmarks) · [Reproduction commands](../benchmarks/README.md#swift-hermes-coding)
