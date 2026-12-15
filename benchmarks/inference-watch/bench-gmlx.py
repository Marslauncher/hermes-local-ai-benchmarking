#!/usr/bin/env python3
"""Qualify local Qwen4 GGUF and DFlash 2 with gmlx on one idle Mac."""

import argparse
from contextlib import contextmanager
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import file_digest
import importlib.util
import os
from pathlib import Path
import re
import secrets
import signal
import subprocess
import sys
from threading import Event, Thread
from types import SimpleNamespace


REPO = Path(__file__).resolve().parents[2]
PRODUCTION = "http://127.0.0.1:8084"
MODEL = "qwen4-35b-a3b"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pressure_level():
    return subprocess.check_output(
        ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"], text=True, timeout=4
    ).strip()


@contextmanager
def memory_guard():
    if pressure_level() != "1":
        raise RuntimeError("Wait for normal host memory pressure before testing.")
    done = Event()

    def monitor():
        warnings = 0
        while not done.wait(15):
            try:
                level = pressure_level()
            except (OSError, subprocess.SubprocessError):
                level = "4"
            warnings = warnings + 1 if level == "2" else 0
            if level == "4" or warnings >= 2:
                os.kill(os.getpid(), signal.SIGUSR1)
                return

    worker = Thread(target=monitor, daemon=True)
    worker.start()
    try:
        yield
    finally:
        done.set()
        worker.join(timeout=5)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--output", type=Path, required=True)
    args.add_argument("--runtime", type=Path, required=True, help="Executable from the pinned gmlx wheel.")
    args.add_argument("--hermes", type=Path, required=True, help="Local Hermes Agent executable.")
    args.add_argument("--draft-file", type=Path, help="Verified GGUF DFlash 2 companion. Omit for the no-draft control.")
    args.add_argument("--runtime-root", type=Path, default=Path("/Users/Shared/mac-local-ai"))
    args.add_argument("--lock", type=Path, required=True, help="Exclusive lock used for other benchmarks on this Mac.")
    args.add_argument("--host-label", default="Test Mac")
    args.add_argument("--context", type=int, choices=(16384, 65536), default=65536)
    args.add_argument("--compact-cache", action="store_true")
    options = args.parse_args()
    output = options.output.resolve()
    output.mkdir(mode=0o700)
    receipt = output / "receipt.private.json"
    common = load("common", REPO / "benchmarks/inference-watch/bench-mometal.py")
    code = load("code", REPO / "scripts/mac-ai-bench.py")
    ledger = load("ledger", REPO / "benchmarks/long-context/splash-context-bench.py")
    hermes = common.hermes
    hermes.CONTEXT = options.context
    report = {
        "runtime": "gmlx 0.5.13", "runtime_revision": "e82899693b4c376dfe69ed9f6fa5ac5591f940ae",
        "mlx_kquant": "0.5.22", "model_revision": hermes.STOCK_REVISION, "context_tokens": options.context,
        "draft": options.draft_file is not None, "host": options.host_label,
        "requested_kv": "uniform affine 8-bit", "started_at": common.now(),
        "compact_cache": options.compact_cache,
    }
    if options.draft_file:
        with options.draft_file.open("rb") as draft:
            report["draft_sha256"] = file_digest(draft, "sha256").hexdigest()
        if report["draft_sha256"] != "6105d5449d575c797247cd624b72fe8c36f5507d371285ce1036a902edb8b4ca":
            args.error("The companion file does not match the benchmark's verified DFlash 2 artifact.")
    arm = {"trials": []}
    report["arm"] = arm
    log = output / "server.private.log"

    def update():
        hermes.update(receipt, report)

    update()
    with options.lock.open("a") as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        initial = common.advertised_context(PRODUCTION)
        status = ledger.get_json(PRODUCTION + "/status", timeout=8)
        if (status["active_requests"] or status["admission"]["waiting"] or status["state"]["active_lanes"]
                or status.get("memory_pressure") != "normal" or status.get("thermal_state") != "nominal"):
            raise RuntimeError("Inference slot busy or insufficient memory or thermal headroom.")
        if initial != 524288:
            raise RuntimeError("Production context differs from the expected 512K setting.")
        port = common.reserve_port()
        home = output / "home"
        env = {"HOME": str(home), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
               "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1", "TRANSFORMERS_OFFLINE": "1",
               "GMLX_DECODE_BATCH": "1", "GMLX_COMFY_SETTINGS": str(home / "no-comfyui.json"),
               "NO_PROXY": "127.0.0.1,localhost", "PYTHONDONTWRITEBYTECODE": "1",
               "XDG_CACHE_HOME": str(home / "cache"), "XDG_DATA_HOME": str(home / "data"),
               "HF_HOME": str(home / "hf"), "TMPDIR": str(home / "tmp")}
        if options.compact_cache:
            env.update(GMLX_CACHE_LIMIT_GB="1.5", APC_NUM_BLOCKS="384", GMLX_APC_CKPT_BUDGET_MB="512",
                       GMLX_APC_ANCHOR_BUDGET_MB="256", GMLX_SPEC_APC_SIDECAR_BUDGET_MB="128")
        for folder in ("cache", "data", "hf", "tmp"):
            (home / folder).mkdir(parents=True, mode=0o700)
        command = [str(options.runtime.resolve()), "serve", str(options.runtime_root / common.STOCK_FILE),
                   "--host", "127.0.0.1", "--port", str(port), "--foreground", "--no-menubar", "--no-auth",
                   "--max-models", "1", "--max-kv-size", str(options.context), "--no-family-defaults",
                   "--kv-bits", "8", "--kv-quant-scheme", "uniform", "--no-asr"]
        if options.draft_file:
            command.extend(["--draft-gguf", str(options.draft_file.resolve())])
        try:
            with memory_guard(), hermes.suspend_standalone(options.runtime_root, SimpleNamespace(allow_stopped=False)):
                hermes.ALIAS = MODEL
                code.MODELS["qwen4"] = MODEL
                ledger.MODEL = MODEL

                def check_model(base, model):
                    if model != MODEL or common.advertised_context(base) != options.context:
                        raise RuntimeError("The private server did not advertise the requested model and context.")

                def count(base, body):
                    return ledger.get_json(base + "/v1/tokenize", body, timeout=90)["count"]

                ledger.count = count
                code.check_model = check_model
                with common.open_server(port, command, env, log, 140) as base:
                    report["loaded_host_memory"] = ledger.vm()
                    report["advertised_context"] = common.advertised_context(base)
                    code.benchmark(base, MODEL, output / "shared-code.private.json", 3)
                    tiers = ["3K", "10K", "64K"] if options.context == 65536 else ["3K", "10K"]
                    settings = SimpleNamespace(tiers=tiers, repeats=1, hermes=options.hermes.resolve())
                    common.workloads(base, output, arm, settings, receipt, report)
                    records = [ledger.record(i) for i in range(4000)]
                    calibration, _ = ledger.prompt(records, 400, "calibration")
                    tier = f"{options.context // 1024}K"
                    size, body, expected, actual = ledger.fit_prompt(
                        base, records, round(options.context * 0.95), count(base, calibration) / 400, secrets.token_hex(16))
                    pair = arm["ledger"] = {"counted_input_tokens": actual, "tier": tier}
                    pair["cold"] = ledger.stream(base, body, expected, f"{tier} cold ledger")
                    update()
                    label = body["cache_salt"].removeprefix("context-window-bench-")
                    body, expected = ledger.prompt(records, size, label, followup=True)
                    pair["warm"] = ledger.stream(base, body, expected, f"{tier} warm ledger")
                    report["final_host_memory"] = ledger.vm()
                    update()
        except Exception as error:
            report["error"] = f"{type(error).__name__}: {error}"
            print(report["error"], flush=True)
        finally:
            hermes.ALIAS = "mac-ai-qwen4"
            try:
                report["production_endpoint_restored"] = common.advertised_context(PRODUCTION) == initial
            except (OSError, ValueError, KeyError):
                report["production_endpoint_restored"] = False
            if log.exists():
                log_text = log.read_text(errors="replace")
                report["dflash2_loader_verified"] = any(
                    "[mtp] drafter:" in line and "dflash2" in line for line in log_text.splitlines()
                )
                report["requested_kv_dropped"] = "kv_bits=8 group=64 -> dropped" in log_text
                report["speculation_rounds_observed"] = [
                    {"rounds": int(rounds), "drafted": int(drafted), "accepted": int(accepted)}
                    for rounds, drafted, accepted in re.findall(
                        r"\[spec\] rounds=(\d+) drafted=(\d+) accepted=(\d+)", log_text
                    )
                ]
            report["finished_at"] = common.now()
            update()
    return int("error" in report or not report["production_endpoint_restored"])


if __name__ == "__main__":
    def stop(_signum, _frame):
        raise SystemExit(143)

    def pressure(_signum, _frame):
        raise RuntimeError("Sustained memory pressure.")

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    signal.signal(signal.SIGUSR1, pressure)
    sys.exit(main())
