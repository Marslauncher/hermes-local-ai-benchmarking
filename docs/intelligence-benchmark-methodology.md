# Intelligence and capability benchmarking

The intelligence scorecard records measured quality, coverage, exact model and runtime revisions, and requested/effective reasoning. It places measured accuracy ahead of raw generation speed in the dashboard. Historical public accuracy samples and native Hermes first-pass capability grades are retained in separate cohorts. Their test protocols differ and their numbers cannot be mixed into one weighted result.

## December 23 standalone update

The four machines ran independently. Each complete pilot has 54 selected cases. A correct final answer earns one point. Malformed responses count against the strict score. Normalized scoring accepts an otherwise clear answer in the supported forms. The four HumanEval+ answers must pass independent tests in an isolated evaluator. Blank responses score zero. These results measure performance on this sample. They do not establish a human proficiency level.

### When time to first answer matters

The [Glimmer prefill results](../results/architecture-sweep/dec23-standalone/splash-1375.md) compare released Splash 1.9.1 with two settings of the same PR build and runtime Metal compiler adaptation. Only the INT8 prefill switch differs across the PR measurements. On fresh 16,271-token prompts it reduced the median wait for visible text from 30.26 to 20.34 seconds on Mac A and from 28.82 to 19.18 seconds on Mac B. Immediate repeats already took under two seconds. Code generation speed alone would miss the improvement in reading a large new input.

The [direct task measurements](../results/architecture-sweep/dec23-standalone/splash-1375-samples.json) include unsuccessful attempts. At Low reasoning the enabled build scored 47/54 and 48/54, versus 47/54 and 45/54 for stable. All six native runs across the two hosts passed native Hermes checks. With 32,656 fresh input tokens, the median wait fell from 67.88 to 44.54 seconds on Mac A and from 58.66 to 37.79 seconds on Mac B relative to stable. All 144 fresh and cached retrievals returned all six codes in order.

### Repeated conversation turns

With Qwen4 DFlash2 and tqLLM PR 438, median first-token latency across 27 follow-ups dropped from 12.86 to 0.38 seconds on [Mac A](../results/architecture-sweep/dec23-standalone/tqllm-438-mac-a.json) and 13.44 to 0.39 seconds on [Mac B](../results/architecture-sweep/dec23-standalone/tqllm-438-mac-b.json). This measures cache reuse on a fixed conversation history with reasoning Off and a 512-token response limit. Both builds passed all follow-ups. On both Macs the new build passed 28 of 33 strict checks overall versus 29 for its parent. All three edited prompts failed the new build's JSON checks. Validate structured output after changing older messages.

The separate Low pilot on Mac A used a 32,768-token allowance. The two builds gave identical visible answers and scored 45/54. Case 33 reached the limit on both. The later test of the repeated-passage guard is excluded from both scores. Mac B had completed its 33 matched speed pairs at collection. Its 54-case quality result is pending.

### Choosing a Windows runtime

[Eleven completed direct panels](../results/architecture-sweep/dec23-standalone/windows.json) cover [594 case measurements](../results/architecture-sweep/dec23-standalone/windows-cases.json). Unsloth Low scored 48/54 on both RTX 3090s, one answer ahead of the new llamAmpere version. The earlier control below scored 50/54. Each tested effort ran once. Neither update displaces that reference on these scores.

On Windows 3090 B the new qwen4_fast bridge reserved 512 tokens for a final answer. It eliminated two blank answers and kept 47/54. Sustained decode rose from 453.67 to 461.87 tok/s, while total request time increased from 237.20 to 242.61 seconds. The hybrid route uses different weights and placement. Cache state was not matched across revisions. Native Hermes task completion requires separate verification.

A CUDA launch failure interrupted Unsloth Off on B. A separate Seppia Low run stopped below its free-VRAM floor. Partial runs remain visible in the source file and do not receive a full score. Scheduling priority changed during this batch. Do not attribute a performance change to scheduling without an independent control. Temperature, memory and request safeguards remained active. The reference configurations are unchanged.

## Qwen4 on RTX 3090 by reasoning effort

[The paired comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-fast-reasoning) uses 54 distinct questions on each independent PC. **The highest score was 50/54 with llamAmpere Low. The fastest complete batch was qwen4_fast hybrid Off with 46/54 in about one minute.** Among the faster configurations, Low earned one extra point. Both Low and High used over two minutes on two questions that exhausted their output budgets without returning visible answers.

| Effort | Control correct (/54) | Hybrid correct (/54) | Hybrid code (/4) | Hybrid blanks (count) | A hybrid sustained (tok/s) | B hybrid sustained (tok/s) |
|---|---:|---:|---:|---:|---:|---:|
| Off | 43 | 46 | 3 | 0 | 479.88 | 472.22 |
| Low | 50 | 47 | 3 | 2 | 469.25 | 453.67 |
| High | 47 | 46 | 4 | 2 | 475.12 | 467.05 |

The answer counts in this table held separately on each PC. In the Off comparison, hybrid fixed six answers and lost three. At Low it lost three and gained none. At High it fixed two and lost three. Only High passed all four hybrid coding exercises, a small sample that still needs separate Hermes workflow checks. The [Low agent tests](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-fast-low-tasks) remain the relevant comparison for delegation.

### What the comparison measures

- Each task earns one point for a correct final answer or successful independent code tests. Wrong or blank replies earn zero. The seven subsets and exact extraction rules are the same as in the Low study below.
- Both PCs completed 54 direct requests per route and distinct effort. Medium produced the same rendered input as High in the hybrid preflight. The control also mapped Medium to High. Scoring it again would duplicate a setting.
- Off and High add 216 new direct trials. We reused the verified greedy [hybrid Low](../results/architecture-sweep/dec23-qwen4-fast-low.json) and [control](../results/architecture-sweep/dec23-qwen4-direct.json) receipts. Each request had 64,000 context tokens, a 32,768-token output allowance, a one-hour deadline and temperature zero. Every prompt had the same token count as its paired control. The providers did not report a separate reasoning token total.
- Each scored hybrid panel started in a fresh process. Warmup probes ran separately for Off and High. The control shared process state across earlier work. The runtime, quant, cache treatment, memory placement and speculation differ. Comparing complete configurations helps choose a route. It cannot isolate the effects of DFlash2, host memory or a particular CUDA optimization.
- The sustained rate includes failed attempts and uses the provider timing formula below. All servers closed after testing. These single passes cannot establish repeatability, so production choices stay unchanged.

[Question-level grades, timings, artifact pins and paired differences](../results/architecture-sweep/dec23-qwen4-fast-reasoning.json)

## Which Glimmer setting works for Hermes tools?

[Both Macs ran the same two coding tasks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/glimmer-hermes-effort). **Low took 60.84 seconds on Mac A and 58.72 seconds on Mac B.** Low, Medium and High each passed the structured tool check and both tasks. Among those three settings, Low finished first on each Mac. One attempt per setting gives a useful starting point for bounded tasks with tests. It cannot establish that Low will match High on harder work.

