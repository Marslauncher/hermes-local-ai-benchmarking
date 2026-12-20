# Standalone Apple Silicon · matched capability and runtime comparisons

[Live master comparison and model cards](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/)

All cases use the fixed native Hermes seven-category suite. Mac A and Mac B use 48 GiB M5 Pro and Mac C uses 32 GiB M2 Pro. Each route runs separately on one host. The two same-model alternate routes provide the clearest runtime comparison because both members of each pair were measured on the same host. All primary artifact grades and incomplete or timed-out workflow boundaries remain intact. The linked [uniform coding contract audit](coding-diagnostic/README.md) records separate guarded-demo checks with their original primary grades preserved.

## Route summary

| Model route | System | Grades | Mean artifact points (/100) | Complete workflows | Median comparable decode (tok/s) | Median completed E2E (tok/s) | Total matched wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| [Qwen4-35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-qwen4-35b) | Mac A | 7/7 | 95.69 | 7/7 | 101.897 (n=7) | 82.408 | 887.7 |
| [Swift Qwen4-35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-swift-qwen4) | Mac B | 7/7 | 96.75 | 6/7 | 124.203 (n=7) | 96.044 | 949.0 |
| [LuceLoop 26B Fast](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-luceloop-26b) | Mac B | 7/7 | 96.43 | 7/7 | 91.197 (n=7) | 59.231 | 403.0 |
| [Ornith 1.5 35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-ornith-15-35b) | Mac B | 7/7 | 55.29 | 4/7 | 69.410 (n=6) | 57.444 | 1480.4 |
| [MiniCPM5-15B-A2.5B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-minicpm5-15b) | Mac C | 7/7 | 41.43 | 0/7 | 35.512 (n=7) | — | 2310.3 |
| [Muse Glimmer 1.5 30B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-muse-glimmer-15) | Mac B | 7/7 | 97.03 | 7/7 | 30.837 (n=7) | 20.573 | 1367.9 |
| [MiniCPM5-15B-A2.5B · GGUF runtime](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-minicpm5-15b-gguf) | Mac C | 7/7 | 87.05 | 4/7 | 33.537 (n=7) | 28.745 | 1864.5 |
| [Muse Glimmer 1.5 30B · ExecuTorch runtime](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-muse-glimmer-15-executorch) | Mac B | 7/7 | 99.29 | 7/7 | 43.876 (n=2) | 32.439 | 857.7 |

Wall time and work-product acceptance directly reflect the bounded native task. Decode-rate estimates count generated tokens under runtime-specific accounting. Some official Muse and Ornith client windows are buffered; unreliable estimates are excluded, with raw boundaries and diagnostic subsets linked per run. Total wall includes all measured matched cases, including timeouts; the completed workflow column is essential when interpreting the mean score and total.

## Mac C · MiniCPM5 MLX-VLM vs llama.cpp Metal GGUF

| Matched category | Baseline score (/100) | Alternate score (/100) | Baseline wall (s) | Alternate wall (s) | Wall reduction (%) | Workflow status (baseline → alternate) | Subjective visual (baseline → alternate) |
|---|---:|---:|---:|---:|---:|---|---|
| [Coding](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/coding/receipt.json) | 15.00 | 75.00 | 330.16 | 330.08 | — | timeout → timeout | — → — |
| [Agentic](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/agentic/receipt.json) | 100.00 | 100.00 | 330.39 | 130.60 | 60.47 | timeout → complete | — → — |
| [WebSearch](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/websearch/receipt.json) | 25.00 | 100.00 | 330.50 | 326.22 | — | timeout → incomplete | — → — |
| [Troubleshooting](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/troubleshooting/receipt.json) | 0.00 | 95.00 | 330.23 | 217.65 | 34.09 | timeout → complete | — → — |
| [Image generation](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/image_generation/receipt.json) | 100.00 | 100.00 | 328.43 | 311.47 | 5.16 | incomplete → complete | 47 → 60 |
| [Dashboards](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/dashboards/receipt.json) | 50.00 | 46.00 | 330.28 | 330.54 | — | timeout → timeout | 50 → 35 |
| [Object design](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b-gguf/object_design/receipt.json) | 0.00 | 93.33 | 330.27 | 217.99 | 34.00 | timeout → complete | — → 69 |

