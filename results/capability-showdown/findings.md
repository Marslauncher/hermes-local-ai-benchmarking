# Interpretation of the seven-model Hermes evaluation

## The matched first pass

The seven-category suite tested two cloud baselines, five previously measured RTX 3090 checkpoints and the subsequently requested Muse Glimmer 1.5. All models used native Hermes Agent with the same source revision and synthetic tasks. Every first-pass category was independently scored under the common 300-second workflow budget, 330-second outer limit, and 20-turn limit. Infrastructure-blocked, unattempted cases were rerun at the same settings. Actual timed-out workflows are retained in the first-pass scorecard. Extended/cumulative recoveries have separate receipts.

Qwen4-35B-A3B with qwen4_fast hybrid DFlash 2 led the local objective artifact scores (99.29/100), followed by MiniCPM5 (95.90/100). Fable passed all seven with an objective mean of 100 and completed every native workflow. Astra completed six first-pass workflows, with the image transport timeout followed by a successful independent recovery. Qwen4's image and dashboard scored full artifact points while their native sessions remained incomplete. Its high active decode throughput alone does not establish lower workflow latency.

For example, Qwen4 generated 29,717 reported tokens in its initial coding workflow at 424.854 decode tok/s and finished in 117.093 s. Fable finished the equally accepted artifact using 5,270 reported output tokens in 45.708 s. Across all seven first-pass cases, the observed wall times were 1,118.38 s for Qwen4 and 502.09 s for Fable. Tokenization and provider reasoning accounting may differ, but elapsed time and the objective work product are directly observed. The Qwen4 bridge maps requested Medium to High. It is a distinct actual local reasoning configuration.

DeepSeek's standalone 65,536-token route used CUDA dense/resident experts, pinned host expert storage and SSD-backed experts. Its native first-pass coding artifact scored95 and safe fleet action sequence scored70, while all seven workflows reached their limits. Longer native continuations recovered its agentic and research reports, and authored coding tests passed in a separate continuation. The extended image attempt produced a 100-point artifact in 930.198 seconds with no final response. The extended dashboard again timed out at 930.201 seconds without an HTML deliverable. The engine measured genuine per-token SSD reads and disk/CPU expert waiting, so the much larger model's wall time reflects its placement as well as reasoning behavior. Individual provider-boundary and engine-telemetry receipts record partial inference separately from completed-workflow throughput.

## Muse Glimmer 1.5 addition

Muse Glimmer 1.5 scored 98.93/100 and completed all seven native workflows in 582.993 seconds. Its official QAD INT4 target and INT4 DFlash 2 draft were entirely CUDA-resident on Windows 3090 B, with genuine 65,536-token FP16 KV and approximately 5.4 GiB free GPU memory after admission. The actual template mapped Medium to learned reasoning strength 32. Median active decode was 140.905 tok/s, median complete E2E was 54.491 tok/s and reported aggregate output was 34,318 tokens. Its completed-suite wall time was 47.9% lower than Qwen4 (1,118.38 seconds), while the objective average differed by 0.36 points. Fable completed the suite in 502.09 seconds, so Muse was 16.1% slower with a 1.07-point objective difference. These are observed single-attempt synthetic comparisons. The local models used their supported reasoning mappings.

It is the strongest measured local route for complete task time plus artifact acceptance in this suite. Qwen4 leads the local objective mean and active decode. Their individual scores and model card artifacts remain available for workload selection.

## Design capability

The shared image task used model-authored SVG artwork rendered to PNG. No same-model native raster artifact was verified in the tested routes. The interactive dashboard was evaluated against a deterministic offline synthetic device inventory and exercised in an isolated browser. Object design used model-generated parametric CSG, independent dimensions/clearance/topology checks and actual derived STL/PNG. The network data and scans are synthetic. The geometry evaluation is a sampled prototyping check at 1 mm resolution.

A separate visually assessed score is shown alongside the objective score. Scores are based on a fixed cross-model rubric and anonymized shuffled safe renders. They are single-reviewer qualitative assessments. For example, the objective 100-point Qwen4 dashboard also received a visual score of 91, while the equally accepted MiniCPM artwork had a visual score of 58 despite its structural objective100. The distinction matters when considering design work.

The [live comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/) exposes each raw generated deliverable, objective acceptance rubric, separate design review and exact recorded inference/workflow timing. The [results CSV](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/results.csv) supports custom comparison.

## Final fleet restoration

Excalibur restored the exact original 17 Docker workloads and all six health-checked services, kept its original VM worker and had zero owned inference processes. Guinevere retained all four original VM workers, returned to 23,788 MiB free GPU memory at 0% utilization after the original suite and 23,782 MiB after the added Muse evaluation, with zero owned benchmark processes. The [sanitized lifecycle evidence](lifecycle/) records the final checks.
