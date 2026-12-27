# Qwen4 with DFlash 2 on a single M5 Pro

December 27, 2026 · Mac B · 48 GiB unified memory · direct streaming requests · reasoning off

## oMLX batch throughput

How much finished output arrived per second? The rate includes prompt processing and waiting. It counts all clients together, from the first request to the last completion. Each value is the median of three batches. Positive change means higher throughput relative to 0.8.9.

| Task | Clients (count) | 0.8.9 (tok/s) | 0.8.10.dev1 (tok/s) | Change (%) | 0.8.9 exact (passed/total) | 0.8.10.dev1 exact (passed/total) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 18-function edit | 1 | 72.11 | 56.84 | -21.2% | 3/3 | 3/3 |
| 2K recall | 1 | 31.02 | 28.27 | -8.9% | 3/3 | 3/3 |
| 18-function edit | 4 | 259.01 | 303.03 | +17.0% | 12/12 | 12/12 |
| 2K recall | 4 | 35.58 | 37.18 | +4.5% | 12/12 | 12/12 |
| 32K recall | 1 | 2.68 | 2.62 | -2.2% | 3/3 | 3/3 |

Each exact match requires the entire target after trimming outer whitespace and a normal stop. One or four simultaneous requests ran in each round. [Batch and per-request evidence](../results/architecture-sweep/dec27-omlx-pair.json)

## oMLX request timing

How long did one person wait? First visible measures the delay before readable text. Decode comes from the server for each request. Batch time covers all clients. Times and token counts are medians, so dividing the displayed token counts by the displayed time may differ from the median rate above.

| Task | Clients (count) | oMLX build | Input (tokens) | Output (tokens) | First visible (s) | Decode per request (tok/s) | Batch time (s) | Exact (passed/total) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 18-function edit | 1 | 0.8.9 | 470 | 421 | 0.284 | 75.78 | 5.838 | 3/3 |
| 18-function edit | 1 | 0.8.10.dev1 | 470 | 421 | 0.252 | 60.79 | 7.406 | 3/3 |
| 18-function edit | 4 | 0.8.9 | 488 | 439 | 1.311 | 79.43 | 6.710 | 12/12 |
| 18-function edit | 4 | 0.8.10.dev1 | 488 | 439 | 0.755 | 83.49 | 5.735 | 12/12 |
| 2K recall | 1 | 0.8.9 | 1,821 | 41 | 0.821 | 77.86 | 1.340 | 3/3 |
| 2K recall | 1 | 0.8.10.dev1 | 1,821 | 41 | 0.846 | 67.79 | 1.450 | 3/3 |
| 2K recall | 4 | 0.8.9 | 1,820.5 | 41 | 3.408 | 34.66 | 4.694 | 12/12 |
| 2K recall | 4 | 0.8.10.dev1 | 1,820.5 | 41 | 3.019 | 39.32 | 4.438 | 12/12 |
| 32K recall | 1 | 0.8.9 | 32,540 | 41 | 14.582 | 53.15 | 15.330 | 3/3 |
| 32K recall | 1 | 0.8.10.dev1 | 32,540 | 41 | 14.709 | 36.59 | 15.812 | 3/3 |

Scores measure exact edits and ordered retrieval on synthetic tasks. These probes do not establish general intelligence, unattended agent performance or full context capacity. [Individual timings and hashes](../results/architecture-sweep/dec27-omlx-pair.json)

## Reading the comparison

For a single edit, 0.8.9 finished sooner in all three rounds. The preview delivered 17.0% more total output per second for four simultaneous edits and won two of those three rounds. At 32K the first visible text took about 15 seconds for a roughly 41-token answer. This wait explains why end-to-end throughput is much lower than decode speed. Both versions produced 33 of 33 exact replies, including all 108 requested codes in order.

Memory readings depend on run order. The first build recorded two pressure warnings and up to 1,018 MiB of swap growth. The second recorded no additional growth relative to its own later baseline. Both kept at least 10.7 GiB available. A reversed run is needed to isolate a memory effect.

## Reproduce the comparison

1. Match the [0.8.9](https://github.com/jundot/omlx/releases/tag/v0.8.9) and [0.8.10.dev1](https://github.com/jundot/omlx/releases/tag/v0.8.10.dev1) app releases and disk image SHA-256 values in the evidence file. Use [Duckets MXFP4](https://huggingface.co/Duckets/Qwen4-35B-A3B-MLX-mxfp4/tree/4012a1adbb6e884dc57db00192e4d87d0c387357) with [IncoAI DFlash 2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe). The newer draft card had the same weights.
2. Both stock loaders rejected this checkpoint format. Both test processes used the same compatibility changes for the MXFP4 per-layer embedding reader at group size 32 and full output head in the draft path. A 384-row dequantization check matched exactly on each build. This comparison applies to the adapted pair. The upstream benchmarks used different hardware and quantization.
3. Start fresh with native KV, prefix caching disabled, four slots, a 65,536-token window, at most 32,768 answer tokens, temperature zero, a one-hour timeout and reasoning disabled. Verify the rendered request and the absence of reasoning output. Exclude one short warm-up per build. Run the stable build first, close the worker, then repeat on the preview. Operating system file caches can persist across runs.
4. Use the [fixture generator and result checker](../benchmarks/architecture-sweep/verify-omlx-pair.py). Each round tests an exact rename in 18 functions and six ordered codes in a roughly 2K prompt at one and four clients. Reverse client order in round two. Finish each round with a single six-code recall near 32K. Index zero repeats across client counts, so these are matched observations with some repeated prompts. The 33 scored replies per build are 15 edits and 18 retrievals.
5. Run `python3 -IB benchmarks/architecture-sweep/verify-omlx-pair.py` from the repository root to recreate the prompts and expected answers, check the recorded digests and recompute both tables offline. The script verifies recorded measurements. A new run requires compatible loaders and hardware.

Three rounds within one session per build are exploratory. Repeat with reversed build order and an independent Hermes task panel before changing a default.
