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
| Mac C · M2 Pro · 32 GiB | Local qualification pending | — | Qwen4-35B-A3B UD-IQ3_XXS candidate staged separately | No measured local baseline yet |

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

## Update checks

Before each scheduled benchmark, refresh the source inventory and resolve the latest relevant release, model revision, or linked development head. The source table records previous and current checked versions and the time of the check. Green indicates a detected update. Newly resolved artifacts are pinned and tested in isolation. Compatibility failures and blocked updates stay in the report, and earlier pins remain available for matched controls. [Source inventory and checker](../benchmarks/source-watch/) · [Live update table](https://marslauncher.github.io/mac-hermes-local-ai/source-watch/)