Wall reduction uses `(1 - alternate wall / baseline wall) × 100` only when the alternate workflow completed. A baseline timeout still represents its observed bounded wall, so the corresponding reduction describes the actual completion-versus-timeout experience. Visual scores remain separate from deterministic artifact scores. A dash means unmeasured or unavailable.

## Mac B · Muse Glimmer llama.cpp Metal GGUF vs official Muse Inference Metal ExecuTorch

| Matched category | Baseline score (/100) | Alternate score (/100) | Baseline wall (s) | Alternate wall (s) | Wall reduction (%) | Workflow status (baseline → alternate) | Subjective visual (baseline → alternate) |
|---|---:|---:|---:|---:|---:|---|---|
| [Coding](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/coding/receipt.json) | 100.00 | 100.00 | 164.16 | 84.71 | 48.40 | complete → complete | — → — |
| [Agentic](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/agentic/receipt.json) | 100.00 | 100.00 | 140.37 | 97.96 | 30.21 | complete → complete | — → — |
| [WebSearch](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/websearch/receipt.json) | 100.00 | 100.00 | 115.28 | 81.75 | 29.09 | complete → complete | — → — |
| [Troubleshooting](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/troubleshooting/receipt.json) | 95.00 | 95.00 | 181.84 | 111.95 | 38.44 | complete → complete | — → — |
| [Image generation](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/image_generation/receipt.json) | 100.00 | 100.00 | 258.45 | 173.57 | 32.84 | complete → complete | 81 → 91 |
| [Dashboards](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/dashboards/receipt.json) | 100.00 | 100.00 | 269.07 | 172.58 | 35.86 | complete → complete | 80 → 88 |
| [Object design](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-muse-glimmer-15-executorch/object_design/receipt.json) | 84.21 | 100.00 | 238.71 | 135.21 | 43.36 | complete → complete | 67 → 93 |

Wall reduction uses `(1 - alternate wall / baseline wall) × 100` only when the alternate workflow completed. A baseline timeout still represents its observed bounded wall, so the corresponding reduction describes the actual completion-versus-timeout experience. Visual scores remain separate from deterministic artifact scores. A dash means unmeasured or unavailable.

## Practical interpretation

- For maximum verified objective capability on the 48 GiB Apple Silicon hosts, official Muse Inference/ExecuTorch achieved 99.29/100 with 7/7 completed workflows in 857.7s. Its same-model llama.cpp baseline scored 97.03/100 in 1367.9s. The optimized route reduced total matched wall by 37.30%, and improved the objectively graded CAD outcome while all other objective category scores matched. The only two client-window rates passing the burst check are image generation and object design; the remaining active decode cells are intentionally unavailable. Cross-route wall and completed end-to-end rates provide measured practical comparison.
- For minimum measured full-suite completion time on the M5 Pro, LuceLoop completed 7/7 in 403.0s at 96.43/100. This is the strongest speed-oriented local candidate on these specific native workflows. Swift generated tokens at the highest measured Mac median but one workflow timed out. The stock Qwen4 route retains its established production evidence and 512K configuration, whereas this matched suite used 64K admissions.
- On the 32 GiB Mac C, the alternate MiniCPM GGUF/Metal route achieved 87.05/100 in 1864.5s with 4/7 complete, compared with 41.43/100 in 2310.3s and 0/7 complete for MLX-VLM. The GGUF route substantially improves native tool deliverables and completion on this test. Dashboard output remains a partial shell, and its coding artifact missed four hidden contract cases. The supplemental pure-function check clarifies the MLX guarded demonstration’s earlier acceptance loss separately.

These are single-run, shared-fixture observations, with actual reasoning requests, renderer checks, time budgets and provider measurement scope recorded. The pair comparisons include quant/export differences, tool parser/runtime behavior and model output length; they are end-to-end route comparisons. The original Hermes production configuration and native desktop state have been verified restored on all tested hosts, with [restoration evidence](../../benchmarks/capability-showdown/methods/macos/host-restoration.json) and [update provenance](../../benchmarks/capability-showdown/methods/macos/hermes-update-provenance.json).
