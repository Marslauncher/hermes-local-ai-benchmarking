# December 21 Splash 1.9.1 matched morning results

Both 48 GiB M5 Pro Macs ran stock Qwen4 with the same immutable Splash release, Qwen4 target/draft, 65,536-token context, INT8 KV, 12 GiB expert allocation, 22 GiB serving cap, and disabled disk prefix cache. Three shared-code repeats, recall, structured tool calls and both native Hermes coding/delegation trials passed on each.

## Intelligence pilot

**Correction · Medium requests ran at High.** Both Macs completed four requested settings. The runtime confirmed three distinct settings for this checkpoint and build. Only Off, Low and High qualify for the comparison below.

| Host | Reasoning | Correct / selected | Graded | Median decode (tok/s) |
|---|---|---:|---:|---:|
| Mac A | Off | 42/54 | 54 | 131.42 |
| Mac A | Low | 46/54 | 54 | 134.98 |
| Mac A | High | 45/54 | 54 | 138.14 |
| Mac B | Off | 41/54 | 54 | 120.01 |
| Mac B | Low | 44/54 | 54 | 116.50 |
| Mac B | High | 44/54 | 54 | 127.59 |

### Additional observations at High

| Host | Requested | Served | Correct / selected | Graded | Median decode (tok/s) |
|---|---|---|---:|---:|---:|
| [Mac A](../intelligence/reasoning-mac-a-qwen4-stock-splash191-morning-medium.json) | Medium | High | 44/54 | 54 | 131.02 |
| [Mac B](../intelligence/reasoning-mac-b-qwen4-stock-splash191-morning-medium.json) | Medium | High | 42/54 | 54 | 125.95 |

The initial report used the requested setting in each request log. Splash issued a separate warning when it rendered the first Medium prompt. The checkpoint rejected Medium and Splash selected High. Both probes produced the same rendered prompt digest on each Mac. All 108 observations remain available for audit. They contribute neither a separate Medium score nor a second vote in the High ranking.

Mac B retained 39 answers across a guard interruption and completed the other 15 after restart. Both sessions reported the same mapping. Mac B then completed the explicit High run and restored its normal 524,288-token service.

The pilot counts correct answers across 54 cases using the fixed source-specific rubric and independent HumanEval+ tests. Decode is the median provider timing across graded cases. No weighted intelligence score is calculated for this cohort.

See the [measurement receipt](dec21-morning-splash191.json) and [matched reasoning ledger](../../benchmarks/intelligence/reasoning-matrix.json).
