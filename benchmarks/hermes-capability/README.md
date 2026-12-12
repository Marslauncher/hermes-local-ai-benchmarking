# Hermes Qwen4 capability benchmark reproduction

[Results and comparisons](../../docs/hermes-capability-suite.md) · [Questions and reference answers](../../docs/hermes-capability-questions.md) · [Visible replies](../../results/hermes-capability/answers/)

Run these commands from the repository root on an Apple Silicon Mac with the pinned Splash Qwen4 deployment serving the `mac-ai-qwen4` model on loopback port 8084. Use the installed Hermes Agent executable that supports a temporary `HERMES_HOME`, such as the checkout's `.venv/bin/hermes` on an ordinary venv install. The relay refuses native tool schemas and other model IDs. [Splash and Hermes setup](../../docs/mac-local-ai-setup.md)

On the first Mac, run the even trials.

```bash
suite_dir=benchmarks/hermes-capability
hermes_bin="$(command -v hermes)"
run_dir="$(mktemp -d)"
python3 "$suite_dir/runner.py" --prompts "$suite_dir/prompts.json" \
  --hermes "$hermes_bin" --output "$run_dir/mac-a" --host-label mac-a \
  --tests 2,4,6,8,10 --modes high,low,none --repeats 3 \
  --output-cap 32768 --thinking-cap 24576 --timeout 450
printf '%s\n' "$run_dir"
```

On the second Mac, use `--output "$run_dir/mac-b" --host-label mac-b --tests 1,3,5,7,9` in the same command. Move the two result directories to one run directory for grading.

Managed Hermes shims can require the original `HERMES_HOME`. For such an install, create an executable launcher with this body and pass it via `--hermes`. Set `runtime_python` to the interpreter in the active Hermes environment and `source_checkout` to its installed Hermes checkout.

```bash
#!/bin/bash
set -eu
runtime_python=/absolute/path/to/active/hermes/venv/bin/python3
source_checkout=/absolute/path/to/installed/hermes-agent
export HERMES_INSTALL_STATE_DIR="$HERMES_HOME/install-state"
exec "$runtime_python" -I -c '
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv.pop(1))
import hermes_bootstrap
from hermes_cli.main import main
raise SystemExit(main())
' "$source_checkout" "$@"
```

To reproduce the Medium alias smoke test, use `--prompts "$suite_dir/smoke-prompts.json" --modes high,medium --alias-probe --tests 0 --repeats 1 --output-cap 2048 --thinking-cap 64` with a fresh output directory. `/v1/models` lists the distinct model template efforts. `/status` lists any aliases resolved since server startup. [Splash alias resolution](https://github.com/incoai/splash/blob/main/docs/server.md#default-reasoning-effort)

The objective grader requires `pytest` and `pandas`. It runs generated Python through a restricted macOS subprocess using the standard system sandbox and disposable fixtures. The grading command uses the public reference document to load the withheld tests after inference.

```bash
python3 -m venv "$run_dir/grading-venv"
"$run_dir/grading-venv/bin/python" -m pip install pytest pandas
"$run_dir/grading-venv/bin/python" "$suite_dir/grade.py" \
  "$run_dir/mac-a" "$run_dir/mac-b" \
  --suite docs/hermes-capability-questions.md --out "$run_dir/objective.json"
python3 "$suite_dir/judge_packet.py" build "$run_dir" "$run_dir/objective.json" \
  "$run_dir/judge-packet.txt" "$run_dir/judge-map.json" \
  --suite docs/hermes-capability-questions.md
```

If repeating the blind subjective evaluation, submit the packet in a single turn of the recorded Hermes MoA preset and save the final JSON reply as `judge-response.json`. Configure the three references to advise once per user turn. Check that the single fan-out trace contains all three references and the requested aggregator. Keep the case mapping local for scoring. [Provider and model IDs](../../results/hermes-capability/moa-verification.json) · [Hermes MoA guide](https://hermesagent.com/docs/user-guide/features/mixture-of-agents)

```bash
python3 "$suite_dir/judge_packet.py" apply "$run_dir/objective.json" \
  "$run_dir/judge-map.json" "$run_dir/judge-response.json" "$run_dir/final-scores.json"
```
