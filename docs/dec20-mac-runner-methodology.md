# December 20 Mac runtime reproduction

These paths are placeholders for independently staged, verified model artifacts and isolated benchmark directories. Use the immutable [model revision manifests](../benchmarks/architecture-sweep/dec20-model-revision-manifests.json), verify every staged artifact's byte count and SHA-256, and perform the [admission and restoration procedure](model-48h-dec20.md#resume-the-outstanding-test-matrix) before loading a candidate. Both machines remain standalone. Record actual memory available after idle production suspension and restore the pre-benchmark configuration after an admitted run. Benchmarks use a loopback-only service and private temporary results; the public repository contains sanitized measurement receipts.

## Exact runtime and configuration

The Mac A candidate release was Splash 1.9.0, revision `5ec5eb710e54bbb0e46b0c96bffb87dfad9258bd`. The isolated native Hermes CLI source revision for these controls was `364f6582025d4c9c85690e1030924699f175b02d`. All measured arms used one inference slot and a 65,536-token advertised context. A native CLI wrapper selects the pinned Hermes module source using its isolated profile and install-state directory. The existing [two-fixture native Hermes runner](../benchmarks/swift/bench-swift-hermes.py) provisions that disposable profile and verifies coding and delegated work. Its dependency-stages test checks the child receipt rather than inferring a delegation from the final prose.

| Arm | Target revision | Draft / adapter | KV | Expert cap (GiB) | Disk cache cap (GiB) | Direct reasoning | Native fixture reasoning |
|---|---|---|---|---:|---:|---|---|
| Qwen4 bare | `3260a77d6f04ad2a5b227b1915b6a1d148140fad` | Inco DFlash2 `c5a9152602aa9af9165e518f1df3aa09688217fe` | INT8 | 12 | 4 | Off | Low (150 s budget) |
| Qwen4 PI PEFT | same | same draft + PI `a611deb0aa902252cea5898bdbef556713887fed` | INT8 | 12 | 4 | Off | Low (150 s budget) |
| Atomic standard Muse | `b9bf6175d25bc2cbdda2bb2965ea1f9acb428845` | official BF16 assistant `f8417c127ef82fd30337acd210ea2a89c9f9f65c` | INT8 | default | 4 | Medium strength32 | Medium (180 s budget) |
| Atomic uncensored Muse | `8ef2a4b676103e8541a885c86f28203a9b0e49d4` | same official assistant | INT8 | default | 4 | Medium strength32 | Medium (180 s budget) |
| SelfForge Gen6 | `96259d20f8aeee94ae5694587c353a9c1cbf81fc` | Inco Qwen4 DFlash2 (actual draft acceptance requires verification) | INT8 | 12 | 0 | Off | Low |

The direct shared-code runner uses three repeats per tier and a 128-token generation cap. The separate short-output recall check uses 48 output tokens; retain a false result even when a dedicated later ledger check succeeds. For the public intelligence panel, the output cap is 1,024 and temperature 0. The actual typed-tool smoke always sends Low and verifies the typed lookup argument and returned marker. Native inventory and dependency-stages trials use the recorded reasoning budgets. For Gen6, the first admitted measured configuration uses 12 GiB experts, no disk prefix cache, fixed Off direct panel and Low native route. The Gen6 template supports Off, Low, High, XHigh with default High; Medium must be explicitly mapped and verified if supported by a runtime. The later direct receipt independently verifies actual draft acceptance and measured speed.

## Stage the exact full artifact with bounded disk reserve

Use [fetch-pinned-ranges-mac.py](../benchmarks/architecture-sweep/fetch-pinned-ranges-mac.py) with a manifest array carrying immutable Hub `url`, local destination `path`, declared `bytes` and `sha256`. Example for the Gen6 single Q4_K_M artifact:

```json
[
  {
    "url": "https://huggingface.co/joshuaswarren/SelfForge-35B/resolve/96259d20f8aeee94ae5694587c353a9c1cbf81fc/SelfForge-35B-Gen6-Q4_K_M.gguf",
    "path": "/path/to/private/staging/SelfForge-35B-Gen6-Q4_K_M.gguf",
    "bytes": 35521117568,
    "sha256": "1fcaae0067e64f608199be46c4d0960f4bb0de0f1c038486426fe874f08ec9bd"
  }
]
```

