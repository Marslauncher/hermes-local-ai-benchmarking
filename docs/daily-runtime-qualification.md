# Daily runtime qualification and model selection

A daily cycle first checks tracked source revisions and qualifies runtime releases, then runs full model tests on the two qualifying routes per architecture. Mac A/Galahad and Mac B/Camelot form the Apple Silicon comparison. Windows 3090 A/Excalibur and Windows 3090 B/Guinevere form the Windows CUDA comparison. Each host remains standalone. Mac C/Merlin is excluded from future scheduled inference sweeps, with historical and already requested one-time evidence retained.

## Matched qualification

Use the exact same representative target checkpoint/quantization and platform-common context, KV format, deterministic temperature, total output cap and fixture on both machines of an architecture. Candidate runtime release, binary digest, relevant placement policy, speculative configuration and settings digest must match between the two hosts. A runtime may require a supported alternate artifact format; such a route is a separate matched quantization/format cohort and needs its own baseline.

A qualifying route has:

- The fixed 54-case intelligence pilot at verified distinct Low, with all cases independently graded and 1,024 total generated tokens per response, including reasoning.
- Three 128-output shared-code trials per short, medium and long input workload, including separately verified exact recall. Record measured generated decode and latency for each.
- Independent native typed tool, coding and delegation acceptance.
- Exact runtime and target pins, measured placement and verified lifecycle restoration. Record if memory, thermal or service admissions block a route.

At least 90% of baseline correct-case count must be retained on **each** host. A 95% threshold is preferred. Within retention tier, rank the geometric mean of six ratios of candidate to baseline shared-code median decode (each host × input tier); lower median first-token latency breaks a tie. Only the highest-ranked configuration of each distinct runtime family is eligible for selection; the baseline itself is included if it passes. Never use a synthetic smoke test, single host measurement, mismatched template, older model-prompt cohort or projected speed as a qualifying receipt.

The [qualification policy](../benchmarks/intelligence/daily-runtime-policy.json) and [selector](../benchmarks/intelligence/select-runtime-candidates.py) support a durable manifest:

```
{
  architecture: {
    baseline: <one actual matched candidate>,
    candidates: [<actual matched candidates>]
  }
}
```

The input root has an optional `cycle_id` and an `architectures` object keyed by `macOS` and `windows-cuda`. Each baseline/candidate identifies `id`, `runtime`, `runtime_family`, `runtime_revision`, `runtime_artifact_sha256`, `target_revision`, `target_sha256`, `quantization`, `settings` and its canonical SHA-256 `settings_digest`. The settings object includes context tokens, KV format, temperature, output limit, placement policy and speculation. `host_runs` is keyed by the two required system labels and holds actual status, observed settings/runtime/target pins, distinct effective reasoning evidence, placement verification, lifecycle, pilot grading, all shared-code repetitions and native acceptance receipts. The selector validates its complete schema and publishes failure reasons instead of selecting an incomplete route.

Run the selector using actual collected receipts:

```sh
python3 benchmarks/intelligence/select-runtime-candidates.py daily-qualification.json --output daily-selection.json
```

Preserve older exact cohorts when newer runtimes appear. A release announcement, staged binary or template-only validation is not a completed model test. Run all compatible models on the selected two pins after qualification, with equal per-architecture settings and separate output-cap sensitivity cohorts when needed. If the task requires capabilities beyond local acceptance or context evidence, retain independent validation and the paid reference route as the fallback.

## Alternate packed, MLX and GGUF formats

Seppia, qwen4_fast, MLX and other alternative serving stacks may require different exact packed or quantized artifacts. Keep each compatible immutable format within its own same-weight comparison cohort; do not transfer a speed ratio between different baselines. The selector accepts optional `format_cohorts` (each with `id`, compatible `baseline` if available, and measured `candidates`) under each architecture. Without a compatible baseline, it records the direct observation and leaves the runtime-only selection pending.

For practical whole-stack selection, set a fully measured `practical_reference` (or the primary measured baseline) and explicit candidate `model_family`. The practical comparison uses the same representative model family, fixed 54 questions, identical common context, output budget, native acceptance, and the same matched shared-code fixture on both hosts. It gates quality against the same practical reference per host and ranks **absolute** median of the six observed host/tier decode medians, after preferred/maximum quality loss. This is a practical model-format-runtime combination ranking. It is not an engine-only acceleration metric, and unlike baseline ratios are never ranked together.

### Availability-aware daily execution

The two Windows RTX 3090 systems form the persistent pool. Evaluate macOS hosts when reachable and idle. Start representative qualification on independently available hosts without waiting for another architecture. When an unavailable counterpart is admitted, repeat the exact pinned runtime, artifact, placement, fixture and settings before declaring paired-within-architecture qualification. Preserve independently recorded results and pending states. Mac C remains historical.
