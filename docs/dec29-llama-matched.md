# Qwen4 XL on Mac B · December 29

**The newer llama.cpp build gave the same grade on every matched case.** Across three settings, all 162 pass or fail outcomes, strict grades, output lengths and cutoff flags matched the December 27 control. Median decode changed by less than 2% at every setting. This comparison gives no reason to change the default Hermes route.

[Open the accuracy table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama29-pilot) · [Compare case outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama29-cases) · [December 29 measurements](../results/architecture-sweep/dec29-llama-matched.json) · [December 27 control](../results/architecture-sweep/dec27-llama-matched.json)

## What the reasoning setting changed

| Reasoning | Correct on each build (/54) | Strict on each (/50) | Code on each (/4) | Empty at cap on each (n) | b13731 decode (tok/s) | b13801 decode (tok/s) | b13801 first visible (s) | b13801 full pilot (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | 45 | 32 | 4 | 0 | 57.36 | 57.13 | 0.232 | 785.70 |
| Low | 46 | 40 | 4 | 3 | 57.03 | 56.91 | 1.549 | 2,014.40 |
| High | 48 | 33 | 4 | 2 | 56.71 | 57.59 | 2.391 | 1,990.29 |

High answered three more questions correctly than Off. Off returned visible text on all 54 cases and finished the panel in about 13 minutes. High took about 33 minutes. Its two empty replies used 1,180.38 seconds. Low had the best strict score but its three empty replies used 1,769.17 seconds. Each empty reply exhausted the full 32,768-token allowance and counts as incorrect. For time-sensitive work, the cost of those long replies matters more than the small difference in decode speed.

Decode and first-visible times are medians. First-visible time covers 54 Off, 51 Low and 52 High replies. The full pilot sums all 54 request durations, including empty replies. First-generated time includes reasoning. The provider supplied generated token counts and the stream exposed reasoning character counts. A separate reasoning token count was unavailable.

### Results by dataset on both releases

| Subset | Selected (n) | Off correct (n) | Low correct (n) | High correct (n) |
|---|---:|---:|---:|---:|
| MMLU-Pro | 14 | 8 | 9 | 9 |
| ARC Challenge | 8 | 8 | 8 | 8 |
| AIME 2024 | 6 | 4 | 4 | 5 |
| GSM8K | 8 | 7 | 8 | 8 |
| MATH-500 integer subset | 6 | 6 | 6 | 6 |
| IFEval strict subset | 8 | 8 | 7 | 8 |
| HumanEval+ | 4 | 4 | 4 | 4 |

The [pilot](intelligence-benchmark-methodology.md) awards one point per accepted response. The main grade uses normalized extraction of explicit options and numbers, plus four independently evaluated HumanEval+ cases. Strict counts original-format passes on the 50 non-code items. These are selected questions from seven datasets. The results have no human IQ calibration or weighted industry ranking. Public case rows include IDs and measurements. Dataset questions, responses and hidden tests remain private.

## Native Hermes checks

| Reasoning | Tickets passed (/2 builds) | Delegations passed (/2 builds) | Repairs passed (/2 builds) | b13731 both tasks (s) | b13801 both tasks (s) | b13801 minimum available (GiB) | b13801 peak swap growth (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Off | 2 | 2 | 2 | 86.17 | 76.01 | 5.81 | 0 |
| Low | 2 | 2 | 2 | 141.34 | 133.98 | 6.45 | 0 |
| High | 2 | 2 | 2 | 138.97 | 152.73 | 6.92 | 0 |

A structured tool check required the right argument and use of the returned status. [Hermes 1.0.8](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) used the same pinned delegation contract in both runs. Delegation required a file read, one real child assignment and the correct result. Repair required an implementation change, intact fixtures, and passing visible and independent tests. Each had a 64-turn and 7,200-second allowance. The total covers both workflows and their tools. Memory covers the entire launch, including direct tests.

The Off workflow pair took 11.8% less time on b13801, while High took 9.9% more. Each workflow ran just once per build and setting. The Off delegation generated 181 tokens on the new build and 261 on the older one. This difference and the lack of repeats limit what we can attribute to the runtime. [Inspect the task measurements](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama29-native).

## Reproduction and limits

We matched the Mac B upstream rows from [b13731](https://github.com/ggml-org/llama.cpp/releases/tag/b13731) with [b13801](https://github.com/ggml-org/llama.cpp/releases/tag/b13801). Both used the same [Qwen4-35B-A3B UD-Q4_K_XL shards](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL), one standalone Metal slot, no draft, lazy per-layer token embeddings, Flash Attention and q8_0 key and value caches. Context was 65,536 tokens, temperature zero, seed 42, with prompt caching disabled. The direct panel allowed 32,768 generated tokens including reasoning and 3,600 seconds per case. Two exact-answer checks and a native acceptance gate preceded the panel. The repetition guard checks visible answers. Each launch closed and restored the original serving state.

The renderer rejected Medium. The three supported settings produced distinct template fingerprints across their actual launches. Each matched its prior fingerprint. Reasoning appeared on Low and High only. The [scorecard builder](../benchmarks/intelligence/build-scorecard.py) checks the host, release, panel, case identities, input lengths, effort fingerprints and control results before joining the two dates. The raw field `matched_runtime_pair` describes an engine comparison within one date. This table compares upstream releases across dates. [Separate short probes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama29-probes) repeated two matching requests four times each with reasoning Off and a 128-token cap.

## Why tqLLM 3.9.0 has no speed result for this checkpoint

A static check of the two GGUF headers found 123 three-dimensional expert tensors. Of those, 48 use Q4_K, 51 use Q5_K and **24 down-projection banks use Q6_K**. The reviewed [Metal expert loader](https://github.com/turbo-tan/tqllm/blob/34db2e3956d6310ecc08e3cbd719f54d0f7418a8/src/backends/metal/mlx_qwen4.cpp#L485-L497) requires a supported layout for these banks. Its [layout table](https://github.com/turbo-tan/tqllm/blob/34db2e3956d6310ecc08e3cbd719f54d0f7418a8/src/backends/metal/kquant.cpp#L16-L28) lacks Q6_K (type 14). Ordinary two-dimensional Q6_K matrix handling is a separate path. No tqLLM inference ran. Recheck this exact quant when the expert loader adds that layout.
