# Qwen4 XL on Mac B · December 30

**Both builds gave the same grade on all 162 matched cases.** With llama.cpp b13815, median generation speed improved by 1.0–2.0% over b13801. The reasoning setting made a larger difference. Off delivered a visible reply on every case. High earned three more points but took about 20 minutes longer across the 54 questions. The current Hermes recommendation stays in place.

[Compare releases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama30-pilot) · [Inspect all case outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama30-cases) · [December 30 measurements](../results/architecture-sweep/dec30-llama-matched.json) · [December 29 control](../results/architecture-sweep/dec29-llama-matched.json)

## Choosing a reasoning setting

| Reasoning | Correct on each build (/54) | Strict on each (/50) | Code on each (/4) | Empty at cap on each (n) | b13801 decode (tok/s) | b13815 decode (tok/s) | Change (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Off | 45 | 32 | 4 | 0 | 57.13 | 58.19 | +1.86 |
| Low | 46 | 40 | 4 | 3 | 56.91 | 58.04 | +1.98 |
| High | 48 | 33 | 4 | 2 | 57.59 | 58.15 | +0.98 |

For a short, time-sensitive subtask, Off had the most consistent delivery on this pilot. Low earned the most strict-format points. High led on normalized accuracy. Where an answer is essential, check that Hermes receives usable text before accepting the work. The renderer rejected Medium on all three launches, so it has no score.

| Reasoning | Visible on each build (/54) | b13801 first visible (s) | b13815 first visible (s) | b13801 full pilot (s) | b13815 full pilot (s) | b13815 time on empty replies (s) |
|---|---:|---:|---:|---:|---:|---:|
| Off | 54 | 0.232 | 0.227 | 785.70 | 770.67 | 0.00 |
| Low | 51 | 1.549 | 1.514 | 2,014.40 | 1,979.24 | 1,739.53 |
| High | 52 | 2.391 | 2.367 | 1,990.29 | 1,955.46 | 1,159.00 |

Three Low replies consumed 87.9% of that run's total request time without producing visible text. Two High replies accounted for 59.3% of its time. Each exhausted the 32,768-token budget and scored zero. These cases explain why a similar decode rate can accompany very different wait times.

Decode rates are medians over all 54 cases. Percentage changes use unrounded rates relative to b13801. First-visible times are medians over replies that actually showed text. First-generated time in the interactive table includes reasoning. The full pilot sums all 54 request durations, including empty replies. Timing excludes model startup and independent grading. The provider reported total output tokens. The stream exposed reasoning characters, with no separate token count for reasoning.

## How the scores were earned

| Subset | Selected (n) | Off correct (n) | Low correct (n) | High correct (n) |
|---|---:|---:|---:|---:|
| MMLU-Pro | 14 | 8 | 9 | 9 |
| ARC Challenge | 8 | 8 | 8 | 8 |
| AIME 2024 | 6 | 4 | 4 | 5 |
| GSM8K | 8 | 7 | 8 | 8 |
| MATH-500 integer subset | 6 | 6 | 6 | 6 |
| IFEval strict subset | 8 | 8 | 7 | 8 |
| HumanEval+ | 4 | 4 | 4 | 4 |

The table applies to both builds. The [pilot rubric](intelligence-benchmark-methodology.md) gives one point per accepted response. The primary score includes normalized extraction of explicit options and numbers and four code cases checked in an isolated evaluator. Strict counts original-format passes on the 50 non-code cases. Each setting ran once per build. The same case identities, pass/fail outcomes, strict grades, output lengths and cutoff flags matched across releases. The public evidence contains case IDs and measurements. Dataset prompts, responses and hidden tests stay private. This selected subset provides no human IQ calibration or full industry ranking.

## Native Hermes delivery

| Reasoning | Tool checks passed (/2 builds) | Delegations passed (/2 builds) | Repairs passed (/2 builds) | b13801 both tasks (s) | b13815 both tasks (s) | b13815 minimum available (GiB) | b13815 peak swap growth (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Off | 2 | 2 | 2 | 76.01 | 69.44 | 8.68 | 0 |
| Low | 2 | 2 | 2 | 133.98 | 138.86 | 8.88 | 0 |
| High | 2 | 2 | 2 | 152.73 | 157.62 | 8.97 | 0 |

The combined [Hermes task times](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama30-native) fell 8.6% on Off and increased 3.6% on Low and 3.2% on High. Each task ran once per setting and build. The Off delegation generated 105 tokens on b13815 versus 181 on b13801. Different tool histories and reply lengths prevent attributing the full time change to the runtime.

The structured request had to pass the right argument and use the returned status. The same [Hermes control](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) handled both dates. Delegation required a file read, one real child assignment and a correct result. Repair required an implementation change, unchanged fixtures and passing independent checks. Each workflow could use 64 turns and 7,200 seconds. Memory readings cover the entire launch, including the direct pilot.

## Reproduction and limits

Compare the Mac B upstream runs of [b13801](https://github.com/ggml-org/llama.cpp/releases/tag/b13801) and [b13815](https://github.com/ggml-org/llama.cpp/releases/tag/b13815) using the same [Qwen4-35B-A3B UD-Q4_K_XL shards](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL). The receipts identify each build revision and arm64 archive digest. We verified all 11 loaded runtime files on the b13815 Off process. Each launch logged Metal use and lazy per-layer token embeddings.

- Run one standalone slot, 65,536 tokens of context, Flash Attention, q8_0 key and value caches, temperature zero, seed 42, batch 512 and microbatch 256. Disable prompt caching, context shifting and speculative decoding.
- Use the checkpoint template and confirm distinct fingerprints for Off, Low and High across actual launches. Reasoning appeared on Low and High. Run the fixed 54-case panel with 32,768 generated tokens including reasoning and 3,600 seconds per case. Keep the visible-answer repetition guard in place.
- Check exact-answer prompts and native acceptance before scoring. Run the [short generation probes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama30-probes) separately on Off with four identical requests per workload and a 128-token cap. Python medians were 57.67 and 59.08 tok/s. Explanation medians were 58.41 and 58.94 tok/s. Those probes measure short generation only.
- Rebuild the [scorecard](../benchmarks/intelligence/build-scorecard.py) with `python3 benchmarks/intelligence/build-scorecard.py` and verify with `--check`. It checks release pins, host, checkpoint, harness, case identity, input length, template fingerprints, probe digests and restoration before pairing the dates. The raw field `matched_runtime_pair` refers only to engine comparisons within one date.

The 65,536-token setting is a configured ceiling. This pilot does not measure recall at a full 65,536-token input. Neither a cross-host qualification nor a repeatable improvement over 10% follows from this single-host comparison.
