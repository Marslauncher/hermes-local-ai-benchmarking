# Mac B · Qwen4 with Splash 1.9.3

**Splash 1.9.3 returned visible text sooner at all three reasoning settings. Splash 1.9.2 Low still answered the most questions correctly.** At Low, the median wait for text fell from 0.989 to 0.816 seconds. The newer build scored 47/54 versus 48/54 and generated 4,074 more tokens. The full pilot took 46 seconds longer. A quicker first reply can help interactive work even when a batch finishes later.

[Compare releases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-193-compare) · [Inspect 54 grades](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-193-effort-cases) · [Inspect Hermes tasks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-193-effort-tasks) · [1.9.3 measurements](../results/architecture-sweep/dec28-splash-193.json)

## Direct pilot

| Effort | Splash | Correct (/54) | Code (/4) | Blank (/54) | At cap (/54) | Median decode (tok/s) | First generated (s) | First visible (s) | Total (min) | Output (tokens) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | 1.9.1 | 44 | 4 | 0 | 0 | 136.39 | 0.303 | 0.303 | 2.37 | 19,060 |
| Off | 1.9.2 | 46 | 4 | 0 | 0 | 139.72 | 0.305 | 0.305 | 4.56 | 42,947 |
| Off | 1.9.3 | 44 | 3 | 0 | 1 | 140.84 | 0.237 | 0.237 | 5.61 | 51,804 |
| Low | 1.9.1 | 47 | 4 | 2 | 2 | 155.86 | 0.266 | 0.854 | 10.34 | 90,986 |
| Low | 1.9.2 | 48 | 4 | 2 | 2 | 142.20 | 0.300 | 0.989 | 11.40 | 97,497 |
| Low | 1.9.3 | 47 | 4 | 2 | 2 | 141.95 | 0.253 | 0.816 | 12.16 | 101,571 |
| High | 1.9.1 | 47 | 4 | 3 | 3 | 151.59 | 0.312 | 1.293 | 13.49 | 118,592 |
| High | 1.9.2 | 45 | 4 | 2 | 2 | 150.60 | 0.321 | 1.325 | 10.72 | 115,707 |
| High | 1.9.3 | 46 | 4 | 2 | 2 | 147.10 | 0.247 | 1.144 | 10.97 | 93,961 |

Each [pilot](../benchmarks/intelligence/panel-manifest.json) case earns one point for a correct normalized option or numeric answer, a successful instruction check or passing the independent code tests. The four code checks count toward the 54. Strict formatting for the other 50 is reported separately. The seven sampled datasets give a comparison on these questions only. One pass changes the total by 1.85 percentage points.

The first generated token may be reasoning. First visible measures when the user can read text. Both columns show medians. Blank replies count as misses and have no first-visible time. On 1.9.3, Off returned 54 visible answers and failed one of four code tests. Low and High each returned 52 visible answers. Their two blank replies hit the generation limit. Total time includes every request. Output includes reasoning.

## Exact edits and Hermes

| Effort | Splash | Exact edits (/3) | Median edit decode (tok/s) | Hermes passes (/2) | Hermes total (s) | Min available (GiB) | Peak swap growth (MiB) |
|---|---|---:|---:|---:|---:|---:|---:|
| Off | 1.9.1 | 3 | 298.88 | 2 | 36.10 | 14.37 | 0.00 |
| Off | 1.9.2 | 3 | 381.54 | 2 | 32.96 | 8.04 | 0.00 |
| Off | 1.9.3 | 3 | 363.09 | 2 | 32.56 | 8.18 | 0.00 |
| Low | 1.9.1 | 3 | 233.75 | 2 | 51.39 | 14.11 | 0.00 |
| Low | 1.9.2 | 3 | 271.05 | 2 | 37.97 | 8.20 | 0.00 |
| Low | 1.9.3 | 3 | 249.22 | 2 | 38.72 | 8.26 | 0.00 |
| High | 1.9.1 | 3 | 232.05 | 2 | 62.48 | 12.54 | 1.69 |
| High | 1.9.2 | 3 | 262.81 | 2 | 62.18 | 8.80 | 0.82 |
| High | 1.9.3 | 3 | 148.85 | 2 | 55.34 | 7.65 | 0.00 |

All nine 1.9.3 edits matched exactly. All six native Hermes tasks passed. Delegation requires a child call and a correct reply. Code repair requires an implementation change, unmodified fixtures, visible tests and independent acceptance. Hermes time includes tools. The memory figures cover the whole machine. None of these checks adds points to the direct pilot.

## Comparison limits

The same Mac ran each version once per distinct effort on different dates. All runs used Qwen4-35B-A3B UD-Q4_K_XL, DFlash2, oMLX 0.8.9, Hermes 1.0.8 and the same repetition guard. The expert cache used 13 GiB of a 21 GiB budget. The test window was 65,536 tokens. Temperature was zero. Each uncached pilot request allowed 32,768 generated tokens and 3,600 seconds. Native tasks allowed 64 turns and 7,200 seconds. Medium rendered the same inputs as High with and without tools, so only High contributes a score. Off used the engine's none setting.

Only 14 of the 54 Low responses had matching input and output lengths across 1.9.2 and 1.9.3. Tool calls and output sizes also varied. The three edits test a much narrower task than the pilot. The results do not establish repeatability or warrant a change of default.

[1.9.1 fixed-cache control](../results/architecture-sweep/dec26-splash-matched.json) · [1.9.2 control](../results/architecture-sweep/dec25-evening.json) · [Release](https://github.com/incoai/splash/releases/tag/1.9.3) · [Scorecard generator](../benchmarks/intelligence/build-scorecard.py)
