# Permalloy on two 48 GiB M5 Pro Macs

[Qwen4 IQ3 at 128K, 256K and 512K](dec26-permalloy-context.md) · Exact and Fast on both Macs, reasoning Off and Low, fresh and reused prompts, memory, swap and Hermes task checks.

**Independent single-Mac runs.** Both Macs used identical builds for each configuration, a 65,536-token context and the same test prompts. All rows use Qwen4-35B-A3B. Q4 XL uses the Unsloth checkpoint already tested with Splash. IQ3 uses the smaller weights and BF16 n-gram table from the [maintainer’s measurements](https://github.com/0xbyt4/permalloy/tree/1f271380469ae04d461389d03a1b9ee9104951c8#measurements). Compare runtimes on Q4 XL. The IQ3 comparison changes both the files and the runtime settings.

**Keep Splash + DFlash 2 on Low for broad use.** It scored 48/54 on both Macs. For short, easy-to-check work, IQ3 Fast with reasoning off scored 46/54 in under two minutes. For code repair and delegation, IQ3 Exact on Low was faster on both Macs and scored 47/54. These results cover a 65,536-token test window.

Against the earlier Splash + DFlash 2 runs, Low edits took 36% less time on A and 29% less on B. The repair took 34% less time on A and 14% less on B. Those two configurations change both quantization and serving software. On the same Q4 XL weights, Splash was faster than either Permalloy profile on edits and repair.

On the upstream rewrite, IQ3 Fast delivered 418–419 tok/s. With new Python code it delivered 174–176 tok/s. Permalloy can propose tokens by copying the prompt, so a rewrite is a poor estimate of new-code speed. Use the wall times below for actual agent work.

Across the eight Permalloy configurations, all 48 edits, 16 structured calls and 16 agent tasks passed. Differences in the amount of generated text can outweigh engine speed. For example, IQ3 Fast’s delegation used 2,936 output tokens on Mac A and 788 on Mac B. It took 29.71 and 16.30 seconds respectively. Each native timing comes from one task run.

## Delegating everyday work

| Host | Model · runtime or profile | Off edit (tok/s) | Low edit (tok/s) | Off edit (s) | Low edit (s) | Low delegation (s) | Low repair (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac A | Q4 XL · Splash 1.9.2 + DFlash 2 | 337.29 | 238.17 | 1.73 | 2.50 | 17.93 | 22.08 |
| Mac A | IQ3 · Exact | 354.26 | 332.35 | 1.45 | 1.60 | 15.49 | 14.58 |
| Mac A | IQ3 · Fast | 309.83 | 289.58 | 1.62 | 1.78 | 29.71 | 15.09 |
| Mac A | Q4 XL · Fast | 187.18 | 175.39 | 2.54 | 2.96 | 16.98 | 28.96 |
| Mac A | Q4 XL · Exact | 153.52 | 143.82 | 3.04 | 3.57 | 17.48 | 28.48 |
| Mac B | Q4 XL · Splash 1.9.2 + DFlash 2 | 381.54 | 271.05 | 1.64 | 2.23 | 16.38 | 21.59 |
| Mac B | IQ3 · Exact | 335.51 | 337.38 | 1.52 | 1.58 | 14.15 | 18.62 |
| Mac B | IQ3 · Fast | 308.12 | 298.28 | 1.62 | 1.72 | 16.30 | 19.18 |
| Mac B | Q4 XL · Exact | 159.69 | 149.94 | 2.97 | 3.43 | 15.99 | 28.49 |
| Mac B | Q4 XL · Fast | 202.13 | 185.10 | 2.39 | 2.81 | 14.92 | 28.96 |

Edit rates are medians of three exact prefix changes, with 470 input tokens for Off and 469 for Low. Each of the three inputs contains 18 Python functions. The client divides all generated tokens, including reasoning, by the time from first streamed token through completion. Edit time includes prompt processing. The JSON lists cached tokens for each edit. The [previous Splash control](dec25-evening.md) used oMLX 0.8.9, INT8 KV, a 21 GiB budget and 13 GiB for experts.

Each native task ran once per Mac, quant and profile through the pinned Hermes 1.0.8 harness with Low requested. Delegation requires the child to finish the requested work. The repair must change the target file, preserve the test fixture and pass independent acceptance tests. Clocks include agent and tool overhead. Permalloy can reuse prior turns, while the Splash control disabled caching. These times describe the complete deployments. The source JSON includes observed cache counts. Q4 XL ran edits before the upstream workloads. IQ3 ran the upstream workloads first. Only the delegation and repair tasks used the Hermes agent. The edit, tool, intelligence and upstream tests queried the local server directly.

## Output checks and memory

| Host | Model · profile | Exact edits (/6) | Uncached edits (/6) | Valid calls (/2) | Hermes tasks passed (/2) | Peak swap growth (MiB) | Lowest available (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac A | IQ3 · Exact | 6 | 6 | 2 | 2 | 0 | 4.17 |
| Mac A | IQ3 · Fast | 6 | 6 | 2 | 2 | 291.13 | 3.73 |
| Mac A | Q4 XL · Fast | 6 | 6 | 2 | 2 | 0.63 | 4.54 |
| Mac A | Q4 XL · Exact | 6 | 6 | 2 | 2 | 1.19 | 4.33 |
| Mac B | IQ3 · Exact | 6 | 6 | 2 | 2 | 0 | 4.74 |
| Mac B | IQ3 · Fast | 6 | 6 | 2 | 2 | 0 | 4.91 |
| Mac B | Q4 XL · Exact | 6 | 6 | 2 | 2 | 1.68 | 6.23 |
| Mac B | Q4 XL · Fast | 6 | 6 | 2 | 2 | 0 | 6.45 |

Each row includes Off and Low edits and tool checks plus two Low agent tasks. Memory readings cover that row’s speed and agent tests. Available memory is an estimate for the entire machine. The subsequent 54-question runs used fresh servers.

## Fixed intelligence pilot

With **Low** reasoning, IQ3 Exact answered **47/54** correctly on each Mac. Splash scored **48/54**. The only changed verdict was IFEval case 2662, an instruction-following miss. Each engine exhausted its 32,768-token output budget on MMLU-Pro 11910 and AIME 2024 case 63. These two cases account for about 60% of IQ3 Exact request time. IQ3 Fast lost a further point on AIME 2024 case 77.

On Q4 XL, Permalloy Fast and Exact returned the same Low grades on all 54 cases on both Macs. Both missed AIME 2024 case 62 and GSM8K case 593 relative to Splash. Switching Permalloy Fast from Low to Off on Q4 XL cut the total to just over two minutes, with no blanks and two fewer correct answers per Mac.

IQ3 Fast scored **46/54 with Off and Low** on both Macs. Off finished in 107–108 seconds with no blanks. Low took 455–459 seconds. Low solved MMLU-Pro 699 and missed IFEval 2662, while Off did the reverse. Matching totals can hide differences in which instructions the model follows.

| Host | Model · runtime or profile | Reasoning | Correct (/54) | Blank (/54) | Median decode (tok/s) | Requests (min) | Gains (cases) | Losses (cases) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac A | Q4 XL · Splash + DFlash 2 | Low | 48 | 2 | 136.87 | 12.82 | — | — |
| Mac A | Q4 XL · Exact | Low | 46 | 2 | 100.06 | 14.47 | 0 | 2 |
| Mac A | Q4 XL · Fast | Low | 46 | 2 | 139.74 | 11.25 | 0 | 2 |
| Mac A | IQ3 · Exact | Low | 47 | 2 | 203.48 | 9.34 | 0 | 1 |
| Mac A | IQ3 · Fast | Low | 46 | 1 | 213.65 | 7.64 | 0 | 2 |
| Mac A | Q4 XL · Splash + DFlash 2 | Off | 45 | 0 | 140.92 | 4.11 | — | — |
| Mac A | Q4 XL · Exact | Off | 44 | 0 | 101.12 | 3.15 | 2 | 3 |
| Mac A | Q4 XL · Fast | Off | 44 | 0 | 145.81 | 2.22 | 2 | 3 |
| Mac A | IQ3 · Exact | Off | 46 | 0 | 207.27 | 2.61 | 3 | 2 |
| Mac A | IQ3 · Fast | Off | 46 | 0 | 220.66 | 1.78 | 3 | 2 |
| Mac B | Q4 XL · Splash + DFlash 2 | Low | 48 | 2 | 142.20 | 11.40 | — | — |
| Mac B | Q4 XL · Exact | Low | 46 | 2 | 103.66 | 13.88 | 0 | 2 |
| Mac B | Q4 XL · Fast | Low | 46 | 2 | 141.25 | 10.88 | 0 | 2 |
| Mac B | IQ3 · Exact | Low | 47 | 2 | 203.33 | 9.29 | 0 | 1 |
| Mac B | IQ3 · Fast | Low | 46 | 2 | 217.91 | 7.58 | 0 | 2 |
| Mac B | Q4 XL · Splash + DFlash 2 | Off | 46 | 0 | 139.72 | 4.56 | — | — |
| Mac B | Q4 XL · Exact | Off | 44 | 0 | 105.34 | 3.02 | 2 | 4 |
| Mac B | Q4 XL · Fast | Off | 44 | 0 | 151.90 | 2.08 | 2 | 4 |
| Mac B | IQ3 · Exact | Off | 46 | 0 | 205.35 | 2.60 | 2 | 2 |
| Mac B | IQ3 · Fast | Off | 46 | 0 | 217.01 | 1.80 | 2 | 2 |

We recorded 864 new verdicts across two Macs, two quantizations, two profiles and two reasoning settings. All 64 programming responses passed the isolated checks. Each of the [54 fixed cases](intelligence-benchmark-methodology.md) earns one point for an accepted answer, including four HumanEval+ functions checked in isolation. Blanks earn zero. Gains and losses count changed verdicts against the corresponding Splash run. The result measures this selected sample across seven datasets. It has no calibration to IQ, human proficiency or a full public leaderboard. Client rates use the same first-token timing as the edits. The JSON rows preserve token counts, cache observations where aligned and each verdict. A matched input count means equal numbers of tokens, without assuming identical prompt templates.

## Upstream speed workloads

| Host | Model · profile | Runs per task (n) | Story (tok/s) | New code (tok/s) | Bug fix (tok/s) | Agent (tok/s) | Rewrite (tok/s) | Prompt read (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac A | IQ3 · Exact | 3 | 133.81 | 169.79 | 257.61 | 198.63 | 337.89 | 2203.27 |
| Mac A | IQ3 · Fast | 3 | 144.40 | 174.37 | 278.59 | 210.48 | 418.35 | 2181.35 |
| Mac A | Q4 XL · Fast | 3 | 99.60 | 121.94 | 180.08 | 121.90 | 221.71 | 1998.38 |
| Mac A | Q4 XL · Exact | 3 | 86.87 | 95.13 | 126.70 | 103.86 | 178.43 | 1926.26 |
| Mac B | IQ3 · Exact | 3 | 134.31 | 173.94 | 258.53 | 192.62 | 338.48 | 2246.66 |
| Mac B | IQ3 · Fast | 3 | 136.31 | 175.85 | 286.27 | 215.16 | 419.30 | 2199.40 |
| Mac B | Q4 XL · Exact | 3 | 88.88 | 97.57 | 135.80 | 110.94 | 185.43 | 2108.90 |
| Mac B | Q4 XL · Fast | 3 | 103.91 | 125.98 | 186.86 | 138.21 | 236.11 | 2124.04 |

The [upstream benchmark](https://github.com/0xbyt4/permalloy/tree/1f271380469ae04d461389d03a1b9ee9104951c8/bench) measures speed on a story, new Python code, a bug fix, a three-turn simulated coding agent and a file rewrite. The last column is the input rate on roughly 13.7K tokens. For the generation columns, the client times a short prompt probe and subtracts its cost from the full request, or combines the generation intervals across agent turns. The rewrite gives copied drafts an advantage. These are throughput tests without a correctness score. Cache counts on the single-turn workloads refer to the one-token probe. Some mixed prompts reuse the tool prefix and later agent turns reuse earlier messages.

## Reproduce the comparison

1. Check out [Permalloy 1f27138](https://github.com/0xbyt4/permalloy/tree/1f271380469ae04d461389d03a1b9ee9104951c8) and build with Zig 0.17.1 in ReleaseFast. The [one-line memory patch](../benchmarks/architecture-sweep/permalloy-fit.patch) limits the prompt processing block to 1,024 rows for Q4 XL only. Apply with `patch -p1 < permalloy-fit.patch` in a separate checkout. Leave the IQ3 build unchanged. This cap can affect prompt speed.
2. Load the first shard of [Unsloth UD-Q4_K_XL](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL) with the second shard alongside it and `--no-vision --no-warm --slots 1`. For [ISTA IQ3_XXS](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/5b8788d17dd22efd7ba0b78c05ac2d02ce35a121), use the BF16 n-gram file and BF16 projector in the documented layout. Leave the four slots and vision support enabled. The IQ3 files total 57.40 GB on disk. The engine reads the 40.96 GB table on demand. No image quality was measured.
3. Start a separate loopback server per profile with `--ctx 65536` and either `--profile fast` or `--profile exact`. Fast uses approximate operations that can affect output. Exact refers to the decoding rules within that quant. Use the checkpoint’s built-in draft head with no external draft or optional bending. Run one request at a time. Keep memory and swap safeguards enabled.
4. Run `python3 -I bench/bench.py --url http://localhost:8080 --runs 3 --temperature 1 --top-p 0.95 --top-k 20 --tag localdec26 --out run.json` using the matching port and repeat count above. The engine defaults to High for these requests. The author used two server starts and a different context policy. Our timings come from a single start per row. No claim of statistical superiority follows from these samples.
5. Use the [streaming probes](../benchmarks/architecture-sweep/permalloy-probes.py) with the repetition check embedded in the public script. The original script loaded that same check from a verified file. Both script hashes are recorded. Pass `--port PORT --model ID --effort low --out low.json`. Repeat with Off and a fresh filename. Both use temperature zero, 32,768 output tokens and a one-hour limit per request. The synthetic tool check requires exactly one structured ticket lookup with integer ID 7412. It never executes that call. Hermes has a two-hour limit per task and a 64-turn limit.

## Memory and exclusions

The original Q4 XL build crossed the 1,536 MiB swap-growth stop on Mac B at 65,536 and 32,768 tokens. During the smaller run, the readiness loop caught the stop signal as a connection error. We stopped the process explicitly, excluded its partial output and fixed the controller to terminate its own server directly. Mac A also needed recovery before the capped Q4 XL run completed. The initial load and interrupted repair are excluded. On Mac A the IQ3 file check also stopped before launch when it detected Finder metadata. We moved the metadata outside the model folder, verified the three hashes again and ran the original IQ3 build. After memory stops, retries waited for at least one minute without new swap-outs. Results describe the completed runs under their observed memory conditions. During the IQ3 Exact Low pilot, Mac B reached 1,232 MiB of additional system swap and a low of 3.19 GiB available. System counters include other processes and cannot isolate model memory. That run completed below the stop threshold. We did not qualify the route for continuous service or for the larger 524,288-token production window.

[Measured samples, case verdicts and build information](../results/architecture-sweep/dec26-permalloy.json) · [Control samples](../results/architecture-sweep/dec25-evening.json)
