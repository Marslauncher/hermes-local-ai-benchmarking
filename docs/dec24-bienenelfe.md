# Low reasoning on two M5 Pro Macs

Both Macs ran the two models on the same 54 questions at temperature zero and a 65,536-token context. The cap was 32,768 generated tokens per answer. Each accepted answer earns one point. Strict scoring also checks format on the 50 non-code cases. The four coding questions require passing independent tests. This is a small selected sample. A one-answer lead merits a follow-up on fresh questions.

Bienenelfe Mini scored one more correct answer on each Mac. It produced a visible answer on every question and finished the pilot sooner, even with lower median decode. Qwen4 finished the independent repair faster on Mac A. One run per task cannot establish a reliable lead.

The score and median decode columns come from direct API requests. The last two columns are separate native Hermes tasks. Decode includes reasoning and excludes prompt processing. Elapsed time sums individual requests. It includes prompt processing. Different tokenizers and serving stacks affect rate comparisons.

| Mac | Model and runtime | Correct (/54) | Strict non-code (/50) | Visible (/54) | Median decode (tok/s) | Elapsed (min) | Delegation (s) | Repair (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | Qwen4 XL · oMLX + Splash | 47 | 41 | 52 | 153.84 | 9.87 | 17.98 | 27.44 |
| Mac A | Bienenelfe Mini · llama.cpp | 48 | 42 | 54 | 143.79 | 8.73 | 15.90 | 40.52 |
| Mac B | Qwen4 XL · oMLX + Splash | 47 | 40 | 52 | 148.77 | 10.19 | 14.97 | 42.35 |
| Mac B | Bienenelfe Mini · llama.cpp | 48 | 42 | 54 | 146.64 | 8.57 | 14.39 | 38.38 |

## Correct answers by test

| Test | Mac A Qwen4 | Mac A Bienenelfe | Mac B Qwen4 | Mac B Bienenelfe |
|---|---:|---:|---:|---:|
| aime-2024 | 4/6 | 4/6 | 5/6 | 4/6 |
| arc-challenge | 8/8 | 8/8 | 8/8 | 8/8 |
| gsm8k | 8/8 | 8/8 | 8/8 | 8/8 |
| humaneval-plus | 4/4 | 4/4 | 4/4 | 4/4 |
| ifeval-strict-subset | 8/8 | 8/8 | 7/8 | 8/8 |
| math-500-integer | 6/6 | 6/6 | 6/6 | 6/6 |
| mmlu-pro | 9/14 | 10/14 | 9/14 | 10/14 |

## Questions with different outcomes

| Mac | Test | Case | Correct model | Other outcome |
|---|---|---|---|---|
| Mac A | mmlu-pro | 11910 | Bienenelfe | Missing visible answer |
| Mac B | mmlu-pro | 11910 | Bienenelfe | Missing visible answer |
| Mac B | aime-2024 | 62 | Qwen4 | Rejected answer |
| Mac B | ifeval-strict-subset | 2662 | Bienenelfe | Rejected answer |

On both Macs Bienenelfe returned 133 for 17 × 19 with reasoning disabled. Low reasoning returned 323 on both. The original speed qualification remains failed. The Low pilot is a distinct diagnostic. Both models passed the two native Hermes tasks on both devices.

[Qwen4 pilot and methodology](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-splash-pilot) · [Bienenelfe checkpoint](https://huggingface.co/Aleph-Alpha/Bienenelfe-Mini-GGUF/blob/0786ea75f40cceaf684456b03259fe507ee6b9cd/Bienenelfe-Mini-Q4_K_M.gguf) · [llama.cpp build](https://github.com/ggml-org/llama.cpp/releases/tag/b13683)


[Per-question Bienenelfe measurements](../results/architecture-sweep/dec24-bienenelfe.json) · [Qwen4 measurements](../results/architecture-sweep/dec24-apple.json) · [Sortable timings](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-bienenelfe-low)
