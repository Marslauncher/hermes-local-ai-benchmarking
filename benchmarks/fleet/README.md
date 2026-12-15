# Fleet workload fixtures

These cases use synthetic fleet evidence and the same operator requests across hosts. The initial requests and follow-up cues resemble short troubleshooting and coding exchanges. Larger log excerpts, diagnostic records and runtime context are supplied through fixture tools. The runner reports actual prompt tokens returned by the model server.

| Fixture | Operator workload | Functional evidence |
| --- | --- | --- |
| `retry_classifier` | Scripting and coding | A restricted Python retry implementation checked against 16 independent cases |
| `inference_diagnostics` | System diagnostics | Read timing, health and change records, then verify an ordered recovery |
| `runner_incident` | Log investigation, resolution and mitigation | Correlate event chronology with lease limits, then verify a one-owner retry |
| `fleet_placement` | Hermes fleet management and delegation | Select a verified primary and suitable worker and obtain a simulated handoff receipt |
| `storage_recovery` | Storage management | Identify authorized reclamation, calculate disk headroom and verify a staging plan |
| `hermes_release` | Hermes update and troubleshooting | Verify a staged upgrade, preserve the live route and reassess the failed native check |
| `agent_recovery_feature` | Hermes feature development and agentic recovery | Replay a repeating error and verify bounded reassessment behavior |
| `cua_tailscale` | Hermes CUA and Tailscale investigation | Inspect a mock device screen and verify a read-only alternate route |

The tools read records, validate ordering and return synthetic receipts. The Python grader interprets a small AST subset, with no execution of arbitrary Python. It checks conditionals, comparisons and the returned labels without providing filesystem, shell or network access to submitted code. Operator follow-ups arrive after the first evidence read on the diagnostic, fleet placement and upgrade cases.

## Run a loopback model

Use Python 3.10 or later on macOS, Windows or Linux. Start the chosen backend and verify it is ready before launching the driver. Supply the displayed model ID, runtime version, and a checkpoint commit or other immutable artifact identity. Each run writes a new report. Repeat the same set of cases and runtime knobs before comparing hosts.

```bash
python3 benchmarks/fleet/run-fleet.py \
  --endpoint http://127.0.0.1:8084 --model LOCAL_MODEL_ID \
  --host "Mac A" --runtime "Local runtime and version" \
  --model-revision CHECKPOINT_REVISION --runtime-revision RUNTIME_REVISION \
  --reasoning off --repeats 3 --output benchmark-runs/mac-a-fleet.json
```

Omit `--case` to run the full suite. Use repeated `--case` flags for a smaller subset during qualification. Each direct trial uses a fresh synthetic session identifier, the same evidence, greedy sampling, the configured reasoning level, a fixed output budget and a per-case deadline. A localhost server must expose the supplied model at `/v1/models`. When the server omits a context field, pass its measured configuration with `--context` and the report will identify the context length as operator-supplied. Use separate, idle endpoints or run sequentially for throughput comparisons.

For a reasoning comparison, repeat identical cases with `--reasoning off`, `low`, `medium`, `high`, and, where supported, `xhigh`. Keep the checkpoint, runtime, context, mode, output budget, tool turns, sampling and timeout matched. `--thinking-budget` sets a separate per-request provider thinking limit where supported. Supply the same cap to each run in the cohort. The requested setting, effort sent on the wire, and explicitly reported effective effort remain separate. Compare fixture accuracy and tool functionality alongside wall time and first visible latency.

## Native Hermes

Add `--hermes /path/to/hermes` to exercise Hermes Agent through a temporary profile with only the fleet fixture MCP server. The private localhost proxy allows only the selected model and that case's mock tool calls. With a dependency-managed Hermes installation, use the already installed virtual environment interpreter and its matching Hermes source checkout. Use additional arguments for an explicit launcher when needed.

```bash
python3 benchmarks/fleet/run-fleet.py \
  --endpoint http://127.0.0.1:8084 --model LOCAL_MODEL_ID \
  --host "Mac A" --runtime "Local runtime and version" \
  --model-revision CHECKPOINT_REVISION --reasoning low \
  --hermes /path/to/hermes-environment/bin/python3 \
  --hermes-arg=-m --hermes-arg=hermes_cli.main --hermes-source /path/to/hermes-agent \
  --case retry_classifier --output benchmark-runs/mac-a-hermes-fleet.json
```

Hermes must receive a real context of at least 64,000 tokens. The two modes use the same synthetic fixtures, but harness overhead and provider request shapes can differ. The mock toolset does not control real browsers, storage, VPN peers, SSH, operating-system settings or the Hermes production profile.

## Read the receipt

| Field | Measurement |
| --- | --- |
| `accuracy_score` | Share of expected structured findings that match |
| `function_score` | Share of required reads, ordered recovery and independent code-test checks that pass |
| `decode_tok_s` | Sum of provider-reported completion tokens minus one per request, divided by the sum of first-to-last client delta windows across the task |
| `engine_decode_tok_s` | Optional backend-reported decode tokens divided by its measured decode time |
| `end_to_end_tok_s` | Total reported completion tokens divided by full wall time, including tool turns and harness overhead |
| `first_token_s` | Time to first observed generated delta in the initial request |
| `first_visible_token_s` | Time from the first provider request to the first nonblank streamed assistant content, including any preceding tool turns |
| `reasoning_requested`, `reasoning_effort_sent` | Requested CLI level and the uniform level sent by the benchmark or Hermes across the task's provider requests |
| `reasoning_effective`, `reasoning_effective_evidence` | Effective level when explicitly reported by the provider, or when the serving runtime advertises an applicable alias or override |
| `reasoning_tokens`, `reasoning_token_reports` | Sum of provider-reported reasoning tokens when every request reports a count, plus the number of requests reporting it |
| `reasoning_channel_observed`, `reasoning_channel_exposed` | Whether a nonempty separate reasoning field was observed, and whether the provider exposed that field at all |
| `input_tokens`, `output_tokens` | Cumulative provider-reported counts across the task's model requests |

A rate is blank when the provider does not return usage, terminal completion, or measurable separate deltas for every contributing request. Streaming first-visible time excludes reasoning and tool-call deltas. An unreported reasoning count stays blank, while an explicit zero is preserved. A blocked case records the failure category and any available telemetry without a quality score. A completed model response can fail objective checks. The receipt includes a fixture SHA-256 for matching later runs. Run receipts exclude prompts, model-generated prose and underlying environment state. Supply a neutral hardware label before sharing receipts.

`report_shape` and `checkpoint_keys_present` diagnose formatting and missing findings without retaining reply text. A bare reply and a reply that wraps exactly one valid `checkpoints` object in Markdown or explanatory text use the same objective scoring. Competing checkpoint records and duplicate keys are unscorable. For local recovery, `--include-replies /path/outside/this/repository.jsonl` collects at most 8,192 characters of each final reply in a separate private file. Keep diagnostic replies out of public results.

Categorical checkpoints now present alphabetized choices with plausible alternatives. The evidence determines which label to return, and the summary can explain it in the model's own words. Checkpoint scores require exact values and JSON types, including numeric, boolean and identifier fields. This changes the fixture SHA-256 and prompt size. Rerun the baseline when comparing accuracy or speed against a report from before the choice lists.

```bash
python3 -m unittest discover -s benchmarks/fleet -p test_fleet.py -v
```
