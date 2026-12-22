# Standalone continuation · December 21 Central

Last evidence check 2026-12-22T02:46:41+00:00. [Source review](../../docs/dec21-continuation-research.md) · [Machine-readable measurements](dec21-continuation.json) · [Earlier evening results](dec21-evening-testing.md)

## What the speed numbers mean

Cascade-3 generated tokens faster than the Qwen4 control on both RTX 3090s. It answered 23 of the 54 selected questions correctly with reasoning Off and 22 with binary On. With On, 31 cases returned no final answer and 34 reached the 1,024-token budget. This rules out a speed-based promotion. Generated tokens include any reasoning. The runtime, checkpoint and memory placement all differ from the Qwen4 control.

The [pilot methodology](../../docs/intelligence-benchmark-methodology.md) scores each of 54 fixed cases by its dataset rule, with independent execution for four HumanEval+ cases. An empty answer counts as a miss. Each median uses only the requests with that measurement. First visible measures time to the first visible answer token. A separate weighted benchmark requires ten fully matched categories.

| Host | Checkpoint | Reasoning | Correct (/54) | Visible replies (/54) | Length stops (/54) | Decode (tok/s) | First generated (s) | First visible (s) | Wall (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Windows 3090 A | Qwen4-35B-A3B · Xylolabs 24GB-VRAM-FULL | High | [42/54](../intelligence/reasoning-win-a-llamampere092-qsa-evening-high.json) | 54/54 | 3/54 | 112.06 | 1.08 | 2.44 | 3.48 |
| Windows 3090 A | Nemotron Cascade-3 30B-A3B · mixed Q4_0 experts / Q8_0 | Off | [23/54](../intelligence/reasoning-win-a-cascade3-b13589-off.json) | 54/54 | 8/54 | 184.15 | 0.14 | 0.14 | 0.63 |
| Windows 3090 A | Nemotron Cascade-3 30B-A3B · mixed Q4_0 experts / Q8_0 | On | [22/54](../intelligence/reasoning-win-a-cascade3-b13589-on.json) | 23/54 | 34/54 | 186.12 | 0.20 | 2.21 | 5.65 |
| Windows 3090 B | Nemotron Cascade-3 30B-A3B · mixed Q4_0 experts / Q8_0 | Off | [23/54](../intelligence/reasoning-win-b-cascade3-b13589-off.json) | 54/54 | 8/54 | 179.78 | 0.17 | 0.17 | 0.67 |
| Windows 3090 B | Nemotron Cascade-3 30B-A3B · mixed Q4_0 experts / Q8_0 | On | [22/54](../intelligence/reasoning-win-b-cascade3-b13589-on.json) | 23/54 | 34/54 | 183.32 | 0.23 | 2.24 | 5.76 |
| Mac B | Muse Glimmer 1.5 30B · Official GGUF INT4 Q4_K | Medium | [42/54](../intelligence/reasoning-mac-b-muse-splash191-evening-medium.json) | 49/54 | 8/54 | 82.36 | 0.49 | 5.82 | 6.97 |
| Mac B | Muse Glimmer 1.5 30B · Official GGUF INT4 Q4_K | Off | [39/54](../intelligence/reasoning-mac-b-muse-splash191-evening-off.json) | 54/54 | 4/54 | 71.10 | 0.44 | 0.44 | 1.02 |

Windows 3090 A matched B at 42/54 on Qwen4 High. A generated 112.06 tok/s and B generated 108.39 tok/s. All 54 answers on A matched the prior release on that host. Qwen4 Low scored 45/54 on both hosts. Qwen4 Medium renders High. Cascade-3 exposes one On setting for Low, Medium and High. All three probe templates were byte-identical. The binary On result is separate from the four-level comparison. The provider supplied no numerical reasoning-token counts.

## Windows placement and qualification

| Checkpoint and runtime | GPU only | GPU and RAM | GPU, RAM and SSD | RAM only |
|---|---|---|---|---|
| Xylolabs Qwen4 · llamAmpere 0.9.2 | Unverified | Measured with host-mapped weights and CUDA expert cache | Pending | Pending |
| Cascade-3 mixed Q4 · llama.cpp b13589 | Measured weights, KV and recurrent state on CUDA | Pending | Pending | Pending |

Both Cascade-3 loads put 53/53 layers on CUDA with 18,015.15 MiB of model buffers, 105.47 MiB of KV and 47.62 MiB of recurrent state. Small host compute and output buffers remain. Neither control used a speculative draft. Both used 64,000-token slots and Q4_0 KV. No physical SSD read measurements were taken.

The shared coding fixture stopped before generation on both Cascade-3 hosts. The model-list response omitted the context field, while the runtime properties reported 64,000. The [retry wrapper](../../benchmarks/architecture-sweep/run-cascade3-shared-retry.py) checks the live slot, exact filename, alias, reasoning template and pinned fixture. A live rerun remains pending. The academic coding cases are independent.

## Native Hermes on Qwen4 at Low

Each item earns points for defined checks on a synthetic task. The [measurement file](dec21-continuation.json) lists points earned, maximum points and checks per task. An artifact can earn points after a timeout, but that run still fails completion. Native builds differed on the two hosts, so their times cannot isolate a hardware difference. Decode measures provider generation. End-to-end speed divides generated tokens by total task time including tools.

| Host | Task | Outcome | Rubric (/100) | Decode (tok/s) | End-to-end (tok/s) | Wall (s) |
|---|---|---|---:|---:|---:|---:|
| Windows 3090 A | agentic | complete | 100/100 | 109.68 | 22.32 | 184.32 |
| Windows 3090 A | coding | complete | 100/100 | 108.78 | 56.82 | 233.70 |
| Windows 3090 A | dashboards | complete | 100/100 | 107.38 | 58.30 | 275.85 |
| Windows 3090 A | image generation | complete | 100/100 | 106.23 | 62.86 | 334.91 |
| Windows 3090 A | object design | timeout | 0/100 | 109.49 | 48.69 | 348.59 |
| Windows 3090 A | troubleshooting | complete | 95/100 | 111.87 | 43.56 | 93.31 |
| Windows 3090 A | websearch | complete | 100/100 | 104.95 | 35.66 | 145.64 |
| Windows 3090 B | agentic | complete | 100/100 | 106.66 | 33.75 | 208.81 |
| Windows 3090 B | coding | complete | 100/100 | 105.85 | 61.98 | 297.91 |
| Windows 3090 B | dashboards | timeout | 67/100 | 102.27 | 70.51 | 348.23 |
| Windows 3090 B | image generation | timeout | 100/100 | 102.31 | 84.86 | 348.38 |
| Windows 3090 B | object design | complete | 87.5/100 | 107.75 | 51.30 | 257.92 |
| Windows 3090 B | troubleshooting | complete | 95/100 | 108.68 | 37.79 | 104.87 |
| Windows 3090 B | websearch | complete | 100/100 | 102.47 | 28.39 | 128.38 |

## Apple Silicon recovery

The first Glimmer Medium pass stopped after 31 completed requests on Mac A and 37 on Mac B when the production monitor could no longer verify idle state. The Mac A log recorded file descriptor exhaustion. Mac B recorded a guard error without an exception type. The monitor opened SQLite connections without explicitly closing them. With cyclic garbage collection deferred in a synthetic test, 40 checks accumulated 81 descriptors per monitor. Explicit close reduced the increase to zero.

Both production Qwen4 endpoints were restored at 524,288 tokens. The recovery process leaves production available and stops when requests arrive or memory pressure persists. The same 1.9.1 binary, target and draft digest, 65,536-token limit, INT8 KV, 24 GiB cap and 1,024-token response budget are required before the runner can reuse existing cases. Resumed Medium spans two server starts, so its timings do not qualify for speed alerts. An initial retry on Mac A yielded to the prelaunch memory check. Incomplete panels have no score. Mac B kept all 37 completed answers and regenerated only the missing cases. Its Off trial prefilled the answer channel. Each of 54 runtime starts showed no reasoning and all responses had zero reasoning text, even though the template itself used the Low marker.

| Host | Snapshot | Verified additional panels |
|---|---|---|
| Mac A | Waiting for memory headroom | Pending |
| Mac B | In progress | Medium, Off |

No change to production selection. A speed alert requires at least three matched repeats and the quality, placement and native capability checks.
