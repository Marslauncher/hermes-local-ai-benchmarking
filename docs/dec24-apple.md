# Local delegation on Apple silicon · December 24

Two independent M5 Pro Macs with 48 GiB of unified memory ran the same software. No inference was split between machines. See [all measurements, case results and run fingerprints](../results/architecture-sweep/dec24-apple.json) and the [sortable comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-splash-pilot).

## What worked in Hermes

Both Macs completed actual delegation and code repair with [Qwen4-35B-A3B UD-Q4_K_XL](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL), [DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe), [oMLX 0.8.9](https://github.com/jundot/omlx/blob/v0.8.9/docs/Splash.md) and [Splash 1.9.1](https://github.com/incoai/splash/tree/1.9.1). Splash served the GGUF externally. Each used a 21 GiB expert budget, INT8 KV, one active request, a 65,536-token window and Low reasoning. The requests and engine logs agreed on Low. We did not independently inspect the rendered prompt.

| Hermes task | Mac A wall (s) | Mac B wall (s) | Mac A decode (tok/s) | Mac B decode (tok/s) |
|---|---:|---:|---:|---:|
| Delegate a read and report the result | 17.98 | 14.97 | 124.80 | 110.90 |
| Repair inventory code and pass independent tests | 27.44 | 42.35 | 135.26 | 131.74 |

Delegation required evidence of a child model call and a correct final answer. Repair required an implementation change, untouched fixtures and passing visible and independent tests. The code repair took almost 15 seconds longer on Mac B despite similar decode rates. For delegation, compare the time to a correct result. Decode excludes tool and prompt time and includes reasoning. Each native task ran once per system.

## Accuracy under Low reasoning

The [pilot](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-splash-pilot) has 54 selected problems. Each correct answer earns one point. The four HumanEval+ solutions must pass isolated tests. The strict score additionally checks requested formats on the 50 non-code items. A missing final answer earns zero. A score here describes this sample only. It has no IQ, profession or population equivalent.

| System | Expert budget (GiB) | Correct (/54) | Strict non-code (/50) | Median decode (tok/s) | Sum of request times (s) | Warning samples / checks | Minimum available (GiB) | Swap growth (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 21 | 47 | 41 | 153.84 | 592.32 | 0/312 | 7.49 | 0 |
| Mac B | 21 | 47 | 40 | 148.77 | 611.51 | 310/321 | 7.74 | 0 |
| Mac B | 18 | 47 | 41 | 127.60 | 777.08 | 0/408 | 7.88 | 0 |

On Mac B the 21 GiB run decoded 16.6% faster and used 21.3% less total request time than the 18 GiB run. Every explicit pass/fail grade agreed, while strict format compliance fell by one. The two runs use different expert budgets, so the timing difference cannot be attributed to the warning policy alone. Consecutive warning samples may belong to one event.

All three runs finished with 52 visible answers. MMLU-Pro 11910 and AIME 2024 case 63 reached the 32,768-token limit without a visible answer. They consumed 74.4% of measured request time on Mac A and 70.4% on Mac B at 21 GiB. The equal scores hide different misses. Mac A passed 4/6 AIME and 8/8 instruction checks. Mac B passed 5/6 and 7/8 respectively. Both passed all four code checks. The two Macs agreed on 52 of the 54 pass/fail grades at 21 GiB.

### How memory warnings affected the run

The earlier guard stopped an attempt at 21 GiB on Mac B. The revised test runner records ordinary warnings. It stops below 4 GiB estimated available for 30 continuous seconds, below 2 GiB immediately, on critical pressure, on swap growth above 1,536 MiB or on serious thermal pressure. A recovery to at least 4 GiB resets the timer. Admission still requires a free machine and normal conditions. This change affects benchmark runs only.

The separate Hermes run on Mac B recorded 33 warning samples over 66.8 seconds with a minimum of 7.99 GiB available and zero swap growth. A separate simulated 1,200-second warning sequence tested the timer and safety limits. These observations do not guarantee that future models will fit.

## Throughput on short outputs

| Serving stack | Mac A Python (tok/s) | Mac B Python (tok/s) | Mac A explanation (tok/s) | Mac B explanation (tok/s) |
|---|---:|---:|---:|---:|
| oMLX and Splash, Q4_K_XL with DFlash2 | 206.12 | 212.12 | 102.62 | 104.17 |
| Inferrax, experimental affine copy | 86.81 | 107.39 | 73.88 | 107.73 |
| Inferrax, same copy with DFlash2 | 121.91 | 171.73 | 73.77 | 122.16 |

Reasoning was off. The prompts asked for a Python shortest-path function and an explanation of laptop latency. Each row uses a warm-up and the median of three 128-token, zero-prefix-hit streams. Decode divides generated tokens after the first by the interval between first and last visible content. These capped fragments test speed. They received no quality scores. The methods use different weights and background file transfers occurred. Only the paired Inferrax rows on each device isolate the draft change.

[Inferrax](https://github.com/erfanzar/inferrax/blob/73e865941808c9824c820388ad6aa9ae50ac0fb4/BENCHMARKS.md) failed to consume the original [MXFP4 weights](https://huggingface.co/Duckets/Qwen4-35B-A3B-MLX-mxfp4/tree/4012a1adbb6e884dc57db00192e4d87d0c387357) on both Macs. A [diagnostic row-reader change](../benchmarks/architecture-sweep/inferrax-mxfp4.patch) exposed a second unsupported U32 projection. The timings above use the stock binary on an independently converted 4-bit affine copy with groups of 64. Its sampled relative weight error was 9.54%. Matching answer hashes for the two short controls and eight streams across all four Inferrax runs verify agreement only for the derived copy. Preserve the original weights for deployment.

## Neural Engine, GPU and CPU

[Apple’s M5 MLX measurements](https://machinelearning.apple.com/research/exploring-llms-mlx-m5) and [developer talk](https://developer.apple.com/videos/play/tech-talks/111432/) discuss accelerators inside the GPU. We measured the separate Neural Engine path with [Core ML CPU and Neural Engine](https://developer.apple.com/documentation/coreml/mlcomputeunits/cpuandneuralengine) and inspected each operation’s [compute plan](https://developer.apple.com/documentation/coreml/mlcomputeplan-1w21n).

One Qwen4 expert used FP16 weights from layer 0, expert 0. The test performed gate and up projections from 2,048 to 512 dimensions, SiLU and multiplication, and a down projection to 2,048. Input positions used fixed synthetic values. Median latency follows warm-up. All relative L2 errors versus the FP32 reference were below 1%.

| System | Positions (count) | CPU (µs) | CPU + ANE (µs) | Preferred device | CPU + GPU (µs) | MLX GPU (µs) |
|---|---:|---:|---:|---|---:|---:|
| Mac A | 1 | 43.92 | 57.54 | CPU | 42.92 | 187.08 |
| Mac B | 1 | 42.54 | 60.12 | CPU | 42.13 | 199.60 |
| Mac A | 128 | 249.50 | 166.04 | ANE | 309.21 | 266.79 |
| Mac B | 128 | 245.83 | 172.13 | ANE | 286.96 | 264.38 |
| Mac A | 512 | 903.88 | 359.29 | ANE | 529.12 | 315.29 |
| Mac B | 512 | 870.27 | 366.75 | ANE | 470.13 | 314.71 |

At 128 positions, the CPU + ANE configuration had lower median latency than CPU or MLX. At 512 positions, MLX was fastest among those three. At one position the CPU + ANE plan preferred CPU. The ANE power counter read zero throughout, so hardware execution could not be independently confirmed. These results exclude expert routing, attention and text generation. They motivate a prefill test and provide no whole-model tokens-per-second estimate.

## Sushi and Warpgrid

[The Sushi preview](https://github.com/beamivalice/sushi/releases/tag/v2.0.0-preview1) advertises lower error with a symmetric KV cache. We ran its two Metal write kernels on three fixtures at 128 and 4,096 rows with 256 components, five warm-ups and 100 measurements per case. The fixtures used normal values, outliers and Qwen projection outputs as a proxy. They contain no recorded attention cache. Symmetric groups of 16 used 9 bits per component including metadata versus 8.5 for affine groups of 64. Mean squared error fell 24.4–28.6%. Only one of six median writes on each Mac was faster. The [per-fixture table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-sushi) separates reconstruction error from runtime.

[Warpgrid v0.11.0](https://github.com/cglab-public/warpgrid/releases/tag/v0.11.0) passed 100 distinct host checks on each Mac across Qwen4, Glimmer, Inkling, EXL3 and NemoChonk. Both stock source builds failed Metal initialization because two shader constants shared index zero. A [separate patch](../benchmarks/architecture-sweep/warpgrid-v0.11.0-metal4.patch) moved the Glimmer constant and bindings to index one and enabled Metal 4 when supported. Both patched builds passed 84/84 Metal checks with identical test output. These are kernel checks only. The separate distributed Ethernet claim remains unmeasured.

## Source checks

[RoundtableSpace](https://x.com/RoundtableSpace/status/2135937256821309453) and [petercat721](https://x.com/petercat721/status/2136048439347548185) refer to the same Inferrax experiment on an M5 Max. [The oMLX post](https://x.com/gen_z_mind/status/2136051071781105684) uses Q4_K_M, a different quantization from the completed XL results above. [KurodaTech](https://x.com/KurodaTech/status/2135801863987708210) points to [MLX training gradients](https://github.com/ml-explore/mlx/pull/5214). That change does not establish an inference gain on these Macs. [Beamsters](https://x.com/Beamsters1/status/2136033332442136598) and [TeksEdge](https://x.com/TeksEdge/status/2135827794869542919) motivated the two implementation checks above. [Nanoattention](https://github.com/justrach/nanoattention) and [the Bienenelfe report](https://x.com/1101hati/status/2136054648595251677) require separate generation tests.
