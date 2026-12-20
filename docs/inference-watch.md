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

The earlier published Mac B 512K control recorded 250.31, 211.84, and 226.19 tok/s. Ora exceeded those values by **21.0%, 21.8%, and 8.4%**, respectively. In the fresh comparison, total time for a cold 128-output-token request fell by 15.8%, 4.9%, and 3.6%. Splash's fixed runtime memory plan dropped from 25.17 GiB to 17.50 GiB, a 30.5% reduction. This is the runtime's fixed allocation estimate. [Fresh Mac B control samples](../results/inference-watch/mac-b-stock-ora-ab-shared-code.json) · [Ora samples](../results/inference-watch/mac-b-ora-ora-ab-shared-code.json) · [Earlier control](../results/long-context/worker-throughput.json) · [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/ora-quant)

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

**512K remained the largest tier with complete recall.** The growing 512K Ora request reused 245,760 tokens against 124,384 for stock. At 1M it reused 495,616 against 248,928. The warm comparison at each of those tiers reused the same token count on both runs. Treat the growing first-token differences as observations under the recorded cache states. No active KV spill was recorded, and the standard 512K Hermes service passed readiness after the sweep. [Ora raw results](../results/inference-watch/mac-b-ora-int8-context.json) · [Cache reuse, timing, and memory summary](../results/inference-watch/mac-b-ora-int8-context-comparison.json) · [Sortable ledger comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-sweep)

## Flint v1.1 standalone qualification

