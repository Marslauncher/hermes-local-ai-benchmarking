#!/usr/bin/env python3
"""Verify the running standalone or paired Hermes route on a Mac."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import time


bundle = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("mac_ai_bench", bundle / "mac-ai-bench.py")
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


def verify(mode, profile, port, result_dir, active, throughput, context=None):
    result_dir.mkdir(parents=True, exist_ok=True)
    if context is None and mode == "splash":
        root = Path(os.environ.get("MAC_AI_ROOT", "/Users/Shared/mac-local-ai"))
        settings = root / "splash-state" / "context-settings"
        if settings.is_file():
            context = int(settings.read_text().split()[0])
    if context is None:
        context = 65536
    url = f"http://127.0.0.1:{port}"
    model = {"splash": "mac-ai-qwen4", "pair": "mac-ai-ornith"}[mode]
    script = bundle / "mac-local-ai.sh"
    env = dict(os.environ, MAC_AI_HARNESS_PORT=str(port), MAC_AI_VERIFY_ACTIVE_HERMES=str(int(active)))
    env["MAC_AI_SPLASH_PORT" if mode == "splash" else "MAC_AI_PAIR_PORT"] = str(port)
    if active:
        env.pop("HERMES_HOME", None)
        env.pop("HERMES_PROFILE", None)
    summary = {
        "host": socket.gethostname(), "mode": mode, "model": model, "profile": profile,
        "base_url": url + "/v1", "active_profile_test": active,
        "started_utc": datetime.now(timezone.utc).isoformat(), "checks": {},
    }

    def check(name, operation):
        start = time.monotonic()
        try:
            result = {"status": "passed", **(operation() or {})}
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            result = {"status": "failed", "error": str(error)}
        result["seconds"] = round(time.monotonic() - start, 2)
        summary["checks"][name] = result
        bench.put_json(result_dir / "summary.json", summary)
        print(f"{summary['host']} {name}: {result['status']} ({result['seconds']} s)", flush=True)
        return result["status"] == "passed"

    def endpoint():
        with bench.request(url + "/v1/models", timeout=5) as response:
            cards = json.load(response)["data"]
        card = next((card for card in cards if card.get("id") == model), {})
        if card.get("context_length") != context:
            raise RuntimeError("The endpoint did not advertise the expected model and context.")
        if mode == "splash" and card.get("owned_by") != "splash":
            raise RuntimeError("The default endpoint did not identify itself as Splash.")
        return {"context_length": card["context_length"], "owner": card.get("owned_by")}

    def smoke(command, *args):
        return bench.shell_status(script, [command, mode, *args], env, result_dir / f"{command}.log", 240)

    if not check("endpoint", endpoint):
        return 1
    check("structured_tool_round_trip", lambda: smoke("smoke"))
    check("hermes_delegation", lambda: smoke("hermes-smoke", "--profile", profile))
    check("hermes_coding", lambda: bench.test_coding_task(
        script, mode, profile, env, result_dir / "coding-fixture"
    ))
    if throughput:
        check("throughput", lambda: {"long_context_recall": bench.benchmark(
            url, model, result_dir / "throughput.json", 2
        )["long_context_recall"]})
        if mode == "splash":
            check("extended_context", lambda: bench.test_far_context(url, model))
    return int(any(item["status"] == "failed" for item in summary["checks"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("splash", "pair"))
    parser.add_argument("result_dir", type=Path)
    parser.add_argument("--profile")
    parser.add_argument("--port", type=int)
    parser.add_argument("--context", type=int, help="Override the expected window from the installed configuration.")
    parser.add_argument("--active", action="store_true", help="Use bare Hermes after checking its active profile.")
    parser.add_argument("--throughput", action="store_true")
    options = parser.parse_args()
    raise SystemExit(verify(options.mode, options.profile or f"mac-ai-{options.mode}",
                            options.port or (8084 if options.mode == "splash" else 8081),
                            options.result_dir.resolve(), options.active, options.throughput, options.context))
