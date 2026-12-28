# Swift-Qwen4 on a single M5 Pro

December 28, 2026 · Mac B · 48 GiB unified memory · OXIL 0.3.7 · MLX 6-bit · DFlash 2

## OXIL HYPREX on Swift-Qwen4

**Of the OXIL settings, 18 GiB has the strongest evidence for Hermes.** This is the setting from the [original post](https://x.com/zach0028_/status/2137524430330806615). It passed delegation and code repair and left at least 13.57 GiB available. The 24 GiB setting was fastest, with one memory warning and only 7.61 GiB available at the low point. We stopped short of 36 GiB. Swap growth is system-wide, so the 0.50 MiB reading cannot be attributed to OXIL alone. The 8 GiB setting booted in 2.16 seconds and peaked at 9.94 GiB. That is close to the author’s 9.3–9.7 GiB result on a capped M1 Max. The hardware and memory controls differ. [Release and hardware conditions](https://github.com/zach0028/oxil/releases/tag/v0.3.7)

| Budget (GiB) | Python (tok/s) | Prose (tok/s) | LRU (tok/s) | Checks (passed/4) | Boot (s) | First text (s) | 16-probe peak (GiB) | Full run peak (GiB) | Swap growth (MiB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 21.37 | 13.54 | 18.82 | 4/4 | 2.16 | 1.522 | 9.94 | 9.94 | 0.00 |
| 16 | 55.14 | 34.26 | 37.41 | 4/4 | 14.95 | 1.559 | 17.98 | 17.98 | 0.00 |
| 18 | 63.34 | 38.70 | 46.72 | 4/4 | 3.24 | 0.943 | 19.95 | 20.81 | 0.50 |
| 24 | 89.11 | 53.70 | 67.94 | 4/4 | 7.59 | 0.585 | 26.04 | 26.04 | 0.00 |


Python and prose are median streaming rates over four serial 128-token probes each. LRU is a single 450-token Python cache request. Rates estimate decode from the first to last visible event using completion tokens minus one. A speed probe measures throughput even when its fixed length ends mid-answer. Boot is process launch to successful health check, including warmup. The 16-probe peak covers only the common requests. The full run also counts the final health reading after any extra work. First text is the wait on the first short request after boot. The footprint is the largest sampled process footprint at request boundaries. Swap growth is the largest observed increase in system swap use from the start of each queue. The first queue ran 16, 24 and 18 GiB in that order. A separate queue ran 8 GiB. The operating system file cache was left intact. Only the 18 GiB run also included three edits and native Hermes tasks. [Per-request measurements](../results/architecture-sweep/dec28-oxil.json)

## OXIL response time and resident memory

Overall rates divide completion tokens by the full request time. Each column is the median of four requests. All short Python, prose and LRU requests reported 13 cached tokens, including the repeats. All rates are for a single user. Peak RSS is the largest sampled resident set reported by the operating system. The engine’s physical footprint above is a different memory measurement. Neither is a substitute for the host’s available memory.

| Budget (GiB) | Python first text (s) | Python overall (tok/s) | Prose first text (s) | Prose overall (tok/s) | Server peak RSS (GiB) | Warning samples (count) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 1.304 | 17.64 | 1.298 | 11.98 | 7.86 | 0 |
| 16 | 0.729 | 42.20 | 0.714 | 28.95 | 9.91 | 0 |
| 18 | 0.584 | 49.37 | 0.574 | 33.21 | 11.69 | 0 |
| 24 | 0.323 | 73.30 | 0.314 | 47.72 | 5.49 | 1 |


[Token counts, cached tokens and timings](../results/architecture-sweep/dec28-oxil.json)

## OXIL expert caching and SSD activity

The memory budget tells the engine how much space to plan for. It does not limit physical memory or simulate another computer. Each row uses a fresh server on the same Mac. Hardware, software and OS file caches can affect all timings. 

| Budget (GiB) | Pinned layers (count) | Tiered layers (count) | Expert pool (GiB) | Expert reads (GiB) | Output (tokens) | Reads per output (MiB/token) | Cache hits (%) | Min available (GiB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 0 | 40 | 4.24 | 690.73 | 1,845 | 383.36 | 56.1 | 25.20 |
| 16 | 10 | 30 | 6.15 | 274.48 | 2,054 | 136.84 | 77.9 | 14.88 |
| 18 | 15 | 25 | 5.10 | 228.47 | 2,058 | 113.68 | 77.5 | 13.57 |
| 24 | 29 | 11 | 2.57 | 94.29 | 1,837 | 52.56 | 78.6 | 7.61 |


Expert reads use OXIL’s byte counters across the same 16 requests per budget, excluding any additional edits and Hermes work. These are logical expert reads, including prompt processing. Total output varied across budgets, so the table also normalizes reads by completion tokens. Neither figure measures physical writes or SSD wear. The hit rate uses expert hits divided by hits plus misses on those same requests. Min available comes from the host memory monitor. Memory checks covered the entire test process. [Start, end and request counters](../results/architecture-sweep/dec28-oxil.json)

## OXIL correctness checks

Each of the four checks earns one point. Interval code must pass five independent Python assertions in isolation. Decimal math allows 0.02 percentage points around the target. The tool check validates the requested function, crate and boolean types. No generated tool runs. Log recall requires both embedded tokens. The additional question about pending log records requires an exact integer with no extra text. It is scored separately.

| Budget (GiB) | Interval code | Decimal math | Tool arguments | Log recall | Extra check (exact integer) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | Pass | Pass | Pass | Pass | Fail |
| 16 | Pass | Pass | Pass | Pass | Fail |
| 18 | Pass | Pass | Pass | Pass | Fail |
| 24 | Pass | Pass | Pass | Pass | Fail |


The [upstream math prompt](https://github.com/zach0028/oxil/blob/d133bee1c2f45cbda4ced9cea4ea97ee9fd5362e/crates/oxil-cli/src/bench_eval.rs) contains the correct result in an example. The tool check does not score the optional filter. These probes are compatibility checks. They cannot establish model parity or replace the 54-case pilot. For repeatability the two log values stayed fixed across budgets. All four responses to the extra question had the same digest. The 8 GiB run checked the last number separately. It was correct at 114, but the 46-character response failed the integer-only requirement. [Machine-readable evidence](../results/architecture-sweep/dec28-oxil.json)

The same grades do not establish exact output parity. Compared with the 16 GiB run, each other budget changed 10 of the 15 text response digests. These included the decimal answer, all eight short generation samples and the cache implementation. Tool IDs are excluded. A fully memory-resident 6-bit control would need more free memory than this machine had available. We did not compare raw logits or measure physical disk writes.

## OXIL with Hermes at 18 GiB

Hermes 1.0.8 requested Low reasoning. The observer verified the provider, parent and child traffic, and the reasoning request. The exact template rendered by the engine was not independently verified. Wall time includes agent and tool work.

| Task | Result | Wall time (s) | Parent requests (count) | Child requests (count) | Passing rule |
| --- | --- | ---: | ---: | ---: | --- |
| Delegation | Pass | 45.90 | 3 | 3 | Read a file, use one successful delegation, verify a child session and return the exact result |
| Inventory repair | Pass | 40.71 | 5 | 0 | Change the implementation, preserve fixtures and pass visible and independent checks |

Three separate direct code edits also matched the expected source exactly, with a median decode of 60.38 tok/s. These were mechanical renames across 18 functions per request. [Per-task timings and verification flags](../results/architecture-sweep/dec28-oxil.json)

## Reproduction

Use [OXIL 0.3.7](https://github.com/zach0028/oxil/releases/tag/v0.3.7) with [Swift-Qwen4 MLX 6-bit](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-MLX-6bit/tree/aa4c920e0ea457cf3fa6343ed6dc2a5f6b22a382) and [RadixArk DFlash 2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8). Verify all ten indexed target shards, including the differently numbered final shard. No model-side Python files are needed. Each test used an isolated local server, temperature zero, explicit memory budget, mapped embeddings and TQ4 KV. The runtime reported MLX 0.33.0, the direct-metal4-nax backend, DFlash 2 and MTP loaded. Direct probes requested reasoning off. Persistent prefix storage was disabled. Set LOOPBACK_IP to the numeric IPv4 loopback address and choose a free local port. With the selected directories and budget set in the shell, use this server command.

```sh
oxil-server --host "$LOOPBACK_IP" --port "$PORT" --model-dir "$MODEL" --dflash-dir "$DRAFT" \
  --hyprex auto --hyprex-budget-gb "$BUDGET" --no-ssd-cache --ple-offload mmap \
  --kv-quant tq4 --vision off
```

Record the loaded draft, backend, active HYPREX pool, tiered layers and nonzero expert read counters before accepting a run. The [original post](https://x.com/zach0028_/status/2137524430330806615) reports capped tests on an M1 Max. Its hardware profiles and the explicit budgets above are different conditions. A different checkpoint and engine also preclude a direct speedup claim against the [Splash comparison](dec28-splash-193.md).

## Follow-up candidates for 48 GiB Apple silicon

These are leads for testing. The evidence below describes upstream changes, with no performance credit in the measured tables. The [source inventory](../docs/assets/source-watch.json) covers 413 sources. Of 408 existing entries, 27 changed, 375 stayed current and six checks failed. Five additional sources now have a baseline. Failed checks retain the last successful revision.

| Priority | Model or runtime | Change to isolate | What would establish a benefit |
| ---: | --- | --- | --- |
| 1 | [Unsloth Qwen4 Dynamic v3.5](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/commit/61e125a455b30ec3f2c024c3dc241c12587fad19) | The Q4_K_XL first shard grew by 360 MiB. The second is unchanged. | Hold Splash and DFlash 2 fixed. Compare correct answers, blank responses and complete Hermes tasks at Low. |
| 2 | [llama.cpp b13758](https://github.com/ggml-org/llama.cpp/releases/tag/b13758) | Compare a single cache with a split cache at equal total memory. | Verify each pool is used. Compare first-token delay, expert misses, process footprint and swap. |
| 3 | [Muse Glimmer 1.5 Ora](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF) | A revised 2.5-bit file reuses the previous name. | Verify the new digest. Score truncation and coding against the same model in Q4_K before crediting memory savings. |
| 4 | [Muse on M5](https://github.com/dyl-joseph/muse-inference-m5/commit/13152f3a5c5f7ba6e8676687c4880e545d19374f) | Per-session affinity for Hermes requests | Measure subsequent turns with a re-used prefix and verify that a second session cannot retrieve the first session's data. |
| 5 | [Direct Metal reads](https://github.com/ggml-org/llama.cpp/pull/36132) | Proposed change to eliminate an expert staging copy | Match the actual parent commit. The upstream test used Qwen3.5. Measure Qwen4 independently. |

Two additional release checks are worth keeping separate. [oxinfer 0.0.54](https://github.com/KarpelesLab/oxinfer/releases/tag/v0.0.54) describes Muse Metal verification. A compatible Mac build is still needed. [MLX-Serve's embedded Splash change](https://github.com/ddalcu/mlx-serve/commit/b3ff8a4ad7152f9898a35644ca72a1e452a5f821) was on a development branch. Confirm the embedded build and loaded draft before comparing it to a standalone engine.

## Additional claims from X

The public search found three useful comparisons outside the matched Mac workload. The measurements in these posts belong to their authors. Each needs its own control on this machine.

| Source | What the result measures | Check on the 48 GiB Mac |
| --- | --- | --- |
| [Greenwald on Muse IQ3_XXS](https://x.com/tomgreenwald/status/2136963793771024609) | A compact Muse checkpoint on a [public coding leaderboard](https://huggingface.co/spaces/OpenEvals/local-llm-leaderboard) | Pin the exact quant and compare against official Muse with native Hermes delegation and repair. Keep the leaderboard score separate. |
| [ISTA on Muse IQ2_XS](https://x.com/superalesha/status/2136932506230526380) | Accuracy and loops on a subset of science and math questions on B200 hardware | Check completion at equal token limits. Count blanks and repeated output as misses, and retain the repetition guard. |
| [oMLX speculative verification](https://x.com/bebuu_ai/status/2132377554426138797) | [PR 6203](https://github.com/jundot/omlx/pull/6203) and an aggregate rate across four clients on an M5 Ultra | Verify inclusion in the runtime before testing. Compare single-client time first and four-client throughput separately. |
