# Standalone inference testing report

December 9–10, 2026 Central · Mac A and Mac B · Apple M5 Pro with 48 GiB unified memory per Mac

**Splash 1.8.0 with Qwen4-35B-A3B and the Inco DFlash 2 draft led the matched Mac A comparison.** It decoded at **212.01–232.73 tok/s** across three input sizes, reached the first token in **3.54 s** at 9,722 input tokens, and recovered the expected code at **61,800 input tokens**. Its native Hermes test completed delegation in **16.19 s** and passed an independently checked repository edit in **15.25 s**. Those last two timings are one fixture run each. The historical tables below distinguish performance experiments from production verification and from the two-Mac transport controls. [Matched benchmark results](../results/qwen-stack/splash-dflash2-retry.json) · [Mac A extended validation](../results/qwen-stack/splash-dflash2-validation.json) · [Dual-Mac experiments](dual-mac-optimization-research.md)

## Model and runtime inventory

| Model or configuration | Checkpoint and engine | Hosts with recorded measurements | Workload and status |
|---|---|---|---|
| Nanbeige4.3-33B | 6-bit MLX, revision `8fc9935b9d1960b625145d6477ed816424bceb2f`, MLX 0.32.4 and MLX-LM 0.32.2, 26.93 GB on disk | Both Macs | Historical API, context recall and native delegation. Mac A also ran the coding fixture. Copies subsequently moved to Trash. |
| Ornith 1.5 35B-A3B | 4-bit MLX, revision `19504d912fa8fc7622bf6b1de3db5d5d890b1f02`, MLX 0.32.4 and MLX-LM 0.32.2, about 19.53 GB on disk | Both Macs | Cold-prefix throughput, extended recall, tool calls, native delegation and coding. |
| Qwen4-35B-A3B, speculation off and MTP2 | Unsloth split `UD-Q4_K_XL` GGUF, revision `3260a77d6f04ad2a5b227b1915b6a1d148140fad`, 36.24 GB in two shards, upstream llama.cpp b13104 with Metal | Both Macs | Cold-prefix throughput, extended recall, tool calls, native delegation and coding. |
| Qwen4 MTP2, MTP3 and MTP4 tuning | Same target and llama.cpp b13104, draft depth varied | Mac B | Cold and warm prompts on each draft depth. Separate cold saturation and Hermes suite on MTP4. |
| Qwen4 upstream MTP4 and Unsloth MTP4 | Same target, upstream b13104 versus Unsloth `b13121-mix-3cb2ae4`, runtime commit `274bb18ba` | Mac A | Matched three-size throughput and structured API calls. |
| Qwen4 on Unsloth DFlash 2 | Same target, Unsloth b13121 mix, official 240.36 MB `Q4_K_M` sidecar, depth seven | Mac A | Matched comparison, extended recall, tool round trip, native delegation and coding. |
| Qwen4 on Splash DFlash 2 | Same target, Splash 1.8.0 Apple Silicon, Inco BF16 draft at `c5a9152602aa9af9165e518f1df3aa09688217fe`, 790.33 MB of draft weights | Mac A | Matched comparison, extended recall, tool round trip, native delegation and coding. |
| Inkling 2 Mini with greedy, bundled DSpark and Inco DFlash 2 | Thinking Machines revision `fcd43a4241eb71e9f56f5f4d4bb125438cc613d9`, `mlx-dspark` 0.21.4 and MLX 0.32.5. The external Inco draft at `4f9088ea66c21f2b99ed657d1941c306b03e84d2` is 989.98 MB | Mac A | Native short-form chat, code and math throughput. |
| Laya multilingual routing | `laya-mlx` 0.12.0, GPU, checkpoint `f2b4faf51023039425946074e2cf1361d2db11d5` | Mac A | Closed-label classification accuracy and warmed latency. |
| Rapid-MLX and Merc | Rapid-MLX 1.1.7 CLI, Merc source `5ee41ef9b55a1d4e90a1a2e1b3fb788919b847a4` | Mac A | Runtime and CLI checks. No local inference rates in this report. |

