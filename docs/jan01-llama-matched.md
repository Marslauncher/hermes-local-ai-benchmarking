# January 1 Qwen4 runtime comparison

Qwen4-35B-A3B UD-Q4_K_XL gave the same case-by-case grades on llama.cpp b13815 and b13857 on Mac B. The newer build passed all six native Hermes checks. Median direct decode was within 0.6% of the prior build at every verified effort.

[Compare builds](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama01-pilot) · [Inspect the 162 case outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama01-cases) · [View sanitized measurements](../results/architecture-sweep/jan01-llama-matched.json)

| Reasoning | Correct on both (/54) | Strict on both (/50) | b13815 decode (tok/s) | b13857 decode (tok/s) | b13815 first visible (s) | b13857 first visible (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 45 | 32 | 58.19 | 57.84 | 0.227 | 0.229 |
| Low | 46 | 40 | 58.04 | 58.01 | 1.514 | 1.513 |
| High | 48 | 33 | 58.15 | 57.95 | 2.367 | 2.375 |
| Medium | Unsupported | — | — | — | — | — |

All 54 cases per supported effort were measured on both builds. Both builds passed 4 of 4 HumanEval+ cases at each effort. On each build, three Low responses and two High responses reached the 32,768-token cap with no visible answer. They count as incorrect and have no first-visible latency. Decode and first-visible values are medians. First-visible coverage was 54, 51 and 52 cases at Off, Low and High. Full pilot duration increased by 0.85%, 0.11% and 0.37%, respectively.

The [grading method](intelligence-benchmark-methodology.md) awards one point per accepted answer. Standardized option and numeric extraction applies to the primary score. Strict uses each case's original format rules for the 50 non-code cases. HumanEval+ is graded by independently executing the solution against the pinned tests in isolation. The public comparison exposes case IDs, outcomes and timing. The score measures success on this selected pilot.

## Hermes delivery

| Reasoning | b13815 delegation and repair (s) | b13857 delegation and repair (s) | Change in combined wall time | b13857 minimum available (GiB) | b13857 peak swap growth (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off | 69.44 | 74.07 | +6.7% | 6.34 | 0.00 |
| Low | 138.86 | 132.40 | −4.7% | 6.82 | 188.19 |
| High | 157.62 | 125.48 | −20.4% | 7.12 | 0.00 |

A passing delegation required a real child assignment and a correct result. A passing repair required an implementation edit and independent acceptance tests. Structured tool calls also passed at all three efforts on both releases. Each workflow ran once per build and effort. High's code repair took 94.63 seconds versus 127.23 seconds. It also used fewer input tokens across tool turns (47,771 versus 66,747) and fewer output tokens (1,876 versus 2,525). High delegation took 30.85 seconds versus 30.40 seconds. The 20.4% lower combined wall time needs matched repeats before it supports a runtime choice. The [task measurements](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama01-native) show input and output sizes, individual times and observed decode separately. The short fixed-output probes were within 1% in decode. The memory and swap columns cover the January 1 launches.

## Reproduction and coverage

Use [b13815](https://github.com/ggml-org/llama.cpp/releases/tag/b13815) and [b13857](https://github.com/ggml-org/llama.cpp/releases/tag/b13857) with the [same Unsloth UD-Q4_K_XL shards](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL) and [Hermes revision](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d). The receipts pin the build and binary digest. Both use one Metal slot, a 65,536-token context, Flash Attention, q8_0 KV, no draft, no prompt caching, temperature zero, seed 42, batch 512 and microbatch 256. Check distinct rendered fingerprints and provider streams for Off, Low and High. The renderer rejected Medium.

The b13857 Off run collected 38 of 54 direct cases on December 31, 2026 and the remaining 16 on January 1, 2027 after a clean stop and verified restart with the same pins. Low and High ran on January 1. Both native tasks and the short probes for the published b13857 Off receipt ran on January 1. The b13815 control was collected on December 30. Treat timings as cross-day observations. The direct case limit is 3,600 seconds with 32,768 generated tokens, including reasoning. Native workflows use up to 64 turns and 7,200 seconds. The visible-answer repetition guard is the same in both arms.

This release comparison covers the fixed pilot and native checks at the configured context. Full-window recall, cloud or cross-host comparisons, and repeatable runtime gains require separate measurements. The production recommendation stays as published.
