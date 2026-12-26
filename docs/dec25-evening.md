# Qwen4 at Low reasoning on two M5 Pro Macs and one RTX 3090

[Compare releases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-low-versions) · [Mac effort chart](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-192-effort) · [RTX 3090 effort chart](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/seppia-085-effort) · [Raw measurements](../results/architecture-sweep/dec25-evening.json) · [Earlier settings](dec25-splash-effort.md)

**Low answered 48 of 54 questions correctly on each machine.** On the Macs, Low passed every question High passed and solved two more on A and three more on B. On Windows 3090 B, Low and High tied and Low finished about a minute sooner. The two platforms used different quants, engines, context limits and timing methods. Compare changes within a machine.

For a bounded coding or delegation job, Low is the strongest of the three tested Qwen4 settings on this evidence. Off is worth considering for a mechanical edit with an exact output check. The Mac A Off run missed one of the four programming exercises. Neither update has earned a change to the production default.

## What counted

Each arm gets one point per correct answer on the same 54 selected questions across seven datasets. Blank replies count as misses. The normalized grade accepts explicit option and numeric answers where applicable. Format checks are separate. Four HumanEval+ answers run through the isolated evaluator. [Dataset coverage and limitations](intelligence-benchmark-methodology.md) apply. The pilot is too small to assign a human proficiency level or an overall industry ranking.

The reasoning template produced the same model input for Medium and High. Only High was counted. We used temperature zero, a one-hour limit per direct call and up to 32,768 generated tokens including reasoning. No scored answer was replaced. Request time sums all calls, including failures. Median first visible time covers replies that displayed text. A single pass per setting can reveal failure modes, but cannot establish a repeatable speed gain.

## M5 Pro · oMLX 0.8.9 with Splash 1.9.2

[Per-question results](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-192-effort-cases) · [Scores by dataset](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-192-effort-subsets) · [Hermes tasks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-192-effort-tasks) · [Direct code edits](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-192-edits)