GB and MB in the inventory are decimal file sizes. Memory capacity and the recommended Metal working set use GiB. Initial checkpoint checks verified SHA-256 across both Macs for 12 files and 55,768,597,274 bytes of the Ornith 35B and Qwen GGUF payloads. [Initial checkpoint records](../results/standalone-moe-benchmarks.json) · [Mac A checksum manifest](../results/moe-checksums.json) · [Nanbeige and paired checksum manifest](../results/model-checksums.json) · [New runtime and sidecar provenance](single-mac-optimization-research.md)

## Methodology and acceptance criteria

1. **Hardware and isolation.** Each standalone server ran directly on one Mac and served its own loopback listener. The initial suite ran one model and one request at a time and took macOS memory pressure and swap snapshots around the model checks. The Nanbeige Mac A control shared disk and network activity with model downloads. The later matched Qwen comparison used Mac A, launched each serving stack separately, and kept the two main GGUF shards, model alias, prompt sizes and output cap fixed. The later suites used throwaway Hermes homes so existing settings and gateway identities were outside the experiment.
2. **Replay input.** The standard API suite warmed each engine with a short `OK` request before timing. It built Python repository fixtures using 8, 65 and 230 repeated functions, put a unique label near the start to prevent reuse across requests, and requested up to 128 output tokens. There were two reported runs per size. The matched Qwen suite used 14, 65 and 230 functions and fixed text, yielding **649 / 2,791 / 9,722 input tokens** and exactly 128 output tokens for all 24 timed prompts. Distinct prompts were sent with temperature 0, seed 321 and thinking off. The llama.cpp runs in this comparison reported 13 cached tokens per request. Splash reported zero.
3. **Timing.** First-token latency is measured from the client request to the first nonempty streamed content or reasoning delta. A request is complete when `[DONE]` arrives and usage includes a nonempty completion. Total request time includes streaming through that marker. Decode rate is `(completion tokens − 1) ÷ (last delta time − first delta time)` and excludes the first-token wait. The standard harness accepts samples of at least 32 completion tokens for sustained decode. Prefill rate comes from server timing or measured prefill progress where the engine provides it. Each metric in the tables is a separate median, so dividing any two median columns does not reproduce the median rate.
4. **Context and model verification.** The API must publish the expected model, and the Hermes validation checks a 65,536-token endpoint context. MLX and Splash announce context in `/v1/models`. The llama.cpp-specific historical probe uses `/props` when its model list lacks the window. The regular needle prompt asks the model to return a generated marker that appeared before a long block of code. The extended fixture uses 1,470 functions, accepts only a successful exact-marker retrieval with at least 50,000 measured input tokens, and captured about 61,800 tokens on the qualifying configurations. This tests retrieval at that input size and configured window with a short answer.
5. **Tool round trip and native delegation.** The API smoke test requests one structured tool call, checks the tool name and argument JSON, returns a known value in the correctly linked tool result, and checks that the model repeats the value. Native Hermes tests run with the configured model and assert a successful primary file-tool result, a successful delegate result containing the worker value, and a final answer containing both exact values. The matched streaming comparison also used a one-call API check. Round-trip and native results are recorded separately below.
6. **Coding.** Each run received a fresh `stock_totals` fixture and a visible unittest. The model used Hermes file and terminal tools to normalize SKUs, total repeated signed quantities and ignore malformed rows. The harness then independently reran the visible test and additional cases for empty input, bad rows, malformed fields, invalid integers, signed quantities and zero totals. It checked that the supplied test file was unmodified. Times include the native agent session and in the benchmark suite the independent verification. Each coding time represents one passing run on that particular fixture.
7. **Engine settings.** The historical MLX server used one decode and prompt slot, 512-token prefill chunks, a single cached prompt with a 4 GiB cache budget, and quantized KV starting at 1,024 tokens. Its KV setting was 4-bit for Nanbeige and 8-bit for Ornith 35B. The historical llama.cpp server used a 65,536-token context, one slot, all GPU layers, Flash Attention, `q8_0` K/V, Jinja and Metal. The matched Qwen suite used these llama.cpp settings except for the explicitly pinned draft and avoided timing installation or startup. Splash used `--max-context 64K`, int8 KV, a 4 GB disk cache cap, offline mode, and the BF16 DFlash 2 draft. The Inco stack comparison includes engine, draft, cache and streaming differences.

