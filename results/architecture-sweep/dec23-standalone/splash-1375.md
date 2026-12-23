# Splash 1.9.1 and Glimmer compact prefill

**The clearest gain is less waiting for a fresh prompt.** With [PR 1375](https://github.com/incoai/splash/pull/1375) enabled, the first visible answer arrived about 10 seconds earlier on both Macs at 16K. The same comparison on a cached 16K prompt saved 0.07 seconds on Mac A and cost 0.07 seconds on Mac B. Generation speed changed little. The stable build remains the reference. The PR is a candidate for workloads with frequent large, uncached inputs.

| Host | Median input (tokens) | Stable first visible (s) | PR disabled (s) | PR enabled (s) | Enabled vs disabled (time saved, %) | Stable → enabled decode (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac A | 1,937 | 4.77 | 4.42 | 3.31 | 25.0 | 109.5 → 111.7 |
| Mac B | 1,937 | 4.32 | 4.19 | 3.17 | 24.4 | 115.3 → 114.2 |
| Mac A | 8,081 | 16.87 | 16.34 | 10.50 | 35.7 | 87.7 → 84.3 |
| Mac B | 8,081 | 16.04 | 15.40 | 9.96 | 35.3 | 92.8 → 91.4 |
| Mac A | 16,271 | 30.69 | 30.26 | 20.34 | 32.8 | 83.1 → 83.7 |
| Mac B | 16,271 | 29.08 | 28.82 | 19.18 | 33.4 | 89.6 → 88.5 |
| Mac A | 32,656 | 67.88 | 67.15 | 44.54 | 33.7 | 57.9 → 58.0 |
| Mac B | 32,656 | 58.66 | 57.40 | 37.79 | 34.2 | 69.5 → 67.8 |

Each timing is the median of three fresh synthetic six-record retrievals on a loaded service. All 144 requests, including the immediate cached repeats, returned all six ordered codes exactly. The disabled and enabled PR arms share one build with a runtime Metal compiler adapter. Their difference isolates the compact INT8 prefill setting. All runs use standalone Muse Glimmer 1.5 30B INT4-Q4_K, DFlash2 with the BF16 assistant, INT8 KV, a 20 GiB budget and a 65,536-token window. Reasoning was verified at Low (strength 8) throughout.

| Host | Build | Pilot correct (graded cases) | Visible replies (total) | Median pilot decode (tok/s) | Hermes coding (s) | Hermes delegated coding (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mac A | Stable | 47/54 | 54/54 | 73.69 | 27.02 | 41.71 |
| Mac A | PR disabled | 46/54 | 54/54 | 72.30 | 26.52 | 42.99 |
| Mac A | PR enabled | 47/54 | 54/54 | 70.97 | 22.92 | 34.60 |
| Mac B | Stable | 45/54 | 53/54 | 85.16 | 23.43 | 47.21 |
| Mac B | PR disabled | 48/54 | 54/54 | 86.16 | 26.98 | 42.68 |
| Mac B | PR enabled | 48/54 | 54/54 | 85.41 | 19.79 | 31.90 |

The direct pilot uses the same 54 cases at temperature zero with 32,768 generated tokens and 3,600 seconds per case. The 50 non-code cases cover MMLU-Pro, ARC Challenge, AIME 2024, GSM8K, integer MATH-500 and single-instruction IFEval subsets. Strict and normalized counts agree. One Mac B stable AIME response reached the cap without visible text and scored incorrect. All four HumanEval+ code answers per arm passed independent tests in the isolated macOS evaluator, bringing each score to 54 graded cases. This is a pilot, and the one to three question differences do not establish a quality advantage.

All six native Hermes runs passed wire verification, structured tool use, inventory coding and delegated dependency work with independent acceptance. Each workflow ran once per arm. Different counts of model calls can affect wall time, so these native results are directional.

Mac A switched to foreground scheduling with throughput and latency tier 0 during the PR-disabled pilot. Its PR-enabled pilot and all three 32K trials followed that change. The other tiers on Mac A and all trials on Mac B finished before the change. The first fresh 32K request with the PR disabled on Mac A overlapped about three seconds of low-priority CPU grading. These measurements cannot establish the effect of scheduling.

[Exact revisions, artifact hashes, matched results and receipt hashes](splash-1375.json) · [Per-request measurements](splash-1375-samples.json)
