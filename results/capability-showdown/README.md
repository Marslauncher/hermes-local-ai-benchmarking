# Hermes seven-category capability scorecard

[Live comparison and model cards](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/)

First-pass scores use the shared time and tool-turn budgets. Each category gives objective points out of 100. Extended recoveries remain separate. Best incl. recovery takes the highest artifact score per category across first-pass and explicit extended-recovery trials. Secondary observations, including differently configured follow-up trials, are excluded; the first-pass mean is the matched ranking. The status distinguishes completed workflows from artifacts recovered after an incomplete or timed-out workflow. Provider engine decode is shown only when measured. Cloud model tokenizer and reasoning usage accounting vary.

| Model | Platform | Coding (/100) | Agentic (/100) | WebSearch (/100) | Troubleshooting (/100) | Image generation (/100) | Dashboards (/100) | Object design (/100) | Mean (/100) | Best incl. recovery (/100) | Completed workflows | Median measured decode (tok/s) | Median completed E2E (tok/s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [GPT-6.3 Astra](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#astra-63) | Cloud | 100.00 | 100.00 | 100.00 | 100.00 | 0.00 (timeout) | 100.00 | 100.00 | 85.71 | 100.00 | 6/7 | — | 22.5 |
| [Claude Fable 5.2](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#fable-52) | Cloud | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 7/7 | — | 99.0 |
| [Qwen4-35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#qwen4-35b) | Windows RTX 3090 | 100.00 | 100.00 | 100.00 | 95.00 | 100.00 (timeout) | 100.00 (incomplete) | 100.00 | 99.29 | 99.29 | 5/7 | 382.2 | 128.6 |
| [SelfForge-35B Gen3.2](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#self-forge-35b) | Windows RTX 3090 | 0.00 (timeout) | 100.00 | 100.00 | 95.00 | 100.00 (timeout) | 45.00 (timeout) | 100.00 | 77.14 | 91.43 | 4/7 | 43.0 | 22.9 |
| [MiniCPM5-15B-A2.5B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#minicpm5-15b) | Windows RTX 3090 | 100.00 (incomplete) | 100.00 | 100.00 | 95.00 | 100.00 (incomplete) | 83.00 (incomplete) | 93.33 | 95.90 | 95.90 | 4/7 | 126.7 | 72.7 |
| [LFM2.5-24B-A2B QAD](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#lfm25-24b) | Windows RTX 3090 | 93.75 | 90.00 | 25.00 (incomplete) | 62.00 | 69.17 | 77.00 | 70.04 | 69.57 | 79.57 | 6/7 | 210.7 | 101.3 |
| [DeepSeek V4.1 Flash 1214](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#deepseek-1214) | Windows RTX 3090 | 95.00 (timeout) | 70.00 (timeout) | 25.00 (timeout) | 100.00 (timeout) | 0.00 (timeout) | 0.00 (timeout) | 93.33 (timeout) | 54.76 | 84.76 | 0/7 | 12.1 | — |
| [Muse Glimmer 1.5 30B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#muse-glimmer-15) | Windows RTX 3090 | 100.00 | 100.00 | 100.00 | 95.00 | 100.00 | 100.00 | 97.50 | 98.93 | 98.93 | 7/7 | 140.9 | 54.5 |
| [Qwen4-35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-qwen4-35b) | macOS Apple Silicon | 100.00 | 100.00 | 100.00 | 91.00 | 100.00 | 92.00 | 86.83 | 95.69 | 95.69 | 7/7 | 101.9 | 82.4 |
| [Swift Qwen4-35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-swift-qwen4) | macOS Apple Silicon | 100.00 | 100.00 | 100.00 | 91.00 | 100.00 (timeout) | 100.00 | 86.25 | 96.75 | 96.75 | 6/7 | 124.2 | 96.0 |
| [LuceLoop 26B Fast](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-luceloop-26b) | macOS Apple Silicon | 100.00 | 100.00 | 95.00 | 80.00 | 100.00 | 100.00 | 100.00 | 96.43 | 96.43 | 7/7 | 91.2 | 59.2 |
| [Ornith 1.5 35B-A3B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-ornith-15-35b) | macOS Apple Silicon | 15.00 | 100.00 | 100.00 (incomplete) | 72.00 | 100.00 | 0.00 (timeout) | 0.00 (timeout) | 55.29 | 55.29 | 4/7 | 69.4 | 57.4 |
| [MiniCPM5-15B-A2.5B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-minicpm5-15b) | macOS Apple Silicon | 15.00 (timeout) | 100.00 (timeout) | 25.00 (timeout) | 0.00 (timeout) | 100.00 (incomplete) | 50.00 (timeout) | 0.00 (timeout) | 41.43 | 41.43 | 0/7 | 35.5 | — |
| [Muse Glimmer 1.5 30B](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-muse-glimmer-15) | macOS Apple Silicon | 100.00 | 100.00 | 100.00 | 95.00 | 100.00 | 100.00 | 84.21 | 97.03 | 97.03 | 7/7 | 30.8 | 20.6 |
| [MiniCPM5-15B-A2.5B · GGUF runtime](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-minicpm5-15b-gguf) | macOS Apple Silicon | 75.00 (timeout) | 100.00 | 100.00 (incomplete) | 95.00 | 100.00 | 46.00 (timeout) | 93.33 | 87.05 | 87.05 | 4/7 | 33.5 | 28.7 |
| [Muse Glimmer 1.5 30B · ExecuTorch runtime](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#mac-muse-glimmer-15-executorch) | macOS Apple Silicon | 100.00 | 100.00 | 100.00 | 95.00 | 100.00 | 100.00 | 100.00 | 99.29 | 99.29 | 7/7 | 43.9 | 32.4 |

## Extended and secondary results

| Model | Category | Run scope | Status | Score (/100) | Wall (s) | Evidence |
|---|---|---|---|---:|---:|---|
| GPT-6.3 Astra | image_generation | extended | complete | 100.00 | 134.8 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/astra-63/image_generation/extended/receipt.json) |
| DeepSeek V4.1 Flash 1214 | agentic | extended | blocked | — | 27.2 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/agentic/extended-initial-fence/receipt.json) |
| DeepSeek V4.1 Flash 1214 | websearch | extended | blocked | — | 23.6 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/websearch/extended-initial-fence/receipt.json) |
| DeepSeek V4.1 Flash 1214 | coding | extended | blocked | — | 24.2 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/coding/extended-initial-fence/receipt.json) |
| DeepSeek V4.1 Flash 1214 | agentic | extended | complete | 100.00 | 188.7 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/agentic/extended-native-continuation/receipt.json) |
| DeepSeek V4.1 Flash 1214 | websearch | extended | complete | 100.00 | 290.7 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/websearch/extended-native-continuation/receipt.json) |
| DeepSeek V4.1 Flash 1214 | coding | extended | timeout | 100.00 | 330.3 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/coding/extended-native-continuation/receipt.json) |
| LFM2.5-24B-A2B QAD | websearch | extended | complete | 95.00 | 63.1 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/lfm25-24b/websearch/extended-native-continuation/receipt.json) |
| DeepSeek V4.1 Flash 1214 | image_generation | extended | timeout | 100.00 | 930.2 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/image_generation/extended-fresh-900s/receipt.json) |
| SelfForge-35B Gen3.2 | coding | extended | timeout | 100.00 | 630.2 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/self-forge-35b/coding/extended-fresh-600s/receipt.json) |
| DeepSeek V4.1 Flash 1214 | dashboards | extended | timeout | 0.00 | 930.2 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/deepseek-1214/dashboards/extended-fresh-900s/receipt.json) |
| MiniCPM5-15B-A2.5B | agentic | secondary | incomplete | 25.00 | 105.3 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b/agentic/secondary-updater-interrupted/receipt.json) |
| MiniCPM5-15B-A2.5B | dashboards | secondary | blocked | — | 1.5 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/mac-minicpm5-15b/dashboards/secondary-launch-interrupted/receipt.json) |
| Muse Glimmer 1.5 30B | coding | secondary | complete | 100.00 | 68.9 | [Receipt](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/muse-glimmer-15/coding/dec19-expansion-native-v1/receipt.json) |

[Supplemental coding contract audit and reproducible guarded-CLI diagnostic](coding-diagnostic/README.md).

[Standalone Apple Silicon runtime and matched wall-time comparisons](macos-route-comparison.md).

Objective rubric and prompts are in [the benchmark suite](../../benchmarks/capability-showdown/README.md). The model cards include full measured timing, native tool counts, artifact files, and separately scored rendered design reviews. All synthetic inputs are published.