Use the [standard benchmark source](../scripts/mac-ai-bench.py), [historical server and tool-call harness](../scripts/mac-local-ai.sh), [matched Qwen benchmark](../benchmarks/bench-qwen.py) and [standalone setup guide](mac-local-ai-setup.md) to repeat the workload. For archival replays, select only the models installed on the Mac and use a fresh report path. Historical suites require their corresponding engine and checkpoint. Reruns should record runtime version, model and draft hashes, cache counts, input and output size, number of requests, context cap, tool/delegation status and raw samples. Avoid comparing warmed short-form workloads with cold extended-context runs as if they had the same prefill cost.

## Historical standalone API results

Each cell is **short / medium / long**. Input is actual median token count, which varies with tokenizer and template. First-token latency and total time are seconds, and prefill and decode rates are tokens per second. All runs below had two samples per size and 128 output tokens per sample.

| Host and configuration | Input tokens | First token | Prefill | Decode | Total request |
|---|---:|---:|---:|---:|---:|
| Mac A · Nanbeige initial | 490 / 3,226 / 11,148 | 1.587 / 10.072 / 44.791 | 296.11 / 318.51 / 248.81 | 9.50 / 9.34 / 8.98 | 14.959 / 23.678 / 58.942 |
| Mac B · Nanbeige initial | 490.5 / 3,225.5 / 11,147.5 | 1.568 / 10.680 / 48.579 | 300.26 / 300.56 / 229.43 | 9.05 / 8.99 / 8.40 | 15.608 / 24.822 / 63.717 |
| Mac A · Nanbeige repeat in MoE suite | 490.5 / 3,228 / 11,147.5 | 1.550 / 10.393 / 46.221 | 303.50 / 308.84 / 241.19 | 9.60 / 9.01 / 8.42 | 14.789 / 24.483 / 61.316 |
| Mac A · Ornith 35B | 419 / 2,813 / 9,743.5 | 0.239 / 1.374 / 5.052 | 1,806.76 / 2,065.31 / 1,949.09 | 86.08 / 78.52 / 71.37 | 1.716 / 2.992 / 6.832 |
| Mac B · Ornith 35B | 420 / 2,813 / 9,742.5 | 0.242 / 1.402 / 5.039 | 1,789.61 / 2,025.60 / 1,953.87 | 85.58 / 78.35 / 68.35 | 1.727 / 3.023 / 6.899 |
| Mac A · Qwen4 MTP off | 432 / 2,823 / 9,755.5 | 0.397 / 2.703 / 9.654 | 1,065.42 / 1,042.46 / 1,010.40 | 54.84 / 54.28 / 54.06 | 2.713 / 5.043 / 12.003 |
| Mac B · Qwen4 MTP off | 431 / 2,825.5 / 9,754.5 | 0.406 / 2.669 / 9.485 | 1,041.11 / 1,057.18 / 1,029.95 | 53.86 / 54.23 / 54.15 | 2.765 / 5.011 / 11.831 |
| Mac A · Qwen4 MTP2 | 431 / 2,822.5 / 9,757 | 0.417 / 2.893 / 10.459 | 1,011.95 / 974.06 / 932.84 | 91.42 / 88.30 / 87.44 | 1.807 / 4.332 / 11.911 |
| Mac B · Qwen4 MTP2 | 430.5 / 2,824 / 9,755 | 0.443 / 2.795 / 10.146 | 960.40 / 1,008.80 / 961.42 | 90.36 / 89.48 / 87.29 | 1.849 / 4.215 / 11.602 |
| Mac B · Qwen4 MTP4 cold validation | 431 / 2,820 / 9,754.5 | 0.423 / 2.828 / 10.397 | 998.25 / 995.31 / 938.36 | 103.15 / 99.60 / 99.33 | 1.655 / 4.104 / 11.677 |

Ornith 35B had the lowest total request time among the initial non-Splash long-prompt runs. Qwen MTP2 improved decode by about 61–68% across the matched host and size comparisons with speculation off. At the longest prompt, prefill accounted for most request time and the improvement in total request time was small. Both observations cover this fixture, hardware and runtime. [Mac A initial Nanbeige evidence](../results/primary-baseline.json) · [Mac B initial Nanbeige evidence](../results/worker-baseline.json) · [Two-host MoE and draft-off evidence](../results/standalone-moe-benchmarks.json)