```sh
python3 benchmarks/architecture-sweep/fetch-pinned-ranges-mac.py "$PINNED_MANIFEST" --workers 12 --reserve-gib 11
```

The exact helper uses bounded 32 MiB HTTP 206 range requests, validates the Content-Range and size, records completed ranges, checks disk headroom before each request, and verifies final whole-file SHA-256 before removing the resume state. If final checksum verification fails, retain the failure and recover by staging a verified artifact. It is not a substitute for independently measuring available storage and memory before model admission. The Gen6 disk stage was authorized with 45.0 GiB free before the 33.08 GiB artifact transfer, 11.91 GiB projected reserve, and per-range 11 GiB minimum checks. The source card and engine header family/template admission receipt are [here](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-header-admission.json).

## Launch a verified standalone model

Specify your own `SPLASH_RELEASE_DIR`, `BENCH_DATA_DIR`, `TARGET_PATH`, `DRAFT_PATH`, `MODEL_IDENTIFIER`, `MODEL_ALIAS` and unused `BENCH_PORT`. `TARGET_PATH` points to the staged model directory or exact GGUF file accepted by the local launcher. Use the reviewed tokenizer/config metadata associated with that immutable target. For Qwen4 add `--expert-memory 12G` and `--max-cache-disk 4G`, and for the PI arm only add `--lora "$PI_ADAPTER_DIRECTORY"`. For both Atomic models use `--max-cache-disk 4G`, the exact official BF16 assistant directory and no explicit expert cap. For the planned Gen6 configuration add `--expert-memory 12G` and `--max-cache-disk 0`.

```sh
SPLASH_DATA_DIR="$BENCH_DATA_DIR" HF_HUB_CACHE="$BENCH_DATA_DIR/hub" \
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 \
"$SPLASH_RELEASE_DIR/python/bin/python3" -s -u \
  "$SPLASH_RELEASE_DIR/install/launcher.py" serve \
  --model "$MODEL_IDENTIFIER" --model-dir "$TARGET_PATH" \
  --draft-model "$DRAFT_PATH" --language-only \
  --host 127.0.0.1 --port "$BENCH_PORT" --max-context 65536 \
  --kv-format int8 --max-concurrent-requests 1 \
  --no-webui --offline --served-model-name "$MODEL_ALIAS" --announce-served-name
```

Append the arm-specific cache, expert and adapter arguments above. Check `/v1/models` for the exact served alias and advertised 65,536-token context before any benchmark. Validate full artifact hashes and actual model and draft readiness in the process telemetry. The [direct shared-code helper](../scripts/mac-ai-bench.py) uses the same benchmark function as the original matched Qwen4 and Gen6 runners. For Muse the engine-specific wrapper must override every completion body to remove Qwen4-specific `chat_template_kwargs` and set `reasoning_effort` to `medium`, as in the actual run. Do not request Off for Muse; its template has distinct learned strengths.

The following parameterized Python invocation reproduces that shared fixture request override and verifies the actual model/context on the active loopback route:

```sh
python3 - "$REPO_ROOT" "$BENCH_ENDPOINT" "$MODEL_ALIAS" "$PRIVATE_RESULT_DIR/shared-code.json" medium <<'PY'
import importlib.util, json, sys
from pathlib import Path
repo, endpoint, alias, output, effort = sys.argv[1:]
spec = importlib.util.spec_from_file_location('shared_code', Path(repo) / 'scripts/mac-ai-bench.py')
code = importlib.util.module_from_spec(spec)
spec.loader.exec_module(code)
original_request = code.request
if effort == 'medium':
    def request(url, body=None, timeout=15):
        if body is not None and url.endswith('/v1/chat/completions'):
            body = dict(body)
            body.pop('chat_template_kwargs', None)
            body['reasoning_effort'] = 'medium'
        return original_request(url, body, timeout)
    code.request = request

def check_context(url, model):
    with original_request(url + '/v1/models', timeout=8) as response:
        card = next(c for c in json.load(response)['data'] if c.get('id') == model)
    context = card.get('context_length')
    if not context:
        with original_request(url + '/props', timeout=8) as response:
            context = json.load(response)['default_generation_settings']['n_ctx']
    assert context == 65536

code.check_model = check_context
code.benchmark(endpoint, alias, Path(output), 3)
PY
```

