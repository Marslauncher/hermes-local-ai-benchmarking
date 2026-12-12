#!/usr/bin/env python3
"""Compare the Ora and stock Qwen4 checkpoints on one isolated Splash slot."""

import argparse
from datetime import datetime, timezone
import importlib.util
import os
from pathlib import Path
import signal
import subprocess
import sys


REPO = Path(__file__).resolve().parents[2]
ORA = "oracomputing/Qwen4-35B-A3B-Ora-GGUF:3.5bpw"
ORA_REVISION = "9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b"
STOCK_FILE = "models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"


def load_module(relative_path):
    path = REPO / relative_path
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def utc():
    return datetime.now(timezone.utc).isoformat()


def terminate(signum, _frame):
    raise SystemExit(128 + signum)


def check_idle(api, production):
    status = api.get_json(production + "/status", timeout=8)
    if (status["active_requests"] or status["admission"]["waiting"] or status["state"]["active_lanes"]
            or status.get("memory_pressure") not in ("normal", None)
            or status.get("thermal_state") not in ("nominal", None)):
        raise RuntimeError("Standalone Splash is busy or the host has insufficient memory or thermal headroom.")


def production_context(api, production):
    models = api.get_json(production + "/v1/models", timeout=8)["data"]
    return next((card.get("context_length") for card in models if card.get("id") == api.MODEL), None)


def tool_smoke(options, url, log_path):
    command = ["/bin/bash", str(REPO / "scripts/mac-local-ai.sh"), "smoke", "splash"]
    env = dict(os.environ, MAC_AI_ROOT=str(options.runtime_root), MAC_AI_SPLASH_PORT=url.rsplit(":", 1)[1])
    with log_path.open("w", encoding="utf-8") as log:
        result = subprocess.run(command, env=env, timeout=35, stdout=log, stderr=subprocess.STDOUT)
    return result.returncode == 0