Flint v1.1 UD-Q4_K_XL at `3a53d35c54c9cc25c24d535df4d262e10ab04b33` loaded on Mac B with Splash 1.8.0, the Flint DFlash 2 draft at `39b0a7f7a12a14461b9eac8d90a9fcec24168889`, INT8 KV, and a 262,144-token window. Splash reported 24.73 GiB of planned fixed runtime memory. The structured tool round trip passed. Splash exposed no reasoning switch for this model, so Flint selected when to think. [Flint model card](https://huggingface.co/RecursiveSI/flint-v1.1) · [Pinned benchmark files](../benchmarks/model-manifest.json)

| Shared-code workload | Median input (tokens) | Median first token (s) | Median decode (tok/s) | Median request wall time (s) | Samples (count) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 357 | 0.180 | 161.50 | 0.966 | 3 |
| Medium | 2,466 | 0.732 | 152.39 | 1.562 | 3 |
| Long | 8,572 | 2.598 | 160.69 | 3.388 | 3 |

Each request used a fresh prefix and a 128-output-token budget. A separate 8,546-input-token fixture asked for an exact identifier with a 48-output-token budget. Flint failed that recall check, so the run stopped before the planned fresh stock control, native Hermes trials, and larger contexts. The stock 512K production endpoint passed readiness after restoration. [Raw throughput and recall](../results/inference-watch/mac-b-flint-ab-shared-code.json) · [Qualification receipt](../results/inference-watch/mac-b-flint-qualification.json) · [Shared fixture driver](../scripts/mac-ai-bench.py) · [Sortable qualification results](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/flint-qualification)

## Splash 1.8.1 versus 1.8.0 on Mac A

The December 13 comparison changed the runtime release while holding the stock Unsloth Qwen4-35B-A3B GGUF, Inco DFlash 2 draft, INT8 KV, and 524,288-token server limit fixed. Both arms ran sequentially on the same 48 GiB M5 Pro with one inference slot. Splash 1.8.1 was tested first. Both arms reported 25.17 GiB of planned fixed runtime memory. The release's published speed claim used MLX weights on an M5 Max. [Splash 1.8.1 release](https://github.com/incoai/splash/releases/tag/1.8.1) · [Pinned model files](../benchmarks/model-manifest.json) · [Matched result receipt](../results/inference-watch/mac-a-splash-181-vs-180.json)

The tested `splash-1.8.1-arm64-macos26.tar.gz` archive had SHA-256 `a0870c23da7f04941a1ebccdbd3ac6bbe9a7baf2eb5b0d4a6f5f03a4393d08a9`. The result receipt records both runtime commits and the shared target and draft revisions. [Release archive](https://github.com/incoai/splash/releases/download/1.8.1/splash-1.8.1-arm64-macos26.tar.gz)

### Matched Qwen4 runtime throughput

The shared-code fixture uses 8, 65, and 230 Python functions. Both releases ran three cold requests per tier with thinking off and up to 128 output tokens. All measured requests reported zero cached input tokens. The input counts differ slightly because each request uses a fresh label. [Shared fixture driver](../scripts/mac-ai-bench.py) · [1.8.0 samples](../results/inference-watch/mac-a-splash-1.8.0-shared-code.json) · [1.8.1 samples](../results/inference-watch/mac-a-splash-1.8.1-shared-code.json) · [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-181-runtime)

| Workload | Median input, 1.8.0 / 1.8.1 (tokens) | 1.8.0 decode (tok/s) | 1.8.1 decode (tok/s) | Decode change (%) | 1.8.0 first token (s) | 1.8.1 first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 430 / 432 | 246.34 | 238.59 | −3.15% | 0.210 | 0.208 |
| Medium | 2,823 / 2,824 | 246.01 | 237.98 | −3.26% | 0.990 | 1.000 |
| Long | 9,754 / 9,755 | 222.06 | 221.71 | −0.16% | 3.466 | 3.491 |

### Fresh repository coding and recall

Each tier contains three cold completions. Both releases recalled all three identifiers and returned a parseable Python block with the required function signature in all nine responses. The largest decode gain was 5.15% at roughly 9K input. First-token latency rose slightly at all three tiers. [Repository prompt and checks](master-comparison-methodology.md#repository-coding-workload) · [Per-request results](../results/inference-watch/mac-a-splash-181-vs-180.json)

| Context tier | Median input, 1.8.0 / 1.8.1 (tokens) | 1.8.0 decode (tok/s) | 1.8.1 decode (tok/s) | 1.8.0 first token (s) | 1.8.1 first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3K | 2,560 / 2,561 | 174.10 | 176.84 | 0.922 | 0.945 |
| 10K | 9,168 / 9,167 | 175.47 | 184.50 | 3.321 | 3.363 |
| 64K | 58,964 / 58,967 | 175.15 | 178.11 | 23.115 | 23.319 |

### Native Hermes Low results

The same Hermes Agent build ran four isolated coding fixtures three times per release at Low reasoning. Both releases passed the structured tool round trip and the separate exact-identifier recall test. The coding checks used independent acceptance tests and verified the delegated child's receipt on the dependency fixture. [Hermes fixture driver](../benchmarks/swift/bench-swift-hermes.py) · [Sanitized trial receipts](../results/inference-watch/mac-a-splash-181-vs-180.json)

| Runtime | Independent coding passes (count) | Verified native delegations (count) | Total Hermes wall time (s) | Median Hermes trial wall time (s) |
| --- | ---: | ---: | ---: | ---: |
| Splash 1.8.0 | 12/12 | 3/3 | 266.57 | 22.36 |
| Splash 1.8.1 | 12/12 | 3/3 | 341.93 | 23.05 |

Splash 1.8.1 took 28.3% longer in total on the native fixture batch. The maximum decode gain against the earlier published same-host 512K shared-code results was 9.88%, on the short prompt. The freshly matched 1.8.0 control was faster on all three shared-code tiers. Mac A's original 512K service passed readiness after both arms. [Earlier Mac A 512K samples](../results/long-context/primary-throughput.json) · [Fresh comparison](../results/inference-watch/mac-a-splash-181-vs-180.json)

### Cold and warm ledger recall

Each release used the same synthetic project ledger, temperature 0, seed 321, thinking off, and a 192-output-token budget. Each tier began with a fresh cache salt and then asked an edited follow-up on the same prefix. Cold requests target approximately 95% of the labeled tier. Recall checks three exact identifiers per request. This sweep used one cold and one warm request per tier at the same 524,288-token server limit and 4 GiB disk cache limit. The 512K and 1M input tiers used the configuration linked below. [Ledger fixture functions](../benchmarks/long-context/splash-context-bench.py) · [512K and 1M continuation](#splash-release-ledger-at-512k-and-1m)

#### Cold ledger requests

| Tier | Actual input (tokens) | 1.8.0 decode (tok/s) | 1.8.1 decode (tok/s) | 1.8.0 first token (s) | 1.8.1 first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 64K | 62,252 | 106.33 | 116.34 | 24.759 | 24.676 |
| 128K | 124,490 | 111.30 | 117.82 | 52.094 | 52.311 |
| 256K | 249,007 | 109.93 | 114.77 | 111.858 | 111.621 |

All cold requests reported zero cached tokens and recalled all three identifiers. Cold first-token latency stayed within 0.5% across the releases. [Per-request results](../results/inference-watch/mac-a-splash-181-vs-180-ledger.json) · [Sortable cold comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-181-ledger-cold)

#### Warm ledger follow-ups

| Tier | Actual input (tokens) | Cached input (tokens) | 1.8.0 decode (tok/s) | 1.8.1 decode (tok/s) | 1.8.0 first token (s) | 1.8.1 first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 64K | 62,251 | 62,240 | 110.93 | 124.34 | 0.069 | 0.069 |
| 128K | 124,489 | 118,784 | 120.25 | 119.60 | 2.679 | 2.677 |
| 256K | 249,006 | 248,992 | 86.26 | 101.88 | 0.216 | 0.214 |

All warm requests recalled all three identifiers. The 64K and 256K warm decode gains versus the fresh control were 12.1% and 18.1% in these single observations. The earlier stock sweep at a 1M serving cap reached 130.95 tok/s on the 256K follow-up with the same actual input and cache counts. The warm numbers need matched repeats to establish a release-level gain. [Per-request results](../results/inference-watch/mac-a-splash-181-vs-180-ledger.json) · [Earlier 1M-cap stock sweep](../results/long-context/primary-int8.json) · [Sortable warm comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-181-ledger-warm)

### Splash release ledger at 512K and 1M

The second Mac A pass served both releases at 1,048,576 tokens with a 24 GiB disk cache limit, one inference slot, INT8 KV, and the same Qwen4 target and draft. The fixture used the same seed, sampling, 192-token output cap, and three exact recall checks. Use a separate model state directory for each arm. The cold requests use distinct cache salts at each tier. The earlier archived sweep reused part of the preceding tier's prompt, so its growing-request latency has a different cache state. [Ledger fixture functions](../benchmarks/long-context/splash-context-bench.py) · [Earlier growing-prefix measurements](../results/long-context/primary-int8.json)

With the fixture module loaded as `ledger` and the standalone benchmark endpoint assigned to `base`, the measured requests use this loop.

```python
from secrets import token_hex

records = [ledger.record(i) for i in range(44_000)]
calibration, _ = ledger.prompt(records, 400, "calibration")
tokens_per_record = ledger.count(base, calibration) / 400
for window in (524_288, 1_048_576):
    label = f"fresh-{window}-{token_hex(8)}"
    count, cold, markers, _ = ledger.fit_prompt(
        base, records, round(window * 0.95), tokens_per_record, label
    )
    cold_result = ledger.stream(base, cold, markers, "cold ledger")
    warm, markers = ledger.prompt(records, count, label, followup=True)
    warm_result = ledger.stream(base, warm, markers, "warm ledger")
```

The recall score counts full marker strings in the reply. Marker order and checklist quality are outside this score. Both 512K requests per runtime use the same cap and calibrated input size. The 1.8.1 cold 1M request was calibrated at 996,109 tokens and stopped during prefill after two memory-pressure warnings. The system reported 8% free memory at the first warning. The production 524,288-token endpoint resumed. The stock control then repeated the measured 512K tier. A fresh 1M stock request was deferred for this run. [512K and 1M receipts](../results/inference-watch/mac-a-splash-181-vs-180-ledger-1m.json) · [Cold comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-181-ledger-1m-cold) · [Warm comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-181-ledger-1m-warm)

#### Measured 512K ledger requests at the 1M serving cap

| Runtime | Cache state | Actual input (tokens) | Cached input (tokens) | First token (s) | Decode (tok/s) | Exact recall (count) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1.8.0 | Cold | 498,041 | 0 | 240.994 | 120.40 | 3/3 |
| 1.8.1 | Cold | 498,041 | 0 | 242.392 | 117.90 | 3/3 |
| 1.8.0 | Warm | 498,040 | 498,016 | 0.428 | 118.87 | 3/3 |
| 1.8.1 | Warm | 498,040 | 498,016 | 0.441 | 113.51 | 3/3 |

Both runtimes explicitly reported the displayed cache counts. In this single pair per release, 1.8.1 decoded 2.1% slower cold and 4.5% slower warm. The 512K requests kept full marker recall. The partially cached stock runs at the 1M input tier remain available as separate historical evidence. [Measured samples and guarded stop](../results/inference-watch/mac-a-splash-181-vs-180-ledger-1m.json) · [Historical 1M-cap stock sweep](../results/long-context/primary-int8.json)

#### Attempted 1M ledger tier

| Runtime | Calibrated input (tokens) | Cold outcome | Warm outcome |
| --- | ---: | --- | --- |
| 1.8.0 | — | Deferred after the candidate stopped | Deferred |
| 1.8.1 | 996,109 | Stopped during prefill under sustained memory pressure | Skipped after the cold stop |

## Splash 1.8.1 versus 1.8.0 on Mac B

Mac B independently repeated the release comparison using the same stock GGUF, Inco DFlash 2, INT8 KV, and 524,288-token context cap. An initial isolated startup reported temporary memory pressure and ended before measurement. During the repeat, each release waited for an idle, normal-memory state before testing. The same-host fresh 1.8.0 run controls for the hardware and workload. [Mac B result receipt](../results/inference-watch/mac-b-splash-181-vs-180.json)

### Matched Qwen4 runtime throughput on Mac B

Each release ran three shared-code requests per tier with a 128-output-token budget and fresh prefixes. Both passed the separate exact identifier recall fixture. The 1.8.1 medium and long decode gains were 13.0% and 16.7% over the fresh stock 1.8.0 control. The earlier Mac B Ora comparison recorded 302.80, 258.04 and 245.21 tok/s at these tiers with a different quant and the same shared-code fixture. [1.8.0 samples](../results/inference-watch/mac-b-splash-1.8.0-shared-code.json) · [1.8.1 samples](../results/inference-watch/mac-b-splash-1.8.1-shared-code.json) · [Earlier Ora measurements](#ora-35-bpw-on-mac-b) · [Sortable release comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-181-runtime-mac-b)

| Workload | Median input, 1.8.0 / 1.8.1 (tokens) | 1.8.0 decode (tok/s) | 1.8.1 decode (tok/s) | Decode change (%) | 1.8.0 first token (s) | 1.8.1 first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 431 / 431 | 240.55 | 255.88 | +6.37% | 0.217 | 0.218 |
| Medium | 2,824 / 2,824 | 222.91 | 251.86 | +12.99% | 1.098 | 1.094 |
| Long | 9,754 / 9,755 | 209.53 | 244.55 | +16.71% | 3.857 | 3.854 |

### Repository coding and recall on Mac B

Both releases passed all nine static repository checks. The check requires three exact identifiers, a parseable Python block and the requested function signature. The repository receipts record zero cached input on all 18 requests. The 1.8.1 decode rate improved by 2.9–8.2% across the three tiers and first-token latency rose by 0.9–1.8%. [Repository fixture and acceptance checks](master-comparison-methodology.md#repository-coding-workload) · [Per-request evidence](../results/inference-watch/mac-b-splash-181-vs-180.json)

| Tier | Median input, 1.8.0 / 1.8.1 (tokens) | 1.8.0 decode (tok/s) | 1.8.1 decode (tok/s) | 1.8.0 first token (s) | 1.8.1 first token (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3K | 2,561 / 2,563 | 179.40 | 189.49 | 1.033 | 1.042 |
| 10K | 9,170 / 9,168 | 169.15 | 182.94 | 3.675 | 3.741 |
| 64K | 58,964 / 58,966 | 173.29 | 178.31 | 25.417 | 25.731 |

### Native Hermes Low results on Mac B

The two releases used the same four coding fixtures at Low reasoning, with three trials per fixture. Both passed the structured tool round trip. Independent acceptance tests verified all coding edits, including the dependency fixture's native child receipt. The original 524,288-token service passed readiness after both releases. [Hermes fixture driver](../benchmarks/swift/bench-swift-hermes.py) · [Mac B trial receipt](../results/inference-watch/mac-b-splash-181-vs-180.json)

| Runtime | Independent coding passes (count) | Verified native delegations (count) | Total Hermes wall time (s) | Median Hermes trial wall time (s) |
| --- | ---: | ---: | ---: | ---: |
| Splash 1.8.0 | 12/12 | 3/3 | 395.02 | 34.66 |
| Splash 1.8.1 | 12/12 | 3/3 | 350.20 | 24.76 |

Splash 1.8.1 reduced total fixture time by 11.35% against the fresh Mac B stock run. The earlier Mac B Ora run completed the same fixture set in 321.57 s. On Mac A the 1.8.1 batch was slower than its fresh stock control. [Mac A comparison](#splash-181-versus-180-on-mac-a) · [Earlier Mac B Ora result](#native-hermes-low-fixture-results)

## Qwegn QWP_4 on Mac A

The standalone comparison uses Qwegn v0.52.1 and v0.53.0 with the same Qwen4 QAT QWP_4 pack, Qwegn DFlash 2 QWP draft, streamed n-grams, and Q4 KV. Each release uses one inference slot and a five-token draft proposal budget under `--dflash-window 6`. The fresh Splash 1.8.0 control uses stock Unsloth Qwen4 GGUF, the Inco draft, and INT8 KV. That arm compares complete serving stacks. [Qwegn v0.52.1](https://github.com/qwegnai/qwegn/releases/tag/v0.52.1) · [Qwegn v0.53.0](https://github.com/qwegnai/qwegn/releases/tag/v0.53.0) · [QWP target](https://huggingface.co/qwegnai/Qwen4-35B-A3B-QAT-QWP_4/tree/1e3bda5f02e5efe4645a625b1db63d1ecedbf918) · [QWP draft](https://huggingface.co/qwegnai/Qwen4-35B-A3B-DFlash2-QWP_4/tree/2d6bfcf81c2b76164d719f80e8a58fd09eb0e500)

All clients used a 65,536-token test budget. The Qwegn engine reported a 65,536-token configured budget and its model card exposed 66,560 tokens. The warm and SSD cache limits for Qwegn were 1 GiB and 4 GiB. Each run used private cache and state directories. The first setup attempt used a cache switch that Qwegn accepts for `run` only. The next setup attempt stopped on the distinction between the model card and configured budget. The measured Qwegn arms use supported server options and verify both reported values. [Qwegn serve options](https://github.com/qwegnai/qwegn/blob/v0.53.0/Sources/Apps/qwg/QwgReplAndServe.swift) · [Shared-code fixture](../scripts/mac-ai-bench.py) · [Repository workload](../benchmarks/bench-repo-context.py) · [Ledger fixture](../benchmarks/long-context/splash-context-bench.py)

Run each pinned `qwg` version separately with its own prefix directory and a free local port. Use the cited target and draft directories.

```sh
qwg serve ./target --host 127.0.0.1 --port 18460 \
  --model-name mac-ai-qwen4 --model-alias mac-ai-qwen4 --pin-model \
  --no-profile --no-lazy --cache-dir ./prefix \
  --ssd-cache-limit 4 --warm-cache-limit 1 \
  --context-tokens 65536 --max-concurrent-sessions 1 --kv-mode q4 \
  --memory-policy safe --stream-ngrams --no-load-vision \
  --dflash-draft-pack ./draft --dflash-window 6
```

### Qwegn 64K-cap shared-code throughput

Three cold samples per workload used unique cache salts and up to 128 generated tokens. All three arms passed the separate exact-identifier recall fixture. Qwegn v0.53.0 improved decode 22.4%, 43.5%, and 42.0% over v0.52.1 at the short, medium, and long tiers. The fresh 64K Splash control decoded faster at every tier. [Per-request results](../results/inference-watch/mac-a-qwegn-qwp-ab.json) · [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/qwegn-64k-cap)

| Workload | Median input, 0.52.1 / 0.53.0 / Splash (tokens) | Qwegn 0.52.1 decode (tok/s) | Qwegn 0.53.0 decode (tok/s) | Splash 1.8.0 decode (tok/s) | First token, 0.52.1 / 0.53.0 / Splash (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 431 / 431 / 433 | 127.51 | 156.08 | 235.57 | 0.210 / 0.194 / 0.215 |
| Medium | 2,823 / 2,824 / 2,823 | 121.31 | 174.05 | 233.66 | 0.968 / 1.006 / 1.000 |
| Long | 9,754 / 9,754 / 9,755 | 116.23 | 165.00 | 208.98 | 3.414 / 3.418 / 3.485 |

The shared-code request logs corroborate zero cache on both Qwegn releases. Draft acceptance rose from 803 of 1,189 proposals (67.54%) to 915 of 1,019 (89.79%). Splash reported 983 of 1,678 (58.58%) with its different DFlash draft and verifier. [Cache and draft counts](../results/inference-watch/mac-a-qwegn-qwp-ab.json)

### Qwegn repository coding and recall

All 27 repository requests recorded zero cached input. Every answer contained the three full marker strings and a parseable Python block with the required function signature. Qwegn calibrated input using two one-token usage probes, while Splash provided the count-only route. Actual inputs are shown because the calibration can select different numbers of synthetic files. [Quality checks and samples](../results/inference-watch/mac-a-qwegn-qwp-ab.json)

| Runtime | Tier | Median input (tokens) | Median first token (s) | Median decode (tok/s) | Static checks passed (count) |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwegn 0.52.1 | 3K | 2,665 | 0.947 | 105.14 | 3/3 |
| Qwegn 0.53.0 | 3K | 2,665 | 1.011 | 145.90 | 3/3 |
| Splash 1.8.0 | 3K | 2,563 | 0.932 | 181.13 | 3/3 |
| Qwegn 0.52.1 | 10K | 9,168 | 3.307 | 104.51 | 3/3 |
| Qwegn 0.53.0 | 10K | 9,169 | 3.484 | 146.94 | 3/3 |
| Splash 1.8.0 | 10K | 9,166 | 3.347 | 174.19 | 3/3 |
| Qwegn 0.52.1 | 64K | 58,964 | 22.387 | 96.76 | 3/3 |
| Qwegn 0.53.0 | 64K | 58,967 | 22.008 | 136.59 | 3/3 |
| Splash 1.8.0 | 64K | 58,966 | 23.151 | 173.53 | 3/3 |

### Qwegn native Hermes Low results

All three arms passed the direct structured tool round trip. The native suite used three repeats of four coding fixtures, including an independently verified delegation fixture. Aggregate timing includes all 12 attempts. The measured Qwegn arms both took longer than the fresh stock baseline. [Native trial receipts](../results/inference-watch/mac-a-qwegn-qwp-ab.json) · [Hermes fixture driver](../benchmarks/swift/bench-swift-hermes.py)

| Runtime | Independent coding passes (count) | Verified native delegations (count) | Total Hermes wall time (s) | Median trial wall time (s) |
| --- | ---: | ---: | ---: | ---: |
| Qwegn 0.52.1 | 10/12 | 3/3 | 656.94 | 45.60 |
| Qwegn 0.53.0 | 11/12 | 3/3 | 477.29 | 33.38 |
| Splash 1.8.0 | 12/12 | 3/3 | 234.93 | 18.70 |

Splash remains the tested Hermes default on Mac A. It completed every native coding trial and finished the batch in about half the time of Qwegn 0.53.0.

### Qwegn 64K cold and warm ledger results

One fresh ledger request and one edited follow-up ran per arm with up to 192 output tokens each. Compare warm timing with the measured cache counts in view. The recall score counts exact marker strings wherever they appear in the response. Neither the qualification configuration nor these results establish an upper context limit for Qwegn. [Ledger requests](../results/inference-watch/mac-a-qwegn-qwp-ab.json) · [Ledger fixture functions](../benchmarks/long-context/splash-context-bench.py)

| Runtime | Cache state | Actual input (tokens) | Cached input (tokens) | First token (s) | Decode (tok/s) | Exact recall (count) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwegn 0.52.1 | Cold | 62,252 | 0 | 23.532 | 75.15 | 3/3 |
| Qwegn 0.52.1 | Warm | 62,251 | 57,344 | 2.213 | 75.82 | 3/3 |
| Qwegn 0.53.0 | Cold | 62,252 | 0 | 23.354 | 106.17 | 3/3 |
| Qwegn 0.53.0 | Warm | 62,251 | 62,080 | 0.325 | 100.37 | 3/3 |
| Splash 1.8.0 | Cold | 62,252 | 0 | 24.772 | 103.73 | 3/3 |
| Splash 1.8.0 | Warm | 62,251 | 62,240 | 0.071 | 131.85 | 3/3 |

#### Qwegn 0.54.1 on Mac A

The reviewed 0.54.1 build and its 0.53.0 control both loaded the same QWP4 target and five-token DFlash 2 configuration at a verified 65,536-token engine budget. Sustained system memory pressure stopped both arms before the first complete ledger request. Neither arm produced throughput or recall measurements. Both restored the 524,288-token production endpoint. [Qwegn 0.54.1 release](https://github.com/qwegnai/qwegn/releases/tag/v0.54.1) · [Both admission receipts](../results/inference-watch/mac-a-qwegn-0541-64k-admission.json)

### Qwegn 32K ledger admission and results

The evening comparison used the same pinned target and draft for Qwegn 0.54.1 and 0.53.0, with one slot, Q4 KV, five DFlash 2 proposals and a verified 32,768-token engine budget. Each release completed one cold and one warm request with identical input, output, and cached token counts. All four requests passed exact recall, and both arms restored the production endpoint. [Matched receipts](../results/inference-watch/mac-a-qwegn-0541-32k-ledger.json)

| Runtime | Cache state | Actual input (tokens) | Cached input (tokens) | First token (s) | Decode (tok/s) | Total time (s) | Exact recall (count) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwegn 0.54.1 | Cold | 31,133 | 0 | 11.426 | 100.79 | 13.452 | 3/3 |
| Qwegn 0.53.0 | Cold | 31,133 | 0 | 11.780 | 98.56 | 13.816 | 3/3 |
| Qwegn 0.54.1 | Warm | 31,132 | 30,976 | 0.510 | 110.17 | 2.303 | 3/3 |
| Qwegn 0.53.0 | Warm | 31,132 | 30,976 | 0.304 | 126.19 | 1.969 | 3/3 |

Across these single samples, 0.54.1 decoded 2.26% faster cold and 12.70% slower warm. The earlier 64K stop remains a separate context result. [Cold comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/qwegn-ledger-32k-cold) · [Warm comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/qwegn-ledger-32k-warm)

### Qwegn 0.54.2 runtime comparison at 32K

The official 0.54.2 CLI archive matched its published SHA-256, but its bundled executable failed strict code-signature verification. The separately published disk image also matched its digest. Its app and embedded command-line binary both verified on a read-only mount. The benchmark ran that verified binary. Both releases used the same QWP4 target, DFlash 2 draft, Q4 KV, one slot and 32,768-token engine budget. [Official release artifacts](https://github.com/qwegnai/qwegn/releases/tag/v0.54.2) · [Artifact checks and trial receipts](../results/inference-watch/mac-a-qwegn-0542-32k-ledger.json)

| Version | Prefix source | Input (tokens) | Cached input (tokens) | First token (s) | Decode (tok/s) | Total time (s) | Exact recall (count) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.54.2 | Cold | 31,112 | 0 | 11.533 | 95.71 | 13.667 | 3/3 |
| 0.54.1 | Cold | 31,112 | 0 | 11.484 | 101.52 | 13.453 | 3/3 |
| 0.54.2 | Warm from SSD | 31,111 | 30,976 | 0.329 | 109.17 | 2.134 | 3/3 |
| 0.54.1 | Warm from RAM | 31,111 | 30,976 | 0.338 | 104.80 | 2.430 | 3/3 |

The candidate decoded 5.72% slower on the cold request and finished the warm request 12.18% sooner. Warm prefix placement differed. The memory guard stopped each arm during its second cold request, leaving one complete cold and warm pair per version. Both arms restored the 524,288-token production endpoint. The sample count precludes an alert or a deployment change.

### Qwegn DSpine versus DFlash 2 at 32K

Both drafts ran on the same Qwegn 0.54.2 binary and QAT QWP4 checkpoint with streamed n-grams, Q4 KV, one session, a 32,768-token engine budget and five verified proposals. The first DSpine startup required 26.49 GiB with 18.19 GiB free or reclaimable. A retry after the idle model released memory admitted both routes. Both passed the structured tool round trip. [Pinned DSpine](https://huggingface.co/qwegnai/Qwen4-35B-A3B-QAT-DSpine-QWP_4/tree/7fa75ba4818a321f6ddc11723b48233c8d71c257) · [Measured timings and resource receipts](../results/inference-watch/mac-a-qwegn-dspine-vs-dflash2-32k.json)

| Draft | Ledger prefix | Input (tokens) | Cached (tokens) | Decode (tok/s) | First token (s) | Wall (s) | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DFlash 2 | Cold | 31,110 | 0 | 103.54 | 11.205 | 13.170 | 3/3 |
| DSpine | Cold | 31,110 | 0 | 109.84 | 11.281 | 13.366 | 3/3 |
| DFlash 2 | Warm from RAM | 31,109 | 30,976 | 98.54 | 0.284 | 2.372 | 3/3 |
| DSpine | Warm from SSD | 31,109 | 30,976 | 98.83 | 0.577 | 2.579 | 3/3 |

Each arm also completed nine cold shared-code requests. In approximate 430, 2,825 and 9,755-token tiers, median decode was 169.30, 165.39 and 158.81 tok/s with DFlash 2 and 173.77, 169.80 and 176.09 tok/s with DSpine. The benchmark resource guard stopped the separate identifier check before it could score or start repository tasks in both coding arms. Native Hermes was deferred at this configured budget. Both arms restored the 512K service. [Raw shared-code and admission results](../results/inference-watch/mac-a-qwegn-dspine-vs-dflash2-32k.json)

## LuceLoop 26B Fast on Mac B

The standalone test used LuceLoop 26B Fast UD-Q8_K_XL with the Inco Inkling 2 Mini DFlash 2 draft on Splash 1.8.0, with INT8 KV and a 524,288-token serving limit. Actual benchmark inputs reached roughly 59,000 tokens. A fresh stock Qwen4 control warmed successfully but stayed in memory warning throughout its readiness gate. The test recorded zero fresh control samples, restored the stock 524,288-token endpoint, and deferred another attempt because the memory warning persisted. [LuceLoop pinned GGUF](https://huggingface.co/Lucebox/LuceLoop-26B-Fast-GGUF/tree/11260ec9d1f92c529c81e88814d5d96873b55a4a) · [Inkling draft](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2/tree/4f9088ea66c21f2b99ed657d1941c306b03e84d2) · [Hermes fixture driver](../benchmarks/swift/bench-swift-hermes.py) · [Sanitized evidence](../results/inference-watch/mac-b-luceloop-fast-ab.json)

### LuceLoop cold shared-code results

Three fresh requests per tier had explicitly zero cached tokens and a 128-output-token budget. The draft accepted 838 of 2,304 proposals across these nine samples, or 36.37%. Splash reported 19.98 GiB of planned fixed runtime memory. LuceLoop failed the separate exact-identifier recall fixture. [Samples and memory plan](../results/inference-watch/mac-b-luceloop-fast-ab.json) · [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/luceloop-qualification)

| Workload | Median input (tokens) | Median first streamed token (s) | Median decode (tok/s) | Median wall time (s) | Samples (count) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 474 | 0.390 | 70.21 | 2.200 | 3 |
| Medium | 3,323 | 2.087 | 69.54 | 3.914 | 3 |
| Long | 11,575 | 7.408 | 75.79 | 9.096 | 3 |

### LuceLoop repository recall and visible answers

The server logged thinking disabled for all nine repository requests. Each streamed reasoning and reached the 384-token limit before emitting visible answer text. The decode rates in this table therefore measure generated reasoning. There were zero retrieved markers out of 27, zero parseable Python blocks, and zero requested function signatures. Larger output budgets and warm long-context recall were outside this qualification run. [Per-request outcomes](../results/inference-watch/mac-b-luceloop-fast-ab.json) · [Repository fixture](../benchmarks/bench-repo-context.py)

| Tier | Median input (tokens) | Median first streamed token (s) | Median decode (tok/s) | Visible answers (count) | Recall and signature passes (count) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3K | 2,648 | 1.759 | 83.78 | 0/3 | 0/3 |
| 10K | 9,146 | 6.220 | 80.80 | 0/3 | 0/3 |
| 64K | 58,899 | 45.810 | 77.97 | 0/3 | 0/3 |

### LuceLoop native Hermes Low results

LuceLoop passed all 12 independent coding trials, all three native delegations and the structured tool round trip. Its batch took 299.29 s in total and the median task took 20.79 s. Earlier Mac B batches using the same fixtures took 395.02 s with stock Splash 1.8.0 and 321.57 s with Ora. The repository and separate recall failures leave LuceLoop short of qualification. [Native trial and token counts](../results/inference-watch/mac-b-luceloop-fast-ab.json) · [Earlier stock timings](#native-hermes-low-results-on-mac-b) · [Earlier Ora timings](#native-hermes-low-fixture-results)

## Standalone Windows RTX 3090 qualification

The December 14 runs used two independent Windows PCs with one 24,576 MiB RTX 3090 each. Windows 3090 A had 64 GiB DDR5 at 5,600 MT/s and an i9-13900K. Windows 3090 B had 128 GiB DDR4, reported at 3,568 MT/s, and a Ryzen 9 5950X. Each model and runtime is tested on the same host across its paired arms.

### CUDA preflight and memory-limited test

| Host | Portable CUDA workload | Prompt (tokens) | Output (tokens) | Throughput (tok/s) | Runs (count) |
| --- | --- | ---: | ---: | ---: | ---: |
| Windows 3090 A | Qwen3 0.6B Q8_0 synthetic prefill | 128 | 0 | 13,521.35 | 3 |
| Windows 3090 A | Qwen3 0.6B Q8_0 synthetic decode | 0 | 32 | 504.85 | 3 |
| Windows 3090 B | Qwen4 Q4_K_M all-CPU routed experts and GPU trunk | 417 | 128 | 2.78 | 1 |

On Windows 3090 A, each 35B arm stopped before loading at 6,849 MiB free VRAM and about 28–29 GiB available RAM. Both 35B checkpoint transfers passed their exact hashes. The 0.6B CUDA smoke used llama.cpp b13265 and reports arithmetic means for separate prefill and decode calls. On Windows 3090 B, one Qwen4 Q4_K_M request completed at a 65,536-token configured cap with all routed experts on the host, a concurrent download, and no GPU expert cache. It measured 63.324 s to first token and 6.39 tok/s prefill after reusing 13 tokens. This run was stopped after the first measurement to qualify a GPU expert cache configuration. [CUDA smoke](../results/inference-watch/windows-a-cuda-functional-smoke.json) · [35B preflight receipts](../results/inference-watch/windows-a-gguf-admission.json) · [Preliminary Qwen4 sample](../results/inference-watch/windows-b-qwen4-gguf-preliminary.json)

### Qwen4 EXL3 v2 native 16K comparison

The initial candidate is Qwen4-35B-A3B EXL3 v2 at 2.5 bits per routed expert weight, revision `6866645ee44b889c9a417d84dd586057f53d7ca3`. The model manifest includes two text and multimodal weight shards and a separate 9.84 GiB Engram table. The embedded draft is recorded as one MTP layer. The publisher reports 12.03 GiB of resident text weights, a 23.55 GiB checkpoint, 93.85% top-token agreement and 0.0417 KL divergence against BF16. Published 430.4 tok/s with MTP versus 233.6 tok/s without MTP came from an RTX PRO 6000. The planned benchmark uses a 16,384-token cap. The model config advertises 1,048,576 tokens. [Pinned model card and files](https://huggingface.co/Mia-AiLab/Qwen4-35B-A3B-EXL3-v2-16GB/tree/6866645ee44b889c9a417d84dd586057f53d7ca3)

The isolated CPU-side preparation uses CPython 3.11.15, ExLlamaV3 1.7.1 at source revision `0ae901ba08387d3b5d4237af0bd2d798ad75d22c`, the official CUDA 12.8 PyTorch 2.10.0 Windows wheel, and Triton for Windows 3.6.0.post26. The host reported driver 621.01 and compute capability 8.6. The wheel lock records the SHA-256 of each package. The model downloader verifies the three large safetensors files and verifies other data files against LFS hashes or the pinned Git object. Files from the model card that execute Python are outside this test. [ExLlamaV3 release files](https://github.com/turboderp-org/exllamav3/releases/tag/v1.7.1) · [PyTorch CUDA 12.8 package index](https://download.pytorch.org/whl/cu128/torch/) · [Triton compatibility](https://github.com/triton-lang/triton-windows/blob/readme/README.md) · [Pinned Triton wheel](https://pypi.org/project/triton-windows/3.6.0.post26/)

The two arms use separate native ExLlamaV3 processes, one active request at a time, Q8 KV, the Engram table in host RAM, an empty starting context, deterministic greedy decoding with Qwen4 reasoning off, and the same three synthetic shared-code prompt sizes with three samples each. The second process enables the embedded MTP draft with two proposals. The native runner records streamed first-token latency, engine decode throughput, work time, generated and cached token counts, acceptance and rejection counts, and exact-text recall. It requires both the model verification marker and dedicated RTX 3090 availability. Native generation is an isolated runtime measurement. Hermes tool calls and delegation would require a separate validated serving and harness run. [Native ExLlamaV3 generator implementation](https://github.com/turboderp-org/exllamav3/blob/0ae901ba08387d3b5d4237af0bd2d798ad75d22c/exllamav3/generator/generator.py) · [Shared-code fixture](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/scripts/mac-ai-bench.py)

## Setup verification

The 39 hash-pinned wheels installed into a dedicated environment. `pip check` reported no broken requirements. The official precompiled EXL3 extension imported and enumerated the RTX 3090 with compute capability 8.6. CUDA object inspection confirmed native SM86 images in the extension. The probe loaded no weights and exited in 5.62 seconds.

All 10 pinned model files matched their published digests or pinned Git objects. They occupy 25,289,269,370 bytes (23.55 GiB). Four concurrent range workers resumed the slow second transfer from complete chunks. The initial benchmark launcher misread the exit state of a truncated PowerShell `nvidia-smi` pipeline. The retry read the complete command output and confirmed 23,121 MiB free before loading either model arm. The guarded attempt produced no samples.

#### Results

| Workload | Median input (tokens) | Plain decode (tok/s) | MTP2 decode (tok/s) | Decode gain (%) | Plain first token (s) | MTP2 first token (s) | Plain wall time (s) | MTP2 wall time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 431 | 48.88 | 83.39 | +70.6 | 0.858 | 0.771 | 3.439 | 2.132 |
| Medium | 2,822 | 49.92 | 84.80 | +69.9 | 5.955 | 2.331 | 8.472 | 3.787 |
| Long | 9,755 | 47.55 | 90.09 | +89.5 | 2.063 | 2.313 | 4.742 | 3.657 |

All 18 benchmark streams generated 128 tokens and recorded zero cached input. MTP accepted 750 of 804 recorded proposals, or 93.3%. The exact-recall and Python-signature smoke outputs matched byte for byte across the two arms. Six of nine shared-code completions matched byte for byte. The remaining completions have respective raw output hashes and no independent quality grades. Both arms recalled the exact identifier at 9,715 input tokens and returned a parseable Python block with the requested function signature. The recall first-token time was 6.934 s plain and 11.706 s with MTP2. These were the first longer requests after model warm-up, and the difference has one observation per arm.

Peak GPU memory allocated by PyTorch was 12.61 GiB plain and 13.10 GiB with MTP2. The process-level startup loads took 200.24 s and 40.45 s, respectively. The plain process ran first and paid the cold disk and kernel setup costs. The MTP2 process had the benefit of the operating-system and compiled-kernel caches from the previous arm. Both processes exited successfully and 23,120 MiB of dedicated GPU memory was available when the device was handed back. [Sanitized per-request results](../results/inference-watch/windows-b-exl3-v2-16384-ab.json) · [Native workload driver](../benchmarks/windows/bench-exl3-v2.py) · [Pinned verified model files](../benchmarks/model-manifest.json)

#### Reproducing the native comparison

Use CPython 3.11 and a dedicated environment on Windows. Install the pinned CUDA 12.8 wheels from the [dependency lock](../benchmarks/windows/exl3-v2.requirements.lock). Stage the target and generate its verification marker using the [checkpoint verifier](../benchmarks/windows/prepare-exl3-v2.py). The [optional ranged downloader](../benchmarks/windows/fetch-ranges.py) can resume large Xet files through `HERMES_EXL3_RANGE_HELPER`. Run the same [native driver](../benchmarks/windows/bench-exl3-v2.py) once per drafting mode after checking device headroom. Keep the one-slot 16,384-token context, host Engram storage, Q8 KV and sampling settings fixed. The [sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/windows-exl3-v2-mtp) groups both arms.

### Qwen4 and SelfForge GGUF at 16K

Both Windows 3090 A runs used a 16,384-token window, Q8_0 KV, the same prompt and sampling settings, and llama.cpp b13265 CUDA 12.4. The first 26 layers' routed experts ran on the CPU. The remaining routed experts ran on the GPU, with the optional GPU expert cache disabled. Both arms ran three samples per prompt tier. [Stock Qwen4 GGUF](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/3491e7cd686ae33d406931faf76db98fc6cb9c06) · [SelfForge 35B Gen 3.2 GGUF](https://huggingface.co/joshuaswarren/SelfForge-35B/tree/7bad7ad6fdcc9b4e78c652d69016644efc3ee17d) · [llama.cpp Windows release](https://github.com/ggml-org/llama.cpp/releases/tag/b13265)

| Workload | Median input (tokens) | Qwen4 decode (tok/s) | SelfForge decode (tok/s) | Qwen4 first token (s) | SelfForge first token (s) | Qwen4 wall time (s) | SelfForge wall time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 417 | 58.59 | 58.60 | 1.482 | 1.613 | 3.637 | 3.855 |
| Medium | 2,811 | 59.24 | 62.33 | 6.198 | 6.998 | 8.358 | 9.033 |
| Long | 9,741 | 58.59 | 61.56 | 19.037 | 21.818 | 21.176 | 23.865 |

Both arms passed exact recall with 9,720 input tokens and returned a correct result from the typed tool round trip. SelfForge used more host memory and finished the requests later at all three tiers. The GPU expert cache was faster in the separate Windows 3090 A experiment. Stock Qwen4 reached 89.48, 87.49, and 89.25 tok/s with the 8 GiB host-scheduled cache. SelfForge reached 87.78 and 89.91 tok/s in the first two tiers, then the host memory guard stopped it before the long tier. [Matched samples](../results/inference-watch/windows-a-gguf-16k-resident-experts.json) · [Expert-cache samples](../results/inference-watch/windows-a-gguf-16k-host-scheduled-cache.json) · [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/windows-gguf-16k)

On Windows 3090 B, SelfForge passed exact recall and the typed tool round trip with all three CUDA placement configurations below. Stock Qwen4 stopped at CUDA synchronization during all three configurations, after at least two shared-code samples in each. Its uncompleted tiers have no matched comparison.

| Windows 3090 B SelfForge configuration | Short decode (tok/s) | Medium decode (tok/s) | Long decode (tok/s) | Finished code runs (count) |
| --- | ---: | ---: | ---: | ---: |
| 8 GiB in-graph expert cache | 85.33 | 82.48 | 86.85 | 9 |
| 8 GiB host-scheduled expert cache | 72.39 | 74.83 | 74.03 | 9 |
| Partial CPU experts, GPU cache disabled | 30.61 | 31.37 | 32.99 | 9 |

Each Windows 3090 B configuration used a 16,384-token context with Q8_0 KV. The in-graph result used the 8 GiB expert cache with host pinned weights. A separate environment flag scheduled the copy through the host in the second configuration. The last arm kept the first 26 routed-expert layers on the CPU. [In-graph data](../results/inference-watch/windows-b-gguf-16k-in-graph-cache.json) · [Host-scheduled data](../results/inference-watch/windows-b-gguf-16k-host-scheduled-cache.json) · [Partial-residency data](../results/inference-watch/windows-b-gguf-16k-resident-experts.json)

#### Reproducing the Windows GGUF benchmark

Use Windows with Python 3.14, curl, and an NVIDIA driver that supports the pinned CUDA build. Place the [range downloader](../benchmarks/windows/fetch-ranges.py) and [benchmark driver](../benchmarks/windows/bench-cuda.py) in `%LOCALAPPDATA%\HermesBench\cuda-dec14`. The [staging script](../benchmarks/windows/stage.ps1) verifies both CUDA archives and the checkpoint shards. The driver also verifies these three fixtures under their local names.

| Repository fixture at the tested revision | Local filename |
| --- | --- |
| [Shared-code fixture](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/4d1ab5d3f7e74cab302b1aef686dac88de37f9d3/scripts/mac-ai-bench.py) | `public-shared-code.py` |
| [Repository coding fixture](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/4d1ab5d3f7e74cab302b1aef686dac88de37f9d3/benchmarks/bench-repo-context.py) | `public-repo-context.py` |
| [Cold and warm ledger](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/4d1ab5d3f7e74cab302b1aef686dac88de37f9d3/benchmarks/long-context/splash-context-bench.py) | `public-context-ledger.py` |

From the benchmark directory, run these separately on each host. The admission checks record host and GPU headroom before each arm.

```powershell
py.exe -3.14 .\bench-cuda.py --arm qwen --context 16384 --quick --moe-cache-mib 0 --cpu-expert-layers 26
py.exe -3.14 .\bench-cuda.py --arm selfforge --context 16384 --quick --moe-cache-mib 0 --cpu-expert-layers 26
```

### RTX 3090 repository prompts at 64K

Windows 3090 A ran the same two checkpoints at a 65,536-token configured cap, using the partial-residency CUDA setup with 26 CPU-expert layers and the GPU expert cache disabled. Both arms ran three fresh repository requests per tier, with a 384-token output budget. Every request reused 13 common-prefix tokens. Each arm passed all nine tests for exact record IDs, a parseable Python block and the required function signature. [Per-request data](../results/inference-watch/windows-a-gguf-64k-repository.json) · [Repository fixture](master-comparison-methodology.md#repository-coding-workload)

| Nominal tier | Qwen4 input (tokens) | SelfForge input (tokens) | Qwen4 decode (tok/s) | SelfForge decode (tok/s) | Qwen4 first token (s) | SelfForge first token (s) | Qwen4 wall time (s) | SelfForge wall time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3K | 2,663 | 2,664 | 48.53 | 61.53 | 8.364 | 8.996 | 16.299 | 15.220 |
| 10K | 9,169 | 9,167 | 48.66 | 61.27 | 25.876 | 28.152 | 33.807 | 34.403 |
| 64K | 58,966 | 58,965 | 48.08 | 58.77 | 146.525 | 163.187 | 154.573 | 169.689 |

SelfForge decoded 22–27% faster across these repository tiers. The first-token wait rose at all three tiers, and total time was lower at 3K and higher at 10K and 64K. This workload measures repository retrieval and a requested function signature, with separate evidence needed for broader agent coding performance. [Sortable repository comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/windows-gguf-repo-64k)

#### Cold and warm ledger

Each model ran a fresh request and an edited follow-up with 192 generated tokens. Both passed the typed tool check and retrieved all three exact ledger entries from both cache states. [Shared-code and ledger receipts](../results/inference-watch/windows-a-gguf-64k-ledger.json)

| Checkpoint | Cache state | Input (tokens) | Reused input (tokens) | First token (s) | Decode (tok/s) | Wall time (s) | Exact recall (count) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock Qwen4 | Cold | 62,211 | 13 | 140.350 | 43.27 | 144.767 | 3/3 |
| Stock Qwen4 | Warm | 62,210 | 61,951 | 0.938 | 46.68 | 5.031 | 3/3 |
| SelfForge | Cold | 62,211 | 13 | 153.492 | 60.32 | 156.659 | 3/3 |
| SelfForge | Warm | 62,210 | 61,951 | 0.896 | 61.13 | 4.021 | 3/3 |

### RTX 3090 repository prompts at 128K

Windows 3090 A completed both previously pinned llama.cpp b13265 CUDA 12.4 runs at a 131,072-token cap. Both used Q8 KV, 26 CPU-expert layers, no expert cache, reasoning off, and three fresh requests per tier with a 384-token output cap. Each checkpoint passed all 12 repository checks. The controls and candidate used their exact previously staged weights, and both private runs restored available GPU memory after teardown. [Repository receipts](../results/inference-watch/windows-a-gguf-128k-repository.json) · [Sortable 128K comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/windows-gguf-repo-128k)

| Nominal tier | Qwen4 input (tokens) | SelfForge input (tokens) | Qwen4 decode (tok/s) | SelfForge decode (tok/s) | Qwen4 first token (s) | SelfForge first token (s) | Qwen4 wall time (s) | SelfForge wall time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3K | 2,665 | 2,664 | 59.10 | 60.11 | 8.273 | 8.979 | 14.753 | 15.292 |
| 10K | 9,169 | 9,167 | 57.83 | 60.15 | 25.671 | 27.984 | 32.309 | 34.345 |
| 64K | 59,079 | 58,967 | 57.61 | 59.86 | 146.237 | 162.170 | 152.875 | 168.650 |
| 128K | 117,951 | 117,950 | 55.59 | 57.40 | 289.887 | 318.952 | 296.684 | 325.627 |

SelfForge decoded 3.26% faster at the largest tier. The first token took 10.03% longer and the total request took 9.76% longer. These runs measure repository retrieval and exact code signature checks over HTTP. [Independent native Hermes results at 64K](#native-hermes-coding-on-rtx-3090)

Both checkpoints also retrieved all three ledger entries from a 124,490-token cold request and a warm follow-up with 124,230 cached tokens. Both passed the typed tool round trip. Each cache state has one sample per checkpoint. [Ledger and tool receipts](../results/inference-watch/windows-a-gguf-128k-ledger.json)

| Checkpoint | Cache state | Input (tokens) | Reused input (tokens) | First token (s) | Decode (tok/s) | Wall time (s) | Exact recall (count) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock Qwen4 | Cold | 124,490 | 13 | 280.399 | 54.32 | 283.917 | 3/3 |
| Stock Qwen4 | Warm | 124,489 | 124,230 | 0.856 | 55.50 | 4.299 | 3/3 |
| SelfForge | Cold | 124,490 | 13 | 306.391 | 57.67 | 309.705 | 3/3 |
| SelfForge | Warm | 124,489 | 124,230 | 0.932 | 57.19 | 4.274 | 3/3 |

### Liqdmetal Strata pack on RTX 3090

Windows 3090 B ran the pinned Liqdmetal Qwen4 Strata pack with the official Strata 0.1.79 CUDA 13 SM86 package, Q4 KV, direct PLE reads, configured expert memory budget of 12 GiB, and one slot. The pack and its separate Unsloth PLE shard occupied 57,856,219,757 bytes. The original recipe uses an SM120 executable and a substantially larger resident context allocation. This comparison used 16,384 configured tokens, built-in lookup depth 2, and no MTP, DFlash or steering sidecar. The loader rejected lookup depth 0 before the first 8K request. Setting it to 2 passed the 8K completion and typed tool smoke before the 16K run. [Pinned pack](https://huggingface.co/liqdmetal/Qwen4-35B-A3B-1M-Strata-Pack/tree/77c18edda5a1432693259393098db60a12d34525) · [Official compatible CUDA package](https://github.com/Niko1221/Strata/releases/tag/v0.2.30) · [8K smoke](../results/inference-watch/windows-b-liqdmetal-strata-8k-smoke.json)

Each tier ran three fresh requests with 128 output tokens per request and zero cached prompt tokens. The checkpoint recalled the exact identifier at 9,720 input tokens and completed the typed tool round trip. Peak GPU memory used in readiness and sampling was 14,064 MiB, including the display workload present before the test. The isolated server exited and available VRAM returned to its 23,026 MiB baseline. [Per-request metrics and memory](../results/inference-watch/windows-b-liqdmetal-strata-16k.json)

| Workload | Median input (tokens) | Median first token (s) | Median prefill (tok/s) | Median decode (tok/s) | Median wall time (s) | Requests (count) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 417 | 1.161 | 380.90 | 33.89 | 4.848 | 3 |
| Medium | 2,811 | 5.304 | 533.30 | 27.21 | 9.933 | 3 |
| Long | 9,741 | 14.682 | 667.10 | 37.93 | 18.105 | 3 |

The measured context range reaches 9,741 input tokens. The 1M context claim and publisher 5090 numbers require separate validation. Reproduce the Windows request sequence with the [16K configuration template](../benchmarks/windows/liqdmetal.sm86.spec2-16k.template.json), [artifact manifest](../benchmarks/windows/sm86-artifact-manifest.json) and [fixture driver](../benchmarks/windows/bench-liqdmetal-16k.py). The [pinned HTTP wrapper](https://github.com/Niko1221/Strata/tree/68d642db54d4e41054f74ff09d9d173dbcaa446d/terminal/serve) opens a private localhost listener. [Sortable result](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/windows-strata-16k)

### Strata Compact v3 on RTX 3090

The official Compact v3 QAT pack and its PLE table and tokenizer occupied 26,796,165,809 bytes. The 16K run used strata-q4-lite 0.1.79 on the same Windows 3090 B with CUDA 13 SM86, Q4 KV and one slot. The runtime reported 10 GiB of expert weights in VRAM, 1.34 GiB of experts in pinned host RAM and 10.7 GiB of locked host PLE. No speculative sidecar was active. The 8K completion and typed tool check passed before the 16K run. [Official checkpoint](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata/tree/7075570aadec5c33168c9295521d032bc2b83c48) · [8K smoke](../results/inference-watch/windows-b-strata-compact-v3-8k-smoke.json)

| Workload | Median input (tokens) | Median first token (s) | Median decode (tok/s) | Median wall time (s) | Requests (count) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 417 | 0.195 | 115.36 | 1.292 | 3 |
| Medium | 2,811 | 1.215 | 111.00 | 2.357 | 3 |
| Long | 9,741 | 3.930 | 109.77 | 5.087 | 3 |

All nine requests generated 128 tokens and reported zero cached input. Exact recall passed at 9,720 cold input tokens and the typed tool returned the expected result. Peak sampled GPU usage was 14,875 MiB, with 1,299 MiB in use before the test. Available VRAM returned to 23,027 MiB after the private listener closed. [Per-request metrics and teardown](../results/inference-watch/windows-b-strata-compact-v3-16k.json)

Compact had 2.89–4.08× the median decode rate of the Liqdmetal configuration with the same host and shared-code prompts. The checkpoint layout, expert placement and native executable all differ between those stacks. The measurements cover direct generation, exact recall and a typed tool round trip. [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/windows-strata-16k) · [Pinned artifact manifest](../benchmarks/windows/sm86-artifact-manifest.json) · [Configuration template](../benchmarks/windows/compact-v3.sm86.template.json) · [Shared-code driver](../benchmarks/windows/bench-strata-16k.py)

The 16K route passed direct HTTP testing. Hermes 0.23.6+3019.g5ba2a34 rejected all four native fixture sessions at its 64,000-token agent admission check, before inference or tool calls. Those attempts yielded no coding or delegation score. Native Hermes qualification requires a separate run with a verified server context of at least 64,000 tokens. [Native admission receipts](../results/inference-watch/windows-b-strata-compact-v3-16k-hermes-admission.json)

### Native Hermes coding on RTX 3090

Windows 3090 A ran each of the four native Hermes coding fixtures once per checkpoint through the same 65,536-token llama.cpp server configuration. The private Hermes harness used the installed Windows source at revision `3c4aac36` with Low reasoning. A complete agent pass requires a finished structured turn and independent acceptance. The setup failures from the earlier launcher attempts ended before inference and are recorded with the ledger receipts. [Hermes trial data](../results/inference-watch/windows-a-gguf-64k-native-hermes.json) · [Windows native fixture adapter](../benchmarks/windows/native-hermes.py) · [Fixture source](../benchmarks/swift/bench-swift-hermes.py)

| Checkpoint | Complete agent passes (count) | Independent code passes (count) | Verified delegations (count) | Total wall time (s) |
| --- | ---: | ---: | ---: | ---: |
| Stock Qwen4 | 4/4 | 4/4 | 1/1 | 522.509 |
| SelfForge | 3/4 | 4/4 | 1/1 | 725.564 |

Stock Qwen4 finished all four agent turns and the four-fixture batch in 522.509 s. SelfForge passed all four independent code checks and finished three turns. Its inventory turn hit the 195-second limit after retrying a failed patch, even though the edited code passed. The SelfForge batch took 725.564 s. These single-repeat native results add real tool and delegation evidence to the shared-code timing and repository measurements. [Detailed receipts](../results/inference-watch/windows-a-gguf-64k-native-hermes.json)

### gmlx 0.5.13 on Mac A

gmlx loaded the stock Qwen4 UD-Q4_K_XL GGUF with the Unsloth Q4_K_M conversion of the RadixArk DFlash 2 draft. The pinned arm64 environment used Python 3.12.16, MLX 0.32.3, and mlx-kquant 0.5.22. The server logged the DFlash 2 loader and accepted draft tokens. It also reported that its Qwen4 cache stack could not apply the requested uniform 8-bit KV setting. [Runtime source](https://github.com/asher/gmlx/tree/e82899693b4c376dfe69ed9f6fa5ac5591f940ae) · [Draft provenance](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/blob/3260a77d6f04ad2a5b227b1915b6a1d148140fad/MTP/DFLASH_NOTICE)

| Configured cap (tokens) | Shared-code tier | Median input (tokens) | Median first token (s) | Median decode (tok/s) | Median wall time (s) | Completed requests (count) |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 65,536 | Short | 431 | 0.285 | 135.99 | 1.213 | 3/3 |
| 65,536 | Medium | — | — | — | — | 2/3 |
| 65,536 | Long | — | — | — | — | 0/3 |
| 16,384 | Short | 427 | 0.277 | 132.68 | 1.234 | 3/3 |
| 16,384 | Medium | 2,825 | 1.100 | 117.11 | 2.185 | 3/3 |
| 16,384 | Long | — | — | — | — | 1/3 |

The host memory guard stopped both runs. With smaller runtime and prefix caches at 16K, the first long request completed at 121.81 tok/s on 9,753 input tokens. The guard interrupted the next request. Native Hermes, repository coding and long-context ledger qualification remain unmeasured for this route. The standalone 524,288-token Splash service resumed after each attempt. The comparison shows medians only for tiers with all three requests. [Raw timing, memory and speculation receipts](../results/inference-watch/mac-a-gmlx-0513-qualification.json) · [Sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/gmlx-qualification)

To reproduce, use the verified gmlx wheel with its headless dependencies in an isolated environment. The 16K run capped the MLX buffer cache at 1.5 GiB, the APC block pool at 384 blocks, and the checkpoint, anchor, and draft sidecar caches at 512, 256, and 128 MiB. The benchmark opens one loopback inference slot, checks production availability and macOS memory pressure, and restores the existing Splash service after the test. [Benchmark driver](../benchmarks/inference-watch/bench-gmlx.py)

## Splash 1.8.2 on Mac B

The official 1.8.2 arm used stock Qwen4 UD-Q4_K_XL GGUF, the Inco DFlash 2 draft, INT8 KV, one slot, and the same 4 GiB disk-cache cap as the planned 1.8.0 control. The candidate advertised a 524,288-token window. Its isolated endpoint reported warning memory pressure with 18% system memory free and nominal thermals. The idle headroom guard ended the arm after four minutes without a return to normal. It issued zero benchmark requests and restored the production context. This admission record provides no throughput or quality measurements for 1.8.2. [Official release](https://github.com/incoai/splash/releases/tag/1.8.2) · [Admission receipt](../results/inference-watch/mac-b-splash-182-512k-guard.json)


### Splash release admission at 64K on Mac B

The 1.8.2 candidate and 1.8.0 control both advertised 65,536 tokens with the same checkpoint, draft, INT8 KV and 4 GiB disk cache. Each reported warning memory pressure and nominal thermals. Both hit the four-minute preflight limit before any scored request. The regular 524,288-token service recovered after each arm. The final check showed 19% system memory free, so the 16 GiB expert-store retry was staged pending normal headroom. [Matched admission receipts](../results/inference-watch/mac-b-splash-182-vs-180-64k-admission.json)

### Splash 1.8.2 versus 1.8.0 with 16 GiB experts on Mac B

This standalone comparison served the same stock Qwen4 GGUF and Inco DFlash 2 draft at a 65,536-token limit, with one slot, INT8 KV and a 4 GiB disk cache. Both releases used the 16 GiB expert-store setting. Direct tests requested reasoning Off. Native Hermes tests requested Low. The first launcher used Python 3.11 and lacked the gateway's `aiohttp` dependency. The retry used the installed Hermes 1.0.4 checkout, its managed Python 3.14.9 environment and private per-test state. The valid Splash 1.8.2 API results came from the first run. The native results came from the retry. A missing runner import interrupted the control after its shared-code results were saved. After correcting the import and reloading the same runtime, the control resumed at the repository tests. [Raw timing, memory, and quality receipts](../results/inference-watch/mac-b-splash-182-vs-180-64k-expert16.json)

#### Shared-code throughput with 16 GiB experts

| Runtime | Workload | Samples (count) | Median input (tokens) | Median decode (tok/s) | Median first token (s) | Median wall (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1.8.0 | Short | 3 | 430 | 91.31 | 0.699 | 1.965 |
| 1.8.0 | Medium | 3 | 2,821 | 106.28 | 2.953 | 4.118 |
| 1.8.0 | Long | 3 | 9,751 | 106.40 | 9.208 | 10.437 |
| 1.8.2 | Short | 3 | 429 | 103.77 | 0.695 | 1.917 |
| 1.8.2 | Medium | 3 | 2,826 | 114.63 | 2.529 | 3.638 |
| 1.8.2 | Long | 3 | 9,754 | 112.32 | 9.060 | 10.191 |

[Raw timing, memory, and quality receipts](../results/inference-watch/mac-b-splash-182-vs-180-64k-expert16.json)

#### Repository coding and recall with 16 GiB experts

| Runtime | Tier (tokens) | Median input (tokens) | Median decode (tok/s) | Median first token (s) | Median wall (s) | Full checks (count) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.8.0 | 3,072 | 2,559 | 78.43 | 2.607 | 7.460 | 3/3 |
| 1.8.0 | 10,240 | 9,169 | 90.10 | 8.720 | 13.093 | 3/3 |
| 1.8.0 | 65,536 | 58,966 | 88.09 | 57.379 | 61.727 | 3/3 |
| 1.8.2 | 3,072 | 2,559 | 85.40 | 2.533 | 7.112 | 3/3 |
| 1.8.2 | 10,240 | 9,170 | 91.08 | 10.764 | 14.959 | 3/3 |
| 1.8.2 | 65,536 | 58,964 | 96.89 | 57.643 | 61.596 | 3/3 |

[Raw timing, memory, and quality receipts](../results/inference-watch/mac-b-splash-182-vs-180-64k-expert16.json)

#### Native Hermes on the managed launcher

| Runtime | Typed API tool | Native coding passed (count) | Delegation passed (count) | Total native wall time (s) | Production 512K restored |
| --- | --- | ---: | ---: | ---: | --- |
| 1.8.0 | Pass | 12/12 | 3/3 | 721.613 | Yes |
| 1.8.2 | Pass | 12/12 | 3/3 | 676.990 | Yes |

[Raw timing, memory, and quality receipts](../results/inference-watch/mac-b-splash-182-vs-180-64k-expert16.json)

Splash 1.8.2 increased median shared-code decode by 13.6%, 7.9% and 5.6% at the three tested input sizes. Both arms reported zero cached tokens for all 18 shared-code samples. The largest repository inputs were about 59,000 tokens. Median decode there increased from 88.09 to 96.89 tok/s, with total wall time close to 62 seconds on both releases. Native Hermes finished the same 12 trials 6.2% sooner. These figures describe the 64K expert-offload configuration. [Managed Hermes launcher recipe](../benchmarks/hermes-capability/README.md) · [Native fixture runner](../benchmarks/swift/bench-swift-hermes.py)

### Splash 128K ledger with 16 GiB experts

Mac B ran Splash 1.8.0 and 1.8.2 with the same stock Qwen4 checkpoint, Inco DFlash 2 draft, one 131,072-token slot, INT8 KV and a 16 GiB expert budget. Both used reasoning Off and completed one fresh and one edited follow-up per tier. All samples recalled 3/3 records. The fresh requests confirmed zero cache reuse and the warm requests reused the same counts from memory. [Complete samples and restoration receipt](../results/inference-watch/mac-b-splash-182-vs-180-128k-ledger-expert16.json)

| Ledger input (tokens) | Cache state | 1.8.0 decode (tok/s) | 1.8.2 decode (tok/s) | 1.8.0 first token (s) | 1.8.2 first token (s) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 62,252 | Cold | 105.36 | 90.94 | 28.895 | 27.900 |
| 62,251 | Warm | 112.15 | 107.80 | 0.081 | 0.109 |
| 124,490 | Cold | 118.78 | 113.00 | 57.618 | 61.593 |
| 124,489 | Warm | 118.45 | 125.72 | 2.890 | 2.912 |

The 128K warm pair reused 118,784 tokens and finished in 4.503 s on 1.8.0 and 4.432 s on 1.8.2. These single samples qualify the context and recall fixture. Both tests restored the 524,288-token production endpoint.

### Splash 256K ledger with 16 GiB experts

The separate 256K-cap startup retained the same stock Qwen4 checkpoint, Inco DFlash 2 draft, INT8 KV, one slot, 16 GiB experts and 4 GiB disk cache. Both releases completed the fresh request and its edited follow-up under reasoning Off, and all four answers recalled 3/3 records. The warm requests reused 248,992 tokens from memory. [Actual inputs, timings, system pressure and teardown](../results/inference-watch/mac-b-splash-182-vs-180-256k-ledger-expert16.json)

| Ledger cache state | Input (tokens) | 1.8.0 decode (tok/s) | 1.8.2 decode (tok/s) | 1.8.0 first token (s) | 1.8.2 first token (s) | 1.8.0 wall (s) | 1.8.2 wall (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cold | 249,007 | 90.43 | 98.66 | 124.565 | 123.872 | 126.678 | 125.808 |
| Warm | 249,006 | 91.00 | 98.91 | 0.227 | 0.242 | 2.326 | 2.173 |

Both long cold requests stayed at normal system pressure. The regular 524,288-token endpoint returned and accepted the readiness check after teardown. The immediate production check reported memory warning. Each cell represents one sample.

## Windows 3090 A CUDA release admission

The latest tested staging candidate was llama.cpp b13373 with CUDA 12.4. Both official ZIPs passed SHA-256 verification. The system had 6,927 MiB free VRAM and 28.02 GiB free host memory with a Hyper-V worker running. The matched 35B protocol requires 20 GiB free VRAM and 32 GiB free host memory. The worker remained active and the candidate stopped before model load. The earlier b13304 reasoning results remain the measured control. [Release](https://github.com/ggml-org/llama.cpp/releases/tag/b13373) · [Staging receipt](../results/inference-watch/windows-a-b13373-staging.json)

## DeepSeek 1214 Abyss preparation on Windows 3090 B

All seven shards of the 207.57 GiB Atomic Chat compact IQ2_XXS and Q3_K Engram checkpoint passed SHA-256 verification. The pinned Abyss 1.3.266 reader verified the names and bounds of 1,043 tensors. Its compatibility packer built a 527,213,473-byte sidecar in 3.625 s and converted 88 dense projections to BF16. The tokenizer and Engram index were validated, and the routed experts remained in the original GGUF files. Sidecar preparation establishes a verified load path up to this stage. Generation is measured separately. [Pinned model](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF/tree/fa6c9f4c3e5963f9242eb331b457d9f6e44e0baa) · [Abyss release](https://github.com/zephel01/Abyss/releases/tag/v1.3.266) · [Preparation receipt](../results/inference-watch/deepseek-1214-abyss-sidecar.json)

### First standalone DeepSeek 1214 completion on RTX 3090

A single RTX 3090 generated the expected answer with the verified Atomic weights and Abyss 1.3.266. The private engine used one slot, a 48 GiB host expert tier and a 2,560 MiB VRAM reserve. Reasoning and speculation were off. The engine returned its normal stop event, and the wrapper captured exit status 1 during teardown. A separate process verified the 65,536-token slot with the same prompt and budget. Both emitted their normal stop event. The 64K wrapper terminated its own idle child after it did not exit within six seconds of the quit command. Free VRAM recovered to 23,527 MiB after the 4K run and 23,583 MiB after the 64K run. GPU utilization returned to 1% in each case. [4K receipt](../results/inference-watch/deepseek-1214-abyss-4k-smoke.json) · [64K receipt](../results/inference-watch/deepseek-1214-abyss-64k-smoke.json)

| Context (tokens) | Input (tokens) | Generated incl. EOS (tokens) | Cold startup (s) | First generated token (s) | Engine decode (tok/s) | Generation wall (s) | Exact match |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 4,096 | 16 | 3 | 49.809 | 4.128 | 10.46 | 4.415 | Pass |
| 65,536 | 16 | 3 | 39.691 | 4.753 | 5.77 | 5.290 | Pass |

To reproduce, use the pinned release's `iq_pack.py --gguf <first verified shard> --out <new pack directory> --compat-bf16`. Start Abyss with `--serve --glm-pack <pack directory> --max-context 4096 --prefill auto --vram-reserve-mib 2560` and set `STRATA_GLM_RAM_GB=48`. Wait for `READY 4096`, then send the tokenizer's 16-token rendering of the synthetic prompt through the stdio `GEN` request with a 12-token cap, temperature 0 and speculation disabled. The run required at least 72 GiB available RAM and 22,500 MiB free GPU memory at admission. It used a 110-second startup and generation deadline, with early termination below 14 GiB available RAM or above 80 °C GPU temperature. [Pinned packer and runtime source](https://github.com/zephel01/Abyss/tree/b69a647e8642e1c2ffadac2d34029c190a7698a6)

Both smoke tests used 16 input tokens. The 65,536-token result verifies the available slot size and successful generation. Sustained decoding, long-prompt recall, and native Hermes tools, delegation and coding need separate tests.

### Abyss HTTP tool qualification at 64K

The isolated OpenAI-compatible adapter served the same pinned model and engine at an advertised 65,536 tokens in two independent starts. Each forced request asked the model to call a synthetic function with one required integer. Both returned a tool-call termination and failed the full acceptance check. The repeat captured the expected function name with an empty JSON arguments object. The first trial saved only the validation result. Both private listeners closed and the GPU returned to 1% utilization. [Initial receipt](../results/inference-watch/deepseek-1214-abyss-64k-http-tool-r1.json) · [Controlled repeat](../results/inference-watch/deepseek-1214-abyss-64k-http-tool-r2.json) · [Pinned HTTP adapter and tool parser](https://github.com/zephel01/Abyss/tree/b69a647e8642e1c2ffadac2d34029c190a7698a6/serve)

| Attempt | Context (tokens) | Input (tokens) | Generated (tokens) | Startup (s) | HTTP request wall (s) | Typed tool result |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 65,536 | 287 | 14 | 41.353 | 16.087 | Exact validation failed |
| 2 | 65,536 | 287 | 18 | 41.348 | 17.081 | Correct name, required argument absent |
| 3 | 65,536 | 287 | 14 | 41.193 | 19.417 | Debug trace localized argument loss to parser |

A separate debug run reproduced the missing argument and captured the generated body. The model emitted valid JSON with integer `42` inside the server's forced Qwen-style `<function=record_value>` envelope. The API returned an empty arguments object. The pinned adapter uses the generic tool prefill for a named call on DeepSeek V4.1, and its function-tag parser expects tagged parameters in that envelope. Canonical DeepSeek DSML with the same schema parsed correctly in a model-free control. Verify the native DeepSeek tool formatting in a separate benchmark before using this route for native Hermes. [Debug run, parser controls and cleanup](../results/inference-watch/deepseek-1214-abyss-64k-http-tool-debug.json) · [Forced-tool prefill source](https://github.com/zephel01/Abyss/blob/b69a647e8642e1c2ffadac2d34029c190a7698a6/serve/server.py#L2656-L2673) · [Pinned tool-call parser](https://github.com/zephel01/Abyss/blob/b69a647e8642e1c2ffadac2d34029c190a7698a6/serve/frontend.py#L1159)

### DeepSeek DSML tool-call recovery on RTX 3090

An isolated patch to Abyss 1.3.266 uses the DeepSeek V4.1 tool-call syntax for named and required calls. Model-free controls verified the new prefix and confirmed that auto selection and the Qwen named-call prefix remained the same. The CUDA engine, Atomic weights and 65,536-token slot used the earlier pins. All four HTTP requests returned the exact function and integer argument. The private listener closed and GPU memory recovered. Production settings remained in place. [Tested patch for the pinned Abyss source](../benchmarks/inference-watch/abyss-deepseek-v41-forced-dsml.patch) · [Configuration, hashes and tool responses](../results/inference-watch/deepseek-1214-abyss-64k-dsml-candidate-http.json)

| Tool selection | Response | Input (tokens) | Cached input (tokens) | Generated (tokens) | HTTP wall (s) | Typed argument |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Named | JSON | 289 | 0 | 25 | 21.704 | Pass |
| Named | SSE | 289 | 274 | 25 | 1.887 | Pass |
| Auto | JSON | 277 | 274 | 38 | 1.841 | Pass |
| Auto | SSE | 277 | 274 | 38 | 1.601 | Pass |

Apply the patch to a disposable checkout at `b69a647e8642e1c2ffadac2d34029c190a7698a6`. Verify the final source SHA-256 values in the receipt, then use the isolated loopback setup and exact tool schema from the qualification above. The wall times represent different cache states and serve as qualification measurements.

### DeepSeek native Hermes delegation and coding check

A separate 65,536-token server passed named and auto streamed typed-tool gates again. The native Windows Hermes fixture ran at Low reasoning with the earlier pin. Its `delegate_task` call returned the expected independent marker, and `read_file` and `search_files` succeeded. The trial hit the 195-second deadline while the next request was prefilling. The fixture file was preserved, and the final answer and independent coding acceptance remained incomplete. The listener closed and the GPU recovered. [Native Hermes receipt](../results/inference-watch/deepseek-1214-abyss-64k-dsml-native-low.json) · [Windows native fixture runner](../benchmarks/windows/native-hermes.py)

| Request | Input (tokens) | Observed output (tokens) | Engine decode (tok/s) | Provider wall (s, rounded) | Status |
| --- | ---: | ---: | ---: | ---: | --- |
| Parent | 5,879 | 561 | 9.13 | 92 | Tool call completed |
| Delegated child | 5,309 | 92 | 9.82 | 37 | Independent marker returned |
| Parent follow-up | 5,468 | 22 | 9.64 | 6 | File tool completed |
| Parent at deadline | 7,218 | 0 | — | 27 | Prefill cut at shutdown |

The timed-out workflow generated 675 observed tokens at 3.46 tok/s across the 195-second native attempt. This rate describes partial progress while the runner remained active. Native coding acceptance requires a separate complete result.

### DeepSeek native coding acceptance at extended deadline

The second native Low trial used the same pinned model, adapter, 65,536-token slot and fixture. It set seed 42 and allowed 360 seconds for the agent, 375 for the runner and 390 for the outer guard. Hermes delegated the probe, received its independent marker, read the fixture, and patched the code. The visible tests and the independently graded acceptance tests both passed on that edit. The CLI reached the runner deadline while generating toward its final response. Whole-workflow acceptance remained incomplete. [Extended native receipt and all request metrics](../results/inference-watch/deepseek-1214-abyss-64k-dsml-native-low-retry.json)

| Native Low trial | Fixture wall (s) | Observed output (tokens) | Observed end-to-end (tok/s) | Independent delegate return | Code acceptance | Final answer |
| --- | ---: | ---: | ---: | --- | --- | --- |
| Initial | 195.019 | 675 | 3.461 | Pass | Unrun | Timed out |
| Extended | 375.010 | 1,999 | 5.331 | Pass | Pass | Timed out |

The extended trial completed four provider requests at 8.26–9.58 engine tok/s. The coding turn received 7,067 tokens and generated 1,196 in 166 seconds. The fifth request generated 121 tokens before shutdown. The private listener closed, the benchmark processes exited, and free VRAM recovered to 23,542 MiB at 1% utilization. Record separate bounded-thinking and Off trials when investigating final-turn latency.

### DeepSeek native Hermes completion with bounded Low reasoning

The pinned DeepSeek 1214 checkpoint, repaired Abyss 1.3.266 adapter, Hermes checkout, fixture, seed and 65,536-token slot were retained from the extended Low trial. The isolated runtime applied a 256-token thinking budget per request. Its trace confirmed the budget closed reasoning during the coding turn. The named and automatic typed SSE checks both returned the expected integer. The native fixture delegated, edited the code, received a final answer with the delegate marker and passed independently run tests. One agent terminal call returned an error. The visible and independent checks still passed. [Tool evidence, per-request metrics and cleanup](../results/inference-watch/deepseek-1214-abyss-64k-dsml-native-bounded-low.json)

| Native setting | Fixture wall (s) | Generated (tokens) | Reported reasoning (tokens) | End-to-end (tok/s) | Independent coding | Final answer |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Low, extended unbounded control | 375.010 | 1,999 observed | — | 5.331 observed | Pass | Timed out |
| Low, 256-token thinking budget | 364.262 | 2,054 | 635 | 5.639 | Pass | Pass |

All seven native provider requests completed. Engine decode ranged from 6.52 to 12.32 tok/s. The receipt separates sampled phase transitions from measured wall time and records provider cache counts per request. The isolated listener closed and no benchmark process remained. With one completed bounded trial and an incomplete control, this result qualifies the workflow.

### Standalone MacSeek DeepSeek 1214 on Mac A

The pinned MacSeek source and all seven verified DeepSeek V4.1 Flash 1214 AtomicChat shards ran on a single 48 GiB M5 Pro. The engine reported 5.46 GiB of resident weights and a bounded expert arena, with routed experts available from the local SSD. The tested arena size was 7.64–9.03 GiB for the two typed-call launches. All private processes exited with the regular inference endpoint ready and idle. Mac memory pressure remained normal and swap use stayed at its starting level. [MacSeek source](https://github.com/arnavprabhu/MacSeek/tree/cde88d1a8973508be66320bd978d09b2518edcd0) · [Pinned seven-shard model](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF/tree/fa6c9f4c3e5963f9242eb331b457d9f6e44e0baa) · [Measured receipt](../results/inference-watch/2026-12-17-mac-a-macseek-deepseek-1214.json)

| Private probe | Configured slot (tokens) | Actual input (tokens) | Engine output including EOS (tokens) | Engine decode (tok/s) | Request wall (s) | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Default reasoning, exact two-word answer | 8,192 | 45 | 32 | 8.55 | 9.369 | Reached the output budget before completing the answer |
| Reasoning Off, exact two-word answer | 8,192 | 19 | 4 | 11.35 | 2.432 | Pass |
| Reasoning Off, exact two-word answer | 65,536 | 19 | 4 | 10.99 | 2.251 | Pass |
| Reasoning Off, named typed SSE call | 65,536 | 292 | 38 | 10.56 | 9.821 | Correct JSON integer |
| Reasoning Off, automatic typed SSE call | 65,536 | 292 | 38 | 11.03 | 9.357 | Correct JSON integer |

The first visible text arrived in 1.887 seconds on the cold 65,536-token slot. The two typed-tool runs both returned one correct structured call and finished the stream. These short requests qualify the advertised slot and parsing route. Exact long-input recall is a separate test.

The first native Hermes v1.0.6 Off fixture used the same slot and returned the independent delegation marker through a successful child tool result. The 312.906-second trial completed four provider requests at 7.97–8.27 engine tok/s. The parent invoked a local terminal tool, then its final CLI event contained malformed tool syntax and paths in visible text. It did not change the fixture, so coding acceptance remained unrun. The private process exited cleanly and the regular endpoint remained ready. [Native fixture and acceptance criteria](../benchmarks/swift/swift_coding_fixtures.py) · [Pinned Hermes source](https://github.com/NousResearch/hermes-agent/tree/bfc3c81caa2837c53baa6930c3c9a458b1c0acc0) · [Sanitized measured stages](../results/inference-watch/2026-12-17-mac-a-macseek-deepseek-1214.json)

A retry used a shorter working directory and asked Hermes to pass relative paths. Six requests completed at 8.78–10.58 engine tok/s, generating 907 tokens in a 312.328-second native run. Delegation, file search and two reads succeeded. The last request returned a malformed `write_file` call as text and the fixture remained unchanged. A model-free replay against the pinned parser reproduced both native failures. A well-formed synthetic `write_file` control produced one structured call. The Mac route passes basic typed tools and delegation. Full coding and final-answer acceptance remain open. [Parser replay harness](../benchmarks/macseek/replay-dsml.cpp) · [Pinned reply parser](https://github.com/arnavprabhu/MacSeek/blob/cde88d1a8973508be66320bd978d09b2518edcd0/src/tok/chat.cpp#L528) · [Replay outcomes and timing](../results/inference-watch/2026-12-17-mac-a-macseek-deepseek-1214.json)

The December 18 UTC read-write follow-up stopped during model admission. All seven logical file sizes still matched the verified manifest. macOS had evicted the fifth shard's physical data, leaving a 37,282,531,776-byte logical cloud placeholder with zero allocated blocks. The process sample showed a blocked GGUF reader `pread`. Available internal SSD space was below the missing shard size. The isolated engine exited and regular service health was verified, with normal pressure and unchanged swap. Future retries now check physical residency as well as logical length and verify the restored shard digest. [Admission evidence](../results/inference-watch/2026-12-18-mac-a-macseek-cloud-admission.json)

## Splash 1.9.0 versus 1.8.2 on Mac A

The December 19 evening standalone trial (December 20 UTC) used fresh, sequential Splash 1.8.2 and 1.9.0 servers on the same M5 Pro with 48 GiB unified memory. Both retained stock Qwen4-35B-A3B Unsloth UD-Q4_K_XL GGUF, Inco DFlash 2, INT8 KV, a 65,536-token slot, 16 GiB routed-expert budget, and a 4 GiB disk-cache allowance. The release pins are `dc47951c3e2b778f3acae00dfd598eaa1be59c1b` and `5ec5eb710e54bbb0e46b0c96bffb87dfad9258bd`. The model, draft, fixture and orchestration digests are recorded in the receipt. [Splash 1.9.0 release](https://github.com/incoai/splash/releases/tag/1.9.0) · [Pinned model manifest](../benchmarks/model-manifest.json) · [Per-request and workflow evidence](../results/inference-watch/mac-a-splash-182-vs-190-64k-expert16.json)

### Matched shared-code decode and first-token latency

Each release ran three fresh requests per tier with reasoning Off and 128 generated tokens. All 18 requests reported zero cached input tokens and reliable decode samples. Both separate identifier recall checks passed. The prompt lengths vary slightly with the fresh request labels. [Shared fixture driver](../scripts/mac-ai-bench.py) · [Per-request and workflow evidence](../results/inference-watch/mac-a-splash-182-vs-190-64k-expert16.json) · [Sortable direct comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-190-expert16-direct)

| Workload | Median input, 1.8.2 / 1.9.0 (tokens) | Repeats per release | 1.8.2 decode (tok/s) | 1.9.0 decode (tok/s) | Decode change (%) | 1.8.2 first token (s) | 1.9.0 first token (s) | First-token change (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 430 / 428 | 3 | 181.35 | 192.96 | +6.40% | 0.504 | 0.298 | -40.87% |
| Medium | 2,824 / 2,824 | 3 | 232.51 | 229.57 | -1.26% | 1.157 | 0.865 | -25.24% |
| Long | 9,752 / 9,752 | 3 | 230.10 | 211.97 | -7.88% | 3.934 | 2.917 | -25.85% |

The fresh matched control yields a 25–41% reduction in first-token latency, alongside mixed decode results. Earlier same-host stock shared-code tests at the 524,288-token serving cap recorded tierwise best first-token times of 0.208, 0.984 and 3.435 seconds across the earlier 1.8.0 and 1.8.1 releases and primary throughput sweep. The earlier configuration had a different context and residency budget. The current short result is slower than that historical observation, while medium and long are faster. [Earlier matched releases](#splash-181-versus-180-on-mac-a) · [Historical primary sweep](../results/long-context/primary-throughput.json)

### 16K and 64K ledger recall and prefix reuse

Each ledger size has one cold request and one edited warm follow-up per release, with the same actual input counts, cache state and 192 generated tokens. All eight responses recalled all three exact identifiers. The 65,536-token slot remained constant for both input tiers. [Ledger fixture functions](../benchmarks/long-context/splash-context-bench.py) · [Per-request and workflow evidence](../results/inference-watch/mac-a-splash-182-vs-190-64k-expert16.json) · [Sortable cold ledger](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-190-expert16-ledger-cold) · [Sortable warm ledger](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-190-expert16-ledger-warm)

| Input tier | Cache state | Actual input (tokens) | Cached input (tokens) | 1.8.2 decode (tok/s) | 1.9.0 decode (tok/s) | 1.8.2 first token (s) | 1.9.0 first token (s) | Exact recall, 1.8.2 / 1.9.0 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 16K | Cold | 15,553 | 0 | 119.79 | 126.27 | 6.506 | 4.980 | 3/3 / 3/3 |
| 16K | Warm | 15,552 | 15,520 | 118.34 | 123.92 | 0.066 | 0.071 | 3/3 / 3/3 |
| 64K | Cold | 62,252 | 0 | 106.68 | 110.87 | 27.715 | 20.482 | 3/3 / 3/3 |
| 64K | Warm | 62,251 | 62,240 | 117.67 | 118.86 | 0.071 | 0.072 | 3/3 / 3/3 |

The 1.9.0 cold ledger first-token time fell by 23.46% at 16K and 26.10% at 64K. Warm first-token times were already below 0.1 s and changed by only 1–5 ms. Each decode observation is a single request.

### Fresh native Hermes dependency-stages recovery

Both original arms completed the typed API round trip and ledger before a sustained memory warning stopped the native continuation. Those guards emitted no native quality scores. Each runtime then reloaded independently with the same stock target, draft, 65,536-token cap, 16 GiB expert budget and stable Hermes revision `364f6582025d4c9c85690e1030924699f175b02d`. A fresh native dependency-stages task requested Low reasoning on each arm. Both passed the structured tool round trip, independent code acceptance, visible tests, and actual parent/child delegation with the child receipt preserved. The production 524,288-token service recovered after every arm. [Fixture and native runner](../benchmarks/swift/bench-swift-hermes.py) · [Per-request and workflow evidence](../results/inference-watch/mac-a-splash-182-vs-190-64k-expert16.json) · [Sortable native comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/splash-190-expert16-native-fresh)

| Runtime | Native acceptance | Verified delegation | Wall time (s) | Engine decode (tok/s) | End-to-end (tok/s) | Generated (tokens) | Hermes reasoning (tokens) | API calls |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Splash 1.8.2 | 1/1 | 1/1 | 47.620 | 136.803 | 92.776 | 4,418 | 1,802 | 12 |
| Splash 1.9.0 | 1/1 | 1/1 | 37.693 | 144.884 | 91.741 | 3,458 | 1,069 | 11 |

The fresh 1.9.0 workflow finished 20.85% sooner and engine decode increased approximately 5.9%. It generated fewer tokens and used one fewer model request; whole-task end-to-end output rate was slightly lower. Reasoning counts are persisted Hermes usage. Both fresh observations passed, but one trial per release is insufficient to establish a repeatable native speed improvement or change the production default. The three-repeat direct prefill latency improvement is real under this configuration. The original 512K production service and benchmark selection stay in place.

