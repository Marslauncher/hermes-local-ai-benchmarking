# Large-context tests on Apple Silicon

December 11, 2026 · Two 48 GiB M5 Pro MacBook Pros

## Standalone context sweep

**512K was the largest tier that passed every recall check on both Macs.** At about 498K actual input, Mac A was 2.2% below its near-64K decode baseline and Mac B was 2.4% above its baseline. Both met the decode target at the 1M tier as well, but exact recall became inconsistent and available system memory fell into single digits.

| Tier | Actual input¹ | Mac A decode and change² | Mac A growing / warm TTFT | Mac A recall | Mac B decode and change² | Mac B growing / warm TTFT | Mac B recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| 64K | 61,760 | 114.91 tok/s | 24.26 / 0.083 s | 6/6 | 113.81 tok/s | 28.24 / 0.097 s | 6/6 |
| 128K | 124,490 | 123.55 tok/s, +7.5% | 28.87 / 2.646 s | 6/6 | 110.99 tok/s, −2.5% | 33.14 / 2.939 s | 6/6 |
| 256K | 249,007 | 123.68 tok/s, +7.6% | 85.91 / 0.192 s | 6/6 | 114.37 tok/s, +0.5% | 94.15 / 0.254 s | 6/6 |
| **512K** | **498,041** | **112.34 tok/s, −2.2%** | **137.65 / 0.393 s** | **6/6** | **116.49 tok/s, +2.4%** | **210.19 / 0.558 s** | **6/6** |
| 1M | 996,109 | 112.22 tok/s, −2.3% | 346.75 / 1.033 s | 5/6 | 99.23 tok/s, −12.8% | 514.45 / 1.299 s | 3/6 |

¹ The warmed request in each row had one fewer input token. ² The relative baseline is that Mac’s 64K row. Recall adds the three identifiers across the growing and warmed requests. [Mac A measurements](../results/long-context/primary-int8.json) · [Mac B measurements](../results/long-context/worker-int8.json)

If the 25% constraint also applies to **time to first token while adding new context**, 128K is the last tested tier inside it on both Macs. Its growth TTFT was 19.0% and 17.3% above baseline. At 512K, the warm requests reused 498,016 tokens on each Mac. The growing requests reused 245,760 on Mac A and 124,384 on Mac B, accounting for part of the latency gap.

