# Standalone macOS native Hermes evaluation runner

This directory contains the standalone Apple Silicon run driver and the provider measurement module used by the follow-up capability showdown. The same synthetic seven-case fixture manifest and independent objective/visual rubrics are shared with the original cloud and RTX 3090 comparison. Every native workflow uses a fresh Hermes profile and a separate case workspace, a private loopback measurement proxy, 20 turns and the configured workflow budget (300 seconds for first pass, plus 30 seconds outer process allowance). No production profile or credentials are copied. The proxy accepts only the explicitly selected model and records token counts and timing metadata without preserving prompt or generated text.

## Local, isolated staged layout

Use an already verified standalone local inference server. Load the exact checkpoint, draft and runtime specified in the test's sanitized route receipt. Verify the genuine 65,536-token serving route on the private endpoint and preserve ordinary Hermes configuration and workload state. Prepare the pinned Hermes source checkout and its own Python environment; the runner records their actual revision and dependency versions. Keep one inference workload per host.

From the repository's `benchmarks/capability-showdown` directory, stage the following files in a new local scratch directory:

```sh
mkdir -p "$RUN_DIR/suite"
cp -R cases "$RUN_DIR/suite/"
cp manifest.json fixture-digests.json "$RUN_DIR/suite/"
cp methods/macos/run-mac-hermes.py methods/macos/provider_metrics.py "$RUN_DIR/"
```

Run with explicit local configuration and the actual model ID advertised by that server:

```sh
python3 "$RUN_DIR/run-mac-hermes.py" \
  --model-id mac-qwen4-35b \
  --host 'Mac A' \
  --served-model "$MODEL_API_ID" \
  --endpoint 'http://127.0.0.1:18084' \
  --meta "$RUN_DIR/route.json" \
  --server-log "$RUN_DIR/server.log" \
  --hermes-python "$HERMES_PYTHON" \
  --hermes-source "$HERMES_SOURCE" \
  --output "$RUN_DIR/runs" \
  --deadline 300
```

The `--meta` file is the actual route receipt, including checkpoint/runtime/draft revisions, quantization, admitted context, placement and independently verified effective reasoning when available. `--server-log` is optional and should point to the isolated inference engine's own log. A separate fresh directory and explicit `--cases` selection are required for recoveries. Do not replace already measured first-pass receipts with extended attempts. All cases ask Hermes for Medium; runtime-effective reasoning aliases and unsupported effort levels are recorded separately.

The runner emits synthetic outputs under `runs/<id>/<case>/case`, a native receipt, count-only `provider-boundary.json` and private log/profile state. Publish only the declared synthetic output artifacts and sanitized receipts. Retain private raw logs, profiles, credentials and absolute paths locally. A provider log token-weighted decode metric is preferred when exposed, followed by provider response engine timing or the measured client streaming decode window with TTFT excluded. All those scopes are distinct from end-to-end output tokens per full workflow wall time. Timeout and incomplete workflows remain labeled, and unsupported metrics are blank. An implementation-level generation rate can differ from task completion speed because prefill, native tools, delegation and output length matter.

Use the shared independent grader and visual-review rubric at `benchmarks/capability-showdown/`. Full dashboard verification requires the isolated offline Chrome browser checker. Preserve the original artifact, score and any recovery separately. Restore the host's original production services and workloads after each isolated model block.

### Observed workload and version caveats

Mac B’s downloads of public candidate checkpoint files overlapped portions of the earlier Swift Qwen4 measured block. There was still one model inference workload at a time, but separate disk I/O may affect elapsed time and decoding comparisons. The official native Hermes updates differed by host because the existing update channels differed; the exact per-case Hermes revision is in every native receipt. Mac C retained its preexisting local gateway-ticket patch when its core updater advanced main. See `hermes-update-provenance.json` for the verified update status.

### Supplemental MiniCPM coding check

The fixed full-file coding score remains 15/100 because the candidate included `json` and a file-opening `__main__` demonstration. To reproduce the separately labeled pure-function diagnostic, run the included script with the original MiniCPM case and frozen grader. It preserves the source segments for all three authored functions and uses the same restricted test worker, with the existing twelve hidden cases. Its result is explicitly excluded from the main comparison scores.

```sh
python3 methods/macos/coding-diagnostic.py \
  --run-dir "$RUN_DIR/runs/mac-minicpm5-15b/coding" \
  --grader "$RUN_DIR/suite/grade.py"
```

### MiniCPM MLX interrupted admissions and retry protocol

