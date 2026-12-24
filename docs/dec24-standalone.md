# When faster generation takes longer

[Qwen4 quant comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-qwen4-quants) · [Questions missed](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-pilot-misses) · [95B memory budgets](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-nemochonk) · [Native Hermes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-native-followup) · [Per-case results and exact versions](../results/architecture-sweep/dec24-standalone.json)

**Keep the current default.** The smaller Qwen4 quant started its answers sooner on both 48 GiB M5 Pro Macs. On Mac A, one extra unfinished answer cost 212 seconds, more than all the time saved on other questions. On Mac B, completing the pilot took 14 seconds less. For delegated work, compare the time to a correct final result.

## Same engine and questions, different Qwen4 weights

| System | Weight quant | Correct (/54) | Strict (/50) | Visible (/54) | First token (s) | First visible (s) | Decode (tok/s) | Total (min) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | UD-Q4_K_XL | 47 | 41 | 52 | 0.170 | 0.742 | 153.84 | 9.87 |
| Mac A | UD-Q4_K_M | 46 | 41 | 51 | 0.139 | 0.650 | 169.58 | 12.58 |
| Mac B | UD-Q4_K_XL | 47 | 40 | 52 | 0.242 | 0.894 | 148.77 | 10.19 |
| Mac B | UD-Q4_K_M | 48 | 42 | 52 | 0.155 | 0.646 | 170.91 | 9.96 |

Both ran the [same Unsloth revision](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) through oMLX 0.8.9, Splash 1.9.1 and DFlash2 with BF16 activations, INT8 KV, a 21 GiB expert budget and a single 65,536-token slot. K_M used 35,184,587,040 bytes in two shards. [Published XL controls](../results/architecture-sweep/dec24-apple.json) supplied the 21 GiB records. The earlier 18 GiB control stays separate. Low was recorded at the request and in engine logs. Prompt rendering was not independently verified.

Median decode improved 10.2% on Mac A and 14.9% on Mac B. The 54 questions were each run once per configuration. This is insufficient to establish a reproducible speed record. Both K_M runs passed all three exact short code edits, the structured mock tool call and two native Hermes checks. These successes do not guarantee accuracy across more difficult requests. MMLU-Pro fell from nine correct to eight out of 14 on Mac A, an 11.1% relative loss. The Mac B gain came from one instruction-following case. Neither host qualifies the change for fleet-wide promotion from this sample.

The two XL trials and both K_M trials exhausted the budget on MMLU-Pro 11910 and AIME 63. The additional K_M cap on Mac A affected AIME 62, which XL on that Mac also missed. The change in correctness came from MMLU-Pro 6629. Three capped answers consumed 83% of K_M request time on Mac A.

## Running a 95B MoE on one Mac

The [NemoChonk Nano 95B A7B Preview oQ3e MTP checkpoint](https://huggingface.co/mlx-community/NemoChonk-Nano-95B-A7B-Preview-oQ3e-mtp/tree/f5391b326877e7b399250bf833d3970eb7352d98) matched the size and tensor profile of the original lead. Its exact identity with the author's file remains unconfirmed. Each host verified all 19 files locally. [Inferrax](https://github.com/erfanzar/inferrax/tree/73e865941808c9824c820388ad6aa9ae50ac0fb4) used plain generation, MXFP4 shared weights, no prefix entries and a 131,072-token server limit. The native harness requested 65,536. These short prompts do not validate long-context recall. The Low request elicited reasoning, but its exact rendered strength is unknown.

| System | Expert cache (GiB) | Peak swap growth (MiB) | Correct (/54) | Visible (/54) | Decode (tok/s) | First visible (s) | Total (min) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 19 | 878.81 | 48 | 53 | 38.16 | 3.69 | 25.83 |
| Mac B | 19 | 1,628.50 | Stopped | — | — | — | — |
| Mac B | 12 | 0.19 | 48 | 53 | 22.19 | 6.59 | 49.21 |

Mac B stopped after the speed probes when swap growth exceeded 1,536 MiB. Its fresh 12 GiB run completed. Both finished pilots scored 45/50 on strict formatting and failed the same six questions. Both passed three of four HumanEval+ tests, missing case 22, while each Qwen4 configuration passed all four. Both exhausted the token budget on AIME 63. One more correct answer than XL on this small set offers little support for choosing 95B over Qwen4 for code.

The separate generation probes used one warm-up followed by three full answers. On Mac B the median Python rate went from 32.55 tok/s at 19 GiB to 20.60 tok/s at 12 GiB. The explanation went from 37.12 to 21.87 tok/s. The 19 GiB configuration could not sustain the subsequent workload. Keep those timings separate from the scored pilot. The memory budgets differ between the two finished pilots, so their rates cannot establish a hardware difference.

## How the checks were graded

Each of 54 frozen cases earns one point for an accepted answer. The strict count requires the requested format on 50 non-code cases. Four HumanEval+ solutions run against isolated independent tests. Missing answers score zero. The direct trials used temperature zero, at most 32,768 tokens including reasoning and up to 3,600 seconds per case. Time to first generated token, time to first visible content and generated token rate are medians. Visible latency excludes missing answers. Total time sums all requests, including failures. The visible-passage guard applied to both direct panels. No prompts, solutions or hidden checks appear in the evidence. This sample has no calibrated human equivalent.

Native delegation requires a verified child call and a correct final result. Repair requires a real file change, unchanged fixtures and passing visible and independent tests. All eight model and host combinations in the [native table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-native-followup) passed both checks once. End-to-end speed counts provider completion tokens over the full task including tool time.

[Inkling 2 Mini AD-Q4_K](https://huggingface.co/AtomicChat/Inkling-2-Mini-Uncensored-GGUF/tree/2e6b4ff97f7db71b30bf472fb76d7bf66b60f9c8) used [llama.cpp b13683](https://github.com/ggml-org/llama.cpp/tree/d5805a310531ead22814f7be4c148252bb0bcb4b), Q8_0 KV and a 65,536-token slot. Both hosts passed the ticket tool check and the two native tasks. In each short Off control the server still emitted reasoning and exhausted the 32-token diagnostic allowance without visible content. The Off speed probe was ineligible. This was a configuration check. Inkling has no pilot grade in this cohort. A future comparison needs an independently verified reasoning setting and the full budget.

## Source check

At 13:34 UTC on December 24, the [version table](https://marslauncher.github.io/hermes-local-ai-benchmarking/source-watch/) covered 370 sources and 4,530 references. It recorded 21 updates and four unavailable Hub entries. Existing work retained its original pins. [NInfer 0.28.0](https://github.com/ashalliants/ninfer-3090/releases/tag/v0.28.0-rtx3090) changed the default profile behavior. The [Cascade-3 revision](https://huggingface.co/netprojects/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/43f4c8cdeef43868b13768e6d35d8954799f669f) changed the Q5_K_M and Q8_0 file hashes despite unchanged byte counts. Neither change implies a measured gain on these Macs.