From 512K to 1M, the sampled OS free-memory figure fell from 19% to 9% on Mac A and 12% to 8% on Mac B. Swap use increased from the start of the sweep by 97 MiB on Mac A and 3,456 MiB on Mac B at 1M. Splash recorded all 13 requests on each Mac in resident mode with zero active KV spills or disk KV reuse. The runtime still wrote several gigabytes of cache data by the final sample. Those writes are separate from using the SSD to serve attention. NVFP4 is an available lower-memory Qwen4 KV format and was outside this measured INT8 comparison. [Splash KV formats](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#kv-cache-precision)

Splash 1.8.0 served the same pinned Unsloth Qwen4-35B-A3B UD-Q4_K_XL checkpoint and Inco DFlash 2 draft on each Mac. The sweep advertised the model’s native **1,048,576-token total window** with INT8 KV, automatic expert placement, a 24 GiB SSD cache quota and one in-flight request. It exercised workloads from 64K to 1,048,576 tokens under that same server configuration. The 64K production instance was paused on each host while that host’s sweep ran.

The test generated a deterministic software-project ledger and asked for exact values from the beginning, middle and end. A handoff checklist kept each response at 192 generated tokens. Splash’s tokenizer counted the formatted inputs and the API reported actual input, output and reused tokens. The 64K input was cold. Later inputs extended the ledger and could reuse earlier state. A second request changed only the instructions at the end of the same prefix. “Growing TTFT” includes the prefix reused on that particular call. A fully new prompt at that tier can take longer.

Decode uses streamed output speed, measured after the first content token, with the two requests per tier summarized by their median. The acceptance floor is **75% of the same Mac’s median near 64K**, with correct retrieval of all three identifiers on both requests. Growth latency, warm latency and operating-system memory snapshots provide separate checks. These sample sizes establish observed performance on the ledger. Typical coding workloads differ in prefix reuse, draft acceptance and retrieval difficulty. [Sweep driver](../benchmarks/long-context/splash-context-bench.py)

## Choosing a window

Use 128K when a roughly 25% increase in first-token latency during prefix growth is the priority. Use the 512K configuration for longer projects with reusable prefixes. Estimate the full formatted input, including tool schemas, file contents, prior messages and tool outputs. Reserve space for the answer. Use compact handoffs or retrieve bulky artifacts on demand to limit the working context.

The paired Ornith 122B profile provides a separate model choice for bounded tasks within its 65,536-token total window. The Qwen4 RPC experiment below measures another paired serving route.

## Local SSD expert offload

The **16 GiB expert cap** gave back about **4 GiB** of fixed runtime memory on each Mac. At 61.8K input, it reduced decode by **5.4% on Mac A** and **7.9% on Mac B**. The 12 GiB cap gave back about 8 GiB and slowed Mac B’s decode by **26.4%**, beyond the requested target. All runs passed exact recall. The standalone deployment uses automatic expert placement, consistent with the main context sweep.

| Mac | Expert policy | Planned fixed memory | Decode at 7.7K | Decode at 61.8K | 61.8K cold / warm TTFT | 61.8K expert file reads, prefill / decode³ |
|---|---|---:|---:|---:|---:|---:|
| Mac A | Resident | 25.16 GiB | 113.21 tok/s | 117.50 tok/s | 24.462 / 0.085 s | 0 / 0 GiB |
| Mac A | 16 GiB | 21.19 GiB | 114.70 tok/s, +1.3% | 111.15 tok/s, −5.4% | 25.486 / 0.096 s | 39.17 / 4.93 GiB |
| Mac A | 12 GiB | 17.19 GiB | 100.97 tok/s, −10.8% | 97.61 tok/s, −16.9% | 25.220 / 0.151 s | 74.89 / 15.66 GiB |
| Mac B | Resident | 25.16 GiB | 121.04 tok/s | 118.59 tok/s | 26.860 / 0.092 s | 0 / 0 GiB |
| Mac B | 16 GiB | 21.19 GiB | 119.25 tok/s, −1.5% | 109.25 tok/s, −7.9% | 27.894 / 0.112 s | 39.19 / 4.17 GiB |
| Mac B | 12 GiB | 17.19 GiB | 101.41 tok/s, −16.2% | 87.23 tok/s, −26.4% | 27.992 / 0.171 s | 74.88 / 15.54 GiB |

³ File-backed read counters sum the cold and warm 61.8K requests at each setting. Rates compare to the resident baseline on the same Mac and prompt size. At the end of the 61.8K tier, sampled system-wide free memory was **29% / 37% / 47%** on Mac A and **36% / 44% / 53%** on Mac B for resident / 16 GiB / 12 GiB, respectively. [Mac A resident](../results/long-context/primary-experts-off.json) · [Mac A 16 GiB](../results/long-context/primary-experts-16g.json) · [Mac A 12 GiB](../results/long-context/primary-experts-12g.json) · [Mac B resident](../results/long-context/worker-experts-off.json) · [Mac B 16 GiB](../results/long-context/worker-experts-16g.json) · [Mac B 12 GiB](../results/long-context/worker-experts-12g.json)

The matched test varied only Splash’s routed-expert memory budget (`off`, `16G`, `12G`) on each Mac. The context cap was 131,072 with INT8 KV and the same DFlash 2 draft. Each launch used a distinct request-cache salt. The synthetic prompts and measured sizes were the same across caps. Both short and 61.8K-class cases retain separate prefill and decode counters. The `weights_read_bytes` totals include the independent per-layer embedding table. The phase-specific expert counters measure file reads reported by Splash. Physical SSD throughput and write wear were outside the scope of the test.

Splash’s expert cap applies to routed MoE weights. The installed runtime does not expose SSD-only placement of complete transformer layers. CPU execution of layers and file-backed loading are separate controls. The near-1M INT8 sweep measured active KV spill and SSD KV reuse separately from weight-table reads. [Offload and RDMA architecture](large-context-offload-rdma.md)

## Combining the Macs over Thunderbolt 5

**The new paired Qwen4 test processed 124,511 input tokens over verified RDMA and recovered all three identifiers.** Mac A hosted the API and the MTP4 draft. Mac B executed its share of the target model. Both logs confirmed RDMA. The 131,072-token slot allocated **680 MiB of main K/V and 170 MiB of sparse index K on each Mac**. Mac A also held 320 MiB of draft K/V and index buffers.

| Actual input | First token | Decode | Exact recall |
|---:|---:|---:|---:|
| 669 | 0.912 s | 87.61 tok/s | 3/3 |
| 61,809 | 71.335 s | 86.30 tok/s | 3/3 |
| 124,511 | 149.047 s | 78.04 tok/s | 3/3 |

This uses llama.cpp b13104 with MTP4, Q8_0 K/V, layer split, single-slot serving and independently cold fixtures. Splash used DFlash 2 and different fixtures. The times reflect the complete serving stacks, including their different drafts, runtime and fixtures. For the tested Qwen4 routes, the largest window with full recall was the 512K standalone setup. [Paired request data](../results/long-context/paired-qwen4-rdma.json) · [Sanitized transport and allocation evidence](../results/long-context/paired-rdma-evidence.md)

RDMA can move inference traffic between the Macs. The supported path is inference sharding, with each rank holding the weights and KV for the layers that it executes. A dedicated second-Mac KV store would require the attention runtime to request or prefetch remote blocks and process them on the first Mac. Apple’s API provides two-sided send/receive. Splash does not implement that attention path, and the documented mlx-serve prefix handoff copies state into the destination’s local memory and excludes this Qwen4 architecture. Increasing physical memory via sharding also leaves Qwen4’s native context limit in place. [Apple Thunderbolt RDMA technote](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt) · [Architecture and linked implementations](large-context-offload-rdma.md)

The prior verified Thunderbolt link moved about **9 GB/s in either direction** at 8 MiB message sizes, with a **42–44 μs** 4 KiB round trip. At that one-way goodput, copying a full 1 Mi-token Qwen4 KV payload would take about **1.29 s in INT8** or **0.75 s in NVFP4**, before metadata, extra model state and synchronization. At 100 output tok/s, a continuous remote-KV runtime would have about 90 MB of wire throughput per output token before latency and contention. It would need sparse reads, batching or prefetch. These are bandwidth calculations from the link test and documented cache sizes. [Thunderbolt link measurements](dual-model-testing.md#link-verification) · [Splash cache precision](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#kv-cache-precision)

## Hermes configuration and verification

Both Macs run **Splash Qwen4 with DFlash 2 at 524,288 tokens** as their default standalone Hermes profile. The launch settings use INT8 KV, a 24 GiB cache quota and one in-flight inference request. Hermes uses lean compaction, retains at least two recent actionable user messages, and uses the local Qwen4 endpoint for the summary. Its effective automatic trigger is **393,216 tokens**, leaving 131,072 tokens of window above the trigger for further input and output. The paired Ornith profile remains available with its 65,536-token window.

| Verification on active standalone profile | Mac A | Mac B |
|---|---|---|
| Advertised model and window | Qwen4, 524,288 | Qwen4, 524,288 |
| Structured tool call and tool result | Passed | Passed |
| Hermes read and native child delegation | Passed | Passed |
| Hermes coding change with visible and independent tests | Passed | Passed |
| Extended direct recall | Passed at 61,801 input | Passed at 61,801 input |
| Automatic compaction gate immediately below / at 393,216 | False / true | False / true |
| Forced compaction of separate synthetic history | ~35,773 → ~23,133 tokens in 23.42 s | ~35,773 → ~23,223 tokens in 26.20 s |
| Exact project identifiers recovered after resuming compacted history | 2/2 | 2/2 |

The trigger boundary was checked on each installed Hermes build. The compactor then summarized an isolated synthetic history, and a subsequent model call recovered the identifiers. The forced run exercised the real local summary provider below the production trigger. [Mac A functional checks](../results/long-context/primary-verification.json) · [Mac B functional checks](../results/long-context/worker-verification.json) · [Mac A compaction](../results/long-context/primary-compaction.json) · [Mac B compaction](../results/long-context/worker-compaction.json)

After the paired Qwen4 test, both standalone endpoints resumed at 524,288 tokens and both active Hermes profiles remained `mac-ai-splash`. The temporary RPC worker stopped. The existing Ornith JACCL collective returned the expected result on both ranks.

The launcher reads the same persisted context setting for Splash and the Hermes profile. Changing the context uses a staged installer that backs up the prior profile, settings and launch scripts, restarts Splash, verifies the advertised model/window, and checks the effective Hermes profile. The standalone model, delegation and compression routes use the same local endpoint. Applying the profile is relevant to fresh Hermes processes. [Context installer](../scripts/install-hermes-context.sh) · [Local tool and coding verifier](../scripts/mac-ai-verify.py) · [Compaction and resume verifier](../scripts/hermes-context-smoke.py) · [Hermes compression configuration](https://hermesagent.com/docs/user-guide/configuration#context-compression)

## Reproduce the tests

Use the pinned checkpoint and runtime on each Mac. The benchmark guide includes commands for the context and SSD sweeps, the 512K Hermes profile, and the paired 128K RDMA test. [Reproduction commands](../benchmarks/README.md#long-context-and-ssd-expert-offload)
