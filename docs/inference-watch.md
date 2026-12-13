# Inference upgrade benchmarks

These tests check whether newly released checkpoints and runtimes improve local Hermes work on 48 GiB M5 Pro Macs. Candidates retain their exact model and runtime revisions. Publisher benchmarks are useful for selecting candidates, and measurements on these Macs determine the comparison.

## Comparison method

Run the candidate and stock Qwen4 under the same workload, host, context cap, reasoning level, and cache protocol whenever possible. For model-only comparisons, keep the runtime, draft, and cache precision fixed. When a runtime requires different weights or a different draft, treat the measurement as a serving-stack comparison. Record actual input tokens, time to first token, decode throughput, total wall time, memory, and correctness. Label cold and warm requests separately. Use three matched repeats before reporting a gain above 10%.

Use the synthetic repository fixture for input scaling and exact identifiers. Use isolated Hermes sessions to check structured tool calls, native delegation, and independently tested code edits. Compare scored tasks with the same requested reasoning mode and context. The upgrade target allows up to 5% relative degradation in accuracy and core scores. Losses from 5% to 10% are tradeoffs. A greater loss or a regression in required Hermes checks disqualifies the candidate from an upgrade. See the actual result before selecting a new default. [Repository fixture](master-comparison-methodology.md#repository-coding-workload) · [Hermes coding fixtures](qwen4-nvfp4-and-swift.md#swift-hermes-coding-results) · [Context and recall method](large-context-testing-and-hermes.md#standalone-context-sweep)

## mometal compatibility preflight

On December 12, 2026, Mac A built mometal at `afdfa90d736e86aa61b08210e5989818dd958982` with its installed Apple Command Line Tools and runtime Metal shader compilation. Ten CTest groups passed, the embedded Metal library group failed, and eleven reference-dependent groups were skipped. The failed group reported four missing embedded `.metallib` assertions. Runtime shader, GPU parity, QSA, and synthetic end-to-end groups passed. The standalone Hermes service passed its production readiness check after the smoke test. [Pinned runtime](https://github.com/tinjakr/mometal/tree/afdfa90d736e86aa61b08210e5989818dd958982)

| Runtime and checkpoint | Host | CTest groups passed (count) | CTest groups failed (count) | CTest groups skipped (count) | Qwen4 API result |
| --- | --- | ---: | ---: | ---: | --- |
| mometal · installed Qwen4 oQ4e MLX | Mac A | 10 | 1 | 11 | Loader rejected token embedding shape |

The installed oQ4e checkpoint presented a `248,320 × 4,096` token embedding to a loader configured for `248,320 × 2,048`. No throughput or Hermes accuracy was measured for that combination. Upstream tests use the [`mlx-community` 4-bit checkpoint](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/8f55c0174eea7d6ee46ccaefdc1b59b219800209) with the [RadixArk draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8). That serving stack requires its own run. [Sanitized preflight](../results/inference-watch/2026-12-12-mometal-preflight.json) · [Publisher benchmark method](https://github.com/tinjakr/mometal/blob/afdfa90d736e86aa61b08210e5989818dd958982/docs/benchmarks.md)

To reproduce the preflight, check out the pinned runtime, build locally, and run the test suite. The Qwen4 reference groups require the upstream MLX reference assets. Then load the checkpoint in a loopback-only benchmark process with the desired draft, use the recorded context cap, and check whether `/v1/models` reports a ready model.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build -j 6
ctest --test-dir build --output-on-failure
```

## Ora 3.5 bpw on Mac B

Ora and stock Unsloth Qwen4-35B-A3B use the same Qwen4 architecture and a byte-identical 11.52 GB IQ4_NL n-gram shard. Ora's Qwen4 checkpoint pair occupied **27.01 GB** against **36.24 GB** for stock, a 25.5% reduction in checkpoint storage. The comparison used Splash 1.8.0, the pinned Inco DFlash 2 draft, INT8 KV, and a 524,288-token context cap on the same 48 GiB Mac. We verified both Ora shards by SHA-256 before loading. [Exact model files and checksums](../benchmarks/model-manifest.json) · [Publisher quality measurements](https://huggingface.co/oracomputing/Qwen4-35B-A3B-Ora-GGUF#benchmarks)

The two arms used fresh prefixes and three measured samples per input tier. The Hermes run used Low reasoning on four isolated coding fixtures, three repeats each, plus the structured tool round trip. The dependency fixture verified the delegated child's receipt and the parent's final response. [Matched Ora runner](../benchmarks/inference-watch/bench-ora.py) · [Throughput driver](../scripts/mac-ai-bench.py) · [Hermes coding fixtures](../benchmarks/swift/bench-swift-hermes.py)

### Matched cold shared-code throughput

| Workload | Median input, stock / Ora (tokens) | Stock decode (tok/s) | Ora decode (tok/s) | Ora gain vs stock (%) | Stock first token (s) | Ora first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 432 / 428 | 235.59 | **302.80** | +28.5% | 0.222 | 0.219 |
| Medium | 2,824 / 2,821 | 226.77 | **258.04** | +13.8% | 1.117 | 1.105 |
| Long | 9,753 / 9,756 | 202.28 | **245.21** | +21.2% | 3.907 | 3.835 |

The earlier published Mac B 512K control recorded 250.31, 211.84, and 226.19 tok/s. Ora exceeded those values by **21.0%, 21.8%, and 8.4%**, respectively. In the fresh comparison, total time for a cold 128-output-token request fell by 15.8%, 4.9%, and 3.6%. Splash's fixed runtime memory plan dropped from 25.17 GiB to 17.50 GiB, a 30.5% reduction. This is the runtime's fixed allocation estimate. [Fresh Mac B control samples](../results/inference-watch/mac-b-stock-ora-ab-shared-code.json) · [Ora samples](../results/inference-watch/mac-b-ora-ora-ab-shared-code.json) · [Earlier control](../results/long-context/worker-throughput.json) · [Sortable comparison](https://marslauncher.github.io/mac-hermes-local-ai/#master-comparison/ora-quant)

### Native Hermes Low fixture results

| Checkpoint | Independent coding passes (count) | Verified native delegations (count) | Total Hermes wall time (s) | Median Hermes trial wall time (s) |
| --- | ---: | ---: | ---: | ---: |
| Stock UD-Q4_K_XL | 12/12 | 3/3 | 424.92 | 33.77 |
| Ora 3.5 bpw | 12/12 | 3/3 | **321.57** | **26.39** |

Both checkpoints passed the structured tool round trip and exact retrieval on a separate roughly 9.7K input. Ora reduced total Hermes task time by **24.3%** on these four synthetic fixtures. The broader capability rubric and long-context accuracy are separate tests. The active production profile passed readiness after restoration. [Native Hermes trial receipts](../results/inference-watch/mac-b-ora-stock-hermes.json) · [Comparison summary](../results/inference-watch/mac-b-ora-stock-comparison.json)

### Matched objective capability subset

Ora scored **49/50** against stock's **48/50** using the five Expanded Low prompts originally run on Mac B, with three repeats per prompt. Both used the same prompts, 32,768-token output budget, 24,576-token thinking budget, and local objective grader. The score sums the median rubric points per prompt. This subset covers instruction following, math, hidden-test coding, JSON extraction, and a simulated approval workflow.

| Objective prompt | Stock median score (/10) | Ora median score (/10) |
| --- | ---: | ---: |
| Exact instructions | 10 | 10 |
| Multi-step math | 10 | 10 |
| Hidden-test parser | 8 | 9 |
| JSON extraction | 10 | 10 |
| Simulated approval | 10 | 10 |

The short and roughly 3K decode gains exceeded 10% versus both the earlier published 512K results and the fresh controls, with both checkpoints passing the native Hermes checks and Ora matching or improving each objective prompt's median. Long-context accuracy remains a separate measurement. [Objective grade receipt](../results/inference-watch/mac-b-ora-expanded-low-objective.json) · [Published stock rubric and scoring methodology](hermes-capability-suite.md#scoring-and-timing)

## Ora objective capability across both Macs

The December 12 follow-up ran the five even-numbered prompts on Mac A, matching the original stock host assignment. All 15 Ora trials returned complete answers. Both checkpoints used Hermes Agent v0.23.6, Splash 1.8.0, Inco DFlash 2, INT8 KV, a 524,288-token context cap, and the same Low sampling, prompt fixtures, seeds, output budget, and thinking budget. The Mac A stock samples are archived. Mac B uses the previously published odd-numbered subset. [Full scored receipt](../results/inference-watch/ora-expanded-low-objective.json) · [Stock scoring method](hermes-capability-suite.md#scoring-and-timing)

| Objective prompt or subset | Maximum (points) | Stock (points) | Ora (points) |
| --- | ---: | ---: | ---: |
| Mac A · Factual accuracy | 10 | 10 | 10 |
| Mac A · Logical deduction | 8 | 8 | 8 |
| Mac A · Debugging and code reading | 3 | 3 | 3 |
| Mac A · Long-document cross-referencing | 10 | 10 | 10 |
| Mac A · Data analysis capstone | 8.5 | 8.5 | 8.5 |
| Mac A subtotal | 39.5 | 39.5 | 39.5 |
| Mac B subtotal | 50 | 48 | 49 |
| Both Macs | 89.5 | 87.5 | **88.5** |

Scores sum the median objective rubric points for each prompt across three repeats. Criteria requiring subjective grading are outside these totals. Ora tied stock on the five Mac A medians, and its one-point lead across both Macs came from the Mac B hidden-test parser. Mac A's stock 512K endpoint passed its readiness check after the benchmark. [Per-prompt and per-trial evidence](../results/inference-watch/ora-expanded-low-objective.json)

## mometal and Splash on Mac A

The second mometal test used the runtime's pinned [`mlx-community` Qwen4 4-bit checkpoint](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/8f55c0174eea7d6ee46ccaefdc1b59b219800209) and [RadixArk DFlash 2 draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8). The stock control used Unsloth UD-Q4_K_XL and Inco DFlash 2. Both used 8-bit KV, a 524,288-token context cap, fresh prefixes, and the same repository fixture. This is a comparison of two serving stacks. The mometal arm used its GPU prefill path. A separate ANE test can measure prefill changes while holding weights and draft fixed.

| Context tier | Median input, Splash / mometal (tokens) | Splash decode (tok/s) | mometal decode (tok/s) | Splash first token (s) | mometal first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3K | 2,562 / 2,664 | 180.84 | **189.55** | **0.957** | 2.622 |
| 10K | 9,166 / 9,168 | 177.66 | **195.04** | **3.322** | 8.952 |
| 64K | 58,968 / 58,966 | 169.47 | **178.68** | **23.036** | 58.164 |

Across the three cold tiers, mometal improved median decode by 4.8%, 9.8%, and 5.4%. Its first-token waits were 2.5–2.7 times as long as Splash's. Every repository reply from both arms retrieved all three identifiers and included the required Python function signature. These measurements use the repository fixture, which is separate from the 128-token shared-code fixture in the Ora comparison. [mometal request samples](../results/repo-context/mac-a-mometal-ab-mometal.json) · [Splash control](../results/repo-context/mac-a-mometal-ab-stock.json) · [Reproduction script](../benchmarks/inference-watch/bench-mometal.py)

### mometal native Hermes Low results

| Stack | Independent coding passes (count) | Verified native delegations (count) | Total Hermes wall time (s) | Median Hermes trial wall time (s) |
| --- | ---: | ---: | ---: | ---: |
| Stock Splash | 12/12 | 3/3 | **261.20** | **23.21** |
| mometal GPU prefill | 12/12 | 3/3 | 420.59 | 27.96 |

Both passed the structured tool round trip. The tested mometal stack took 61.0% longer to finish all native Hermes trials. It used a working draft and took three independent repeats at each tier, with the existing stock standalone service restored after the benchmark. [Sanitized Hermes trial receipts](../results/inference-watch/mac-a-mometal-stock-hermes.json)

## Ora ledger context sweep

The standalone ledger test used the same Mac B, growing software-project ledger, edited follow-up, Splash 1.8.0, Inco DFlash 2, INT8 KV, and 1,048,576-token server cap as the archived stock test. Each tier requested up to 192 output tokens. The 64K request began cold. Later growing requests could reuse earlier prefix state. Each displayed decode rate is the median of the growing request and its warm follow-up. Exact recall counts three identifiers per request. [Ledger benchmark driver](../benchmarks/long-context/splash-context-bench.py) · [Stock context baseline](../results/long-context/worker-int8.json)

| Tier | Actual growing input, stock / Ora (tokens) | Stock decode (tok/s) | Ora decode (tok/s) | Ora decode change (%) | Stock exact recall (count) | Ora exact recall (count) | Ora first token, growing / warm (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 64K | 61,760 / 61,760 | 113.81 | 136.06 | +19.6 | 6/6 | 6/6 | 27.646 / 0.089 |
| 128K | 124,490 / 124,490 | 110.99 | 144.18 | +29.9 | 6/6 | 6/6 | 31.655 / 2.871 |
| 256K | 249,007 / 249,007 | 114.37 | 126.50 | +10.6 | 6/6 | 6/6 | 93.370 / 0.205 |
| 512K | 498,041 / 498,041 | 116.49 | 112.30 | −3.6 | 6/6 | 6/6 | 147.464 / 0.511 |
| 1M | 996,109 / 996,109 | 99.23 | 104.96 | +5.8 | 3/6 | 3/6 | 368.569 / 1.056 |

**512K remained the largest tier with complete recall.** The growing 512K Ora request reused 245,760 tokens against 124,384 for stock. At 1M it reused 495,616 against 248,928. The warm comparison at each of those tiers reused the same token count on both runs. Treat the growing first-token differences as observations under the recorded cache states. No active KV spill was recorded, and the standard 512K Hermes service passed readiness after the sweep. [Ora raw results](../results/inference-watch/mac-b-ora-int8-context.json) · [Cache reuse, timing, and memory summary](../results/inference-watch/mac-b-ora-int8-context-comparison.json) · [Sortable ledger comparison](https://marslauncher.github.io/mac-hermes-local-ai/#master-comparison/splash-sweep)

## Flint v1.1 standalone qualification

Flint v1.1 UD-Q4_K_XL at `3a53d35c54c9cc25c24d535df4d262e10ab04b33` loaded on Mac B with Splash 1.8.0, the Flint DFlash 2 draft at `39b0a7f7a12a14461b9eac8d90a9fcec24168889`, INT8 KV, and a 262,144-token window. Splash reported 24.73 GiB of planned fixed runtime memory. The structured tool round trip passed. Splash exposed no reasoning switch for this model, so Flint selected when to think. [Flint model card](https://huggingface.co/RecursiveSI/flint-v1.1) · [Pinned benchmark files](../benchmarks/model-manifest.json)

| Shared-code workload | Median input (tokens) | Median first token (s) | Median decode (tok/s) | Median request wall time (s) | Samples (count) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 357 | 0.180 | 161.50 | 0.966 | 3 |
| Medium | 2,466 | 0.732 | 152.39 | 1.562 | 3 |
| Long | 8,572 | 2.598 | 160.69 | 3.388 | 3 |

Each request used a fresh prefix and a 128-output-token budget. A separate 8,546-input-token fixture asked for an exact identifier with a 48-output-token budget. Flint failed that recall check, so the run stopped before the planned fresh stock control, native Hermes trials, and larger contexts. The stock 512K production endpoint passed readiness after restoration. [Raw throughput and recall](../results/inference-watch/mac-b-flint-ab-shared-code.json) · [Qualification receipt](../results/inference-watch/mac-b-flint-qualification.json) · [Shared fixture driver](../scripts/mac-ai-bench.py) · [Sortable qualification results](https://marslauncher.github.io/mac-hermes-local-ai/#master-comparison/flint-qualification)