The benchmark used the same Muse Glimmer 1.5 30B INT4 Q4_K target, BF16 assistant, Splash 1.9.1, DFlash2, INT8 KV, 20 GiB runtime cap and Hermes 1.0.8. Both systems ran independently. The Mac B Low and Medium rows reuse verified [earlier receipts](../results/architecture-sweep/dec22-glimmer-mac-native-20g.json). The inventory task and the dependency task each earn one point for a clean exit, unchanged fixtures and passing visible and independent tests. The second also requires verified delegation. The task clock includes calls and tools, with warmup and structured tool validation measured separately. Every model call had up to 32,768 output tokens in a 65,536-token window. Each task allowed up to 64 turns and 7,200 seconds.

### Why Off needs its own check

On both Macs the ordinary Off preflight completed a synthetic delegation. All five requests on each Mac carried `none`. Usage still reported **77 reasoning tokens on Mac A and 74 on Mac B**. Both preflights remained unscored. The earlier 24 GiB direct pilots on [Mac A](../results/intelligence/reasoning-mac-a-muse-splash191-32768-off.json) and [Mac B](../results/intelligence/reasoning-mac-b-muse-splash191-32768-off.json) reported zero reasoning tokens for all 54 cases per Mac.

[Splash 1.9.1 handles tool calls separately](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/server/frontend.py#L1225-L1275). With tools available, an effort of `none` can hide reasoning while usage still counts it. The [explicit thinking budget](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/server/frontend.py#L1554-L1565) of zero constrains generation to a tool call or an answer. We tested this setting separately with the same 32,768-token answer allowance.

**Zero reasoning still did not produce a usable tool response.** On each Mac all four parent calls returned HTTP 200 and reported zero reasoning tokens. Each stopped with four output tokens, no visible text and no tool call. No child request occurred. We marked the preflight blocked and left the task scores blank. Low is the lightest verified setting for these tool workflows. The generation stop needs investigation before testing a zero budget again.

## Which Apple Silicon improvements merit a separate comparison?

- [tqLLM PR 438](https://github.com/turbo-tan/tqllm/pull/438) reports a drop from 9.49 to 0.35 seconds to the first token on repeat turns of a ten-turn coding chat on a 48 GB M5 Pro. The test used Qwen4 MLX MXFP4 and DFlash2. Our Qwen4 serving weights are GGUF. A fair trial needs the same MLX weights on both revisions, with full replay, prefix reuse and an edited prefix. The patch also changes when sparse attention starts.
- [Splash PR 1375](https://github.com/incoai/splash/pull/1375) reports 26–31% lower cold first-token latency for Glimmer Q4_K on an M5 Ultra. Test prefill separately from decode, with the same Q4_K checkpoint, activation mode and Neural Engine setting. This result is external and the M5 Pro still needs a matched comparison.

[Source checks, candidate revisions and native task evidence](../results/architecture-sweep/dec23-daily-qualification.json)

## Can Qwen4 Low keep its score at 400–500 tok/s?

**Result.** Qwen4 Low cleared 400 tok/s on each direct configuration of qwen4_fast. The best score was 47/54 compared with 50/54 for the control, a drop of 5.56 percentage points. DFlash2 alone reached 472.68 tok/s on A and 455.85 on B. Hybrid was the only fast setting tested through Hermes. It matched or nearly matched the control task scores and completed the seven workflows in 10.41 and 13.34 minutes. These results support using hybrid for bounded tasks with independent checks, while keeping the control for accuracy-sensitive work.

The [54-question comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-fast-low) uses the same seven scored subsets on each independent RTX 3090. Each correct answer earns one point. An incorrect, missing or unusable answer earns zero. The panel covers 14 MMLU-Pro, 8 ARC Challenge, 8 GSM8K, 8 strict IFEval, 6 AIME 2024, 6 integer MATH-500 and 4 HumanEval+ questions. HumanEval+ uses independent code tests. GPQA Diamond was unavailable and contributes no points to either side. Both hosts repeat the same questions, so the combined results still describe 54 distinct items. The pilot supports a decision about these tasks. It cannot establish statistical equivalence on new projects.

Each host's reference is the earlier Qwen4-35B-A3B Low run with Xylolabs 24GB-FULL, llamAmpere 0.9.2 and Q4_0 KV. It answered 50 of 54 correctly. The comparison uses the [qwen4_fast v0.4.1 Windows release](https://github.com/chenwainuo/qwen4_fast/releases/tag/v0.4.1), [packed UD-IQ4_XS target, DFlash2 Q4 draft and host PLE table](https://huggingface.co/chenwainuo/Qwen4-35B-A3B-qwen4_fast/tree/19470ce0e2f23c891123b288879d9396980a437e), INT8 KV, four prefix cache slots and 768 MiB of VRAM reserve. All 10,240 routed experts were GPU resident. Host memory still held the PLE table. We changed precision, runtime and decoding together, so this comparison cannot isolate the effect of any one of them.

### Direct runs

All runs use a 64,000-token context, up to 32,768 generated tokens per question including thinking and a one-hour deadline per call. We checked the tokenized Low marker on every fast request. Each new qwen4_fast configuration started with a fresh private server. The earlier control shared a process with a speed probe and the Off run. We kept the same order, grading code and response limits.

- **Hybrid** combines DFlash2 speculation with prompt matching. This and the next two settings use temperature zero.
- **DFlash2 only** disables prompt matching. On each PC the final answer text matched hybrid for all 54 questions. Both settings scored 47/54. The two additional blanks were MMLU-Pro 11910 and AIME 2024 case 63. The third deduction came from HumanEval 22. Its integer filter also accepted booleans. This behavior failed the independent tests. The blank attempts consumed about 64% of request time on each PC. Considering only correct answers, sustained decode was 514.61 tok/s on A and 495.09 on B.
- **Hybrid with 4,096 thinking tokens** tests a separate limit on the initial thinking phase. The bridge can close that phase once and resume generation. It intervened on three questions per PC. This eliminated both blanks but lost a previously correct AIME answer (case 62), leaving 46/54. The full output allowance remains 32,768. This follow-up checks whether giving the model space to answer changes correctness.
- **Sampled hybrid** tests the controls supported by the bridge from [Qwen's thinking recommendations](https://huggingface.co/Qwen/Qwen4-35B-A3B#best-practices). Temperature is 1.0, top-p is 0.95, top-k is 20 and seed is 42. There is no separate thinking limit. This recovered the fourth coding point, but each PC scored 45/54 overall, with two blanks. One seed gives a replication check, with no estimate of variation across samples.

Sustained decode divides total generated tokens by the sum of each request's generated tokens divided by its provider-reported decode rate. Median decode gives equal weight to each request. Both include reasoning. A blank can consume the entire token allowance at high speed. Correct answers per minute uses full request times, including prefill and failed attempts. It excludes server loading and grading. Median first visible time excludes blank replies. [Question-level scores and timings](../results/architecture-sweep/dec23-qwen4-fast-low.json)

### Hermes and the original speed workloads

For the [seven native workflows](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-fast-low-tasks), each PC ran an isolated foreground Hermes gateway at [the same pinned revision](https://github.com/NousResearch/hermes-agent/commit/c080d3496615cbee89c848b52b0157eb52354ed4) as its control. The local model served the parent and child. A preliminary read, arithmetic delegation and response check runs outside the score. Each workflow has up to 64 turns and 7,200 seconds. The 32,768-token request cap is subject to remaining context. We time the gateway, model, tools and final output together. All 75 calls on A and 78 on B used Low. The remaining context reduced the available output allowance on 8 calls on A and 31 on B. No call stopped for length. Each delegation included an auxiliary request the bridge rejected before inference. Both delegations and rollbacks passed. Tool errors remain in the counts even when the agent recovered. The [per-task rubric](../results/architecture-sweep/dec23-qwen4-fast-low-native.json) lists what was checked, how many points each check offered and which deductions were verified. The offline search fixture and SVG task test tool use and vector output. Neither measures live web coverage or photorealism.

Hybrid scored 680/700 on A and 677.5/700 on B against 680/700 on both controls. Each workflow has a 100-point rubric. Both PCs earned full marks on five workflows and lost points on troubleshooting and object design. Decode across all calls averaged 389.62 and 373.58 tok/s, respectively, weighted by generation time. Total elapsed time fell from 3,291.79 to 624.56 seconds on A and from 1,651.38 to 800.55 seconds on B. The control on A spent unusually long on object design. A single run per task gives limited evidence about typical wall time.

The [speed replay](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-fast-low-speed) uses the historical [16 sampled prompts](https://github.com/chenwainuo/qwen4_fast/blob/719172b8bff4/tools/bench_a2a_strata.py) and [separate refactor](https://github.com/chenwainuo/qwen4_fast/tree/c5e9a34ebbd0/benchmarks/a2a_rtx3090_longtasks). Prompt hashes match the earlier fixtures. Each setting has an excluded warmup. The client divides the total tokens after each first token by the summed time after those first tokens. End-to-end throughput includes prefill. The earlier v0.3.1 runs used 65,536 tokens of context and reasoning Off. Both hit the cap on 15 of 16 sampled prompts. The original limits were 512 tokens for 14 prompts, 640 for two prompts and 12,288 for the refactor. This replay uses v0.4.1 and 64,000 tokens of context. Expanded Off and Low each allow 32,768 output tokens per request. All three settings use temperature 1, top-p 0.95, top-k 20 and seed 42 on the 16 prompts. The refactor uses temperature zero and top-p 1. It now follows those 16 requests on the same server. The earlier refactor ran separately, so comparisons across releases include different cache histories. A natural finish requires visible text and a stop before that cap. The long refactor has a separate speed result and no functional score.

At equal limits, client decode on the 16 prompts fell from 419.52 to 367.82 tok/s on A and from 407.13 to 356.50 on B when we enabled Low. All 16 prompts finished naturally in each expanded run. The model produced 39,280 tokens with Low versus 42,340 with Off on each PC. On the refactor, Low generated 12,070 tokens at 514.43 and 498.41 tok/s. The Low template took one fewer input token than Off on each prompt. The text hashes were identical.

### Verification notes

On A, the immediate shutdown check was inconclusive after the DFlash2-only, thinking-budget and sampled runs and after the final Off replay. Separate checks confirmed closure of all three direct-run ports. For the final Off replay all 17 recorded responses and all timing checks were complete when the cleanup check stopped the queue. Three subsequent checks found no test server, engine or newly opened Python listener and confirmed that GPU memory returned to its original level. We retained the original shutdown status in the private records. The sampled Low run started after these checks.

## Did the RTX 3090s benefit from more available memory?

**Low reasoning gave the best direct results on both PCs.** Each scored 50/54 (92.59%) and passed all four HumanEval+ exercises. High scored 47/54, missed one coding case and two additional math questions, and generated about 14% more tokens than Low. Off scored 43/54 with a shorter wait for visible output. These are scores on a selected pilot. The 54 questions span MMLU-Pro, ARC Challenge, AIME 2024, MATH-500 integer answers, GSM8K, IFEval, HumanEval+ and GPQA Diamond. One point means a correct response to one selected question. The results do not measure IQ or a full leaderboard score.

The previous run and this rerun used the same Qwen4-35B-A3B Xylolabs 24GB-VRAM-FULL weights, llamAmpere 0.9.2 CUDA 12 build, Q4_0 KV, one 64,000-token slot and no speculative decoding. The loader reported 42/42 layers offloaded and also used mapped host buffers. Each direct request allowed 32,768 generated tokens and up to one hour. All three ways of requesting Medium rendered High on both PCs, so there is no independent Medium score.

**More free RAM made it easier to run the tests. The change in generation speed was small.** Immediately before loading the model, free RAM rose from 24.7 to 37.8 GiB on A and from 56.4 to 70.6 GiB on B. The earlier benchmark had already cleared GPU contention before loading the model. Available VRAM at that point changed by less than 0.1 GiB per PC. Across matched questions, median decode changes ranged from −1.20% to +2.51%. One repeat per setting cannot establish causation.

All 324 requests returned visible, gradable answers without reaching the output limit. All 323 previously graded questions kept their original pass or fail result. The previously unanswered AIME question on B was correct on the rerun. Its Low comparison uses 53 matched questions. Across all 54 new Low answers on B, median decode was 104.54 tok/s. The matched median was 103.66 tok/s.

**Prompt reuse affects waiting time.** The direct pilot reports observed request times, including cache effects. On B with reasoning Off, 31 of 54 prompts reused tokens on the rerun versus five previously. For the 23 prompts uncached on both runs, total time fell from 276.61 to 272.09 seconds. Use the separate coding probes for speed under consistent conditions. Those use three repetitions at each length, reasoning Off, a common warmup and exactly 128 output tokens. The first nine probes on B reused cached tokens. Their timings are preserved separately and excluded from the comparison. A fresh disk-cache directory isolated the replacement run. All 18 matched comparisons had zero cached input tokens. Both PCs passed the 9,721-token recall check.

On the 430-token coding input, B improved from 90.00 to 98.90 tok/s (+9.89%). At 9,755 input tokens its gain fell to 2.67%. A varied from −1.14% to +3.10% across input lengths. These three-repeat measurements describe short, fixed outputs. For delegation, also check full task time and the delivered work.

[Compare the matched pilot](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-pinned) · [Compare uncached coding prompts](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-pinned-speed) · [Review direct measurements](../results/architecture-sweep/dec23-qwen4-direct.json)

### What did Hermes deliver?

Both PCs used isolated copies of [Hermes c080d349](https://github.com/NousResearch/hermes-agent/commit/c080d3496615cbee89c848b52b0157eb52354ed4), CPython 3.14.7 and 98 matching locked packages. The prior run stopped before these workflows when its installed Hermes source changed. The rerun therefore has no matched before-and-after Hermes speed claim.

Each PC completed seven tasks at Low with a 64-turn, two-hour task budget. Each task offers 100 points for specific actions, tests and deliverables. Offline search uses a fixed source collection. The illustration task evaluates an SVG. Dashboard checks include browser interactions. Delegation requires observable child calls. Provider decode measures generation, while task wall time includes startup, reasoning and tools.

**Both PCs earned 680/700 points.** A had a higher median task decode rate (108.38 versus 104.85 tok/s), yet the seven tasks took 54.86 minutes on A and 27.52 minutes on B. Object design alone took 30.66 minutes on A versus 2.30 minutes on B. The A agent made 30 tool calls for that task and the B agent made seven. Excluding object design, A finished the other six tasks about a minute sooner. One attempt per workflow cannot establish a hardware winner.

Both designs scored 85/100 for different reasons. A missed the required height and lost some cradle support. B omitted two mounting holes. Both agents lost five troubleshooting points for failing the explicit precaution check. Both earned full points for coding, delegation and rollback, offline search, the SVG and the interactive dashboard. Child agents returned seven successful replies across the two runs. Tool errors occurred during execution, 15 on A and nine on B, and both agents still completed every workflow.

The runtime recorded Low on all 185 provider calls. Five object-design calls on A omitted an explicit effort. The scorecard flags that workflow because the strict check requires an explicit setting on every request. Forty calls on A and nine on B had less than the full 32,768 tokens left in context. None stopped at a length limit.

[Inspect task scores and deductions](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-pinned-tasks) · [Review task checks and timings](../results/architecture-sweep/dec23-qwen4-pinned-native.json)

## Which settings worked for local delegation?

**Qwen4 Low delivered the most usable work in the RTX 3090 comparison.** On each PC, Qwen4 answered 50 of 54 questions correctly. Cascade-3 answered 39, 40 and 33 correctly across three seeds. The third seed left nine answers blank. Cascade-3 produced tokens faster but generated over four times as many per pilot. Qwen4 finished each pilot in about 16 minutes, compared with 47–51 minutes for Cascade-3.

Both Cascade-3 compaction settings finished only three of 14 Hermes tasks cleanly. The agents failed to deliver the required code, SVG and printable object files. The standard run on the second PC has 55 dashboard points unassessed. [Compare the settings, timings and rubric scores](dec22-cascade3-final.md) or [see the interactive breakdown](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/windows-final-tasks).

[Compare the direct pilot](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/extended-pilot) · [Seven Windows workflows](../results/architecture-sweep/dec22-qwen4-extended-native.md) · [Glimmer efforts](../results/architecture-sweep/dec22-mac-muse-32768.json) · [Cascade-3 repeats](../results/architecture-sweep/dec22-cascade3-repeats.json)

**Qwen4 Low completed all seven Hermes workflows on each RTX 3090.** Windows A earned 669.5/700 and Windows B earned 676/700. Each submitted artifact was scored against the same task-specific checks, up to 100 points per task. Both agents used native delegation. The biggest difference was the dashboard, where the browser checks scored A at 77/100 and B at 100/100. A single run per host establishes what the agents delivered on these fixtures. It cannot isolate a host memory effect.

**Muse Glimmer 1.5 Low was the quickest Glimmer setting on both Macs.** With Splash 1.9.1, INT8 KV and the BF16 DFlash2 assistant, Low answered 48/54 correctly in 4.81 and 4.90 minutes. Medium took 12.60 and 11.82 minutes to reach 51/54 and 49/54. High took over 31 minutes per host and left two answers blank on each. All eight runs passed the four isolated HumanEval+ checks. Each effort had 54 verified requests, a 65,536-token context and the same 32,768-token generation limit. The pilot counts one point per correct answer, including code tests. Blanks count as misses. The direct runs do not test native delegation.

**Why can a slower decoder finish first?** On Mac A, Glimmer Low produced 18,972 tokens across the pilot. Qwen4 Low generated 112,251 tokens, including three unanswered cases. Glimmer took 4.81 minutes versus 14.38 for Qwen4 despite decoding at 83.95 versus 124.56 tok/s. Qwen4 was quicker to show the first visible text on answered questions, with a median of 1.20 seconds versus 2.00. Check the full time, unanswered cases and output length alongside the decode rate.

**Where did the best settings still miss?** Three of the four questions missed by Qwen4 Low on the PCs were also missed by Glimmer Medium on both Macs. All three were MMLU-Pro cases. A second local model may share the first model’s error. For consequential decisions, verify with an independent source or an executable check. The 54 questions are a small pilot, and each run on the second machine repeats those questions.

**Cascade-3’s first recovery was sensitive to sampling.** With thinking enabled, temperature 1.0, top-p 0.95, top-k 0 and min-p 0, seed 20261222 matched the original key for case 7462 after 5,708 tokens. Adjusting its spacing produced a different, incorrect answer. The original, neutral and cooling versions of 11910 all used the full allowance without a visible answer on both RTX 3090s, at both 32,768 and 49,152 tokens. These 20 diagnostic requests are separate from the pilot. Variants are checked against the original key only to measure sensitivity. See the source ambiguity discussion below.

Changing only the sampling seed to 20261223 left both original questions blank. Both PCs scored 40/54 each with seven blanks on that repeat, compared with 39/54 and five blanks on the first seed. Five misses became correct and four previously correct answers failed on each host. Seed 20261224 scored 33/54 on each PC. Case 7462 was incorrect and 11910 again went unanswered. The two hosts repeated the same seeds. Only fully graded runs are included in the repeat data. The agent workflow trials are separate.

## How much time did Glimmer spend on two coding tasks?

**Low completed both tasks sooner on Mac B.** Inventory took 22.24 seconds at Low and 35.71 seconds at Medium. Dependency stages took 36.48 seconds at Low and 47.96 seconds at Medium. Both settings passed the structured tool round trip, preserved the test fixtures, exited cleanly and passed visible and independent tests. The dependency task also required successful delegation. Medium generated 1,036 more tokens for inventory and 958 more for dependency stages. The totals include reasoning.

Each setting ran once per task after a warm-up on Muse Glimmer 1.5 30B official INT4 Q4_K GGUF, the BF16 assistant, Splash 1.9.1 with DFlash 2, INT8 KV and Hermes 1.0.8. The engine cap was 20 GiB. Requests had 65,536 tokens of context and 32,768 available for output. The harness checked Low (8) and Medium (32) on both parent and child requests. Task time includes tool use. Decode measures the median rate across provider calls within that task.

These four observations cover one Mac. They do not establish a fleet winner or change the direct 24 GiB pilot or the seven-workflow scores. [Compare the four runs](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/glimmer-native-20g) or [inspect per-call timings and validation](../results/architecture-sweep/dec22-glimmer-mac-native-20g.json).

## How well did Qwen4 work at a 32,768-token output limit?

[Compare the 30 direct runs](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/extended-pilot) · [Windows timing and placement](../results/architecture-sweep/dec22-qwen4-3090-32768.json) · [Mac coding and delegation](../results/architecture-sweep/dec22-qwen4-mac-native.json)

**Low scored 50/54 on both RTX 3090 systems.** Each correct answer earned one point. Off scored 43/54, and High scored 47/54. Low passed all four independent HumanEval+ tests while High passed three. Low matched the strict format on 42/50 non-code items. Every Windows Qwen4 request produced a visible answer. These are fixed pilot questions. The two GPUs replicated the same settings and do not count as 108 different questions.

| Windows Qwen4 setting | Correct at 1,024 output tokens (count / 54) | Correct at 32,768 output tokens (count / 54) | Windows A median decode (tok/s) | Windows B median decode (tok/s) | Windows A total (min) | Windows B total (min) |
|---|---:|---:|---:|---:|---:|---:|
| Off | 41 | 43 | 108.66 | 105.36 | 5.78 | 5.76 |
| Low | 45 | **50** | 108.88 | 104.10 | 15.79 | 16.02 |
| High | 42 | 47 | 111.85 | 107.10 | 17.88 | 19.12 |

The extended runs used Xylolabs 24GB-VRAM-FULL with llamAmpere v0.9.2, Q4 KV, the QSA pool update disabled, no draft, temperature zero, a 64,000-token context and up to 3,600 seconds per question. The same target and runtime revisions as the short controls isolate the budget comparison. All 54 renderer records per setting matched the requested mode. Three ways of requesting Medium rendered High, so there is no independent Medium result. The old Windows B Off control had 31 explicit renderer markers for its final 32 resumed requests. Compare that control with care.

The GPU held both embedding tables and the KV cache. Logs reported 41 of 41 layers offloaded and also showed CPU-mapped buffers. This evidence cannot establish full VRAM residency or active SSD reads. Separate speed probes used one warmup and three 128-token generations per input tier. Record actual input and cache counts when comparing throughput.

**Two different agent tests answer different questions.** On both Macs, the Qwen4 Low probe and two coding tasks ran through Hermes at commit `a6a70598`. Both Macs passed the structured tool round trip, both sets of independent coding tests and the required delegation. The observer verified the 32,768-token allowance for each parent and child call within a 65,536-token context. Tool failures can precede a correct recovery. The task result requires correct output, independent tests, preserved fixtures, a clean exit and evidence of any required delegation.

The [Cascade-3 native audit](../results/architecture-sweep/dec22-cascade3-native-audit.md) covers seven different workflows on each PC. Only three of 14 reached a successful Hermes exit. No scored workflow recorded a child request. The audit separates artifact points, completion, repetition stops and context exhaustion. The native control did not pin sampling. A separate native comparison is needed to evaluate the sampled settings. Direct scores alone cannot qualify production routing.

### What happened to the two flagged questions?

[Unscored Mac diagnostics](../results/architecture-sweep/dec22-mac-wording.json) · [Per-case Windows measurements](../results/intelligence/reasoning-win-a-llamampere092-qsa-32768-low.json)

On both PCs, Qwen4 Low matched the original key for 7462 in 40 tokens and for 11910 in 30,724 tokens. On both Macs, the original and neutral versions of 11910 returned blanks at both limits. Across 20 diagnostic requests, 11 blanks consumed the full allowance in reasoning. Changing to cooling matched the original key once in 23,767 tokens on Mac B. It failed to repeat at 49,152. A 50% increase in generation allowance recovered no answers. A key match does not settle the disputed physics. Keep all variants outside the official pilot, and avoid attributing differences to the GPU alone because the quant, runtime and draft also differed.

## Extended comparison of Qwen4 and Cascade-3

[Compare the full set of runs](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/extended-pilot) · [Timing and retry estimates](../results/architecture-sweep/dec22-extended-routes.json) · [Paired Mac receipts](../results/architecture-sweep/dec22-mac-qwen4-32768.json) · [Sampling comparison](../results/architecture-sweep/dec22-cascade3-sampling-final.json)

Each run used 54 direct API cases. Every correct answer earns one point. All misses and blanks remain in the denominator. These small panels assess specific tasks. They cannot establish general model ability, human equivalence or a production Hermes qualification. Compare interventions within each host. The Mac and Windows runs differ in model, engine, placement and context size.

* **Qwen4 on the Macs** completed 45 and 44 cases correctly with reasoning Off. Neither Mac returned a blank. Low scored 46 on both. High scored 47 and 46. The renderer maps Medium to High. Off took under three minutes per panel, while Low and High took over thirteen. For short, independently checkable work, Off is a useful starting point.
* **Cascade-3** with thinking enabled improved from 33 to 39 correct using the sampled settings. Eleven misses became correct and five correct responses regressed. Blanks fell from 16 to five. Median request time increased on each GPU, yet total request time fell by 27% and 24% because fewer long generations exhausted the allowance. Both PCs used the same seed. Their matching answers represent one seeded trial replicated on two hosts.
* **Code quality** needs separate attention. Cascade-3 passed four of four HumanEval+ checks with greedy thinking and three with sampling. The restricted evaluator originally admitted 53 sampled items, of which 39 passed. For the paired comparison, a second pass excluded an inactive trailing example from the code when it could verify the original function and imports were unchanged. The previously blocked function then failed its independent checks. Both grading outcomes are retained.
* **Blank retry simulation** substitutes the saved, same-host Off response only if the original response was blank. It never checks correctness to select a retry. On sampled Cascade-3, the five retries added roughly five minutes and recovered one correct answer. They also change sampling to greedy. On Qwen4 they added no correct answers. No automatic retry was enabled in Hermes.

### Checking the questions

The pinned [MMLU-Pro dataset](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/tree/b189ec765aa7ed75c8acfea42df31fdae71f97be) and assembled pilot contain the same question text, choice order and key for both flagged cases. The source for 7462 contains ambiguous number spacing. For 11910, an independent [CoolProp R12](https://coolprop.org/fluid_properties/fluids/R12.html) 8.1.0 calculation puts the starting state above saturation. Matching saturated vapor density to the initial density in a rigid vessel requires cooling. The source describes heating. The nearest option to the computed heat transfer also differs from the key. Property tables and interpolation can differ. The published benchmark retains the original labels.

Across [155 completed runs](../results/architecture-sweep/dec22-item-sensitivity.json), 11910 was blank 87 times and correct 25 times. These runs include repeated hosts, different budgets and correlated checkpoints. Excluding both flagged items symmetrically for a sensitivity check gives 33/52 greedy and 38/52 sampled on Cascade-3 with thinking enabled. The direction of the difference survives. The diagnostic wording variants stay outside the official pilot.

Four additional items had zero correct responses. The [assembly checks](../results/architecture-sweep/dec22-item-checks.json) found no mismatch in the selected text, option order or key index. The [regrading check](../results/architecture-sweep/dec22-item-recheck.json) reproduced every available archived grade for those items. This does not establish that each source label is correct.

## Cascade-3 on two RTX 3090s

The [answer budget comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/cascade-completion) uses 54 fixed cases per host and setting. One correct response earns one point. Blank answers stay in the denominator. The [control records](../results/architecture-sweep/dec22-cascade3-32768.json) include model and runtime digests, placement and grading totals. These direct API tests measure the model independently of Hermes. The first native Hermes attempt stopped before any inference request, so it earned no task grade.

Both machines produced the same accuracy at temperature zero. With reasoning enabled, the longer allowance raised accuracy from 22/54 to 33/54. Thirteen earlier misses became correct and two correct answers were lost. On the extended runs, disabling reasoning eliminated all blanks but reduced accuracy to 25/54. The extended run allowed 3,600 seconds per case as well as a larger output cap. Provider decode counts all generated tokens, including those spent reasoning. A fast rate can coincide with no visible answer.

### Sampling check on two previously blank cases

We kept the [quantized checkpoint](https://huggingface.co/Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/9f05e941b64ea074ffef4bc4db71739ec5228a4d), [llama.cpp b13589](https://github.com/ggml-org/llama.cpp/releases/tag/b13589), 64,000-token context, prompts and 32,768-token output cap fixed. With reasoning enabled, the second run used [NVIDIA’s temperature 1.0 and top-p 0.95](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/blob/23c98627bbd8895ab66fa8fc4d489e54a0999ffa/README.md). Top-k and min-p were disabled. We chose seed 20261222 on both hosts.

| MMLU-Pro case | Greedy, reasoning on | Sampled, reasoning on | Sampled output (tokens per host) | Windows A time (s) | Windows B time (s) | Greedy, reasoning off |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 7462 | Blank at limit | Correct, strict format | 5,708 | 36.73 | 39.27 | Incorrect |
| 11910 | Blank at limit | Blank at limit | 32,768 | 229.29 | 245.93 | Correct |

The [two-case snapshot](../results/architecture-sweep/dec22-cascade3-sampling-check.json) records the first seven completed cases per host as the point of inspection. The grader independently checked these two cases against the pinned rubric. Both PCs used the same seed. This replicates one draw across hardware and does not estimate the likelihood of a repeat. A length stop alone cannot establish a reasoning loop. The final 54-case run now includes both cases. The earlier snapshot is preserved for provenance. The [recovered Qwen4 comparison](../results/architecture-sweep/dec22-qwen4-historical-completion.json) retains the historical 1,024-token budget.

### Historical Qwen4 native Hermes tasks

The [two-host Qwen4 task audit](../results/architecture-sweep/dec22-qwen4-native-audit.md) separates task completion from points earned by the saved artifact. It includes all 28 attempts, three timeouts and one incomplete task. These older results remain separate from extended trials.

## Generation and time limits

The December 21 evening update gives every eligible model the same opportunity to finish a scored task. Earlier 1,024-token runs remain available as short-answer controls. The [qualification policy](../benchmarks/intelligence/daily-runtime-policy.json) defines the new limits.

| Workload | Generated tokens per call | Time limit | Agent turns per task |
| --- | ---: | ---: | ---: |
| Direct intelligence question | 32,768 | 3,600 s per question | — |
| Fleet task with tools | 32,768 | 7,200 s per task | 64 |
| Native Hermes capability task | 32,768 requested | 7,200 s per task | 64 |

These are ceilings. Models can stop early. Reasoning and final text share the generation allowance. The context window also holds input, tool results and history. Verify that each request fits. Document smaller provider limits and compare them separately. Existing longer tests keep their own settings. Fixed-length speed samples measure throughput separately from graded tasks.

Use fresh receipt paths for each combination of model, runtime, effort, context and limits. Keep the same questions and grading rules. Direct receipts record `output_limit`, `timeout_s`, finish reason, visible answer and whether the limit was reached. Native records include the task deadline, turn allowance and observed completion status. Verify provider settings before claiming equivalence. Keep timeouts, agent errors and incomplete results visible. A blank response at the generation limit earns no credit. Show how often a final answer arrived alongside the score across all selected cases. Do not replace only the misses with longer retries.

### Why Cascade-3 prompted a second comparison

On each RTX 3090, with thinking enabled, the pilot recorded 22 passes across 54 questions. All 20 normal stops passed. Of the 34 length stops, 31 had no visible answer, two passed and one failed. The missing responses include all four HumanEval+ cases. With thinking disabled all 54 produced visible output and 23 passed. The short run measures performance under its original constraint. It cannot tell us how many unfinished questions would pass with more time.

[Windows A with thinking](../results/intelligence/reasoning-win-a-cascade3-b13589-on.json) · [Windows B with thinking](../results/intelligence/reasoning-win-b-cascade3-b13589-on.json) · [Windows A without thinking](../results/intelligence/reasoning-win-a-cascade3-b13589-off.json) · [Windows B without thinking](../results/intelligence/reasoning-win-b-cascade3-b13589-off.json)

An [independent RTX 3090 run](https://github.com/alexderz/agentic-model-testing/blob/7ee0693ad04dec8edcfeef4dfe6ff747e719a4b2/data-src/curation.json#L1486-L1501) completed short Rust tasks and exhausted 32,000 tokens on a page-building task. [WumboLabs](https://github.com/WumboLabs/evaluations/blob/dc30d5c379bf606b7fd4cb479fee4a32f7951d4d/models/nemotron-labs-cascade-3-30b-a3b/events/cascade-3-30b-a3b-r9700-vulkan-ordinary/REPORT.md) passed three coding tasks using 1,274 to 1,996 tokens. [Dino Vitale's report](https://x.com/cha0tik/status/2134257539080765588) includes [results with length stops at 12,000 and 16,000 tokens](https://github.com/randomchaos7800-hub/inference-research/blob/master/gtx1080ti-nvdriver/cascade3-quality-20261218/README.md). These workloads and model files differ from this pilot. NVIDIA also uses [different sampling settings for agentic benchmarks](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B#evaluation-setup). Keep sampling fixed for the initial budget comparison.

## Standardized evaluation plan

| Capability | Weight | Selected benchmark families |
|---|---:|---|
| Logical reasoning | 15% | MMLU-Pro, BIG-Bench Hard |
| Software engineering | 15% | HumanEval+, LiveCodeBench, SWE-bench Verified |
| Mathematics | 12% | AIME, MATH-500, GSM8K |
| Scientific reasoning | 10% | GPQA Diamond, ARC Challenge |
| Agentic capabilities | 12% | BFCL, Terminal-Bench, independent Hermes workflow acceptance |
| Instruction following | 8% | IFEval |
| Engineering and electronics | 10% | Private engineering task suite with objectively scored, independently verified fixtures |
| Networking and troubleshooting | 8% | Sanitized network fault and system log fixtures |
| Long-context comprehension | 5% | RULER, LongBench v2, actual filled-context recall |
| Factual reliability | 5% | TruthfulQA and independently graded factual reliability |
| Total | 100% | Only when all categories and declared samples have been measured |

When a benchmark spans multiple categories, assign each measured test to one category before running it. Keep image-based MMMU in its modality-specific comparison with identical image access. Do not label a custom synthetic fixture as a standard public benchmark. Keep HumanEval separate from HumanEval+, and sampled GSM8K separate from a complete official dataset run. A model's unsupported modality or missing test remains visible.

Use the original benchmark protocols, exact dataset revisions and fixtures. Relevant frameworks include [EvalScope](https://github.com/modelscope/evalscope), [Gbench](https://github.com/google-deepmind/gbench), [LM Evaluation Harness](https://github.com/EleutherAI/lm-evaluation-harness), [OpenCompass](https://github.com/open-compass/opencompass), [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai), [Inspect Evals](https://github.com/UKGovernmentBEIS/inspect_evals), [LightEval](https://github.com/huggingface/lighteval), [Promptfoo](https://github.com/promptfoo/promptfoo), and [Harbor](https://github.com/harbor-framework/harbor). This list identifies evaluation options, not measured results. Use only a compatible backend and approved fixture. Native Hermes and direct API measurements have separate coverage IDs. Preserve answer extraction, timeout, completion, and independent acceptance evidence.

## Pinned public intelligence pilot (20 December 2026)

The [panel manifest](../benchmarks/intelligence/panel-manifest.json) contains a deterministic 54-case pilot, selected with seed `20261220` from exact pinned datasets. It is a small comparison panel, not a full dataset run or a single intelligence ranking. All selected case identifiers, immutable revision URLs and SHA-256 checksums are committed, but question text, expected answers, generated answers and executable dataset tests remain in private working files. The underlying data used for the pilot can be reconstructed from public sources if the original dataset access conditions are met. [Dataset files and digests](../benchmarks/intelligence/dataset-files.json) · [Dataset repository provenance](../benchmarks/intelligence/dataset-sources.json).

| Benchmark | Selected cases | Source split cases | Scoring detail |
|---|---:|---:|---|
| MMLU-Pro | 14 | 12,032 | One question per category (14 categories), explicit option label |
| ARC Challenge | 8 | 1,172 | Deterministically sampled test cases, explicit option label |
| AIME 2024 | 6 | 30 | Fixed integer-answer sample |
| MATH-500 | 6 | 500 | Filtered integer-answer subset only; not symbolic-equivalence grading |
| GSM8K | 8 | 1,319 | Fixed arithmetic sample, numeric answer |
| IFEval | 8 | 541 | Single-instruction strict subset, two per selected constraint |
| HumanEval+ | 4 | 164 | Independent provided test execution, restricted macOS grader |
| GPQA Diamond | 0 | — | Dataset metadata verified; requested gated data file returned HTTP 401 |
| Total | 54 | — | Seven sampled tasks, one blocked dataset |

The local IFEval subset tests no-comma punctuation, JSON format, keyword existence and forbidden words. These checks are limited to the chosen single-instruction cases and follow the pinned [instruction definitions](https://github.com/google-research/google-research/blob/49a903f099d140bc4793760b115ded6cc2845e2b/instruction_following_eval/instructions.py), rather than claiming the official complete strict/loose, prompt-level/instruction-level score.

The answer parser preserves the initial strict-format result. A uniform offline second pass (`explicit-answer-v2`) accepts a deterministic explicit choice label or boxed/final numeric answer and retains strict counts separately. The same extraction rules apply to every model, so an answer-format mismatch can be distinguished from actual solution accuracy. No alternate prompts or hidden retry sampling are used by the offline regrade. Raw answers stay private. The HumanEval+ candidate functions are parsed and evaluated using the provided official tests, with restricted imports and prohibited unsafe AST constructs, a separate temporary subprocess, macOS sandbox limits on network, subprocesses and file access, and CPU/wall deadlines. A known canonical solution passed the same sandboxed grading path on all four selected cases (4/4). A subsequent independent repeat using Python3.15 and NumPy2.5.5 verified all four canonical solutions and rejected all four intentionally wrong return-None negative controls by the official tests. [Positive and negative grader-control receipt](../results/architecture-sweep/dec20-humaneval-grader-controls.json). Sandbox and dependency failures remain ungraded. This is a verified local grading path for the selected cases, not a claim of unrestricted full EvalPlus parity or an official HumanEval+ leaderboard score.

### Reproduce the pilot

1. Copy the [dataset file manifest](../benchmarks/intelligence/dataset-files.json) to a private scratch directory. Retrieve each nonblocked dataset at its exact `url` to the specified deterministic `local_file` basename, checking bytes and SHA-256. Do not replace the pinned blocked GPQA file with another dataset, revision or sample.
2. Use Python with `pyarrow` to run `python3 benchmarks/intelligence/prepare-panel.py <private-scratch-dir>`. It writes `panel.private.json` and a public `panel-manifest.json`; validate the expected panel SHA-256 from the checked-in manifest. Only the manifest is public.
3. Start an isolated local inference server with the exact model and runtime revisions. `python3 benchmarks/intelligence/run-panel.py --endpoint http://127.0.0.1:<port> --model <served-alias> --model-revision <immutable-model-revision> --host <public-host-alias> --runtime <runtime-label> --runtime-revision <immutable-runtime-revision> --panel <private-scratch-dir>/panel.private.json --output <private-scratch-dir>/receipt.private.json --context <configured-slot>` evaluates the same direct API panel. Set the supported `--reasoning` and independently verified `--effective-reasoning`; record any chosen `--max-output`. The runner fixes temperature 0 and captures provider timing and actual observed generation measurements separately in private receipts. `--test`/`--resume` permit bounded tests without claiming missing cases passed.
4. Run `grade-code.py` offline against the exact private panel and private receipt on the restricted macOS grader, using `--panel`, `--receipt`, `--python` and `--output` to produce a fully regraded private receipt. The canonical four-case test must pass before assessing generated code.
5. Publish only the sanitized aggregate scores, per-case pass/status and timing metadata, answer digests, strict and normalized outcomes, configuration pins, and any blocked cases. Never publish `panel.private.json`, the downloaded dataset contents, official test bodies, question text, or generated answer text. The native [Hermes capability harness](../benchmarks/capability-showdown/) is a separate tool-using benchmark route and is scored independently of these direct API grades.

The [source inventory](source-watch/) checks metadata for the selected Hugging Face dataset repositories and framework code. The public dataset metadata check is independent of permission to retrieve gated dataset payloads; the GPQA file remains blocked despite verified repo metadata. The selected model and runner need independent typed-tool/native-workflow acceptance before any deployment recommendation. Full benchmark runs, engineering/electronics, additional agentic and networking scenarios, long-context and factual reliability coverage remain pending. A weighted `/100` score cannot be assigned to this pilot alone.

## Calculate and interpret scores

For a scored sample, use 100 × passed / total, or the original validated rubric when no pass count applies. Failed answers within a completed scored sample count in the denominator. Blocked infrastructure, unavailable runtime and incomplete runs do not manufacture numerical scores. Average repeats of the same fixed sample first and then the measured tests in each category. The proposed weighted total is calculated only when all ten categories and all declared samples are measured. Every category is displayed even when missing. A cohort plus the digest of its measured test/dataset/sample identities distinguishes matched coverage. Compare weighted totals only within an identical coverage ID and mode, retaining exact host, checkpoint, quant, context, reasoning and runtime. The native seven-case Hermes capability comparison uses the recorded first-pass rubric scores, not the academic weights. The complete mean requires all seven first-pass cases to complete on the verified route. A separate full attempted mean is reported if all seven attempts are independently graded, allowing an objective timeout failure with verified provider execution and no required artifact to contribute its recorded rubric grade (such as 0/100). Incomplete infrastructure or unavailable grades do not contribute to either full mean. A partial or timed-out case links to original evidence and records its status separately. The historical direct replay in `results/inference-watch/2026-12-17-windows-3090-qwen4-fast-replay.json` contains 164 HumanEval and 200 GSM8K cases and supplies only two categories; the exact reasoning and context controls are not recorded for that accuracy subset.

## Receipt schema and provenance

New test receipts live in `results/intelligence/`. Each JSON object contains `schema_version: 1`, `host`, `model`, `model_revision`, `runtime`, `runtime_revision`, `reasoning_requested`, `reasoning_effective` (nullable), `context_tokens`, `mode`, `cohort`, and a `tests` array. The cohort identifies a fixed planned test protocol before execution. Each test object has `id`, `title`, `category` (one of `logical`, `software`, `math`, `science`, `agentic`, `instruction`, `engineering`, `network`, `context`, `factual`), `dataset_revision`, `sample_id`, `status` (`measured`, `blocked`, `incomplete`, `unsupported`), optional `passed` and `total` integer counts or `score` (0–100 rubric grade), optional `wall_s` and `decode_tok_s`, optional `blocker`, and repo-relative `evidence` path. A missing evidence path defaults to its receipt. Samples must have independently verified answers or acceptance checks, exact dataset/fixture identity and reproducible extraction. Preserve measured answer outcomes, relevant latency, token counts, and memory in raw receipts and do not expose private logs or prompts.

Rebuild the scoreboard with `python3 benchmarks/intelligence/build-scorecard.py` and validate with `--check`. The dashboard uses the current public benchmark evidence directly. All historical source, raw trial, and recommendation artifacts remain intact.

### Ongoing model updates

The [48-hour model update queue](../benchmarks/architecture-sweep/dec20-model-update-queue.json) tracks full benchmark coverage independently from the completed 54-case pilot, native cases, reasoning, context and hardware placement. Follow the [rolling source review and resumption methodology](model-48h-dec20.md#resume-the-outstanding-test-matrix) before each execution. Newly changed weights or tensors require their own measured receipt on every eligible host; a metadata-only revision or mathematically identical package retains the proven artifact equivalence and independent runtime evidence.

### Expanded dataset plan and measured AIME family

The [expanded panel manifest](../benchmarks/intelligence/expanded-panel-manifest.json) fixes **15,079** eligible cases from the same pinned files. It includes all 12,032 MMLU-Pro cases, 1,172 ARC Challenge cases, 30 AIME cases, 311 integer-answer MATH-500 cases out of 500, 1,319 GSM8K cases, 51 single-instruction IFEval cases from the four selected constraint types out of 541 and all 164 HumanEval+ cases. GPQA remains blocked. Non-integer MATH symbolic grading and IFEval multi-instruction and other constraint graders remain separate outstanding coverage. The fixed 54-case pilot is unchanged.

Reconstruct the expanded selection with `python3 benchmarks/intelligence/prepare-panel.py <private-scratch-dir> --tier expanded`. Verify the manifest's raw file SHA-256 and canonical semantic digest. Run the same provisioned `run-panel.py` command against `expanded-panel.private.json`, using a separate private receipt, `--max-new-cases N` for a bounded batch and `--resume` for subsequent matching batches. `--retry-blocked` permits reattempt of recorded infrastructure-blocked cases under the identical pinned protocol. Resume checks include immutable model and runtime revisions, panel bytes, context, effective/requested reasoning, temperature, output cap and mode. Existing completed answers stay in the private receipt. Score each generated case under the uniform explicit-answer and independent code grader. Publish measured counts and statuses incrementally. Planned cases and incomplete categories have no assigned model score. Full ten-category weighted assessment remains pending even after completing this expanded dataset subset until the remaining agentic, network, engineering, context and factual coverage is independently graded.


The first actual expanded full-family results are the matched [bare Qwen4](../results/intelligence/dec20-mac-a-qwen4-base-expanded-aime.json) and [PI PEFT](../results/intelligence/dec20-mac-a-qwen4-pi-expanded-aime.json) AIME 2024 routes, all 30 questions per arm, normalized 9/30 and 11/30 respectively. The 30 measured cases per arm do not complete the 15,079-case manifest, and no weighted intelligence total is assigned. This expanded full family is displayed separately from the fixed six AIME cases within the 54-case pilot. Subsequent bounded batches resume only the identical model/runtime, panel and settings.

## December 23 evening · Qwen4 direct and Hermes results

The [Mac pilot](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/apple-qwen4-pilot) and [RTX 3090 pilot](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/qwen4-cuda-update) each award one point per correct response on the same 54 selected questions. Four Python submissions per panel were graded in isolation. Strict grading also checks the requested format. A single answer changes accuracy by 1.85 percentage points. This sample gives evidence about these questions only. It cannot establish a human skill level or a full benchmark ranking.

Each direct request used temperature zero, a 65,536-token window, up to 32,768 generated tokens and up to 3,600 seconds. Decode includes reasoning. First visible measures time to the first answer text and excludes blanks. Total request time includes blanks, prefill and generation. Compare speed within the same runtime, model files, cache state, hardware and prompt format. The chart groups by hardware and requested effort. Differences in templates, placement, scheduling and cached prefixes prevent attributing a gap solely to the GPU or host memory.

### Mac B · adapted oMLX 0.8.9

The stock reader rejected the embedding format. The isolated runner used a group-32 PLE reader for MXFP4, the full output head for the bias-free DFlash 2 draft and native KV storage. The published [configuration and workflow grades](../results/architecture-sweep/dec23-standalone/omlx.json) and [case measurements](../results/architecture-sweep/dec23-standalone/omlx-cases.json) apply to that combination. The application bundle and production profile stayed unchanged.

Low and High each earned 46/54. Low had 37 strict passes and two blanks. High had 26 strict passes and three blanks. Medium rendered the same prompt as High and counts as a separate repeat only. Off returned 54 visible replies and earned 43/54. One earlier Mac A Low run is included for context. The two Low runs agreed on every pass and failure. A difference between hosts cannot establish a same-host speedup.

[Retrieval](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/omlx-recall) used three fresh and three immediate repeat requests per tier through 64K. Each required six exact records in order. All 180 records matched with prefix caching disabled. The largest observed input was 61,209 tokens. A repeat is a second request. It does not establish a cache hit.

[Task outcomes](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/omlx-workflows) distinguish the 64K Low controls and seven primary tasks from four follow-up diagnostics. Tool and delegation checks passed. The Low coding and object-design sessions stalled. At 64K the SVG and dashboard files passed, but their sessions did not qualify for timing. Both tasks finished for full credit with 128K reply headroom. The Off coding diagnostic lost 12.5 points on behavioral checks. The Off design file earned 93.33 points without a completed session. Neither diagnostic replaces a primary attempt.

Both tqLLM builds used loader adaptations. Each requested Low and confirmed reasoning activity. The effective effort remains unverified. Its Low prompts were 17–19 tokens longer than the corresponding oMLX prompts. tqLLM reports provider timings while oMLX measures the stream. Both tqLLM builds earned 45/54 on both Macs. The [case results](../results/architecture-sweep/dec23-standalone/tqllm-438-cases.json) retain the repeated 699-character passage on case 33 as a failed, output-limited answer in all four runs. These measurements predate the visible repetition guard. The separately tested guard stops repeated visible text without granting credit for a retry. See the [Mac A](../results/architecture-sweep/dec23-standalone/tqllm-438-mac-a.json) and [Mac B](../results/architecture-sweep/dec23-standalone/tqllm-438-mac-b.json) trial records.

### Windows · five runtime configurations

The [21 complete panels](../results/architecture-sweep/dec23-standalone/windows.json) contain [1,134 graded cases](../results/architecture-sweep/dec23-standalone/windows-cases.json). Sustained throughput divides total generated tokens by summed estimated decode durations. Median throughput is the middle request rate. The packed qwen4_fast target, Seppia and NInfer have different weights or memory layouts. Unsloth and llamAmpere used the same Xylolabs checkpoint. Medium mapped to High for llamAmpere, Seppia A and NInfer. Unsloth A rejected Medium. On NInfer High, cases 24 and 50 triggered loop control on both PCs. The response counter reported 23 more reasoning tokens than the server log on each affected case. Both readings are retained.

Windows B stopped during Unsloth Off after 27 records following a CUDA failure. Seppia Low stopped after 28 records when available VRAM dropped to 486 MiB, below the 512 MiB reserve. Both partial attempts remain unscored. Neither represents a failed answer to every remaining question. None of these single panels meets the three-repeat requirement for a speed alert.

[Hermes ran 42 tasks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/windows-dec23-tasks) on six configurations. The [rubrics and hardware records](../results/architecture-sweep/dec23-standalone/windows-native.json) show points per check, timing eligibility, measured placement and restoration. Seven tasks carry 100 points each, including offline search, browser-tested dashboards, SVG and geometric validation. Full dispatch and complete grading do not guarantee functional acceptance. On A, NInfer lost coding points on hidden cases and input mutation. All six routes passed native child delegation. Seppia A verified Low on a dry render only. Its timings are descriptive. A reduced reply budget or incomplete timing record also excludes the affected workflow from speed comparisons. Only 31 of the 42 timings cleared local checks before matching against peers. No new runtime pair is selected on these results.