### Historical functionality on the same endpoints

API tool means arithmetic, structured call including argument validation, and tool-result round trip. Recall values are actual input tokens where the hidden identifier was recovered. Delegation and coding are elapsed seconds. Coding passes include both the visible and independent checks. The separate native `mac-ai-moe` and `mac-ai-qwen4` profile spot checks passed on both Macs in the original deployment. [Per-run functionality and installed profiles](../results/standalone-moe-benchmarks.json)

| Host and configuration | API tool round trip | Standard recall | Extended recall, first token | Native delegation | Independent coding | Drafts accepted / proposed |
|---|---|---:|---|---|---|---:|
| Mac A · Nanbeige initial | Pass, 17.97 s | 11,115 | — | Pass, 198.90 s | — | — |
| Mac B · Nanbeige initial | Pass, 19.86 s | 11,116 | — | Pass, 222.70 s | — | — |
| Mac A · Nanbeige repeat | Pass, 17.99 s | 11,114 | — | Pass, 276.64 s | Pass, 386.75 s | — |
| Mac A · Ornith 35B | Pass, 3.37 s | 9,710 | 61,791, 51.585 s | Pass, 24.88 s | Pass, 30.56 s | — |
| Mac B · Ornith 35B | Pass, 3.95 s | 9,712 | 61,791, 51.796 s | Pass, 30.19 s | Pass, 33.64 s | — |
| Mac A · Qwen4 MTP off | Pass, 3.47 s | 9,723 | 61,803, 65.200 s | Pass, 24.46 s | Pass, 22.27 s | 0 / 0 |
| Mac B · Qwen4 MTP off | Pass on retest | 9,722 | 61,801, 63.909 s | Pass, 25.70 s | Pass, 24.95 s | 0 / 0 |
| Mac A · Qwen4 MTP2 | Pass, 1.95 s | 9,723 | 61,804, 70.647 s | Pass, 20.49 s | Pass, 17.58 s | 559 / 606, 92.24% |
| Mac B · Qwen4 MTP2 | Pass on retest | 9,721 | 61,801, 68.664 s | Pass, 24.95 s | Pass, 37.17 s | 511 / 556, 91.91% |
| Mac B · Qwen4 MTP4 | Pass, 2.04 s | 9,724 | 61,803, 69.690 s | Pass, 49.03 s | Pass, 32.10 s | 83.86% |

The Mac B MTP on and off raw API retest records retain pass status without an elapsed time. An em dash indicates that the corresponding run has no recorded check. The initial Nanbeige reports predate the shared coding fixture. [Mac B API retest](../results/worker-api-recheck.json) · [Mac A baseline evidence](../results/primary-baseline.json) · [Mac B baseline evidence](../results/worker-baseline.json)

### Historical pressure and swap snapshots

The percentages are the system-wide memory free percentages returned by `memory_pressure -Q`. Values are immediately before and after the per-mode check group. Swap use is in the `M` units reported by macOS. These snapshots include other system activity and provide no per-process peak or evidence that one engine caused earlier swap usage. [Recorded memory and swap fields](../results/standalone-moe-benchmarks.json)

| Host and configuration | System memory free before → after | Swap used before → after |
|---|---:|---:|
| Mac A · Nanbeige repeat | 86% → 33% | 1,665.94 → 3,850.31 M |
| Mac A · Ornith 35B | 89% → 50% | 3,794.31 → 3,746.31 M |
| Mac B · Ornith 35B | 89% → 45% | 3,121.75 → 3,113.75 M |
| Mac A · Qwen4 MTP off | 89% → 39% | 3,746.31 → 3,650.31 M |
| Mac B · Qwen4 MTP off | 85% → 22% | 3,113.75 → 3,113.75 M |
| Mac A · Qwen4 MTP2 | 89% → 37% | 3,650.31 → 3,618.31 M |
| Mac B · Qwen4 MTP2 | 80% → 17% | 3,113.75 → 3,113.75 M |

## Mac B draft-depth tuning

