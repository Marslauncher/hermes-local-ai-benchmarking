# Qwen4 on two M5 Pro Macs with the same Splash memory settings

**On Low, Splash 1.9.2 answered more questions correctly on each Mac, while 1.9.1 finished the pilot sooner.** The newer release scored 48/54 on each host. The older release scored 46/54 on Mac A and 47/54 on Mac B. The gap is one or two cases on a small sample. For an accuracy-sensitive task, keep the additional correct answers in view alongside the time to complete it.

[Compare the two releases](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-fixed-cache) · [Per-case grades](https://marslauncher.github.io/hermes-local-ai-benchmarking/#intelligence/splash-191-fixed-cases) · [1.9.1 measurements](../results/architecture-sweep/dec26-splash-matched.json) · [1.9.2 reference](../results/architecture-sweep/dec25-evening.json)

## Direct answers

The earlier [automatic expert allocation](dec25-splash-effort.md) used different memory settings. This control holds the expert cache at **13 GiB within a 21 GiB total budget**. Compare releases within the same host and effort. Each arm ran once, on separate dates. This is a control for the allocation difference. It does not isolate a specific implementation change.

| Host | Effort | Splash | Correct (/54) | Blank (/54) | At cap (/54) | Request time (min) | Median decode (tok/s) | First visible (s) | Generated (tokens) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | Off | 1.9.1 | 44 | 0 | 0 | 2.53 | 135.34 | 0.300 | 20,427 |
| Mac A | Off | 1.9.2 | 45 | 0 | 0 | 4.11 | 140.92 | 0.284 | 38,173 |
| Mac A | Low | 1.9.1 | 46 | 2 | 2 | 10.39 | 148.64 | 0.937 | 89,492 |
| Mac A | Low | 1.9.2 | 48 | 2 | 2 | 12.82 | 136.87 | 0.977 | 102,494 |
| Mac A | High | 1.9.1 | 47 | 3 | 3 | 13.55 | 146.78 | 1.184 | 119,048 |
| Mac A | High | 1.9.2 | 46 | 2 | 2 | 13.89 | 135.57 | 1.283 | 117,698 |
| Mac B | Off | 1.9.1 | 44 | 0 | 0 | 2.37 | 136.39 | 0.303 | 19,060 |
| Mac B | Off | 1.9.2 | 46 | 0 | 0 | 4.56 | 139.72 | 0.305 | 42,947 |
| Mac B | Low | 1.9.1 | 47 | 2 | 2 | 10.34 | 155.86 | 0.854 | 90,986 |
| Mac B | Low | 1.9.2 | 48 | 2 | 2 | 11.40 | 142.20 | 0.989 | 97,497 |
| Mac B | High | 1.9.1 | 47 | 3 | 3 | 13.49 | 151.59 | 1.293 | 118,592 |
| Mac B | High | 1.9.2 | 45 | 2 | 2 | 10.72 | 150.60 | 1.325 | 115,707 |

One point per correct answer. The [fixed pilot](../benchmarks/intelligence/panel-manifest.json) samples seven datasets. The same 54 cases ran with matching input token counts, temperature zero and verified uncached requests. A pass requires the specified answer, instruction checks or independent isolated code tests. The individual grades preserve strict formatting outcomes. Blank replies count as misses. A blank at the cap appears in both columns. Time sums all requests including misses. First visible is the median for replies with visible output. Total generation includes reasoning. These selected cases do not provide a full leaderboard result or a human ability score.

**What changed on Low.** On Mac A, 1.9.2 gained one AIME and one instruction-following pass. On Mac B it gained an instruction-following pass. Both versions passed all four code exercises on Low on both Macs. On 1.9.1 two unanswered items consumed 72% of the pilot time on Mac A and 70% on Mac B. The faster median rate describes generation once underway. It does not measure how quickly a usable answer arrives.

**Off was quicker for tightly scoped work.** On 1.9.1, switching from Off to Low added two correct answers on Mac A and three on Mac B. Each Mac spent about eight extra minutes on the 54 questions. That is the cost for this suite. A short coding task can behave differently.

**High cost just over three extra minutes per Mac on 1.9.1.** Compared with Low, Mac A gained one instruction-following pass. Mac B gained one instruction-following pass and lost one AIME pass, leaving its score unchanged. Both Macs got 47/54 on High, with three blank replies each. The 1.9.2 High runs scored 46/54 and 45/54. Low on 1.9.2 still holds the highest accuracy of this group on both machines.

Medium produced the same input as High with and without tools. It receives no separate score. Off used the engine's none setting. Each direct request allowed 32,768 output tokens and 3,600 seconds. Scores keep the first attempt. The dates and exact commits are in the linked data.

## Work completed through Hermes

| Host | Effort | Splash | Exact edits (/3) | Median edit (tok/s) | Hermes passes (/2) | Hermes total (s) | Lowest available (GiB) | Peak swap growth (MiB) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Mac A | Off | 1.9.1 | 3 | 300.48 | 2 | 36.37 | 9.85 | 0.87 |
| Mac A | Off | 1.9.2 | 3 | 337.29 | 2 | 34.44 | 8.08 | 0.00 |
| Mac A | Low | 1.9.1 | 3 | 204.43 | 2 | 38.50 | 10.84 | 349.82 |
| Mac A | Low | 1.9.2 | 3 | 238.17 | 2 | 40.01 | 8.00 | 0.00 |
| Mac A | High | 1.9.1 | 3 | 206.03 | 2 | 41.22 | 10.75 | 0.50 |
| Mac A | High | 1.9.2 | 3 | 261.28 | 2 | 58.35 | 8.80 | 0.00 |
| Mac B | Off | 1.9.1 | 3 | 298.88 | 2 | 36.10 | 14.37 | 0.00 |
| Mac B | Off | 1.9.2 | 3 | 381.54 | 2 | 32.96 | 8.04 | 0.00 |
| Mac B | Low | 1.9.1 | 3 | 233.75 | 2 | 51.39 | 14.11 | 0.00 |
| Mac B | Low | 1.9.2 | 3 | 271.05 | 2 | 37.97 | 8.20 | 0.00 |
| Mac B | High | 1.9.1 | 3 | 232.05 | 2 | 62.48 | 12.54 | 1.69 |
| Mac B | High | 1.9.2 | 3 | 262.81 | 2 | 62.18 | 8.80 | 0.82 |

Hermes earned a pass for an observed child delegation and correct final response. The second pass required a working code change that preserved the test fixture and passed both visible and independent acceptance checks. Each task allowed 7,200 seconds and 64 turns. The three exact edit probes are separate fixed tasks. System memory measurements include other processes and retain the original idle swap baseline. Benchmarks ran independently on each 48 GiB Mac. The hosts did not pool memory.

Both versions used Qwen4-35B-A3B UD-Q4_K_XL, IncoAI DFlash2, oMLX 0.8.9, the same isolated Hermes revision and the visible-passage-v1 repetition guard. The test window was 65,536 tokens. The server reported a higher theoretical capacity on each release. Neither value measures successful recall at that longer length.

On Low, the 1.9.2 median edit rate was higher on each Mac. Both versions returned all three exact edits. The two Hermes tasks together took 40.01 seconds on 1.9.2 versus 38.50 on 1.9.1 on Mac A. Mac B took 37.97 versus 51.39 seconds. The different timing order across hosts is a reason to keep these measurements separate.

With High on Mac A, one code repair took 20.91 s on 1.9.1 and 40.09 s on 1.9.2. The agent made five parent calls and generated 634 tokens in the first case, versus eight calls and 2,005 tokens in the second. That difference in work makes a single run a poor estimate of the speed difference between the engines. Both releases passed all 12 native tasks and all 18 exact edits.

Use this comparison alongside the [method for grading answers](benchmark-score-interpretation.md) and [earlier release report](dec25-evening.md). A single pilot per setting cannot qualify a new production route or a reproducible speed improvement.