def run_arm(label, model, revision, weights, report, api, throughput, hermes, options):
    home = options.output / label
    home.mkdir()
    arm = {"checkpoint": model, "revision": revision, "trials": []}
    report["models"][label] = arm
    destination = options.output / "hermes-ab.json"
    hermes.update(destination, report)
    try:
        with hermes.splash(options.runtime_root, model, weights, home) as url:
            arm["startup_memory"] = api.snapshot(url)
            arm["structured_tool_round_trip"] = tool_smoke(options, url, home / "structured-tool.private.log")
            print(f"{label} structured tool round trip: {arm['structured_tool_round_trip']}", flush=True)
            if label == "ora" and not arm["structured_tool_round_trip"]:
                raise RuntimeError("Ora did not pass the structured tool gate.")
            throughput.benchmark(url, hermes.ALIAS, home / "shared-code-fixture.json", 3)
            for repeat in range(1, options.repeats + 1):
                for name in hermes.FIXTURES:
                    trial = hermes.run_trial(options, url, name, home / f"hermes-{repeat}-{name}")
                    arm["trials"].append({"repeat": repeat, **trial})
                    hermes.update(destination, report)
                    print(f"{label} {repeat} {name}: {'pass' if trial['passed'] else 'fail'} ({trial['wall_s']:.2f} s)",
                          flush=True)
            if options.repo:
                command = [sys.executable, str(REPO / "benchmarks/bench-repo-context.py"), "--endpoint", url,
                           "--model", hermes.ALIAS, "--context-limit", str(hermes.CONTEXT),
                           "--levels", "16K", "32K", "64K", "128K", "256K", "512K",
                           "--out", str(home / "repository-context.json")]
                arm["repository_context_exit"] = subprocess.run(command, timeout=3000).returncode
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        arm["error"] = str(error)
        print(f"{label}: {type(error).__name__}: {error}", file=sys.stderr, flush=True)
    arm["passed"] = sum(trial["passed"] for trial in arm["trials"])
    arm["attempted"] = len(arm["trials"])
    arm["completed_utc"] = utc()
    hermes.update(destination, report)
    return "error" not in arm


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ora-gguf", required=True, type=Path, help="First shard of the pinned Ora 3.5 bpw GGUF.")
    parser.add_argument("--runtime-root", type=Path, default=Path("/Users/Shared/mac-local-ai"),
                        help="Installed mac-local-ai directory containing pinned Splash, stock GGUF, and draft.")
    parser.add_argument("--hermes", type=Path, default=Path.home() / ".hermes/hermes-agent/.venv/bin/hermes",
                        help="Hermes Agent executable.")
    parser.add_argument("--output", required=True, type=Path, help="New directory for the matched run receipts.")
    parser.add_argument("--host-label", default="Test Mac", help="Neutral label recorded in the receipts.")
    parser.add_argument("--repeats", type=int, choices=(1, 2, 3), default=3, help="Hermes repeats per fixture.")
    parser.add_argument("--reasoning", default="low", help="Hermes reasoning level for both arms.")
    parser.add_argument("--budget", default=150, type=int, help="Hermes run budget per fixture in seconds.")
    parser.add_argument("--repo", action="store_true", help="Also run the 16K–512K repository context fixture per arm.")
    options = parser.parse_args()
    options.runtime_root = options.runtime_root.expanduser().resolve()
    options.ora_gguf = options.ora_gguf.expanduser().absolute()
    options.hermes = options.hermes.expanduser().absolute()
    options.output = options.output.expanduser().resolve()
    stock = options.runtime_root / STOCK_FILE
    for path in (options.ora_gguf, stock):
        second = path.with_name(path.name.replace("00001-of-", "00002-of-"))
        if second == path or not path.is_file() or not second.is_file():
            parser.error(f"Expected two staged GGUF shards starting with {path.name}.")
    if not options.hermes.is_file() or not os.access(options.hermes, os.X_OK):
        parser.error("The configured Hermes Agent executable is unavailable.")
    if options.budget < 1:
        parser.error("The Hermes budget must be positive.")
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, terminate)

    api = load_module("benchmarks/long-context/splash-context-bench.py")
    throughput = load_module("scripts/mac-ai-bench.py")
    sys.path.insert(0, str(REPO / "benchmarks/swift"))
    hermes = load_module("benchmarks/swift/bench-swift-hermes.py")
    hermes.ALIAS = api.MODEL
    options.allow_stopped = False
    production = f"http://127.0.0.1:{os.environ.get('MAC_AI_SPLASH_PORT', '8084')}"
    check_idle(api, production)
    initial_context = production_context(api, production)
    if not initial_context:
        parser.error("Standalone Splash did not advertise the expected Qwen4 model and context.")

    options.output.mkdir(parents=True, exist_ok=False, mode=0o700)
    report = {"host": options.host_label, "started_utc": utc(), "runtime": "Splash 1.8.0",
              "draft": "incoai/Qwen4-35B-A3B-DFlash2", "draft_revision": hermes.DRAFT_COMMIT,
              "kv": "int8", "context_tokens": hermes.CONTEXT, "reasoning_effort": options.reasoning,
              "repeats_per_hermes_fixture": options.repeats, "models": {}}
    with hermes.suspend_standalone(options.runtime_root, options):
        ora_ok = run_arm("ora", ORA, ORA_REVISION, options.ora_gguf, report, api, throughput, hermes, options)
        if ora_ok:
            run_arm("stock", hermes.STOCK, hermes.STOCK_REVISION, stock, report, api, throughput, hermes, options)
    report["production_endpoint_restored"] = production_context(api, production) == initial_context
    report["ended_utc"] = utc()
    hermes.update(options.output / "hermes-ab.json", report)
    return int(not ora_ok or not report["production_endpoint_restored"]
               or len(report["models"]) != 2 or any("error" in arm for arm in report["models"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