Use the final argument `off` to preserve the original common Qwen4/Gen6 request behavior. The native acceptance invocation imports [bench-mometal.py](../benchmarks/inference-watch/bench-mometal.py), whose `tool_round_trip` independently probes typed Low read/response, and whose `hermes.run_trial` executes the two exact native fixtures with verified output and delegation. Set `hermes.ALIAS` to the served alias, `hermes.CONTEXT=65536`, and pass a `SimpleNamespace(hermes=<isolated pinned CLI wrapper>, reasoning=<recorded effort>, budget=<recorded seconds>)` to `hermes.run_trial` for `inventory` and `dependency-stages`, in new private trial directories. Use [run-fleet.py](../benchmarks/fleet/run-fleet.py) for expanded native fleet cases with the same pinned CLI wrapper, explicit context and runtime revision. The Gen6 fleet stage uses `--reasoning low --max-output 3072 --timeout 150` after the initial acceptance/panel route, subject to guarded availability.

## Public intelligence and filled context

Follow the [public intelligence runner and offline grading instructions](intelligence-benchmark-methodology.md#reproduce-the-pilot), supplying exact model and runtime revision, current context, effective/requested reasoning and output cap. Actual source-matched pilot settings are given above; do not reinterpret them using another runner's defaults. The 54-case panel (and 15,079-case expanded plan) is privately reconstructed from exact dataset files. Publish sanitized receipts, not raw dataset or generated responses.

The portable [muse-ledger.py](../benchmarks/long-context/muse-ledger.py) wraps the existing Splash context helper, explicitly overrides the Muse template to Medium strength32, uses `max_tokens=1024`, computes near-95% input target sizes, and measures independent cold and warm three-record recall. It preserves provider `predicted_per_second` as decode for generated tokens including reasoning, and records the first visible token timing separately. The actual matched standalone recovery used 16K and 64K. For longer tiers, stage and admit a sufficiently large serving slot and adequate memory before requesting the tier, then provide the explicit supported `--windows` values.

```sh
python3 benchmarks/long-context/muse-ledger.py \
  --endpoint "$BENCH_ENDPOINT" --model "$MODEL_ALIAS" --repo "$REPO_ROOT" \
  --windows 16384 65536 --output "$PRIVATE_RESULT_DIR/ledger.json"
```

Keep original failing or infrastructure-blocked receipts, recovery routes, actual provider timing, memory evidence, and independent acceptance/quality grades. Stop the isolated runtime after the run and independently verify the restored production service. [Matched standard and uncensored results](model-48h-dec20.md#mac-a-matched-standard-and-uncensored-muse).

### SelfForge Gen6 native recovery protocol

The first Low dependency-stages native workflow used the standard Hermes fixture and 20-turn default with 150-second run budget. Its actual delegation passed but independent implementation acceptance failed. The first independent fresh High retry left the 20-turn bound and used a 180-second run budget; independent implementation/delegation succeeded but the final Hermes CLI exited1 on the tool-turn limit. The subsequent fresh High retry changed only the explicit CLI `--max-turns` argument to 36 and the run budget to 240 seconds using the same pinned isolated CLI wrapper, fixture, model/runtime and context. It fully passed both independent code and delegation checks, final exit0. Record these as three distinct attempts, including both prior failures. [Actual native receipt](../results/architecture-sweep/dec20-mac-a-selfforge-gen6-native-acceptance.json).

A portable way to apply the explicit turn limit is a small executable Python wrapper that replaces the fixture runner's `--max-turns` argument value before executing the same pinned Hermes launcher. Supply that wrapper to `hermes.run_trial`, with `reasoning='high'` and `budget=240`, and choose a fresh trial directory. The observed recovery was not achieved by changing the independently checked fixture or its answer.

For the direct fleet recovery of cases that failed or blocked in the original Off sweep, the selected new route uses `--reasoning high --max-output 2048 --max-turns 18 --timeout 120` with five explicit cases: `retry_classifier`, `fleet_placement`, `storage_recovery`, `hermes_release`, and `agent_recovery_feature`. The fresh native fleet recovery uses the same local endpoint and model pins, `--reasoning high --max-output 3072 --max-turns 24 --timeout 180`, and the pinned isolated Hermes CLI source. Each route retains its own result file, guard/lifecycle status and actual rendered reasoning evidence. Do not merge successful retries into original first-pass results.
