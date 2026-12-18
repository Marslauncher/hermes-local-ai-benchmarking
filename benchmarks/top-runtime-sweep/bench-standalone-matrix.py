#!/usr/bin/env python3
"""Reproduce the isolated Mac B serving-stack matrix on a managed standalone Mac.

Use only locally staged, checksum-pinned model/runtime files. The benchmark uses
the repository's synthetic code, typed tool, native Hermes and repository tasks.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
from statistics import median
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
from urllib.request import urlopen
from urllib.parse import urlsplit

ARMS = (
    "splash-dflash2", "llama-fit-mtp4", "llama-auto-moe-mtp4",
    "llama-fit-dflash2", "unsloth-fit-mtp4", "unsloth-fit-dflash2",
    "llama-plain", "llama-dspark", "unsloth-plain", "unsloth-dspark",
)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_json(url):
    with urlopen(url, timeout=8) as response:
        return json.load(response)


def pressure():
    return int(subprocess.check_output(
        ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
        text=True,
    ).strip())


def context_size(base, model):
    for card in get_json(base + "/v1/models")["data"]:
        if card["id"] == model:
            if card.get("context_length"):
                return card["context_length"]
            return get_json(base + "/props")["default_generation_settings"]["n_ctx"]
    return None


def idle_production(options):
    status = get_json(options.production_endpoint + "/status")
    idle = not any((
        status["active_requests"], status["admission"]["waiting"],
        status["state"]["active_lanes"],
    ))
    if not (status["ready"] and idle and status["memory_pressure"] in ("normal", "warning")
            and status["thermal_state"] == "nominal" and pressure() != 4):
        raise RuntimeError("The production inference route is busy or lacks safe headroom.")
    if context_size(options.production_endpoint, options.production_model) != options.production_context:
        raise RuntimeError("Production context differs from the declared preflight.")


@contextmanager
def memory_guard(seconds, observations):
    done = threading.Event()
    reasons = []
    started = time.monotonic()

    def monitor():
        warnings = 0
        while not done.wait(4):
            level = pressure()
            observations.append(level)
            warnings = warnings + 1 if level == 2 else 0
            if level == 4 or warnings >= 3 or time.monotonic() - started > seconds:
                reasons.append("sustained memory pressure" if level == 4 or warnings >= 3 else "arm deadline")
                if not done.is_set():
                    os.kill(os.getpid(), signal.SIGUSR1)
                return

    def stop(*_):
        raise RuntimeError("Benchmark guard stopped the arm: " + reasons[-1])

    previous = signal.signal(signal.SIGUSR1, stop)
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join(timeout=8)
        signal.signal(signal.SIGUSR1, previous)


def validate_manifest(options):
    manifest = json.loads(options.pins.read_text(encoding="utf-8"))
    entries = manifest["files"]
    pins = {}
    for file in entries:
        path = Path(file["path"]).expanduser().resolve()
        expected = file["sha256"].lower()
        if digest(path) != expected:
            raise RuntimeError("Artifact checksum mismatch: " + path.name)
        pins[path] = expected

    required = [options.target]
    if "00001-of-" in options.target.name:
        second = options.target.with_name(options.target.name.replace("00001-of-", "00002-of-"))
        required.append(second)
    for arm in options.arms:
        if arm.startswith("splash"):
            if options.splash_runtime is None or options.splash_draft is None:
                raise RuntimeError("Splash arm needs its runtime and draft paths.")
            required.extend((options.splash_runtime / "python/bin/python3",
                             options.splash_runtime / "install/launcher.py",
                             options.splash_draft / "model.safetensors",
                             options.splash_draft / "config.json"))
        else:
            required.append(options.unsloth if arm.startswith("unsloth") else options.llama)
            if arm.endswith("dflash2"):
                required.append(options.gguf_draft)
            if arm.endswith("dspark"):
                required.append(options.dspark_draft)
    for path in required:
        if path is None or path.expanduser().resolve() not in pins:
            raise RuntimeError("Every target, executable and selected draft must be in the manifest.")
    return [{"artifact": file.get("label", Path(file["path"]).name),
             "sha256": file["sha256"]} for file in entries], manifest.get("revisions", {})


def make_command(options, arm, port, directory, common):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("LLAMA_", "GGML_"))}
    if arm.startswith("splash"):
        state = directory / "splash"
        if options.splash_metadata:
            source = options.splash_metadata
            manifest = json.loads((source / "files.json").read_text())
            for name in common.METADATA_FILES:
                if digest(source / name) != manifest[name]:
                    raise RuntimeError("Splash model metadata checksum mismatch.")
            for name in (*common.METADATA_FILES, "files.json"):
                target = state / "models/.metadata" / source.name / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / name, target)
        env.update(
            SPLASH_DATA_DIR=str(state),
            HF_HUB_CACHE=str(state / "hub"),
            HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1",
        )
        cmd = [
            str(options.splash_runtime / "python/bin/python3"), "-s", "-u",
            str(options.splash_runtime / "install/launcher.py"), "serve",
            "--model", options.model_id, "--model-dir", str(options.target),
            "--draft-model", str(options.splash_draft), "--language-only",
            "--host", "127.0.0.1", "--port", str(port), "--max-context", str(options.context),
            "--kv-format", "int8", "--max-concurrent-requests", "1",
            "--max-cache-disk", "4G", "--no-webui", "--offline",
            "--served-model-name", options.alias, "--announce-served-name",
        ]
        if options.expert_memory_gib is not None:
            cmd += ["--expert-memory", f"{options.expert_memory_gib}G"]
        return cmd, env

    binary = options.unsloth if arm.startswith("unsloth") else options.llama
    cmd = [
        str(binary), "--model", str(options.target), "--alias", options.alias,
        "--host", "127.0.0.1", "--port", str(port), "--ctx-size", str(options.context),
        "--parallel", "1", "--flash-attn", "on", "--jinja", "--no-webui", "--metrics",
        "--cache-type-k", "q8_0", "--cache-type-v", "q8_0",
        "--fit", "on", "--fit-target", "4096", "--reasoning-effort",
        "none" if options.model_family == "inkling" else "low",
    ]
    if "auto-moe" in arm:
        cmd += ["--moe-cache-fit"]
    else:
        cmd += ["--n-gpu-layers", "all", "--batch-size", "2048", "--ubatch-size", "512"]
    if arm.endswith("mtp4"):
        cmd += ["--spec-type", "draft-mtp", "--spec-draft-n-max", "4"]
    elif arm.endswith("dflash2"):
        cmd += ["--spec-type", "draft-dflash2", "--spec-draft-n-max", "7",
                "-md", str(options.gguf_draft)]
    elif arm.endswith("dspark"):
        cmd += ["--spec-type", "draft-dspark", "--spec-draft-n-max", "4",
                "-md", str(options.dspark_draft)]
    else:
        cmd += ["--spec-type", "none"]
    return cmd, env


def shared_code(options, runner, base, arm, save):
    runner.stream_completion(base, options.alias, "Reply with just OK.", 8)
    for name, size in runner.WORKLOADS.items():
        result = arm["workloads"].setdefault(name, {"samples": []})
        for repeat in range(options.shared_repeats):
            prompt = (
                f"Benchmark input {secrets.token_hex(12)}. Here is a synthetic Python repository.\n"
                f"```python\n{runner.synthetic_code(size)}\n```\n"
                "For each of the first 30 functions, write one numbered sentence describing what it does. "
                "Keep writing one sentence per function until you have all 30."
            )
            measurement, _ = runner.stream_completion(base, options.alias, prompt, 128)
            measurement["reliable_decode_sample"] = measurement["completion_tokens"] >= 32
            result["samples"].append(measurement)
            save()
        result["medians"] = {}
        for key in ("prompt_tokens", "first_token_seconds", "request_seconds",
                    "prefill_tokens_per_second", "decode_tokens_per_second"):
            values = [row[key] for row in result["samples"] if row[key] is not None
                      and (key != "decode_tokens_per_second" or row["reliable_decode_sample"])]
            result["medians"][key] = round(median(values), 3) if values else None
        save()
    needle = "RECALL-" + secrets.token_hex(6).upper()
    prompt = (
        f"The deployment identifier is {needle}. Remember it.\n"
        f"{runner.synthetic_code(runner.WORKLOADS['long'])}\n"
        "What is the deployment identifier stated before the source code? Return just the identifier."
    )
    measurement, answer = runner.stream_completion(base, options.alias, prompt, 48)
    arm["recall_10k"] = {
        "metrics": measurement, "passed": needle in answer, "exact_only": needle == answer.strip(),
    }
    save()


def long_repository(options, base, directory, arm, hermes):
    report = directory / "repo-context.json"
    script = str(options.repo / "benchmarks/bench-repo-context.py")
    command = [sys.executable, "-u", script]
    if options.model_family == "inkling":
        adapter = (
            "import importlib.util,sys; path=sys.argv.pop(1); "
            "spec=importlib.util.spec_from_file_location('bench_repo_context',path); "
            "module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); "
            "original=module.decode_body; "
            "module.decode_body=lambda *args: {**original(*args),'reasoning_effort':'none'}; "
            "sys.exit(module.main())"
        )
        command = [sys.executable, "-u", "-c", adapter, script]
    command += [
        "--endpoint", base, "--model", options.alias, "--context-limit", str(options.context),
        "--levels", *options.repository_tiers, "--out", str(report),
        "--output-tokens", "384", "--repeats", "1", "--request-timeout", "360",
    ]
    with (directory / "repo.private.log").open("w") as log:
        child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            arm["repo_exit"] = child.wait(timeout=options.arm_budget)
        finally:
            hermes.stop_group(child)
            if report.exists():
                arm["repo_context"] = json.loads(report.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arms", choices=ARMS, nargs="+")
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--installation-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--pins", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--model-family", choices=("qwen4", "inkling", "minicpm"), required=True)
    parser.add_argument("--alias", required=True)
    parser.add_argument("--llama", type=Path)
    parser.add_argument("--unsloth", type=Path)
    parser.add_argument("--gguf-draft", type=Path)
    parser.add_argument("--dspark-draft", type=Path)
    parser.add_argument("--splash-runtime", type=Path)
    parser.add_argument("--splash-draft", type=Path)
    parser.add_argument("--splash-metadata", type=Path)
    parser.add_argument("--expert-memory-gib", type=int)
    parser.add_argument("--hermes", type=Path, required=True)
    parser.add_argument("--context", type=int, default=65536)
    parser.add_argument("--production-endpoint", default="http://127.0.0.1:8084")
    parser.add_argument("--production-model", default="mac-ai-qwen4")
    parser.add_argument("--production-context", type=int, default=524288)
    parser.add_argument("--shared-repeats", type=int, default=3)
    parser.add_argument("--native-repeats", type=int, default=1)
    parser.add_argument("--native-budget", type=int, default=220)
    parser.add_argument("--repository-tiers", nargs="+", default=["64K"])
    parser.add_argument("--arm-budget", type=int, default=1150)
    parser.add_argument("--continue-after-tool-failure", action="store_true")
    options = parser.parse_args()
    for name in ("repo", "installation_root", "output", "lock", "pins", "target", "llama",
                 "unsloth", "gguf_draft", "dspark_draft", "splash_runtime", "splash_draft",
                 "splash_metadata", "hermes"):
        path = getattr(options, name)
        if path is not None:
            # Keep the original target filename so split GGUF symlinks remain verifiable.
            setattr(options, name, path.expanduser().absolute())
    endpoint = urlsplit(options.production_endpoint)
    if endpoint.scheme != "http" or endpoint.hostname not in ("127.0.0.1", "::1", "localhost"):
        parser.error("This runner requires a loopback-only production endpoint.")
    if options.context < 64000 or min(options.shared_repeats, options.native_repeats) < 1:
        parser.error("Native Hermes requires at least a 64,000-token cap and positive repeat counts.")
    pins, revisions = validate_manifest(options)

    common = load("matrix-common", options.repo / "benchmarks/inference-watch/bench-mometal.py")
    runner = load("matrix-shared-code", options.repo / "scripts/mac-ai-bench.py")
    hermes = common.hermes
    hermes.CONTEXT, hermes.ALIAS = options.context, options.alias
    if options.model_family == "inkling":
        request = runner.request

        def inkling_request(url, body=None, timeout=15):
            if body and "messages" in body:
                body = {**body, "reasoning_effort": "none"}
            return request(url, body, timeout)

        runner.request = inkling_request

    options.output.mkdir(mode=0o700)
    report = {
        "date": now(), "model_id": options.model_id,
        "model_family": options.model_family, "context_tokens": options.context,
        "artifact_sha256": pins, "revisions": revisions,
        "shared_code_fixture_sha256": digest(options.repo / "scripts/mac-ai-bench.py"),
        "direct_reasoning": "none" if options.model_family == "inkling" else "off",
        "native_reasoning": "low", "arms": {},
    }

    def save():
        hermes.update(options.output / "comparison.json", report)

    with options.lock.open("a") as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        save()
        for name in options.arms:
            idle_production(options)
            directory = options.output / name
            directory.mkdir()
            arm = {"started_utc": now(), "workloads": {}, "pressure_samples": []}
            report["arms"][name] = arm
            save()
            try:
                with hermes.suspend_standalone(options.installation_root, SimpleNamespace(allow_stopped=False)):
                    for _ in range(30):
                        if pressure() == 1:
                            break
                        time.sleep(3)
                    else:
                        raise RuntimeError("Normal pressure did not recover after unloading the idle service.")
                    port = common.reserve_port()
                    cmd, env = make_command(options, name, port, directory, common)
                    with memory_guard(options.arm_budget, arm["pressure_samples"]):
                        with common.open_server(port, cmd, env, directory / "runtime.private.log", 250) as base:
                            arm["advertised_context"] = context_size(base, options.alias)
                            if arm["advertised_context"] != options.context:
                                raise RuntimeError("The requested context was not advertised.")
                            try:
                                arm["typed_tool_round_trip"] = common.tool_round_trip(base)
                            except Exception as error:
                                arm["typed_tool_round_trip"] = False
                                arm["typed_tool_error_type"] = type(error).__name__
                            save()
                            if not arm["typed_tool_round_trip"] and not options.continue_after_tool_failure:
                                raise RuntimeError("Typed-tool acceptance failed.")
                            shared_code(options, runner, base, arm, save)
                            arm["native_repeats"] = []
                            settings = SimpleNamespace(hermes=str(options.hermes), reasoning="low",
                                                       budget=options.native_budget)
                            for repeat in range(1, options.native_repeats + 1):
                                with tempfile.TemporaryDirectory(prefix="hermes-matrix-") as scratch:
                                    trial = Path(scratch) / "trial"
                                    try:
                                        arm["native_repeats"].append(
                                            hermes.run_trial(settings, base, "dependency-stages", trial)
                                        )
                                        save()
                                    finally:
                                        if trial.exists():
                                            shutil.move(trial, directory / f"native-{repeat}.private")
                            long_repository(options, base, directory, arm, hermes)
                            save()
            except Exception as error:
                arm["error"] = type(error).__name__ + ": " + str(error)
            finally:
                try:
                    idle_production(options)
                    arm["production_context_restored"] = True
                except Exception:
                    arm["production_context_restored"] = False
                arm["finished_utc"] = now()
                save()
            if not arm["production_context_restored"]:
                break
        report["completed_utc"] = now()
        save()
    return int(any("error" in arm for arm in report["arms"].values()))


if __name__ == "__main__":
    for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(signum, lambda *_: sys.exit(143))
    sys.exit(main())
