# December 21 Splash 1.9.1 matched morning results

Both 48 GiB M5 Pro Macs ran stock Qwen4 with the same immutable Splash release, Qwen4 target/draft, 65,536-token context, INT8 KV, 12 GiB expert allocation, 22 GiB serving cap, and disabled disk prefix cache. Three shared-code repeats, recall, structured tool calls and both native Hermes coding/delegation trials passed on each.

## Intelligence pilot

| Host | Reasoning | Correct / selected | Graded | Median decode (tok/s) |
|---|---|---:|---:|---:|
| Mac A | Off | 42/54 | 54 | 131.42 |
| Mac A | Low | 46/54 | 54 | 134.98 |
| Mac A | Medium | 44/54 | 54 | 131.02 |
| Mac A | High | 45/54 | 54 | 138.14 |
| Mac B | Off | 41/54 | 54 | 120.01 |
| Mac B | Low | 44/54 | 54 | 116.50 |
| Mac B | Medium | 42/54 | 54 | 125.95 |
| Mac B | High | 44/54 | 54 | 127.59 |

Both Macs completed all four verified independent efforts. Mac B recovered from an initial fail-closed guard stop, retained its 39 Medium responses, verified the same template digest, completed the remaining Medium and High panels, and independently restored its normal 524,288-token production service.

The selected pilot contains 54 cases; scores reflect correct answers against the fixed source-specific rubric and independent HumanEval+ tests. Decode is the median provider timing across graded cases. No weighted intelligence score is calculated for this cohort.

See the [measurement receipt](dec21-morning-splash191.json) and [matched reasoning ledger](../../benchmarks/intelligence/reasoning-matrix.json).