| System | Effort | Correct (/54) | Code (/4) | Blank (/54) | Median decode (tok/s) | Median first visible (s) | All requests (min) | Delegation (s) | Code repair (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | Off | 45 | 3 | 0 | 140.92 | 0.284 | 4.11 | 14.36 | 20.08 |
| Mac A | Low | 48 | 4 | 2 | 136.87 | 0.977 | 12.82 | 17.93 | 22.08 |
| Mac A | High | 46 | 4 | 2 | 135.57 | 1.283 | 13.89 | 18.26 | 40.09 |
| Mac B | Off | 46 | 4 | 0 | 139.72 | 0.305 | 4.56 | 13.13 | 19.83 |
| Mac B | Low | 48 | 4 | 2 | 142.20 | 0.989 | 11.40 | 16.38 | 21.59 |
| Mac B | High | 45 | 4 | 2 | 150.60 | 1.325 | 10.72 | 17.99 | 44.20 |

**Two unanswered questions consumed about two-thirds of each Low run.** The same MMLU-Pro and AIME cases exhausted the output budget on both machines. They used 497.20 of 769.37 seconds on A and 455.92 of 684.12 seconds on B. The median wait of under a second for the answers that appeared hides this cost. The blank cases used almost their entire budget on reasoning.

Relative to 1.9.1, Low gained one correct answer on each host, an AIME problem on A and an instruction-following problem on B. Low median decode fell 11.03% on A and 4.42% on B. All 324 prompt lengths matched the earlier runs. The expert cache allocation changed alongside the engine, so this comparison cannot attribute either change to the release alone.

Both independent 48 GiB Macs used the same Qwen4-35B-A3B Unsloth UD-Q4_K_XL checkpoint, IncoAI DFlash2 draft, INT8 KV and BF16 activations. The [Splash release](https://github.com/incoai/splash/releases/tag/1.9.2) initially reported 65,521 usable tokens with automatic allocation. Both stopped before scoring. A separate configuration reserved 13 GiB for experts inside the same 21 GiB budget. It exposed 311,281 slots but the measured context remained 65,536. No long-context recall claim follows from the allocation.

All 12 native Hermes 1.0.8 tasks passed, including both High delegation tests. The scoring run on 1.9.1 still records its original Mac B High interruption. Delegation required a real child and correct result. Repair required a changed implementation, intact fixtures and successful visible and independent tests. All 61 observed model calls matched the requested effort with zero cached tokens. Each task had up to 64 turns and two hours. Ordinary memory warnings did not interrupt work. Available memory stayed above 8 GiB during sampling, and peak swap growth stayed below 1 MiB.

All 18 short direct edits matched the expected source after trimming outer whitespace. These warm, uncached edits each rename a prefix in 18 Python definitions. With reasoning Off, median decode was 337.29 tok/s on A and 381.54 tok/s on B. Each variant ran once. Direct decode counts generated tokens from the first generated chunk through completion. Native time also covers agent actions, tool output and verification.

## Windows 3090 A · waiting for an idle GPU

Two independent 30-second checks found GPU use above the 12% admission threshold in 59 of 60 samples. Remote desktop video encoding remained active. No new model ran on A, so the Windows comparison covers B only.

## Windows 3090 B · Seppia 0.8.5 versus 0.8.4

**Low remains the strongest setting on this pilot.** Low and High solved the same 48 questions. Low returned all 48 in the required format and completed the panel 63.76 seconds sooner. High had 41 strict passes. Off finished in 64.30 seconds and passed three of four programming checks. The gap between the two versions was small on the direct tests, and native coding qualification remains open.

| Reasoning | Correct (/54) | Strict + code (/54) | Code (/4) | Request time (s) | Median first visible (s) | Sustained decode (tok/s) | Excluding caps (tok/s) | 0.8.4 excluding caps (tok/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | 46 | 38 | 3 | 64.30 | 0.094 | 465.53 | 465.53 | 465.66 |
| Low | 48 | 48 | 4 | 190.86 | 0.264 | 458.88 | 457.40 | 457.75 |
| High | 48 | 41 | 4 | 254.61 | 0.395 | 463.85 | 451.16 | 451.14 |

The [0.8.4 controls](dec25-splash-effort.md) and 0.8.5 used identical questions and grading. Every pass and miss matched across releases. At each setting, 52 of 54 saved visible replies were identical. Each correct answer earns one point. The strict score requires the specified format on 50 questions. Both scores use the same isolated HumanEval+ tests for four programs. Each run used temperature zero, a 64,000-token context, up to 32,768 generated tokens and 3,600 seconds per question. The renderer mapped Medium to High, so only three settings had distinct panels.

### Why High looks slower

The full High rate fell from 503.01 to 463.85 tok/s. Both releases reached the output cap and missed AIME case 24. On 0.8.4 that answer included a repeated 1,647-character passage. The same offline detector, `visible-passage-v1`, found no qualifying repetition in any of the 162 new direct replies or seven final Hermes messages. One observation cannot establish that the release fixed the issue.

All questions count toward the score and the full rate. For the separate timing sensitivity check, excluding capped answers leaves 53 questions each on Low and High and 54 on Off. On High those 53 questions ran at 451.16 tok/s versus 451.14 previously. Sustained decode divides generated tokens, including reasoning, by the sum of per-request decode seconds estimated from the provider rates. Request time includes prompt processing. First-visible latency starts at submission and ends at the first displayed text.

### Native Hermes and the coding diagnostic

Hermes 1.1.1 finished all seven tasks. The six fully graded tasks earned **566/600 versus 587/600**. Delegation, offline search, SVG illustration and the interactive dashboard earned 100 each. Troubleshooting earned 91, losing four points for incomplete evidence and five for unnecessary network or driver changes. Object design earned 75, losing ten points for footprint and height checks and fifteen for mounting-hole geometry.

The original coding submission earned 15 static points for a parseable function and authored tests. Its standalone example imported `json` and `os`, which the restricted evaluator rejects anywhere in the file. It stopped before running the functional and input-preservation checks worth 85 points. The original rubric total remains 581/700 with those 85 points untested. We excluded coding from both six-task comparisons.

**Separate diagnostic, excluded from scoring.** We removed only the trailing standalone example. The function, helpers, constants and allowed mapping declaration were byte-identical. The same isolated evaluator passed all 12 functional checks and confirmed unchanged inputs in all 12. No new generation, broader permissions or score replacement was involved. This establishes the behavior of the extracted function within the fixture. The original file still requires review before delegation.

Across seven workflows, total wall time increased from 573.06 to 936.25 seconds. The median task decode rate fell from 330.91 to 320.22 tok/s. Pooling provider token counts after first-token adjustment over measured decode seconds gave 290.16 tok/s on 0.8.5. Per-call rendered effort markers and native first-visible times were unavailable. The default template rendered Low, and 86 of 92 observed calls explicitly requested Low.

- The provider recorded 151,037 generated tokens. Hermes counted 132,524 across 86 calls. The six calls without an explicit effort setting accounted for the entire 18,513-token difference. Their purpose was unverified.
- Seventeen of 31 illustration calls and 13 of 20 dashboard calls had less than the full 32,768-token reply allowance remaining. Both workflows retain their grades. Their timings are ineligible for a matched full-budget comparison. The harness allowed 64 turns and 7,200 seconds per task.

### Version and memory controls

This run used Seppia 0.8.5 CUDA 13.4 (`a34f3d7fe0c6`), Hermes 1.1.1 (`4f19896848cf`), Unsloth Qwen4-35B-A3B UD-IQ4_XS (`3260a77d6f04`), RadixArk DFlash2 (`162f0a55c9d0`, seven draft tokens) and INT8 KV. Both builds had a 20 GiB GPU budget. Cache capacity changed from 9,922 to 9,842 of 10,240 routed experts. The new build reported 38 of 40 layers in VRAM and 2,005 MiB free after load. Host memory backed all 40 layers, with 16.70 GiB of pinned expert weights and 10.73 GiB for PLE. GPU-only, physical SSD streaming and CPU-only modes remain unverified. The observed placement differences and single runs rule out a version-only speed claim.
