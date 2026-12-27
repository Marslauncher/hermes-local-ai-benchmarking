# December 27 · Qwen4 XL on standalone Macs

Mac B completed all six configurations. Mac A has no result in this snapshot. The plan covers two releases and three reasoning settings on each of two Macs. The current Hermes recommendation stays in place.

[Open the task results](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/llama27-native) · [Inspect the public measurements](../results/architecture-sweep/dec27-llama-matched.json) · [Review the intelligence pilot](intelligence-benchmark-methodology.md)

| System | Release | Reasoning requested | Ticket | Delegation | Code repair | Graded (/54) | Correct / graded |
|---|---|---|---|---|---|---:|---:|
| Mac B | llama.cpp b13731 | Off | Pass | Pass | Pass | 54 | 45/54 |
| Mac B | Unsloth b13683-mix-c46bd51 | Off | Pass | Pass | Pass | 54 | 48/54 |
| Mac B | llama.cpp b13731 | Low | Pass | Pass | Pass | 54 | 46/54 |
| Mac B | Unsloth b13683-mix-c46bd51 | Low | Pass | Pass | Pass | 54 | 46/54 |
| Mac B | llama.cpp b13731 | High | Pass | Pass | Pass | 54 | 48/54 |
| Mac B | Unsloth b13683-mix-c46bd51 | High | Pass | Pass | Pass | 54 | 47/54 |

## Reading the High results

**Unsloth High spans a restart.** The first launch completed the Hermes checks and saved 22 pilot answers. The Mac restarted before the remaining cases were recorded. The cause is unknown. The second launch verified the same checkpoint, runtime, context and High template, then completed the remaining 32 cases. All 22 original records matched exactly. Each case contributes one grade.

Use the High comparison for case accuracy and individual request timings. The Unsloth High memory figures cover the two observed segments, with swap growth measured from a fresh idle baseline for each. Timings exclude unrecorded work and the restart gap. There is no uninterrupted panel duration or sustained throughput claim for this run. The measurement file marks the two segments on each corresponding case.

## What changed on Mac B

With reasoning off, Unsloth answered 48 of 54 items correctly and upstream answered 45. Median direct decode was 64.90 and 57.36 tok/s respectively. The two Hermes tasks took a combined 85.18 seconds on Unsloth and 86.17 on upstream. The difference in decode rate had little effect on the total time spent delegating and repairing code in this run.

Upstream Low answered 46 items correctly. Three responses used all 32,768 output tokens without producing a visible answer. They count as incorrect. These three cases took 1,784.64 seconds of the 2,030.30 seconds spent on the full panel. The 1.535-second median time to first visible text covers the other 51 cases. This is why a median alone can understate the wait on difficult questions.

### Accuracy and response time on Mac B

| Release | Reasoning | Correct (/54) | No visible answer (cases) | Output limit reached (cases) | Median decode (tok/s) | Sum of request times (s) |
|---|---|---:|---:|---:|---:|---:|
| llama.cpp b13731 | Off | 45 | 0 | 0 | 57.36 | 781.38 |
| Unsloth b13683-mix-c46bd51 | Off | 48 | 0 | 0 | 64.90 | 310.31 |
| llama.cpp b13731 | Low | 46 | 3 | 3 | 57.03 | 2,030.30 |
| Unsloth b13683-mix-c46bd51 | Low | 46 | 2 | 2 | 64.62 | 1,404.85 |
| llama.cpp b13731 | High | 48 | 2 | 2 | 56.71 | 2,000.96 |
| Unsloth b13683-mix-c46bd51 | High (22 + 32) | 47 | 2 | 2 | 64.47 | 1,670.50 |

Each sum covers the 54 recorded requests. It excludes startup, tool calls, time between requests and any unrecorded work. A capped response can also count as empty. Each empty answer earns zero points.

## What the checks mean

A ticket pass requires a structured function request with the right argument and a reply containing the returned status. In a fresh [Hermes 1.0.8](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) session, delegation requires a file read, one successful child assignment and the correct final value. A separate repair requires a real implementation edit, unchanged fixtures and successful visible and independent tests. Each task allows up to 64 turns and 7,200 seconds. This pinned harness keeps the earlier controls comparable. A newer release changes the delegation instructions and needs its own validation.

The direct pilot runs after two exact-answer controls. Its grade is independent of the Hermes tasks. Each accepted case earns one point. Strict grading keeps the original format checks for 50 non-code cases. Four HumanEval+ tasks use an isolated evaluator. The selected seven-dataset pilot does not establish a population percentile or an IQ score. Compare accuracy only across the same complete 54-case panel. A provider or grading failure reduces coverage and remains separate from an incorrect answer.

## Configuration and timing

The plan specifies [upstream b13731](https://github.com/ggml-org/llama.cpp/releases/tag/b13731) and [Unsloth b13683 mix](https://github.com/unslothai/llama.cpp/releases/tag/b13683-mix-c46bd51) with the same two [Qwen4 UD-Q4_K_XL shards](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL) with no speculative draft. Each process uses one slot, 65,536 tokens of context, 32,768 generated tokens per scored call including reasoning, a 3,600-second call allowance, temperature zero and seed 42. The server disables prompt caching and requests Flash Attention and q8_0 key and value caches. Loader logs must confirm Metal use and lazy reads of per-layer token embeddings. These reads do not establish expert streaming or full GPU residency.

Each launch requests Off, Low or High. To verify High, the benchmark compares its rendered input with the actual disabled Off launch and the Low launch on the same build. This matters because a server with reasoning enabled can render a request for no reasoning as High. The checkpoint template rejects Medium as an independent level. The display distinguishes the request from observed behavior. The repetition detector covers visible answers. Framework output, prompts, hidden tests and reasoning text stay private.

Only an eligible Off launch runs the short Python and explanation probes, each repeated four times with a 128-token cap. Decode measures generation using the runtime timer. First generated output can include reasoning. First visible time ends at the first visible text. End-to-end rate counts generated tokens over request wall time. The first native chunk can include reasoning or tool calls. Native wall time includes the tools and agent orchestration. Whole-run memory figures cover the direct and native tests together.

Each completed run shows its own timing after the native checks, effort verification and control tests pass. Pending means the other release has yet to produce a comparable result. Matched requires the same Mac, effort, template fingerprint and complete panel coverage across the two builds. For short probes, request hashes must also match. A dash indicates unavailable or unverified timing. A single set of observations per configuration cannot establish a sustained improvement. The [scorecard builder](../benchmarks/intelligence/build-scorecard.py) reads the public measurements. The JSON records release tag targets, archive digests, the control harness, the panel and the case grades. Upstream supplied build provenance. For the Unsloth package, the official release asset digest identifies the binary. No build attestation was available.
