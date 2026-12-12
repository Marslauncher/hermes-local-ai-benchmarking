#!/usr/bin/env python3
"""Compare a local mometal build with stock Splash on synthetic Hermes workloads."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import file_digest, sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from types import SimpleNamespace
from urllib.request import Request


REPO = Path(__file__).resolve().parents[2]
STOCK_FILE = "models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
MOMETAL_REVISION = "afdfa90d736e86aa61b08210e5989818dd958982"
TARGET = "mlx-community/Qwen4-35B-A3B-4bit"
TARGET_REVISION = "8f55c0174eea7d6ee46ccaefdc1b59b219800209"
DRAFT = "RadixArk/Qwen4-35B-A3B-Dflash2"
DRAFT_REVISION = "162f0a55c9d0649a91eaf7d4514df15f6c5c95c8"
METADATA_FILES = (
    "config.json", "tokenizer/chat_template.jinja", "tokenizer/tokenizer.json", "tokenizer/tokenizer_config.json",
)

RUNNER = REPO / "benchmarks/swift/bench-swift-hermes.py"
sys.path.insert(0, str(RUNNER.parent))
spec = importlib.util.spec_from_file_location("hermes_coding", RUNNER)
hermes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hermes)
hermes.ALIAS = "mac-ai-qwen4"


def now():
    return datetime.now(timezone.utc).isoformat()


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8"))


def reserve_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def advertised_context(base):
    cards = json.loads(hermes.get_text(base + "/v1/models", timeout=3))["data"]
    return next((card.get("context_length") for card in cards if card.get("id") == hermes.ALIAS), None)


@contextmanager
def open_server(port, command, env, log_path, timeout):
    base = f"http://127.0.0.1:{port}"
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"Benchmark server exited during startup ({process.returncode}).")
                try:
                    cards = json.loads(hermes.get_text(base + "/v1/models", timeout=2))["data"]
                    if any(card.get("id") == hermes.ALIAS for card in cards):
                        break
                except (OSError, ValueError, KeyError):
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Benchmark server did not return the model card.")
            yield base
        finally:
            hermes.stop_group(process)


def mometal_server(options, case):
    port = reserve_port()
    shared = options.output / "mometal-cache"
    env = {key: os.environ[key] for key in ("HOME", "PATH", "USER", "LOGNAME", "LANG", "TMPDIR") if key in os.environ}
    env.update(MOMETAL_PSO_CACHE_DIR=str(shared / "shaders"), MOMETAL_TILE_CACHE_DIR=str(shared / "tiles"))
    command = [str(options.mometal), "serve", str(options.target), "--model-name", hermes.ALIAS,
               "--host", "127.0.0.1", "--port", str(port), "--max-seq", str(hermes.CONTEXT), "--kv-bits", "8",
               "--dflash", str(options.draft), "--mtp", "off", "--loop", "off", "--no-ane-share", "--no-keep-warm",
               "--ane-models", options.ane, "--cache-dir", str(case / "prefix"), "--max-disk-cache-gb", "4"]
    return open_server(port, command, env, case / "mometal.private.log", 240)


def stock_metadata(runtime_root, stock):
    models = runtime_root / "splash-state/models"
    for assembly in (models / ".resolved").glob("*/model.json"):
        try:
            record = json_file(assembly)
            key = record.get("metadata", "")
            if (Path(record.get("model", "")).resolve() != stock.resolve()
                    or record.get("target_format") != "gguf" or record.get("vision_format") != "none"
                    or not re.fullmatch("[0-9a-f]{64}", key)):
                continue
            entry = models / ".metadata" / key
            manifest = json_file(entry / "files.json")
            if set(manifest) == set(METADATA_FILES) and all(
                sha256((entry / name).read_bytes()).hexdigest() == manifest[name] for name in METADATA_FILES
            ):
                return entry
        except (OSError, TypeError, ValueError):
            continue
    raise RuntimeError("No verified language-only stock GGUF metadata is available from the installed Splash service.")


def splash_control(runtime_root, stock, draft, metadata, case):
    port = reserve_port()
    state = case / "splash"
    # Seed the verified GGUF metadata so Splash can reuse it on the isolated first launch.
    destination = state / "models/.metadata" / metadata.name
    for name in (*METADATA_FILES, "files.json"):
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(metadata / name, path)
    env = dict(os.environ, SPLASH_DATA_DIR=str(state), HF_HUB_CACHE=str(state / "hub"),
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1")
    runtime = runtime_root / "splash-1.8.0-arm64-macos26"
    args = [str(runtime / "python/bin/python3"), "-s", "-u", str(runtime / "install/launcher.py"), "serve",
            "--model", hermes.STOCK, "--model-dir", str(stock), "--draft-model", str(draft),
            "--language-only", "--host", "127.0.0.1", "--port", str(port), "--max-context", str(hermes.CONTEXT),
            "--kv-format", "int8", "--max-concurrent-requests", "1", "--max-cache-disk", "4G",
            "--no-webui", "--offline", "--served-model-name", hermes.ALIAS, "--announce-served-name"]
    return open_server(port, args, env, case / "splash.private.log", 150)


def tool_round_trip(base):
    tools = [{"type": "function", "function": {"name": "lookup_ticket", "description": "Find a status code",
              "parameters": {"type": "object", "properties": {"ticket_id": {"type": "string"}},
                             "required": ["ticket_id"]}}}]
    messages = [{"role": "user", "content": "Use lookup_ticket with ticket_id ABC-123 and repeat its status code."}]

    def chat():
        body = {"model": hermes.ALIAS, "messages": messages, "tools": tools, "tool_choice": "auto",
                "temperature": 0, "max_tokens": 384, "reasoning_effort": "low"}
        request = Request(base + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with hermes.CLIENT.open(request, timeout=40) as response:
            return json.load(response)["choices"][0]["message"]

    message = chat()
    calls = message.get("tool_calls") or []
    if len(calls) != 1 or calls[0]["function"]["name"] != "lookup_ticket":
        return False
    if json.loads(calls[0]["function"]["arguments"]) != {"ticket_id": "ABC-123"}:
        return False
    messages.extend([{**message, "role": "assistant"},
                     {"role": "tool", "tool_call_id": calls[0]["id"], "content": "Status code: ZEBRA-7294."}])
    return "ZEBRA-7294" in (chat().get("content") or "")


def workloads(base, case, arm, options, output, report):
    arm["structured_tool_round_trip"] = tool_round_trip(base)
    hermes.update(output, report)
    if not arm["structured_tool_round_trip"]:
        raise RuntimeError("The inference route did not pass the structured tool smoke test.")
    repo_output = case / "repository.json"
    command = [sys.executable, "-u", str(REPO / "benchmarks/bench-repo-context.py"), "--endpoint", base,
               "--model", hermes.ALIAS, "--context-limit", str(hermes.CONTEXT), "--levels", *options.tiers,
               "--repeats", str(options.repeats), "--out", str(repo_output), "--request-timeout", "360"]
    arm["repo_exit"] = subprocess.run(command, check=False).returncode
    arm["repository_artifact"] = repo_output.name
    hermes.update(output, report)
    settings = SimpleNamespace(hermes=str(options.hermes), reasoning="low", budget=150)
    for repeat in range(1, options.repeats + 1):
        for name in hermes.FIXTURES:
            trial = hermes.run_trial(settings, base, name, case / f"{repeat}-{name}")
            arm["trials"].append({"repeat": repeat, **trial})
            hermes.update(output, report)
            print(f"{case.name} {repeat} {name}: {'pass' if trial['passed'] else 'fail'} ({trial['wall_s']:.2f} s)",
                  flush=True)


def run(options):
    root = options.runtime_root
    production = f"http://127.0.0.1:{os.environ.get('MAC_AI_SPLASH_PORT', '8084')}"
    live = json.loads(hermes.get_text(production + "/status", timeout=3))
    if (live["active_requests"] or live["admission"]["waiting"] or live["state"]["active_lanes"]
            or live.get("memory_pressure") not in ("normal", None)
            or live.get("thermal_state") not in ("nominal", None)):
        raise RuntimeError("Standalone Splash is busy or the host has insufficient memory or thermal headroom.")
    initial_context = advertised_context(production)
    if initial_context is None:
        raise RuntimeError("Standalone Splash did not advertise its configured Qwen4 context.")

    stock = root / STOCK_FILE
    stock_draft = root / "models" / f"qwen4-dflash2-{hermes.DRAFT_REVISION}"
    second = stock.with_name(stock.name.replace("00001-of-", "00002-of-"))
    if not all(path.is_file() for path in (stock, second, stock_draft / "model.safetensors")):
        raise RuntimeError("Stock Qwen4 shards or the pinned Inco draft are unavailable.")
    metadata = stock_metadata(root, stock)
    with options.mometal.open("rb") as binary:
        binary_sha256 = file_digest(binary, "sha256").hexdigest()
    options.output.mkdir(parents=True, mode=0o700)
    output = options.output / "comparison.json"
    report = {"started_at": now(), "host": options.host_label, "mometal_revision": options.mometal_revision,
              "mometal_binary_sha256": binary_sha256, "model": TARGET, "model_revision": TARGET_REVISION,
              "draft": DRAFT, "draft_revision": DRAFT_REVISION,
              "stock_model": hermes.STOCK, "stock_model_revision": hermes.STOCK_REVISION,
              "stock_draft_revision": hermes.DRAFT_COMMIT, "stock_metadata_key": metadata.name,
              "ane": "off" if options.ane == "off" else "local CoreML pack", "context_tokens": hermes.CONTEXT,
              "hermes_reasoning": "low", "repeats": options.repeats, "arms": {}}
    hermes.update(output, report)
    with (root / ".mometal-benchmark.lock").open("a") as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        try:
            with hermes.suspend_standalone(root, SimpleNamespace(allow_stopped=False)):
                for label in ("mometal", "stock"):
                    case = options.output / label
                    case.mkdir()
                    arm = {"trials": []}
                    report["arms"][label] = arm
                    server = (mometal_server(options, case) if label == "mometal" else
                              splash_control(root, stock, stock_draft, metadata, case))
                    try:
                        with server as base:
                            workloads(base, case, arm, options, output, report)
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                        arm["error"] = str(error)
                        hermes.update(output, report)
                        raise
        finally:
            try:
                report["production_endpoint_restored"] = advertised_context(production) == initial_context
            except (OSError, ValueError, KeyError):
                report["production_endpoint_restored"] = False
            report["finished_at"] = now()
            hermes.update(output, report)
    return int(not report["production_endpoint_restored"] or any(arm["repo_exit"] for arm in report["arms"].values()))


def interrupted(_number, _frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mometal", required=True, type=Path, help="Local reviewed mometal executable.")
    parser.add_argument("--mometal-revision", default=MOMETAL_REVISION, help="Source revision of the supplied binary.")
    parser.add_argument("--target", required=True, type=Path, help=f"Local snapshot of {TARGET}@{TARGET_REVISION}.")
    parser.add_argument("--draft", required=True, type=Path, help=f"Local snapshot of {DRAFT}@{DRAFT_REVISION}.")
    parser.add_argument("--output", required=True, type=Path, help="New directory for the run receipts.")
    parser.add_argument("--runtime-root", type=Path, default=Path("/Users/Shared/mac-local-ai"),
                        help="Installed mac-local-ai directory with pinned Splash and stock model data.")
    parser.add_argument("--hermes", type=Path, default=Path.home() / ".hermes/hermes-agent/.venv/bin/hermes",
                        help="Hermes Agent executable.")
    parser.add_argument("--host-label", default="Test Mac", help="Neutral label recorded in the receipts.")
    parser.add_argument("--ane", default="off", help="Path to reviewed CoreML packs, or off for the GPU comparison.")
    parser.add_argument("--tiers", nargs="+", default=["3K", "10K", "64K"], help="Nominal repository context tiers.")
    parser.add_argument("--repeats", type=int, choices=range(1, 11), default=3, help="Repeats per repository tier and Hermes task.")
    options = parser.parse_args()
    for field in ("mometal", "target", "draft", "output", "runtime_root", "hermes"):
        setattr(options, field, getattr(options, field).expanduser().absolute())
    for executable in (options.mometal, options.hermes):
        if not executable.is_file() or not os.access(executable, os.X_OK):
            parser.error("Supply executable files for mometal and Hermes Agent.")
    if not (options.target / "model.safetensors.index.json").is_file() or not (options.draft / "model.safetensors").is_file():
        parser.error("Stage the pinned target and draft model files before running the comparison.")
    if options.ane != "off":
        packs = Path(options.ane).expanduser().absolute()
        if not packs.is_dir():
            parser.error("--ane must be off or point to a directory of reviewed CoreML packs.")
        options.ane = str(packs)
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    return run(options)


if __name__ == "__main__":
    raise SystemExit(main())
