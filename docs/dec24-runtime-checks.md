# Which changes helped local delegation?

[Compare reasoning](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/ninfer-effort) · [Inspect the seven Hermes grades](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/ninfer-hermes) · [Compare the same 54 cases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/ninfer-cases) · [Neural Engine](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-nanoattention-glimmer) · [Versions, timings and rubric checks](../results/architecture-sweep/dec24-runtime-checks.json)

The December 24 trials support keeping the current defaults. Qwen4 completed all 14 Windows Hermes tasks, with points lost on troubleshooting and printable geometry. In short direct tests, moving from Off to High took about four extra minutes per PC. It earned one extra correct answer on B and tied on A. On the Macs, adding the Neural Engine reduced prompt processing time on Glimmer. Generating the response took about as long either way.

## RTX 3090 · NInfer 0.28.0

Both PCs ran the same [WarlaxZ Qwen4 UD-IQ4_XS target with MTP](https://huggingface.co/WarlaxZ/Qwen4-35B-A3B-UD-IQ4_XS-NInfer-3090/tree/59e7a57e4b55d0f663fd9ba2d1c8da4e42a98f8f) with [RadixArk DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8) on the [0.28.0 release](https://github.com/ashalliants/ninfer-3090/releases/tag/v0.28.0-rtx3090). The released server reports source 27a293c32, which shares its Git tree with release 50f74e709. CUDA graphs were enabled. One slot used a 64,000-token context, INT8 KV, a 1,024-token prefill chunk, seven draft positions and a 4 GiB host prefix cache. Scored direct requests recorded zero cached tokens.

| System | Effort | Correct (/54) | Code (/4) | Blank (/54) | Median first visible (s) | Sustained decode (tok/s) | Total request time (min) |
|---|---|---:|---:|---:|---:|---:|---:|
| Windows 3090 A | Off | 46 | 4 | 0 | 0.093 | 311.33 | 1.93 |
| Windows 3090 A | Low | 46 | 3 | 2 | 0.367 | 298.75 | 5.48 |
| Windows 3090 A | High | 46 | 4 | 2 | 0.511 | 314.79 | 6.00 |
| Windows 3090 B | Off | 45 | 3 | 0 | 0.119 | 242.56 | 1.76 |
| Windows 3090 B | Low | 45 | 3 | 1 | 0.489 | 228.11 | 6.24 |
| Windows 3090 B | High | 46 | 4 | 1 | 0.608 | 236.36 | 5.74 |

The [fixed pilot](../benchmarks/intelligence/panel-manifest.json) has 54 selected cases. Each contributes one point, including four programs checked in an isolated evaluator. The strict total combines exact-format passes on 50 responses and the same four program grades. The normalized total allows the defined numeric or option extraction. Six blanks reached the generation cap and count as misses. Separate engine loop interventions affected six other responses. The case table labels those interventions, including one answer that passed the original rubric. Reported reasoning-token counts and the server logs differ by 46 tokens on each of three panels with interventions. Both counts are preserved.

Each effort used temperature zero, up to 32,768 generated tokens including reasoning and 3,600 seconds per question. [Medium aliases High](https://github.com/ashalliants/ninfer-3090/blob/50f74e7091de886c1b8932885dec08a8c25c620e/docs/serving.md#L2036-L2051). There are six independent panels and 324 scored cases. The sustained rate divides all generated tokens by the sum of provider decode durations. Median speed gives each request equal weight. The first-visible median excludes missing answers. Elapsed request totals include unsuccessful attempts. [Three short code probes per size](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/ninfer-code-probes) are separate from the accuracy pilot.

### Why the two machines differ

[Memory placement](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/ninfer-placement) changed during recovery. Windows A requested 1,024 MiB of GPU headroom and kept 9,452 experts in VRAM and 788 in host memory. Windows B initially stopped at 510 MiB free, below its 512 MiB floor, before answering a question. A new run reserved 2,048 MiB, kept 8,824 experts in VRAM and 1,416 in host memory, and disabled INT8 hyper-connection mixing automatically. A file-backed n-gram component alone provides no evidence of physical SSD expert reads. Neither PC qualified as GPU-only or CPU-only. A separate attempt to reproduce the 2,048 MiB setting on A stopped before inference when background GPU activity exceeded the 12% admission threshold. It has no score.

Relative to the [0.27.0 control](../results/architecture-sweep/dec23-standalone/windows.json), A kept the same reserve and returned identical final text on all 162 cases. Its largest increase in sustained decode was 2.54% at High. On B, 55 of 162 final answers matched and scores fell by one on Off and Low. Changes in memory placement and mixing prevent attribution to the runtime or to host memory speed. Each trial ran once. No new speed record qualifies.

### Native Hermes · Low

[Hermes](https://github.com/NousResearch/hermes-agent/tree/c080d3496615cbee89c848b52b0157eb52354ed4) allowed up to 64 turns and 7,200 seconds per workflow. All 199 provider calls verified Low. Each of seven tasks earns 100 points from explicit functional checks. Open the scoring criteria in the [task table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/ninfer-hermes) for earned and possible points. The tests used synthetic inputs, an offline search exercise, an isolated coding evaluator and offline browser tests. Actual model answers and hidden reference tests stay private.

Both systems earned full marks on coding, delegation, search, SVG illustration and dashboard development. Each lost five points for unnecessary network or driver changes and 2.5 on support geometry. B also lost four points for incomplete causal evidence. A earned 692.5/700 in 955.10 seconds. B earned 688.5/700 in 938.08 seconds. Six illustration calls on A and 14 on B had less than the full 32,768-token reserve. The illustration grades count, but their speeds are excluded from matched claims. The project rubric measures this task set only.

## Apple Silicon runtime checks

Both 48 GiB M5 Pro Macs ran independently. The [measurement file](../results/architecture-sweep/dec24-runtime-checks.json) records individual timings, checks and revisions. These runs cover eight native Hermes tasks, four two-turn tool checks, eight short reasoning controls, 80 direct Inferrax requests and 12 Nanoattention trials. They add no 54-question pilot scores.

### Native Hermes and reasoning controls

[AtomicChat Qwen4 Uncensored AD-Q4_K_M](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/tree/e2b8f44da7572a0aab765d53989773b6e73eac43) and [Gemma 4 31B Heretic Q4_K_M](https://huggingface.co/mradermacher/gemma-4-31B-it-heretic-GGUF/tree/e7af550f408ef0d55644cd0bf65a188c738c6104) used [llama.cpp b13683](https://github.com/ggml-org/llama.cpp/releases/tag/b13683), 65,536 tokens of context and Low requested in Hermes. AtomicChat used an F16 cache without Flash Attention. Two earlier launches per Mac stopped before inference because the logs did not confirm lazy embedding reads. More detailed logging confirmed them. Gemma used Q8_0 with Flash Attention.

Both models passed delegation and code repair once per Mac. Delegation required a verified child call and correct reply. Repair required an edit, preserved fixtures, no extra files and passing visible and independent tests. Each model also passed a separate two-turn tool check. Decode divides output tokens by generation time across calls. End-to-end rates use elapsed task time including tools.

The server had reasoning enabled. Two direct requests asked for Off and required an exact short identifier or arithmetic answer with no reasoning stream. AtomicChat answered both correctly while reasoning. Gemma exhausted both 32-token budgets before visible text. Both therefore skipped the 128-token Off speed trial. Low rendered distinctly for AtomicChat, while Gemma rendered all four settings alike. The actual native reasoning strength remains unverified. The temporary Gemma and AtomicChat weights were removed from both Macs after evidence verification.

### Inferrax and DFlash2

[Inferrax](https://github.com/erfanzar/inferrax/tree/73e865941808c9824c820388ad6aa9ae50ac0fb4) used the [derived affine 4-bit Qwen4 copy](dec24-apple.md) with groups of 64, a 16 GiB expert cache, 65,536 tokens of context, temperature zero, reasoning Off and prefix caching disabled. The draft was [DFlash2 MXFP4](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe). The derived target had 9.54% sampled relative weight error. The percentage describes weight conversion error. Answer accuracy needs separate testing.

Each Mac ran plain then draft and later reversed the order. Each launch passed two short controls, then ran one warm-up and three timed streams per workload. The Python and chat inputs were 62 and 63 tokens. All streams stopped at 128 output tokens. Decode uses 127 intervals between the first and last visible chunks. End-to-end uses all 128 tokens over request time. Matched output hashes agreed across modes, orders and Macs. Python median decode gained 24.2–62.0% across pairs. Chat changed by −28.8% to +13.4%. These prompts test speed and repeatability. Finished code and native workflows need separate checks.

### Nanoattention and Muse Glimmer

[Nanoattention v0.3.91](https://github.com/justrach/nanoattention/tree/2b1311744eb85564013780fbeaa6c3e253bd0bd4) ran [Muse Glimmer 1.5 INT4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/tree/a40eef960bfbb0afd41ced4ba1fc168f46d968bf) without a draft, using a 4,096-token context and 256-token output limit. Each Mac ran three GPU-only trials and three mixed GPU and Neural Engine trials in complementary order. Every run used the same 1,368-token input and generated 245 tokens. Decode uses 244 generation intervals.

Mixed execution saved 1.19 seconds of median prompt processing on Mac A and 1.13 seconds on Mac B. Initial Neural Engine setup alone took 30.83 and 35.82 seconds respectively. Decode changed by only 0.02 tok/s on either Mac. All 12 outputs matched each other and contained the six requested records in order. Each had 11 lines, so zero met the six-line-only requirement.
