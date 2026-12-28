# Mac B · Seven inference tests on a 48 GiB M5 Pro

Seven experiments ran on one 48 GiB M5 Pro. For small coding assignments, the updated Qwen4 on Splash completed both Hermes checks in 36.55 seconds. Among the two 95B downloads, IQ3_S was quicker for both Hermes tasks, while MXFP4 with a larger cache led the mechanical rename test. Different question sets measure different abilities. No default was changed.

## Mistral 5 Nano 95B with OXIL

IQ3_S delivered the fastest short Python and prose completions. MXFP4 improved most with a larger expert budget. Going from 18 to 24 GiB raised its median Python speed by 56% and prose speed by 30%. All four runs passed the four upstream checks and all three mechanical edits, with no observed swap growth. Each setting ran once. The 18 GiB runs also passed both native Hermes tasks.

| Checkpoint | Budget (GiB) | Python (tok/s) | Prose (tok/s) | LRU (tok/s) | Edit (tok/s) | Python overall (tok/s) | Prose overall (tok/s) | Boot (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| IQ3_S | 18 | 39.98 | 39.92 | 32.57 | 38.30 | 32.48 | 32.51 | 14.60 |
| IQ3_S | 24 | 43.22 | 43.30 | 38.65 | 41.81 | 36.68 | 36.30 | 5.90 |
| MXFP4 | 18 | 20.21 | 19.86 | 19.42 | 40.42 | 16.30 | 16.17 | 11.34 |
| MXFP4 | 24 | 31.59 | 25.79 | 23.36 | 57.28 | 24.96 | 21.26 | 7.04 |

The IQ3_S download was 37.22 GiB and the native MXFP4 files totaled 58.98 GiB. Both were removed after testing. The Mac reported iogpu.wired_limit_mb = 42000 on every startup and shutdown. The comparison measures changes to the HYPREX budget with this system setting held constant. OXIL 0.3.7 ran with TQ4 KV, temperature zero, Low requested, one request at a time and vision off. Python and prose are medians of four 128-token probes each. LRU uses one 450-token cache implementation. Edit speed is the median of three exact renames. Decode estimates use completion tokens minus one over first-to-last visible event time when no separate reasoning was returned. Overall rates include the wait for the first token. Boot includes warmup. A fixed output length measures speed even when a response ends mid-task. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Mistral expert placement and memory

OXIL reported both pinned and tiered layer counts. Active tiering required nonzero cache misses and rising SSD counters. The HYPREX budget is a planning input. Model state, buffers and tools use additional memory.

| Checkpoint | Pinned layers (count) | Tiered layers (count) | Sampled footprint (GiB) | Min available (GiB) | Swap growth (MiB) | Warnings (samples) | Logical reads (GiB) | Cache hits (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| IQ3_S · 18 GiB | 3 | 25 | 13.29 | 15.43 | 0.00 | 0 | 168.30 | 86.2 |
| IQ3_S · 24 GiB | 10 | 18 | 10.72 | 11.08 | 0.00 | 0 | 101.90 | 88.3 |
| MXFP4 · 18 GiB | 0 | 28 | 17.02 | 12.63 | 0.00 | 0 | 511.26 | 71.2 |
| MXFP4 · 24 GiB | 2 | 26 | 19.54 | 7.26 | 0.00 | 0 | 341.57 | 78.9 |

Logical expert reads and cache hits cover the first 16 direct requests. Output lengths vary. The counter measures bytes requested by OXIL, with no measurement of physical SSD writes. Footprint uses server readings at launch, request boundaries and finish. The reported process footprint excludes some mapped memory. A smaller footprint can coincide with less memory available to the host. The minimum available memory and swap growth are system-wide. OS file caches can affect subsequent runs. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Mistral correctness and edits

One point each for interval code passing five assertions, decimal math within 0.02 percentage points, a structured tool request with correct argument types and retrieving both embedded log values. The exact integer and exact edits are separate checks.

| Checkpoint | Upstream checks (passed/4) | Code | Math | Tool | Recall | Integer only | Edits (passed/3) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| IQ3_S · 18 GiB | 4/4 | Pass | Pass | Pass | Pass | Fail | 3/3 |
| IQ3_S · 24 GiB | 4/4 | Pass | Pass | Pass | Pass | Fail | 3/3 |
| MXFP4 · 18 GiB | 4/4 | Pass | Pass | Pass | Pass | Fail | 3/3 |
| MXFP4 · 24 GiB | 4/4 | Pass | Pass | Pass | Pass | Fail | 3/3 |

The [upstream prompt](https://github.com/zach0028/oxil/blob/d133bee1c2f45cbda4ced9cea4ea97ee9fd5362e/crates/oxil-cli/src/bench_eval.rs) includes the decimal answer as an example. The tool check never executes a generated action. Edits require an exact mechanical rename in 18 functions. The extra arithmetic task asked for an integer only. IQ3_S returned the correct final number with extra text at both budgets. MXFP4 gave an incorrect number at both. These probes provide narrower evidence than the 54-question pilot. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Mistral through Hermes

Both 18 GiB runs used Hermes 1.0.8 with Low requested. The larger budget repeats covered direct probes and edits only. Delegation needs a file read, one successful delegation, a verified child and the correct exact result. Repair needs an implementation change, preserved fixtures and passing visible and independent checks.

| Checkpoint | Task | Result | Wall time (s) | Parent requests (count) | Child requests (count) | Provider verified |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| IQ3_S · 18 GiB | Delegation | Pass | 29.51 | 3 | 1 | Pass |
| IQ3_S · 18 GiB | Inventory repair | Pass | 40.51 | 4 | 0 | Pass |
| MXFP4 · 18 GiB | Delegation | Pass | 54.04 | 3 | 1 | Pass |
| MXFP4 · 18 GiB | Inventory repair | Pass | 68.42 | 4 | 0 | Pass |

Time includes inference and tool work. Only the observer can verify actual routing. Reading the request alone cannot prove the reasoning template used inside the engine. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

Tested files · [ISTA IQ3_S](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF/tree/e91443894077fb5c48c426c242fe05e277bf9137) · [Native MXFP4](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/001e8a39c5a0559a4da5683056bcc5547f0a2a18) · [OXIL release](https://github.com/zach0028/oxil/releases/tag/v0.3.7) · [Source post](https://x.com/zach0028_/status/2137524430330806615)

## Five inference changes on M5 Pro

Each row has a separate control. Scores from different task sets should be compared within their own rows. All trials ran on one machine with a single active inference server.

| Change | Matched control | Observed result | Decision |
| --- | ---: | ---: | ---: |
| Qwen4 Dynamic v3.5 XL | Older XL on Splash 1.9.3 | 48/54 at 150.82 tok/s, up from 47/54 at 141.95 tok/s. Both passed two Hermes tasks. | Promising for coding. Check long reasoning before changing defaults. |
| llama.cpp b13758 cache split | 8 GiB Metal | 6 GiB Metal plus 2 GiB host reduced Python from 23.17 to 21.45 tok/s and prose from 22.93 to 18.79 tok/s. Both scored 4/5. | Use one Metal cache on this Mac. |
| Muse Ora 2.5 v2 | Q4_K with DFlash 2 | 47.01 vs 42.00 tok/s, with 6.18 GiB lower peak server RSS. Both passed 6/6 direct checks, 3/3 edits and 2/2 Hermes tasks. | Consider Ora for limited memory. The two Hermes tasks took 178.41 s versus 185.75 s, a 4% reduction. |
| Muse session reuse | Anonymous chats, same idle eviction | With Hermes session IDs, median first token fell from 6.71 s to 0.22 s across four matched follow-ups. Each mode recalled 4/4. | Enable idle eviction in this two-slot setup to avoid rejecting a third chat. Expect cold starts after a restart. |
| llama.cpp PR 36132 | Parent 8899c497 | Direct reads improved Python from 23.84 to 27.14 tok/s and prose from 23.22 to 26.79 tok/s. Both scored 4/5. | Retest on longer tasks before switching. |

The system reported a GPU wired limit of 42,000 MB. The earlier XL control predates this setting and the background app cleanup. No isolated measurement of the OS change was made. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Unsloth Dynamic v3.5 on Splash

Qwen4-35B-A3B UD-Q4_K_XL gained one IFEval instruction check and lost none. Median pilot decode rose 6.25%, while median time to first visible output increased by 0.078 s across the 52 answers with visible text. Both revisions exhausted 32,768 output tokens on MMLU-Pro 11910 and AIME 2024 case 63. Both blanks scored zero. Total request time fell by 94.45 s, of which about 85 s came from one unanswered MMLU-Pro item. Both passed delegation and inventory repair. The earlier control ran before the host memory setting and background apps changed. This comparison measures the two configurations as tested.

| Revision | Correct (/54) | Blank (/54) | Code (/4) | Median decode (tok/s) | First visible (s) | Total (min) | Hermes (/2) | Hermes time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3260a77d | 47 | 2 | 4 | 141.95 | 0.816 | 12.16 | 2 | 38.72 |
| b068eecc | 48 | 2 | 4 | 150.82 | 0.894 | 10.59 | 2 | 36.55 |

Each [pilot question](../benchmarks/intelligence/panel-manifest.json) earns one point for the correct normalized option or number, a successful instruction check or passing code tests. A blank gets zero. The four code cases count toward 54. Median pilot decode includes generated reasoning. Total time adds the 54 request durations and excludes setup, edits and the two Hermes tasks. The two separate native tasks test delegation and repair. The temporary v3.5 file was removed and both original shards were preserved. A single changed answer moves this pilot by 1.85 percentage points. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Unsloth short tasks and resource use

The new [v3.5 XL weights](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/commit/61e125a455b30ec3f2c024c3dc241c12587fad19) and [tested revision](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/b068eeccbecff93347583944ec4d42bca763b8ce) have identical XL hashes. Only the first shard changed from the [prior control](dec28-splash-193.md).

| Revision | Python (tok/s) | Prose (tok/s) | Exact edits (/3) | Edit decode (tok/s) | Min available (GiB) | Swap growth (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3260a77d | 187.42 | 94.03 | 3 | 249.22 | 8.26 | 0.00 |
| b068eecc | 174.36 | 103.87 | 3 | 248.90 | 17.88 | 0.00 |

Both used Splash 1.9.3 in oMLX 0.8.9 with the same DFlash 2 draft. The 65,536-token context used INT8 KV and a 13 GiB expert cache within a 21 GiB budget. The pilot and native tasks requested Low. Short probes requested no reasoning. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Qwen4 cache and direct Metal reads

The direct Metal patch increased Python decode by 13.8% and prose by 15.4% over its exact parent. The direct path was active and no fallback appeared in the server log. On b13758, reserving 2 GiB for a host tier produced 4,644 host hits but reduced both rates. All five runs passed the same four checks and missed the strict integer answer. None showed swap growth.

| Server | Checks (/5) | Python (tok/s) | Prose (tok/s) | Python overall (tok/s) | Prose overall (tok/s) | Boot (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| b13758 · Metal | 4/5 | 23.17 | 22.93 | 15.86 | 15.88 | 2.13 |
| b13758 · Metal + host | 4/5 | 21.45 | 18.79 | 14.81 | 13.49 | 1.70 |
| PR parent · 8899c497 | 4/5 | 23.84 | 23.22 | 16.27 | 16.08 | 2.24 |
| PR 36132 · c28abf24 | 4/5 | 27.14 | 26.79 | 20.24 | 20.42 | 1.87 |
| b13759 · Metal | 4/5 | 24.23 | 23.73 | 16.44 | 16.32 | 2.54 |

The five checks are the four OXIL tasks plus the strict integer question. Two 128-token samples per topic give a median. Overall rates include time to first token. This standalone comparison used the old XL 3260a77d weights, no speculative draft, 65,536 context, Q8 K and V cache, no reasoning and one slot. It does not measure a complete Hermes turn. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Qwen4 expert cache measurements

The two [b13758](https://github.com/ggml-org/llama.cpp/releases/tag/b13758) layouts request equal total memory on the same Mac. Only verified host cache hits qualify as a split test. The separate [direct Metal change](https://github.com/ggml-org/llama.cpp/pull/36132) is measured against [its parent](https://github.com/ggml-org/llama.cpp/commit/8899c49721efad3d456942684fbf2efc0af18694).

| Server | Metal budget (GiB) | Host budget (GiB) | Host hits (count) | Peak footprint (GiB) | Swap growth (MiB) | Warnings (samples) | Process reads (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| b13758 · Metal | 8 | 0 | — | 10.75 | 0.00 | 0 | 71.89 |
| b13758 · Metal + host | 6 | 2 | 4644 | 9.44 | 0.00 | 0 | 78.28 |
| PR parent · 8899c497 | 8 | 0 | — | 9.94 | 0.00 | 0 | 72.12 |
| PR 36132 · c28abf24 | 8 | 0 | — | 9.77 | 0.00 | 0 | 48.08 |
| b13759 · Metal | 8 | 0 | — | 11.65 | 0.00 | 0 | 53.24 |

The [b13759](https://github.com/ggml-org/llama.cpp/releases/tag/b13759) follow-up uses the b13758 layout with more checks passed, breaking ties by median overall rate on the short prompts. No two physical memory pools are implied. Process reads differ from OXIL logical reads. An initial launch repacked the experts on the CPU and triggered the memory guard after 2.12 GiB of swap growth. It produced no score. All five scored runs used --no-repack with CPU MoE, lazy loading, memory mapping and direct I/O enabled. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)

## Muse Ora v2 and Q4_K on Mac B

[Ora 2.5 v2](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF/tree/a3a81973fb4231246bbf498d35529167044295cf) and the retained Q4_K used the same [llama.cpp b13758 build](https://github.com/ggml-org/llama.cpp/tree/df263f8d224348370e1c5cd0cab7cd04c863f953), Q4_K chat template, 65,536-token context, Q8 KV and DFlash 2 draft with four proposals. The template rendered Low at strength 8. Both runs used temperature zero with 32,768 output tokens available per request. The direct checks award one point per exact control, interval merge, decimal calculation, typed function call, log recall and strict integer response. The integer response must be 114 with no extra text. The decimal prompt includes an example containing the right number, limiting its value. Three mechanical code edits must match exactly. All nine requests contribute to the median provider decode rate, including generated reasoning.

| Target | Target size (GiB) | Direct checks (passed/6) | Edits (exact/3) | At cap (count) | Decode (tok/s) | Edit decode (tok/s) | Direct wall (s) | Hermes (passed/2) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Q4_K | 14.61 | 6/6 | 3/3 | 0 | 42.00 | 46.06 | 73.61 | 2/2 |
| Ora 2.5 v2 | 8.27 | 6/6 | 3/3 | 0 | 47.01 | 49.51 | 67.58 | 2/2 |

Full GPU offload was requested. The server verified DFlash 2 activity through accepted tokens and omitted the GPU layer count. Timing covers the nine direct requests and excludes startup and native Hermes. Each result is a single pass. This compact suite cannot establish the publisher’s claims about accuracy retention on other tasks. [Per-request evidence](../results/architecture-sweep/dec28-m5.json)

## Hermes session affinity with Muse Glimmer

The [M5 provider instructions](https://github.com/dyl-joseph/muse-inference-m5/blob/13152f3a5c5f7ba6e8676687c4880e545d19374f/docs/m5-pro.md#reuse-chat-history-in-hermes-agent) also support the standard Muse Inference 0.1.0rc7 worker. The experiment used that worker, its Apple Metal text INT4 checkpoint, 65,536 tokens, two sessions, one opening prefix entry and seven DFlash 2 proposals. All three rows use idle-session eviction through the runtime’s evict_idle_sessions option on a temporary worker. The same option applies to the native Muse affinity tasks. This tests the Hermes header recipe only. The fork’s custom Metal kernels and 524,288-token profile were outside this test.

| Worker policy | Matched bodies (count/total) | Follow-up recall (correct/total) | Empty chat (correct/1) | Other chat marker seen (count) | Prompt (tokens) | Reused (tokens) | First token (ms) | Response (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Anonymous | 4/4 | 4/4 | 1/1 | 0 | 4,365.50 | 0.00 | 6,712.55 | 8.60 |
| Hermes affinity | 4/4 | 4/4 | 1/1 | 0 | 4,429.50 | 4,406.00 | 219.26 | 0.63 |
| Cold replay | 1/1 | 1/1 | — | 0 | 4,349.00 | 0.00 | 6,737.58 | 8.68 |

Each fresh worker received alternating synthetic logs for two chats, each with a distinct marker. Across four follow-ups with identical request bodies, the worker reused a median 4,406 tokens. Time to first token dropped by 96.7%. A restart erased the speed gain. Total response time also reflects different numbers of generated tokens. Requests used full visible history, temperature zero, Low reasoning and a 4,096-token cap. Hermes 1.0.8 generated the headers from independent temporary provider configurations. Each chat had two follow-ups. A third chat had to reply NONE. Seeing no foreign markers in a limited trial does not prove general isolation. Matching bodies compare follow-up payloads against anonymous requests. Cold replay restarted the worker before replaying the first follow-up. Timings and tokens are medians of follow-ups only. Missing provider metrics show a dash. [Measurements](../results/architecture-sweep/dec28-m5.json)

## Muse session limit without eviction

On the initial worker, two named chats occupied both available slots. The third chat received HTTP 429. It had no model answer to grade. The next experiment repeated the full comparison with idle-session eviction enabled, using the same two-slot limit.

| Original policy | Recall (correct/total) | First token (ms) | Reused (tokens) | Response (s) | New chat (correct/1) |
| --- | --- | --- | --- | --- | --- |
| Anonymous | 4/4 | 6,708.65 | 0.00 | 8.63 | 1/1 |
| Hermes affinity | 4/4 | 219.40 | 4,406.00 | 0.63 | HTTP 429 |
| Cold replay | 1/1 | 6,733.53 | 0.00 | 8.67 | — |

Each row reports median follow-up timings. Cold replay measures one turn on a restarted worker. The header alone did not admit a third chat. [Measurements](../results/architecture-sweep/dec28-m5.json)

## Native Hermes checks with Muse

The isolated [Hermes 1.0.8](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) run required one successful child delegation with a correct file-based answer, plus a code repair with protected fixtures, visible tests and independent acceptance. Stable header requires every parent request in that task to carry the same nonempty header, with at least two parent requests. Wall time includes tool calls. The INT4 worker used a consistent header across all three parent requests for delegation and all five for repair. The two tasks took 49.00 s together. A separate native control without session IDs would be needed to attribute the native task time to this option.

| Setup | Task | Status | Result | Parent requests (count) | Child requests (count) | Header present (count) | Stable header | Wall (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Q4_K | Delegation | complete | Pass | 3 | 2 | — | — | 79.438 |
| Q4_K | Inventory repair | complete | Pass | 5 | 0 | — | — | 106.316 |
| Ora 2.5 v2 | Delegation | complete | Pass | 3 | 2 | — | — | 77.002 |
| Ora 2.5 v2 | Inventory repair | complete | Pass | 5 | 0 | — | — | 101.407 |
| Hermes affinity | Delegation | complete | Pass | 3 | 1 | 3 | True | 20.849 |
| Hermes affinity | Inventory repair | complete | Pass | 5 | 0 | 5 | True | 28.154 |

[Numeric evidence](../results/architecture-sweep/dec28-m5.json)

## Muse memory and draft acceptance

The first two rows cover the same GGUF workload. The temporary Ora weights were removed after testing. The last three cover session reuse with the separate INT4 worker. Compare memory within a workload.

| Setup | Min available (GiB) | Peak server RSS (GiB) | Swap growth (MiB) | Warnings (samples) | Proposed (tokens) | Accepted (tokens) | Acceptance (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q4_K | 20.03 | 17.28 | 0.00 | 0 | 1960 | 1718 | 87.7 |
| Ora 2.5 v2 | 26.40 | 11.10 | 0.00 | 0 | 1944 | 1724 | 88.7 |
| Anonymous | 19.02 | 17.78 | 0.00 | 0 | — | — | — |
| Hermes affinity | 19.35 | 17.89 | 0.00 | 0 | — | — | — |
| Cold replay | 19.99 | 17.72 | 0.00 | 0 | — | — | — |

RSS sums the resident memory of the server and its children and can count shared pages more than once. Available memory and swap are system-wide. Draft acceptance divides the total accepted draft tokens by total proposed across direct requests. A dash means the worker omitted the metric. [Numeric evidence and file hashes](../results/architecture-sweep/dec28-m5.json)
