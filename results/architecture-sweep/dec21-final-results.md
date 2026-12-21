# December 21 standalone qualification results

**Follow-up:** [Galahad passed both previously failed native Hermes tests after fixing the local source staging](dec21-galahad-local-retest.md). The full 64K retest also completed both intelligence panels.

Frozen 54-case public intelligence pilot including independently sandbox-graded HumanEval+ code. Native capability artifact checks use weighted 100-point task rubrics; native execution completion is tracked separately. Provider-reported median case decode is not equivalent to end-to-end Hermes throughput. The two Windows configurations have different checkpoint quantizations and placement, so this is a deployment comparison.

## Intelligence pilot and median provider decode

| Host | Runtime | Reasoning | Correct / graded | Median decode (tok/s) |
|---|---|---|---:|---:|
| Windows RTX 3090 A | Seppia v0.8.2 CUDA12.8 DFlash2 | off | 44/54 | 519.58 |
| Windows RTX 3090 A | Seppia v0.8.2 CUDA12.8 DFlash2 | low | 45/54 | 498.77 |
| Windows RTX 3090 A | Seppia v0.8.2 CUDA12.8 DFlash2 | high | 43/54 | 493.57 |
| Windows RTX 3090 A | llama.cpp b13562 CUDA12.4 | off | 44/54 | 104.11 |
| Windows RTX 3090 A | llama.cpp b13562 CUDA12.4 | low | 44/54 | 103.96 |
| Windows RTX 3090 A | llama.cpp b13562 CUDA12.4 | high | 42/54 | 104.41 |
| Windows RTX 3090 B | Seppia v0.8.2 CUDA12.8 DFlash2 | off | 44/54 | 520.36 |
| Windows RTX 3090 B | Seppia v0.8.2 CUDA12.8 DFlash2 | low | 45/54 | 498.94 |
| Windows RTX 3090 B | Seppia v0.8.2 CUDA12.8 DFlash2 | high | 43/54 | 493.04 |
| Windows RTX 3090 B | llama.cpp b13562 CUDA12.4 | off | 44/54 | 102.45 |
| Windows RTX 3090 B | llama.cpp b13562 CUDA12.4 | low | 44/54 | 102.99 |
| Windows RTX 3090 B | llama.cpp b13562 CUDA12.4 | high | 42/54 | 102.72 |
| Mac A | Magnitude 0.3.46 ICN Metal SSD expert streaming | low | 46/54 | 41.55 |
| Mac A | Magnitude 0.3.46 ICN Metal SSD expert streaming | high | 40/54 | 41.86 |
| Mac B | Magnitude 0.3.46 ICN Metal SSD expert streaming | low | 31/40 (partial 54-case pilot) | 28.66 |

Medium aliases High in Seppia. The current llama.cpp control has no verified distinct Medium level. Magnitude Low and High are documented and verified; Off and Medium have no verified distinct native rendering.

## Native Hermes task checks

| Host | Runtime | Coding | Agentic | WebSearch | Troubleshooting | Image generation | Dashboards | Object design | Mean (/100) | Completed runs | Total wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Windows RTX 3090 A | Seppia v0.8.2 CUDA12.8 DFlash2 | 100 | 100 | 100 | 87.0 | 100 | 100 | 87.5 | 96.36 | 7/7 | 587.28 |
| Windows RTX 3090 A | llama.cpp b13562 CUDA12.4 | 100 | 100 | 100 | 95 | 100 | 100 | 100 | 99.29 | 5/7 | 1358.46 |
| Windows RTX 3090 B | Seppia v0.8.2 CUDA12.8 DFlash2 | 100 | 100 | 100 | 95 | 100 | 100 | 100 | 99.29 | 7/7 | 494.42 |
| Windows RTX 3090 B | llama.cpp b13562 CUDA12.4 | 15 | 100 | 100 | 95 | 100 | 100 | 97.5 | 86.79 | 7/7 | 1191.53 |

The Excalibur llama.cpp image-generation and dashboard runs timed out after producing artifacts that passed the deterministic rubric. The native task mean includes those artifact grades, and the completion count records the timeouts. Native Seppia response logs did not expose comparable provider decode telemetry; use total wall time for the Hermes tasks.

### Mac status

- Mac A completed both supported 54-case panels. Structured tool round trip passed, and both isolated native Hermes fixtures failed before making an API call. Production was restored.
- Mac B completed 40 of 54 Low cases with 31 correct. Both native Hermes fixtures and the structured tool round trip passed. The guard stopped the incomplete direct panel, and the standalone production route was subsequently recovered. High remains pending.

See [graded aggregate data](dec21-final-results.json), [source queue and pinned artifacts](dec21-manual-source-qualification.json), and the [capability grading methodology](../../benchmarks/capability-showdown/README.md).
