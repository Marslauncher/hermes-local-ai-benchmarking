# Fleet benchmarks

Run the same synthetic workload on every eligible fleet system. Record the checkpoint revision, runtime build, Hermes build, configured and actual context, reasoning, cache reuse, and number of model requests. Compare the candidate with the incumbent on the same system, using fresh prefixes, the same fixture, and the same settings. [Runner and fixtures](../benchmarks/fleet/) · [Source update table](https://marslauncher.github.io/mac-hermes-local-ai/source-watch/) · [Dashboard lab](https://marslauncher.github.io/mac-hermes-local-ai/fleet-dashboard/)

## Workloads and acceptance

The prompts reproduce common project patterns such as brief follow-ups, multi-step changes, and decisions based on attached evidence. The public inputs are synthetic. The dashboard borrows layout and event types from a switch troubleshooting reference, including link transitions, VLAN, LLDP, STP, and DHCP events. The lab includes four distinct subnets, responsive-host filtering, per-IP history, diagnostics, selected-host port inventory, packet-capture results and vendor lookup state. [Dashboard task, fixture and rubric](../benchmarks/fleet-dashboard/) · [Vendor API documentation](https://macvendorlookup.com/api)

| Workload | What the model must do | What is graded |
| --- | --- | --- |
| Scripting and coding | Repair a retry classifier and cover edge cases | Correct behavior under independent tests, safe scope, and verified edits |
| System diagnostics | Interpret system resource and inference evidence | Accurate diagnosis, prioritization, and clear verification |
| Logs and incident response | Reconcile a failed deployment with service and runner logs | Root cause, mitigation, rollback, and supporting events |
| Hermes fleet management | Place work among compatible available workers | Capacity, placement constraints, model choice, and failover |
| Storage management | Recover disk headroom from inventory and dependency evidence | Protected data, retention, correct bytes, and verification |
| Hermes update and development | Check versions, stage a compatible update, and fix an agent recovery path | Release evidence, isolated validation, implementation, and rollback |
| Hermes troubleshooting, CUA and Tailscale | Triage UI and management reachability using fixture tools | Permission handling, management path diagnosis, recovery, and post-checks |
| Dashboard design and functionality | Build and demonstrate a network operations dashboard against the same four-subnet fixture | Visual hierarchy, responsive and keyboard behavior, correct metrics, and working actions |

Fixture tools read only the supplied benchmark data. Native Hermes fixtures use isolated profiles and test tools. A direct HTTP fixture checks model decision and tool-call behavior. A separate native Hermes run verifies the real harness. The dashboard lab provides deterministic network data, so it can be graded on any OS without reaching the fleet or looking up real MAC addresses.

## Fleet scorecard

This table gives the evidence-backed starting route on each system. The rates below come from earlier coding-related fixtures. New-suite measurements are added with their workload and test mode once available. A selected checkpoint here is a benchmark choice. Production rollout depends on its broader qualification.

| System | Best-tested starting route | Coding-related decode (tok/s) | Fixture and context | Native Hermes evidence |
| --- | --- | ---: | --- | --- |
| Mac A · M5 Pro · 48 GiB | Qwen4-35B-A3B UD-Q4_K_XL · Splash 1.8.0 · DFlash 2 | 174.10 / 175.47 / 175.15 | [Repository coding at about 3K / 10K / 64K](inference-watch.md#fresh-repository-coding-and-recall) | 12/12 code passes and 3/3 delegations |
| Mac B · M5 Pro · 48 GiB | Qwen4-35B-A3B Ora 3.5 bpw · Splash 1.8.0 · DFlash 2 | 258.04 / 245.21 | [Shared code at about 3K / 10K](inference-watch.md#ora-35-bpw-on-mac-b) | 12/12 code passes and 3/3 delegations |
| Windows 3090 A · 64 GiB | Stock Qwen4-35B-A3B Q4_K_M · llama.cpp CUDA | 48.53 / 48.66 / 48.08 | [Repository coding at about 3K / 10K / 64K](inference-watch.md#rtx-3090-repository-prompts-at-64k) | 4/4 code passes and 1/1 delegation |
| Windows 3090 B · 128 GiB | Qwen4-35B-A3B Compact v3 · Strata CUDA | 111.00 / 109.77 | [Shared code at about 3K / 10K, with a 16K slot](inference-watch.md#strata-compact-v3-on-rtx-3090) | [4/4 native code passes and 1/1 delegation at 64K](../results/fleet/baselines/windows-b-compact-v3-native.json) |
| Mac C · M2 Pro · 32 GiB | Qwen4-35B-A3B UD-IQ3_XXS · Splash 1.8.0-m1 + DFlash 2 | — | [64K diagnostics with Splash and llama.cpp](#splash-180-with-dflash-2-on-mac-c) | [Native diagnostics passed with six tool calls](../results/fleet/mac-c-splash-180m1-dflash2-64k-native-low.json). Coding qualification pending. |

### Initial fleet qualification

Mac B completed the eight direct fixture cases with Splash 1.8.2, DFlash 2, a 65,536-token slot and a 16 GiB expert budget. It passed all eight tool and workflow checks, including the independently graded script. None of the final answers passed the initial structured-report accuracy grader. Decode ranged from **142.96 to 172.52 tok/s** with a median of **153.72 tok/s**. This is a qualification run with one repeat per case. The earlier, quality-qualified route remains the benchmark selection for Mac B. [Per-case metrics and checks](../results/fleet/mac-b-splash-182-64k-expert16-direct.json)

Windows 3090 A completed the same eight cases on llama.cpp b13304 CUDA 12.4, the ggml-org Q4_K_M checkpoint, and a verified 65,536-token slot. Median decode was **56.60 tok/s**, with a **53.71–59.52 tok/s** range. Mean function score was **95.83%**, and mean structured accuracy was **20.83%** under the initial grader. Seven cases met every function requirement. The retry classifier missed its independent coding check. [Per-case metrics and checks](../results/fleet/windows-a-b13304-64k-direct.json)

Mac A ran the same serving configuration as Mac B. All eight answers included a JSON report wrapped in Markdown or prose. The revised parser scored those reports, resulting in eight full functionality scores and two full case passes, with median decode **151.19 tok/s**. A follow-up fixture provides canonical choices and plausible alternatives for categorical findings, so a correct diagnosis can use the same scoring vocabulary on every model. Use matching fixture digests for accuracy and speed comparisons. [Wrapped-report qualification](../results/fleet/mac-a-splash-182-64k-expert16-direct.json) · [Fixture revision and reproducibility](../benchmarks/fleet/)

Mac A completed seven cases on the canonical-choice fixture. All seven met the function checks and five passed the entire case. Scripting reached its output limit, so it has no scored result on that fixture revision. The completed cases decoded at a median of **157.70 tok/s**. [Canonical-choice results](../results/fleet/mac-a-splash-182-64k-canonical-direct.json)

Mac A also passed one native Hermes 1.0.4 diagnostics trial at Low reasoning with the same checkpoint and serving configuration. Six fixture tool calls executed over five model requests. Decode was **134.43 tok/s**, end-to-end generation was **80.33 tok/s**, and the trial took **18.398 s**. This run confirms the native diagnostics tool path. [Native Hermes receipt](../results/fleet/mac-a-splash-182-64k-native-diagnostics.json)

## Reading the metrics

- **Decode (tok/s)** uses measured tokens from server telemetry or a complete stream. A case without reliable token counts has an empty rate.
- **First token (s)** measures time from the first model request to its first streamed output, including reasoning and tool calls. **First visible (s)** measures time from the initial model request to the first text delta, including any preceding tool turns. That text may appear before the final answer. **Wall time (s)** includes all harness turns and tool work.
- **Accuracy and functionality** are separate. Accuracy checks conclusions and evidence. Functionality checks fixtures, tool results and executable acceptance tests. The dashboard also carries an independent design score.
- A candidate needs complete required coverage and tool and coding checks before displacing the current selection. Treat 5–10% quality losses as tradeoffs. Require three matched repeats and no required quality regression before a speed alert. Keep workload, mode, context, and cache state visible.

## Reasoning comparisons

The [matched fleet reasoning table](https://marslauncher.github.io/mac-hermes-local-ai/#fleet/matched-fleet-reasoning) groups repeated trials for the same case, fixture revision, checkpoint, runtime, harness, context and recorded controls. Each row shows the requested effort, the runtime's resolved effort when verified, output and thinking budgets, completed and passing case counts, mean accuracy and functionality, and median token rates and latencies. Compare each model's supported effort levels within the same group. For a new sweep, run Off and the supported reasoning levels with a shared output budget, and preserve any runtime mapping from a requested level to an effective level.

The thinking and output budgets apply to each model request. The output and reasoning token columns sum all model requests within the trial. The [measured trials table](https://marslauncher.github.io/mac-hermes-local-ai/#fleet/measured-fleet-trials) includes the effort forwarded to the provider and whether the stream carried reasoning. Reasoning token totals are available when the provider reports counts for every request. A dash means the evidence for that field is unavailable. A zero represents an explicit token count of zero. Evidence links retain the exact fixture and attempt, including separate HTTP and native Hermes runs.

The [fleet reasoning coverage table](https://marslauncher.github.io/mac-hermes-local-ai/#fleet/fleet-reasoning-coverage) counts matched trials for every system, including settings with zero attempts. Earlier native coding results also appear in measured trials with their own fixture label. The Windows 3090 B native coding baseline used Low at 65,536 context and passed four independent coding fixtures, including one verified delegation. It generated 12,464 output tokens in 321.871 s of aggregate task time, or 38.72 end-to-end tok/s. [Native coding receipt](../results/fleet/baselines/windows-b-compact-v3-native.json)

### Initial matched sweeps

Mac A ran the retry classifier and runner incident fixtures twice at each setting over direct HTTP. Splash 1.8.2 and DFlash 2 served Qwen4-35B-A3B at a 65,536-token context with INT8 KV and a 16 GiB expert budget. Each request had a 3,072-token output cap, a 1,024-token thinking cap, and strict thinking set to `auto`. All 20 trials passed. Splash served requested Medium as High, which the server recorded and the identical rendered-prompt digests confirmed. Off, Low, High and XHigh produced distinct templates. [Off and baseline timing](../results/fleet/mac-a-splash-182-reasoning-direct-off.json) · [Medium alias evidence](../results/fleet/mac-a-splash-182-reasoning-direct-medium.json) · [XHigh trial data](../results/fleet/mac-a-splash-182-reasoning-direct-xhigh.json) · [Splash effort mapping and thinking limits](https://github.com/incoai/splash/blob/dc47951c3e2b778f3acae00dfd598eaa1be59c1b/docs/server.md#default-reasoning-effort)

Native Hermes 1.0.4 on Mac A ran one runner incident and one agent recovery feature trial at each of the four distinct settings under the same server limits. Each incident trial passed. Each recovery-feature trial passed all tool and ordering checks and scored 3/4 on accuracy, missing the checkpoint about a different operation. This sweep found the same accuracy at every setting. Incident wall time grew from 10.468 s at Off to 23.674 s at XHigh, and first visible text grew from 4.468 s to 9.405 s. [Off trial data](../results/fleet/mac-a-splash-182-reasoning-native-off.json) · [Low trial data](../results/fleet/mac-a-splash-182-reasoning-native-low.json) · [High trial data](../results/fleet/mac-a-splash-182-reasoning-native-high.json) · [XHigh trial data](../results/fleet/mac-a-splash-182-reasoning-native-xhigh.json)

Mac B ran one diagnostics trial and one recovery-feature trial at each distinct effort over direct HTTP, with the same stock checkpoint and server limits as Mac A. All four diagnostics trials passed. The recovery feature scored 3/4 on accuracy and passed all function checks at every effort. Diagnostics took 6.566 s at Off, 6.033 s at Low and 9.265 s at XHigh. [Off trial data](../results/fleet/mac-b-splash-182-64k-direct-reasoning-off.json) · [Low trial data](../results/fleet/mac-b-splash-182-64k-direct-reasoning-low.json) · [High trial data](../results/fleet/mac-b-splash-182-64k-direct-reasoning-high.json) · [XHigh trial data](../results/fleet/mac-b-splash-182-64k-direct-reasoning-xhigh.json)

Windows 3090 A ran each of four distinct settings twice on system diagnostics over direct HTTP. llama.cpp b13304 served Qwen4-35B-A3B Q4_K_M with a 65,536-token context, a 2,048-token output cap and a 1,024-token server thinking cap. All eight runs passed. The provider streamed reasoning at Low, High and XHigh and did not report token counts for it. Its active template rejected Medium with HTTP 400, so Medium has no measured row. The XHigh arm ran after a private server restart with the same flags and model. [Runtime and Medium rejection evidence](../results/fleet/evidence/windows-a-b13304-reasoning-runtime.json) · [XHigh trial data](../results/fleet/windows-a-b13304-reasoning-xhigh.json)

Windows 3090 B ran one diagnostics trial and one agent recovery trial at each of Off, Low, High and XHigh. Strata 0.1.79 CUDA 13 SM86 served Qwen4 Compact v3 at 65,536 tokens with a 2,048-token output cap and a 1,024-token thinking cap. The runtime's Qwen4 dialect maps Medium to High, so the sweep used four distinct settings. All diagnostics trials passed. The recovery fixture scored 3/4 on accuracy and passed all function checks at every effort. Diagnostics ranged from 110.15 to 115.03 tok/s, while wall time rose from 7.158 s at Off to 17.364 s at XHigh. [Off trial data](../results/fleet/windows-b-strata-compact-v3-reasoning-off.json) · [Low trial data](../results/fleet/windows-b-strata-compact-v3-reasoning-low.json) · [High trial data](../results/fleet/windows-b-strata-compact-v3-reasoning-high.json) · [XHigh trial data](../results/fleet/windows-b-strata-compact-v3-reasoning-xhigh.json) · [Runtime evidence](../results/fleet/evidence/windows-b-strata-compact-v3-runtime.json)

Mac C qualified the 28.74 GB Qwen4 UD-IQ3_XXS checkpoint on its 32 GiB M2 Pro at a verified 65,536-token slot. An earlier all-CPU expert placement started but prefilled its first 256 tokens at only 5.32 tok/s. The completed diagnostics baseline used llama.cpp b13304 with 29 CPU MoE layers, remaining eligible layers on Metal, Q8_0 KV and mmap with lazy loading. With reasoning Off, the six-tool diagnostic passed in 145.912 s at 6.29 tok/s decode. Its active template rejects Medium with HTTP 400. [Completed baseline](../results/fleet/mac-c-b13304-mixed-64k-reasoning-off.json) · [CPU-expert admission evidence](../results/fleet/evidence/mac-c-all-cpu-moe-preflight.json) · [Mixed-route settings](../results/fleet/evidence/mac-c-b13304-mixed-64k-reasoning-runtime.json) · [Checkpoint files](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ3_XXS)

An authenticated receipt pull confirmed that the initial sweep stopped during Low and the private listener closed. The Low receipt records its start and contains zero scored results. High and XHigh have no receipts from that sweep. [Recovered lifecycle evidence](../results/fleet/evidence/mac-c-b13304-mixed-64k-reasoning-runtime.json)

A separate SSH-launched retry finished Low, High and XHigh with the same fixture, model, 64K context, 2,048-token output cap, 1,024-token thinking cap and 200-second task deadline. Every trial passed all accuracy and tool checks. Low reached 12.44 tok/s in 74.240 s, High reached 10.94 tok/s in 109.714 s, and XHigh reached 10.19 tok/s in 170.591 s. The runtime streamed reasoning in those three trials without reporting reasoning token totals. Off came from the initial server start, so its timing is indicative. The retry closed its private listener. [Low trial](../results/fleet/mac-c-b13304-mixed-64k-reasoning-low.json) · [High trial](../results/fleet/mac-c-b13304-mixed-64k-reasoning-high.json) · [XHigh trial](../results/fleet/mac-c-b13304-mixed-64k-reasoning-xhigh.json) · [Retry settings and teardown](../results/fleet/evidence/mac-c-b13304-mixed-64k-reasoning-retry.json)

### Splash 1.8.0 with DFlash 2 on Mac C

Official Splash 1.8.0 returned exit 70 on the M2 Pro device check because the engine requires Apple GPU family 9. The community `1.8.0-m1` build at `353e4daf44f681482a5d77e111e95aaf53284230` admitted Apple8. The first port startup found a change-time mismatch in generated GGUF metadata on a secondary NTFS volume. A retry kept the large assets there and generated its private model metadata on APFS. The fixed route served the existing 28.74 GB Qwen4 UD-IQ3_XXS weights and the 790.33 MB Inco BF16 draft at a verified 65,536-token context. It used one slot, INT8 KV, an 8 GiB expert store, a 24 GiB Metal budget and SSD prefix caching disabled. [Official release](https://github.com/incoai/splash/releases/tag/1.8.0) · [M2 port and archive](https://github.com/paperniuk/splash/releases/tag/1.8.0-m1) · [Pinned draft](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe) · [Runtime evidence and artifact hashes](../results/fleet/evidence/mac-c-splash-180m1-dflash2-runtime.json)

All four direct diagnostics trials passed accuracy and six tool checks at the same fixture digest and output, thinking and deadline caps used with llama.cpp. Medium rendered the same prompt as High. Separate server starts and expert placement differ between the runtimes. Each cell represents one trial. [Off trial](../results/fleet/mac-c-splash-180m1-dflash2-64k-off.json) · [Low trial](../results/fleet/mac-c-splash-180m1-dflash2-64k-low.json) · [High trial](../results/fleet/mac-c-splash-180m1-dflash2-64k-high.json) · [XHigh trial](../results/fleet/mac-c-splash-180m1-dflash2-64k-xhigh.json)

| Reasoning | llama.cpp decode (tok/s) | Splash + DFlash 2 decode (tok/s) | llama.cpp wall (s) | Splash + DFlash 2 wall (s) | Draft tokens accepted / proposed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off | 6.29 | 44.81 | 145.912 | 16.236 | 371 / 639 |
| Low | 12.44 | 46.70 | 74.240 | 16.000 | 353 / 494 |
| High | 10.94 | 46.14 | 109.714 | 22.833 | 542 / 765 |
| XHigh | 10.19 | 48.27 | 170.591 | 31.384 | 869 / 1,215 |

The separate native Hermes Low trial passed all checks, executed six fixture tools and measured 42.26 tok/s decode, 20.401 s to first visible text, and 48.648 s wall time. It accepted 761 of 1,122 proposed draft tokens. Run the [public Fleet fixture driver](../benchmarks/fleet/README.md) against the exact private backend to repeat both modes. [Native Hermes trial](../results/fleet/mac-c-splash-180m1-dflash2-64k-native-low.json)

### DeepSeek 1214 with Abyss on Windows 3090 B

A separate 65,536-token native Hermes Low experiment tested the repaired DeepSeek tool formatting. The extended trial returned the expected delegate marker, edited the coding fixture and passed independent tests. Its final reply timed out after 375.010 s. The observed 5.331 end-to-end tok/s describes an incomplete fixture. The benchmark retains Qwen4 Compact v3 as the selected Windows 3090 B route. [Direct HTTP recovery and native test comparison](inference-watch.md#deepseek-native-coding-acceptance-at-extended-deadline)

#### DeepSeek bounded Low reasoning trial

Using an engine-verified 256-token thinking budget, the DeepSeek 1214 native Low trial passed its typed API checks, native delegation, coding acceptance and final answer. The 364.262-second run generated 2,054 tokens, including 635 reported reasoning tokens, at 5.639 end-to-end tok/s. Keep it distinct from the unbounded Low control and from the selected Compact v3 Qwen4 route. [Reasoning and tool evidence](inference-watch.md#deepseek-native-hermes-completion-with-bounded-low-reasoning)

## Update checks

Before each scheduled benchmark, refresh the source inventory and resolve the latest relevant release, model revision, or linked development head. The source table records previous and current checked versions and the time of the check. Green indicates a detected update. Newly resolved artifacts are pinned and tested in isolation. Compatibility failures and blocked updates stay in the report, and earlier pins remain available for matched controls. [Source inventory and checker](../benchmarks/source-watch/) · [Live update table](https://marslauncher.github.io/mac-hermes-local-ai/source-watch/)

## Hermes v1.0.6 native reasoning diagnostics on Mac A

The pinned Hermes v1.0.6 environment and Splash 1.8.2 served stock Qwen4 with the Inco DFlash 2 draft, INT8 KV, a genuine 65,536-token slot, one request lane, a 1,024-token thinking budget and a 3,072-token per-request output budget. Each native diagnostics trial had a fresh Hermes profile with the synthetic MCP fixture and distinct session ID. The matching fixture digest was `6b2f2d9ad9f2ae12d43d58a0f9b36f9b676bd41fb56408d7a20aa8a5adcb4d19`. The initial base environment stopped before reaching the provider on five attempted trials. Installing the pinned MCP extra (`mcp` 2.3.0) recovered the native route. [Pinned Hermes](https://github.com/NousResearch/hermes-agent/tree/bfc3c81caa2837c53baa6930c3c9a458b1c0acc0) · [Pinned Splash](https://github.com/incoai/splash/releases/tag/1.8.2) · [Admission and recovery evidence](../results/inference-watch/2026-12-18-mac-a-native-fleet-reasoning-recovery.json)

| Expert budget (GiB) | Run | Requested effort | Effective effort | Passed / planned (count) | Reasoning (tokens, median) | Decode (tok/s, median) | First generated (s, median) | First visible (s, median) | Wall (s, median) | End-to-end (tok/s, median) |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | [Initial sequence](../results/fleet/mac-a-splash-182-native-v106-16g-off-20261218.json) | Off | Off | 3/3 | 0 | 126.18 | 1.18 | 1.18 | 14.79 | 33.33 |
| 16 | [Initial sequence](../results/fleet/mac-a-splash-182-native-v106-16g-low-20261218.json) | Low | Low | 1/3 | 365 | 129.49 | 1.20 | 6.86 | 17.80 | 50.73 |
| 12 | [Initial sequence](../results/fleet/mac-a-splash-182-native-v106-12g-off-20261218.json) | Off | Off | 3/3 | 0 | 100.67 | 1.27 | 1.27 | 16.71 | 28.37 |
| 12 | [Initial sequence](../results/fleet/mac-a-splash-182-native-v106-12g-low-20261218.json) | Low | Low | 3/3 | 506 | 95.38 | 1.28 | 7.69 | 23.38 | 47.69 |
| 12 | [Initial sequence](../results/fleet/mac-a-splash-182-native-v106-12g-medium-20261218.json) | Medium | High | 3/3 | 556 | 96.37 | 1.28 | 8.10 | 24.82 | 50.26 |
| 12 | [Initial sequence](../results/fleet/mac-a-splash-182-native-v106-12g-high-20261218.json) | High | High | 1/3 | 521 | 102.76 | 1.28 | 6.91 | 23.60 | 52.12 |
| 12 | [Fresh restart](../results/fleet/mac-a-splash-182-native-v106-12g-high-restart-20261218.json) | High | High | 3/3 | 683 | 95.45 | 1.29 | 9.14 | 26.16 | 51.83 |
| 12 | [Fresh restart](../results/fleet/mac-a-splash-182-native-v106-12g-xhigh-restart-20261218.json) | XHigh | XHigh | 3/3 | 979 | 95.52 | 1.31 | 9.98 | 31.05 | 56.75 |

All 20 completed native trials passed every accuracy and functionality check. The 16 GiB sequence stopped during its second Low attempt at the pressure guard. The 12 GiB sequence completed Off, Low and Medium three times each and one High trial before the next pressure stop. Restarting the bounded 12 GiB server completed three High and three XHigh attempts. Both the backend alias and identical template digests verify that requested Medium resolves to High. The restart forms a separate cohort because the server cache was newly initialized.

With the 12 GiB budget, the initial sequence completed the diagnostic fastest at Off. Low and Medium took longer and generated more reasoning tokens. The resumed XHigh trials used a median 979 reasoning tokens in 31.05 seconds. End-to-end token rates include reasoning output, so total task wall time also matters. The fixture scores did not vary across completed runs. More complex tasks are needed to establish a reasoning-related accuracy improvement. The regular production endpoint recovered its 524,288-token context with normal pressure, nominal thermals, and zero active or waiting requests.

## December 19 native expansion coding follow-up

One pending native Hermes v1 coding case ran on the independent Windows 3090 B using the official Muse Glimmer 1.5 QAD INT4 GGUF and official DFlash 2 draft. The active CUDA runtime verified all 53 target layers and all six draft layers on the GPU, F16 KV and a 65,536-token slot. The isolated Hermes source was pinned at `364f6582025d4c9c85690e1030924699f175b02d`. The exact supplied coding fixture and independent grader were verified against commit `75654ed5c7d29e70df8ecfdfc33f850321bb3685`.

| System | Model and runtime | Context (tokens) | Reasoning (requested / effective) | Score (/100) | Decode (tok/s) | E2E (tok/s) | Wall (s) | Requests verified | Samples (n) | Evidence |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Windows 3090 B | Muse Glimmer 1.5 QAD INT4 · llama.cpp b13468 CUDA 12.4 · DFlash 2 | 65,536 | Medium / strength 32 | 100 | 157.48 | 49.55 | 68.90 | 9/9 | 1 | [Receipt](../results/capability-showdown/muse-glimmer-15/coding/dec19-expansion-native-v1/receipt.json) · [Grade](../results/capability-showdown/muse-glimmer-15/coding/dec19-expansion-native-v1/grade.json) |

The expansion trial enforced temperature 0, seed 42, a 4,096-token per-request output cap, 12 tool turns, and a 420-second agent budget (425-second outer limit). It passed all 12 hidden contract cases and preserved the input. The independent grader awarded 100/100, with 3,414 generated tokens and a complete final answer. Engine decode uses completed generation intervals weighted by tokens. End-to-end throughput includes prefill and tool execution. Separate first-token latency was not instrumented and remains blank. The private listener and lock closed, and the GPU returned to its original 22,944 MiB free.

This single observation uses a different native Hermes revision and time/turn budget from the original seven-category matched cohort. It is shown as a secondary result in the [Muse model card](https://marslauncher.github.io/mac-hermes-local-ai/capability-showdown/#muse-glimmer-15) and excluded from the matched score and throughput medians. The result does not establish a repeatability or improvement threshold. [Runtime and protocol reproduction](../benchmarks/capability-showdown/methods/windows/README.md#december-19-muse-native-expansion-coding).


## December 19 native reasoning follow-up

Fresh standalone Mac A Splash 1.8.2 and 1.9.0 runs each completed the shared native dependency-stages fixture at requested Low on a 65,536-token server cap, 16 GiB expert budget and identical stable Hermes revision. The original ledger-retaining runs stopped at the memory guard before native completion; each fresh native-only reload passed the independent code and delegation gates. Reported reasoning counts are persisted Hermes usage. Provider template resolution was uninstrumented for these Mac trials. [Matched Mac A runtime and context report](inference-watch.md#splash-190-versus-182-on-mac-a)

Windows 3090 A completed one qwen4_fast v0.4.1 native dependency-stages trial at 64,000 context, with requested and sent Medium mapped to a verified High chat template on all nine provider requests. Windows 3090 B's three admissions stopped before provider inference. They remain linked as infrastructure attempts without capability results. These workflows are tracked separately from the matched fleet reasoning distribution, and the alias does not establish an independent Medium effort. [Windows alias and admission evidence](architecture-sweep.md#qwen4_fast-native-medium-alias-at-64000-context)