Each version of the experiment used the same Mac B GPU, runtime and model and one cold plus one identical warm input per size. The short and medium prompts each generated 128 tokens. The long prompt was an exact recall task and completed in six tokens, so the comparison metric uses only sustained short and medium warm decode. The recorded 4-draft improvement is **18.6%** over the 2-draft tuning control. Acceptance percentage is accepted divided by drafted, and varies by workload and depth. The separate 4-draft validation used the standard cold-prefix workload and checks listed above. The [two-draft](../results/mtp-depth/arm-n2.json), [three-draft](../results/mtp-depth/arm-n3.json), and [four-draft](../results/mtp-depth/arm-n4.json) samples and the [full MTP4 validation](../results/mtp-depth/mtp4-validation-outcome.json) accompany the table. [Reproduction wrapper](../benchmarks/validate-mtp4.sh)

| Draft depth | Warm decode short / medium, tok/s | Median short and medium, tok/s | Cold first token short / medium / long, s | Median prefill, tok/s | Aggregate accepted / proposed |
|---|---:|---:|---:|---:|---:|
| 2 | 92.85 / 90.40 | 91.62 | 0.396 / 2.776 / 10.071 | 990.64 | 344 / 350, 98.29% |
| 3 | 105.10 / 92.32 | 98.71 | 0.387 / 2.777 / 10.114 | 1,006.37 | 378 / 412, 91.75% |
| 4 | 109.52 / 107.76 | 108.64 | 0.384 / 2.755 / 10.042 | 1,013.15 | 404 / 444, 90.99% |

## Matched Qwen serving-stack comparison on Mac A

The columns are 649, 2,791 and 9,722 input tokens. Every sample generated 128 output tokens. Interpreting decode alongside total request time protects the conclusion against differences in streamed chunk size. Speculation counters were cumulative within each case, including its warm-up and structured call. The two MTP4 arms each recorded **609 / 704** accepted and drafted tokens. Unsloth DFlash 2 recorded **657 / 913**. The matched Splash harness did not capture equivalent cumulative counters. [Matched Qwen harness](../benchmarks/bench-qwen.py) · [Upstream MTP4](../results/qwen-stack/upstream-mtp4.json) · [Unsloth MTP4](../results/qwen-stack/unsloth-mtp4.json) · [Unsloth DFlash 2](../results/qwen-stack/unsloth-dflash2.json) · [Splash DFlash 2](../results/qwen-stack/splash-dflash2-retry.json)

| Serving configuration | First token, s | Prefill, tok/s | Decode, tok/s | Total request, s | Structured API call |
|---|---:|---:|---:|---:|---|
| Upstream b13104 MTP4 | 0.673 / 2.809 / 10.455 | 955.83 / 992.10 / 930.42 | 103.23 / 99.97 / 95.50 | 1.904 / 4.080 / 11.786 | Pass |
| Unsloth b13121 mix MTP4 | 0.702 / 2.861 / 10.080 | 922.00 / 975.90 / 965.07 | 111.33 / 101.39 / 102.93 | 1.844 / 4.114 / 11.314 | Pass |
| Unsloth b13121 mix DFlash 2 | 0.737 / 2.760 / 10.177 | 878.12 / 1,009.53 / 955.57 | 155.34 / 130.24 / 136.86 | 1.554 / 3.736 / 11.105 | Pass |
| Splash 1.8.0 DFlash 2 | **0.279 / 0.988 / 3.538** | **2,364.18 / 2,836.53 / 2,754.18** | **232.73 / 212.01 / 218.70** | **0.826 / 1.587 / 4.120** | Pass |

Compared with upstream MTP4, Splash delivered approximately **2.12–2.29× decode throughput** and completed the longest matched request in **4.12 s**, versus **11.79 s**. The first Splash launch stopped before serving when its generated `config.json` failed a file-status metadata check. File content and modification time matched. A repeat with the same verified archive and model files succeeded. The checks and timings below come from a separate validation run with one sample per size, the extended retrieval prompt and isolated native Hermes tests. [First-launch record](../results/qwen-stack/splash-dflash2.json) · [Unsloth full validation](../results/qwen-stack/unsloth-dflash2-validation.json) · [Splash full validation](../results/qwen-stack/splash-dflash2-validation.json)

