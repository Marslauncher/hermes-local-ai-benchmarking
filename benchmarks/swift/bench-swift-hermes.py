#!/usr/bin/env python3
"""Compare stock Qwen4 and Swift on isolated Hermes coding fixtures."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import socket
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from textwrap import dedent
import time
from urllib.request import ProxyHandler, build_opener

from swift_coding_fixtures import FIXTURES, write_fixture


STOCK = "unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL"
SWIFT = "ukisai/Swift-Qwen4-35B-A3B-GGUF:Q4_K_M"
STOCK_REVISION = "3260a77d6f04ad2a5b227b1915b6a1d148140fad"
SWIFT_REVISION = "660ec6cb76afef682697c24d03c331ee2d9c0d05"
DRAFT_REVISION = "c5a9152"
DRAFT_COMMIT = "c5a9152602aa9af9165e518f1df3aa09688217fe"
ALIAS = "mac-ai-qwen4-coding-bench"
CONTEXT = 524288
CLIENT = build_opener(ProxyHandler({}))
METRICS = {
    "prefill_input_tokens": "splash_prefill_input_tokens_total",
    "decode_output_tokens": "splash_decode_output_tokens_total",
    "proposed_draft_tokens": "splash_drafted_tokens_total",
    "accepted_draft_tokens": "splash_accepted_draft_tokens_total",
    "decode_wall_ms": "splash_decode_wall_milliseconds_total",
}


def get_text(url, timeout=5):
    with CLIENT.open(url, timeout=timeout) as response:
        return response.read().decode()


def counters(url):
    output = {}
    wanted = {metric: name for name, metric in METRICS.items()}
    for line in get_text(url + "/metrics").splitlines():
        values = line.split()
        if len(values) > 1 and values[0] in wanted:
            output[wanted[values[0]]] = float(values[1])
    return output


def stop_group(process):
    for sig, grace in ((signal.SIGINT, 10), (signal.SIGTERM, 10), (signal.SIGKILL, 5)):
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid, sig)
            process.wait(timeout=grace)
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            continue


def bash_script(script, action, *arguments, timeout=120):
    return subprocess.run(
        ["/bin/bash", str(script), action, *arguments],
        text=True, capture_output=True, timeout=timeout,
    )


@contextmanager
def suspend_standalone(root, options):
    script = root / "mac-ai-splash.sh"
    initial = bash_script(script, "context-settings")
    initial.check_returncode()
    label = f"gui/{os.getuid()}/local.mac-ai.hermes-splash"
    running = subprocess.run(
        ["/bin/launchctl", "print", label], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0
    if not running and not options.allow_stopped:
        raise RuntimeError("Expected a loaded standalone service. Use --allow-stopped for a fresh benchmark host.")
    try:
        if running:
            bash_script(script, "suspend").check_returncode()
        yield
    finally:
        if running:
            status = bash_script(script, "start", timeout=125)
            if status.returncode != 0:
                raise RuntimeError("Standalone Splash did not pass its readiness check after resume.")
            print(status.stdout.strip(), flush=True)
            if bash_script(script, "context-settings").stdout != initial.stdout:
                raise RuntimeError("Standalone Splash context settings changed during the run.")


@contextmanager
def splash(root, checkpoint_id, path, private_dir):
    state = private_dir / "splash"
    state.mkdir()
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        port = reserve.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    runtime = root / "splash-1.8.0-arm64-macos26"
    draft = root / "models" / ("qwen4-dflash2-" + DRAFT_REVISION)
    env = dict(os.environ, SPLASH_DATA_DIR=str(state), HF_HUB_CACHE=str(state / "hub"),
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1")
    args = [
        str(runtime / "python/bin/python3"), "-s", "-u", str(runtime / "install/launcher.py"), "serve",
        "--model", checkpoint_id, "--model-dir", str(path), "--draft-model", str(draft),
        "--language-only", "--host", "127.0.0.1", "--port", str(port),
        "--max-context", str(CONTEXT), "--kv-format", "int8", "--max-concurrent-requests", "1",
        "--max-cache-disk", "4G", "--no-webui", "--offline",
        "--served-model-name", ALIAS, "--announce-served-name",
    ]
    with (private_dir / "splash.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(args, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("Benchmark Splash process exited during startup.")
                try:
                    cards = json.loads(get_text(url + "/v1/models", timeout=2))["data"]
                    if any(x.get("id") == ALIAS and x.get("context_length") == CONTEXT for x in cards):
                        break
                except (OSError, ValueError, KeyError):
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError("Benchmark Splash did not advertise the configured model and context.")
            yield url
        finally:
            stop_group(process)


def parse_events(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except (ValueError, TypeError):
            continue
        if isinstance(item, dict):
            yield item


def session_counts(hermes_home, child_receipt=None):
    file = hermes_home / "state.db"
    if not file.exists():
        return {}
    try:
        with sqlite3.connect(file.as_uri() + "?mode=ro", uri=True) as db:
            rows = db.execute(
                "SELECT model, parent_session_id IS NOT NULL, input_tokens, output_tokens, "
                "reasoning_tokens, api_call_count FROM sessions WHERE api_call_count > 0"
            ).fetchall()
            child_confirmed = bool(child_receipt and db.execute(
                "SELECT 1 FROM messages JOIN sessions ON sessions.id = messages.session_id "
                "WHERE sessions.parent_session_id IS NOT NULL AND messages.role = 'assistant' "
                "AND instr(messages.content, ?) > 0 LIMIT 1",
                (child_receipt,),
            ).fetchone())
    except sqlite3.Error:
        return {}
    return {
        "parent_sessions": sum(not row[1] for row in rows),
        "child_sessions": sum(bool(row[1]) for row in rows),
        "models_recorded": sorted({str(row[0]) for row in rows if row[0]}),
        "input_tokens": sum(row[2] or 0 for row in rows),
        "generated_tokens": sum(row[3] or 0 for row in rows),
        "reasoning_tokens": sum(row[4] or 0 for row in rows),
        "api_calls": sum(row[5] or 0 for row in rows),
        "child_receipt_in_transcript": child_confirmed if child_receipt else None,
    }


def run_trial(options, url, name, trial_dir):
    fixture = FIXTURES[name]
    trial_dir.mkdir()
    worktree = trial_dir / "fixture"
    worktree.mkdir()
    original = write_fixture(fixture, worktree)
    module_file = fixture.module + ".py"
    hermes_home = trial_dir / "hermes"
    hermes_home.mkdir(mode=0o700)
    route = {"provider": "custom", "base_url": url + "/v1", "api_mode": "chat_completions",
             "api_key": "mac-ai-loopback", "fallback_providers": []}
    settings = {
        "model": {**route, "default": ALIAS, "context_length": CONTEXT},
        "agent": {"reasoning_effort": options.reasoning, "run_budget_seconds": options.budget},
        "delegation": {**route, "model": ALIAS, "backend": "default", "max_concurrent_children": 1},
        "gateway": {"unmanaged_idle_exit_seconds": 2},
        "terminal": {"backend": "local"},
        "fallback_providers": [],
    }
    (hermes_home / "config.yaml").write_text(json.dumps(settings), encoding="utf-8")
    env = {
        key: os.environ[key] for key in ("HOME", "PATH", "LANG", "LC_ALL", "USER", "LOGNAME", "SHELL", "TMPDIR")
        if key in os.environ
    }
    env.update(HERMES_HOME=str(hermes_home), HERMES_DISABLE_LAZY_INSTALLS="1",
               PYTHONDONTWRITEBYTECODE="1", NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    tools = "file,terminal,delegation" if fixture.note else "file,terminal"
    prompt = (
        fixture.requirements + " Use the tools to inspect and edit only " + module_file +
        " in this fixture directory. Keep the supplied files intact and run python3 -m unittest -v. "
        "Report the implemented change and the test outcome. Use standard-library Python and keep work local."
    )
    command = [
        options.hermes, "chat", "--cli", "--oneshot", "--ignore-rules", "--format", "stream-json",
        "--in", str(worktree), "--reasoning", options.reasoning, "--max-turns", "20",
        "-t", tools, "-q", prompt,
    ]
    try:
        initial_metrics = counters(url)
    except (OSError, ValueError):
        initial_metrics = {}
    log_path = trial_dir / "events.jsonl"
    started = time.monotonic()
    timed_out = False
    with log_path.open("w", encoding="utf-8") as stdout, (trial_dir / "stderr.log").open("w") as stderr:
        process = subprocess.Popen(command, env=env, cwd=worktree, stdout=stdout, stderr=stderr,
                                   start_new_session=True)
        try:
            process.wait(timeout=options.budget + 10)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            stop_group(process)
    seconds = time.monotonic() - started

    events = list(parse_events(log_path))
    last = next((event for event in reversed(events) if event.get("type") == "result"), {})
    tool_calls = Counter(event["name"] for event in events if event.get("type") == "tool_use")
    tool_results = Counter(event["name"] for event in events
                           if event.get("type") == "tool_result" and not event.get("is_error"))
    protected_ok = all((worktree / file).is_file() and (worktree / file).read_bytes() == content
                       for file, content in original.items() if file != module_file)
    changed = (worktree / module_file).is_file() and (worktree / module_file).read_bytes() != original[module_file]
    extra_files = sum(file.is_file() and file.relative_to(worktree).as_posix() not in original
                      and "__pycache__" not in file.parts for file in worktree.rglob("*"))
    independent = {"visible_tests": False, "independent_acceptance": False}
    if protected_ok and changed and extra_files == 0:
        for name_key, args in (
            ("visible_tests", ["-m", "unittest", "-v"]),
            ("independent_acceptance", ["-c", dedent(fixture.acceptance)]),
        ):
            try:
                check = subprocess.run([sys.executable, *args], cwd=worktree, env=env,
                                       capture_output=True, text=True, timeout=12)
            except subprocess.TimeoutExpired:
                continue
            independent[name_key] = check.returncode == 0
            (trial_dir / f"{name_key}.log").write_text(check.stdout + check.stderr, encoding="utf-8")
    tag = "GREEN-STAGES-296" if fixture.note else None
    usage = session_counts(hermes_home, tag)
    if tag:
        receipt = any(event.get("type") == "tool_result" and event.get("name") == "delegate_task"
                      and not event.get("is_error") and tag in event.get("output", "") for event in events)
        delegated = bool(tool_results.get("delegate_task") and (receipt or usage.get("child_receipt_in_transcript"))
                         and tag in last.get("text", ""))
    else:
        delegated = None
    try:
        final_metrics = counters(url)
    except (OSError, ValueError):
        final_metrics = {}
    metrics_delta = {name: round(value - initial_metrics[name], 4)
                     for name, value in final_metrics.items()
                     if name in initial_metrics and value >= initial_metrics[name]}
    if metrics_delta.get("proposed_draft_tokens") and "accepted_draft_tokens" in metrics_delta:
        metrics_delta["draft_acceptance_percent"] = round(
            100 * metrics_delta["accepted_draft_tokens"] / metrics_delta["proposed_draft_tokens"], 2)
    failed_exit = process.returncode != 0 or last.get("exit_code") != 0
    return {
        "fixture": name,
        "wall_s": round(seconds, 3),
        "passed": (not timed_out and not failed_exit and protected_ok and extra_files == 0 and changed
                   and all(independent.values()) and delegated is not False),
        "timed_out": timed_out,
        "hermes_exit_code": process.returncode,
        "hermes_final_event_exit_code": last.get("exit_code"),
        "implementation_changed": changed,
        "fixture_preserved": protected_ok,
        "extra_files": extra_files,
        **independent,
        "delegation_verified": delegated,
        "tool_calls": dict(sorted(tool_calls.items())),
        "successful_tool_results": dict(sorted(tool_results.items())),
        "hermes_final_event_tokens": last.get("tokens", {}),
        "hermes_persisted_usage": usage,
        "splash_metrics_delta": metrics_delta,
    }


def update(output, data):
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output)


def run(options):
    root = options.runtime_root.resolve()
    stock = root / "models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
    swift = options.swift_gguf.resolve()
    for path in (stock, swift):
        second = path.with_name(path.name.replace("00001-of-", "00002-of-"))
        if second == path or not all(file.is_file() and file.stat().st_size > 10**9 for file in (path, second)):
            raise RuntimeError("Expected both shards of each model before starting the benchmark.")
    options.result_dir.mkdir(parents=True, exist_ok=False)
    output = options.result_dir / "swift-hermes-coding.json"
    result = {
        "host": options.host_label,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "runtime": "Splash 1.8.0",
        "draft": "incoai/Qwen4-35B-A3B-DFlash2",
        "draft_revision": DRAFT_COMMIT,
        "kv": "int8",
        "context_tokens": CONTEXT,
        "reasoning_effort": options.reasoning,
        "repeats_per_task": options.repeats,
        "case_budget_s": options.budget,
        "models": {},
    }
    update(output, result)
    arms = (("stock", STOCK, STOCK_REVISION, stock), ("swift", SWIFT, SWIFT_REVISION, swift))
    if options.swift_first:
        arms = tuple(reversed(arms))
    with suspend_standalone(root, options):
        for label, checkpoint, revision, path in arms:
            arm = result["models"][label] = {"checkpoint": checkpoint, "revision": revision, "trials": []}
            update(output, result)
            with tempfile.TemporaryDirectory(prefix=label + "-raw-", dir=options.result_dir) as directory:
                private_dir = Path(directory)
                try:
                    with splash(root, checkpoint, path, private_dir) as url:
                        for repeat in range(1, options.repeats + 1):
                            for name in FIXTURES:
                                trial = run_trial(options, url, name, private_dir / f"{repeat}-{name}")
                                arm["trials"].append({"repeat": repeat, **trial})
                                if not trial["passed"]:
                                    trial_dir = private_dir / f"{repeat}-{name}"
                                    traces = [trial_dir / "stderr.log", trial_dir / "events.jsonl"]
                                    private = options.result_dir / f"{label}-{repeat}-{name}.private.log"
                                    private.write_text("\n".join(
                                        path.read_text(encoding="utf-8", errors="replace") for path in traces
                                    ), encoding="utf-8")
                                update(output, result)
                                print(f"{label} {repeat} {name}: {'pass' if trial['passed'] else 'fail'} "
                                      f"({trial['wall_s']:.2f} s)", flush=True)
                except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                    arm["error"] = str(error)
                    if (private_dir / "splash.log").exists():
                        (options.result_dir / f"{label}-startup.private.log").write_text(
                            (private_dir / "splash.log").read_text(encoding="utf-8", errors="replace"),
                            encoding="utf-8")
                    print(f"{label} {type(error).__name__}: {error}", file=sys.stderr, flush=True)
            passing = [trial["wall_s"] for trial in arm["trials"] if trial["passed"]]
            arm["passed"] = len(passing)
            arm["attempted"] = len(arm["trials"])
            arm["median_passing_wall_s"] = round(statistics.median(passing), 3) if passing else None
            update(output, result)
    result["ended_utc"] = datetime.now(timezone.utc).isoformat()
    update(output, result)
    return int(any(arm["attempted"] != len(FIXTURES) * options.repeats for arm in result["models"].values()))


if __name__ == "__main__":
    def cancel(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, cancel)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swift_gguf", type=Path)
    parser.add_argument("result_dir", type=Path)
    parser.add_argument("--host-label", required=True)
    parser.add_argument("--runtime-root", type=Path, default=Path("/Users/Shared/mac-local-ai"))
    parser.add_argument("--hermes", default="/opt/homebrew/bin/hermes")
    parser.add_argument("--repeats", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--reasoning", choices=("low", "medium", "xhigh"), default="low")
    parser.add_argument("--budget", default=150, type=int)
    parser.add_argument("--swift-first", action="store_true")
    parser.add_argument("--allow-stopped", action="store_true")
    args = parser.parse_args()
    args.result_dir = args.result_dir.resolve()
    raise SystemExit(run(args))