On Mac C, the official Hermes updater’s final launchd application refresh terminated an active Agentic trial externally. A separate dashboard admission was terminated before its first provider request, shortly after the previous image case exited; the precise cause of that pre-provider termination remains unverified. Both observations are archived as secondary infrastructure records, excluded from the matched and extended score aggregates. The lane added a 35-second native gateway cooldown between fresh case retries. This cooldown is outside each measured case wall time. Clean retries use identical fixtures, reasoning request, 300-second workflow allowance and 30-second outer process allowance. Actual model/tool-parser timeouts during admitted provider work remain measured primary outcomes, including complete artifacts that were written before a missing final answer.

### Uniform supplemental coding audit

The separate `coding-crosscheck.py` script applies the same optional inert guarded-demo pruning rule to every available first-pass coding artifact across cloud, Windows RTX 3090 and Apple Silicon. It preserves the exact remaining AST structure and original authored tests, verifies original artifact digests, and reruns the same restricted grading worker. This was also reproduced using only the staged public artifact files, with an identical summary receipt. The original matched scoring and rankings remain intact. From this repository, use the published data and result directories to reproduce the audit in a fresh local output directory:

```sh
python3 benchmarks/capability-showdown/methods/macos/coding-crosscheck.py \
  --data docs/capability-showdown/data.json \
  --published-results results/capability-showdown \
  --grader benchmarks/capability-showdown/grade.py \
  --output "$RUN_DIR/coding-diagnostic"
```

### MiniCPM alternate Metal route

After the MLX-VLM run showed repeated bounded tool-loop and finalization failures, an alternative official MiniCPM5-15B-A2.5B Q4_K_M GGUF checkpoint was admitted on the same Mac C hardware using llama.cpp b13468 Metal. The route retains a 65,536-token context, Q8_0 K/V caches, full 29/29 layer offload, and a native Hermes typed tool smoke. The configured request enables binary thinking; a finer Medium strength mapping remains unverified. A full seven-case matched evaluation is recorded under a distinct route identifier so the MLX observations, timeouts and scores are available for direct runtime comparison.

### Client streaming measurement audit

Some MLX-LM routes expose no genuine per-request decode timing, so the runner estimates active generation using completed client streaming windows. `validate-decode.py` audits these estimates using the count-only provider boundary and retains the original native receipt digest. A completed standalone Mac request delivering at least 1,000 generated tokens within a subsecond client window, or at least 32 tokens within 0.1 seconds at a client-arrival rate of at least 5,000 tok/s, triggers a conservative buffering review. If actual provider engine timing is unavailable, the affected case’s comparable decode value remains blank and raw timing evidence stays linked. Ornith’s dashboard contained an 8,191-token client decode window lasting approximately 0.161 seconds; its aggregate 419.842 tok/s estimate is therefore excluded. Other Ornith case estimators passed the observed burst check. The rubric and observed elapsed task wall time remain unchanged.

Official Muse ExecuTorch coding also showed a 153-token client-arrival window of approximately 0.000056 seconds. Its aggregate comparable client rate is omitted; the diagnostic unflagged timed-window subset remains separately labeled. Completion wall time and independently accepted code were the evidence for promotion of the alternate official runtime.

### Official Muse Inference Apple Metal route

The second same-model runtime path uses the official Meta ExecuTorch Apple Metal export at its verified Hugging Face revision and the pinned Muse Inference 0.1.0rc5 arm64 wheel. A genuine native Hermes typed read_file smoke passed. The launcher and serving model card verified 65,536 configured/advertised context, concurrency one and DFlash2 max seven proposals. The actual native MLX/Metal worker and DFlash startup marker were independently observed. The packaged template maps requested Medium to numeric learned strength32, with actual HTTP Medium forwarding verified and live provider renderer introspection unavailable.

Promotion required an independently graded coding artifact score of at least 90/100 and at least 10% paired wall-time improvement against the already measured llama.cpp Metal Muse route. The official runtime achieved 100/100 and 84.709s against 164.162s, a 48.399% wall-time reduction. It therefore qualified for the remaining six unchanged cases. The raw buffered client decode estimate and unflagged subset timing are diagnostic only. The model pin/wheel manifests and promotion decision are linked in the actual route receipt.

### Final host verification

[Host restoration evidence](host-restoration.json) links the completed standalone Mac A route (production context524,288 restored with normal memory pressure and nominal thermals), all four Mac B native sandbox lifecycles (production context524,288 ready, normal pressure, nominal thermal state, active requests0, owned benchmark and Muse workers0), and Mac C native desktop refresh (exact target installed/running build, launchd-supervised default gateway, four queued admissions preserved and zero owned benchmark profile processes). [Native update provenance](hermes-update-provenance.json) includes all three exact desktop and core revision checks. The final route/desktop evidence is independent of scored synthetic case artifacts.