| Mac A validation | One-run decode short / medium / long, tok/s | Extended recall | API tool round trip | Native Hermes delegation | Independent coding |
|---|---:|---|---:|---:|---:|
| Unsloth DFlash 2 | 148.73 / 134.29 / 130.61 | Pass at 61,802 input, first token 67.742 s, request 68.242 s | Pass, 1.51 s | Pass, 24.99 s | Pass, 49.07 s |
| Splash DFlash 2 | 224.49 / 216.52 / 210.43 | Pass at 61,800 input, first token 24.245 s, request 24.335 s | Pass, 0.74 s | Pass, 16.19 s | Pass, 15.25 s |

The lab’s isolated Hermes profile used the same launcher checks with a Splash-compatible context lookup. The [production verification on both Macs](local-ai-testing-and-deployment.md#production-standalone-verification) covers separate 128-token throughput comparisons and tool, delegation, coding, and extended-context acceptance through the active defaults. Short, single-run fixture outcomes verify the integration and do not establish a model-quality or reliability ranking across repositories.

## Other standalone workloads and controls

### Inkling 2 Mini

Mac A ran the official model offline using `mlx-dspark` 0.21.4 with MLX 0.32.5. Each case ran three trials each for short chat, code and math with up to 128 generated tokens. Each speculative arm had its own greedy baseline. Below, accepted tokens include the guaranteed token per verification step. This native comparator uses different prompts and measurement boundaries from the Hermes API tests. No Hermes integration or software-editing pass rate was measured for Inkling. [Replay helper](../benchmarks/inkling-ab.py) · [Bundled DSpark results](../results/inkling/dspark.json) · [Inco DFlash 2 results](../results/inkling/dflash.json)

| Inkling mode | Decode aggregate, tok/s | Decode chat / code / math, tok/s | End-to-end aggregate, tok/s | Accepted tokens per verification |
|---|---:|---:|---:|---:|
| Greedy control for DSpark | 36.5 | 36.0 / 36.7 / 36.7 | 35.2 | 1.00 |
| Bundled DSpark, automatic cap, lookup drafts off | 54.5 | 41.7 / 55.2 / 66.7 | 51.8 | 2.61 |
| Greedy control for DFlash 2 | 37.2 | 36.8 / 37.3 / 37.6 | 35.9 | 1.00 |
| Inco DFlash 2, automatic cap, tree verification | 86.9 | 60.3 / 92.3 / 108.1 | 80.1 | 4.50 |

### Laya and runtime preflight

- **Laya:** The multilingual classifier correctly labeled **15 / 15** synthetic code-change, document-review and service-status prompts. With 15 warmups and 45 timed calls on the GPU, warmed latency was **3.832 ms p50** and **4.123 ms p95** by nearest rank. Those are classification metrics on a small closed-label set. [Laya results](../results/laya/routing.json)
- **Rapid-MLX 1.1.7:** The isolated server CLI loaded and its help exposed server flags for Qwen4 adaptive-loop early exit. This was a CLI preflight. [Rapid-MLX CLI evidence](../results/runtime-preflights.md#rapid-mlx)
- **Merc:** The pinned source package passed `merc doctor` on the M5 Pro. It confirmed the C compiler, MLX 0.32.5, the patched MLX-LM revision and a recommended Metal working set of **37.4 GiB**. Model and long-context speed numbers were researched from upstream instead of timed locally. [Merc preflight](../results/runtime-preflights.md#merc) · [Research and model-fit analysis](single-mac-optimization-research.md)

### Single-Mac controls used in the dual-Mac report

The dual-Mac test included a Mac A-only control for each Qwen RPC comparison. With speculation off, llama.cpp b13104 `llama-bench` averaged **1,159.15 tok/s** for 512-token prefill and **55.40 tok/s** for 128-token decode. Separate MTP4 HTTP runs with 642 input and 128 output tokens had **100.08 tok/s** median decode, **0.659 s** median first token and **1.906 s** median total, with **291 / 358** accepted and drafted tokens. These controls match their paired runs in the dual comparison. [Local-only llama-bench control](../results/rpc/solo.json) · [Local-only MTP4 HTTP control](../results/rpc/solo-mtp4.json) · [Transport and paired-model analysis](dual-mac-optimization-research.md)
