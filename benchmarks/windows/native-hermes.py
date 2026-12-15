"""Run published coding fixtures through a private Windows Hermes home."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from textwrap import dedent
import time

SOURCE = Path(__file__).with_name("public-swift-coding-fixtures.py")
SHA = "598615a9b45a400f4a5ad24cc5c403f73bcc78d123b840b34bf11bfd87568ddf"


def stream_events(path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            parsed = json.loads(line)
        except ValueError:
            continue
        if isinstance(parsed, dict):
            yield parsed


def isolated_launcher(hermes, home):
    active_python = SOURCE.with_name("hermes-python.ready")
    if not active_python.is_file():
        return [hermes], {}
    executable = Path(active_python.read_text(encoding="ascii").strip())
    source = Path(hermes).resolve().parent.parent / "hermes-agent"
    if not executable.is_file() or not (source / "hermes_cli" / "main.py").is_file():
        raise RuntimeError("The verified installed Windows Hermes interpreter became unavailable.")
    return [str(executable), "-m", "hermes_cli.main"], {
        "PYTHONPATH": str(source), "HERMES_INSTALL_STATE_DIR": str(home / "install-state"),
    }


def native_trials(endpoint, model, context, output, repeats):
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA:
        raise RuntimeError("Native fixture file did not match its pinned digest.")
    fixtures = runpy.run_path(str(SOURCE))
    hermes = shutil.which("hermes.exe")
    if not hermes:
        raise RuntimeError("Hermes Agent CLI is unavailable.")
    version = subprocess.run([hermes, "--version"], text=True, capture_output=True, timeout=60).stdout.splitlines()
    for repeat in range(1, repeats + 1):
        for name, fixture in fixtures["FIXTURES"].items():
            record = run_trial(hermes, endpoint, model, context, output / f"{repeat}-{name}", fixture, fixtures["write_fixture"])
            yield {"fixture": name, "repeat": repeat, "hermes_version": version[0] if version else None, **record}


def run_trial(hermes, endpoint, model, context, output, fixture, write_fixture):
    worktree, home = output / "fixture", output / "hermes"
    worktree.mkdir(parents=True)
    home.mkdir()
    originals = write_fixture(fixture, worktree)
    module = fixture.module + ".py"
    route = {"provider": "custom", "base_url": endpoint + "/v1", "api_mode": "chat_completions",
             "api_key": "local-bench", "fallback_providers": []}
    config = {"model": {**route, "default": model, "context_length": context},
              "agent": {"reasoning_effort": "low", "run_budget_seconds": 180},
              "delegation": {**route, "model": model, "backend": "default", "max_concurrent_children": 1},
              "terminal": {"backend": "local"}, "fallback_providers": []}
    (home / "config.yaml").write_text(json.dumps(config), encoding="utf-8")
    keys = ("PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "COMSPEC", "WINDIR", "USERPROFILE", "TEMP", "TMP",
            "APPDATA", "LOCALAPPDATA", "HOMEDRIVE", "HOMEPATH", "USERNAME", "NUMBER_OF_PROCESSORS")
    env = {key: os.environ[key] for key in keys if key in os.environ}
    env.update(HERMES_HOME=str(home), HERMES_DISABLE_LAZY_INSTALLS="1", NO_PROXY="127.0.0.1,localhost",
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    prompt = (fixture.requirements + " Use the tools to inspect and edit only " + module +
              " in this fixture directory. Keep supplied files intact and run py -3.14 -m unittest -v. "
              "Report the implemented change and test outcome. Use standard-library Python and keep work local.")
    query = output / "prompt.txt"
    query.write_text(prompt, encoding="utf-8")
    options = "file,terminal,delegation" if fixture.note else "file,terminal"
    launcher, launch_settings = isolated_launcher(hermes, home)
    env.update(launch_settings)
    command = [*launcher, "chat", "--cli", "--oneshot", "--ignore-rules", "--format", "stream-json", "--in", str(worktree),
               "--reasoning", "low", "--max-turns", "20", "-t", options,
               "--query-file", str(query)]
    events_file = output / "events.jsonl"
    started = time.monotonic()
    with events_file.open("w", encoding="utf-8") as stdout, (output / "hermes.log").open("w", encoding="utf-8") as stderr:
        try:
            completed = subprocess.run(command, env=env, cwd=worktree, stdout=stdout, stderr=stderr, timeout=195)
            exit_code = completed.returncode
        except subprocess.TimeoutExpired:
            exit_code = None
    elapsed = round(time.monotonic() - started, 3)
    events = list(stream_events(events_file))
    final = next((event for event in reversed(events) if event.get("type") == "result"), {})
    tool_calls = Counter(event["name"] for event in events if event.get("type") == "tool_use")
    protected = all((worktree / name).is_file() and (worktree / name).read_bytes() == original
                    for name, original in originals.items() if name != module)
    changed = (worktree / module).is_file() and (worktree / module).read_bytes() != originals[module]
    extra = any(path.is_file() and path.relative_to(worktree).as_posix() not in originals
                and "__pycache__" not in path.parts for path in worktree.rglob("*"))
    tests = {"visible_tests": False, "independent_acceptance": False}
    if protected and changed and not extra:
        for key, args in [("visible_tests", ["-m", "unittest", "-v"]),
                          ("independent_acceptance", ["-c", dedent(fixture.acceptance)])]:
            try:
                check = subprocess.run([sys.executable, *args], env=env, cwd=worktree, capture_output=True, timeout=15)
                tests[key] = check.returncode == 0
            except subprocess.TimeoutExpired:
                pass
    delegated = None
    if fixture.note:
        tag = "GREEN-STAGES-296"
        delegated = (tag in str(final.get("text", "")) and any(
            event.get("type") == "tool_result" and event.get("name") == "delegate_task" and not event.get("is_error")
            and tag in str(event.get("output", "")) for event in events))
    return {"wall_s": elapsed, "cli_exit_code": exit_code, "final_event_exit_code": final.get("exit_code"),
            "tool_calls": dict(tool_calls), "fixture_preserved": protected and not extra,
            "code_changed": changed, "delegation_verified": delegated, **tests,
            "passed": exit_code == 0 and final.get("exit_code") == 0 and all(tests.values()) and delegated is not False}
