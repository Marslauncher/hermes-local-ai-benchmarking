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
