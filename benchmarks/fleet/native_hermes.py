"""Isolated Hermes Agent integration for the mocked fleet tool contract."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic

from fixture_tools import TrialBlocked
from provider_metrics import ProviderMeasurement


def clean_runtime_env(directory):
    allowed = ("PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "COMSPEC", "WINDIR",
               "LANG", "LC_ALL", "NUMBER_OF_PROCESSORS")
    env = {name: os.environ[name] for name in allowed if name in os.environ}
    for name in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "TMPDIR"):
        env[name] = str(directory)
    env.update(HERMES_HOME=str(directory / "profile"), HERMES_INSTALL_STATE_DIR=str(directory / "install"),
               HERMES_DISABLE_LAZY_INSTALLS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
               NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    return env


@contextmanager
def meter(options, fixture, request, measurements):
    allowed = {f"mcp_fleet_fixture_{tool['name']}" for tool in fixture.tools()}
    allowed_double = {f"mcp__fleet_fixture__{tool['name']}" for tool in fixture.tools()}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            if self.path != "/v1/models":
                self.send_error(404)
                return
            with request(options.endpoint, self.path) as response:
                body = response.read(1024 * 1024)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2 * 1024 * 1024:
                    self.send_error(413)
                    return
                data = json.loads(self.rfile.read(length))
                supplied = {entry["function"]["name"] for entry in data.get("tools") or []}
                if data.get("model") != options.model or supplied not in (allowed, allowed_double):
                    self.send_error(403, "The route accepts only the chosen model and fixture tools.")
                    return
                data["max_tokens"] = options.max_output
                data.pop("max_completion_tokens", None)
                if options.thinking_budget is not None:
                    data["thinking_token_budget"] = options.thinking_budget
                if data.get("stream"):
                    data["stream_options"] = {"include_usage": True}
                start = monotonic()
                measure = ProviderMeasurement(data, start)
                complete = False
                with request(options.endpoint, self.path, data, timeout=options.timeout) as response:
                    self.send_response(200)
                    self.send_header("Content-Type", response.headers.get("Content-Type", "application/json"))
                    self.end_headers()
                    if data.get("stream"):
                        for raw in response:
                            now = monotonic()
                            line = raw.strip()
                            if line == b"data: [DONE]" and not complete:
                                # Save telemetry before forwarding the completion marker.
                                measurements.append(measure.result())
                                complete = True
                            elif line.startswith(b"data: "):
                                if not complete:
                                    measure.record(json.loads(line[6:]), now)
                            self.wfile.write(raw)
                            self.wfile.flush()
                    else:
                        raw = response.read(2 * 1024 * 1024)
                        event = json.loads(raw)
                        measure.record(event, monotonic(), stream=False)
                        measurements.append(measure.result())
                        self.wfile.write(raw)
            except (ValueError, KeyError, TypeError, OSError):
                self.close_connection = True

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def final_reply(stdout):
    for line in reversed(stdout.splitlines()):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "result" and event.get("exit_code") == 0:
            return event.get("text") or ""
    return ""


def trial(options, case_name, fixture, identifier, request, summarize):
    if not options.resolved_context or options.resolved_context < 64000:
        raise TrialBlocked("native_context_below_64000")
    measurements = []
    with TemporaryDirectory(prefix="hermes-fleet-") as folder, meter(options, fixture, request, measurements) as base:
        directory = Path(folder)
        profile = directory / "profile"
        profile.mkdir(mode=0o700)
        env = clean_runtime_env(directory)
        if options.hermes_source:
            env["PYTHONPATH"] = str(options.hermes_source.resolve())
        state = directory / "mock-tool-state.json"
        route = {"provider": "custom", "base_url": base + "/v1", "api_mode": "chat_completions",
                 "api_key": "fixture-loopback", "fallback_providers": []}
        config = {
            "model": {**route, "default": options.model, "context_length": options.resolved_context},
            "agent": {"run_budget_seconds": int(options.timeout), "max_turns": options.max_turns},
            "providers": {"custom": {"base_url": route["base_url"], "request_timeout_seconds": options.timeout,
                                     "stale_timeout_seconds": options.timeout}},
            "fallback_providers": [],
            "tools": {"tool_search": {"enabled": "off"}},
            "mcp_servers": {"fleet_fixture": {"command": sys.executable,
                                             "args": [str(Path(__file__).with_name("serve-fixture.py")),
                                                      case_name, str(state)]}},
        }
        (profile / "config.yaml").write_text(json.dumps(config), encoding="utf-8")
        query = directory / "query.txt"
        query.write_text(f"Fixture session {identifier}.\n" + fixture.prompt(fixture.case.title), encoding="utf-8")
        command = [str(options.hermes.absolute()), *options.hermes_arg, "chat", "--cli", "--oneshot",
                   "--ignore-rules", "--format", "stream-json", "--in", str(directory),
                   "-t", "fleet_fixture", "--max-turns", str(options.max_turns), "--query-file", str(query)]
        if options.reasoning != "default":
            command.extend(("--reasoning", "none" if options.reasoning == "off" else options.reasoning))
        try:
            result = subprocess.run(command, cwd=directory, env=env, text=True, encoding="utf-8", errors="replace",
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=options.timeout + 120)
        except subprocess.TimeoutExpired as error:
            error.measured = summarize(measurements)
            raise
        reply = final_reply(result.stdout)
        if not measurements:
            raise TrialBlocked("native_local_route_not_used")
        if result.returncode != 0 or not reply:
            error = TrialBlocked("native_turn_incomplete")
            error.measured = summarize(measurements)
            raise error
        state_data = json.loads(state.read_text(encoding="utf-8")) if state.is_file() else fixture.state()
        return {**fixture.score(reply, state_data), **summarize(measurements),
                "tool_calls": len(state_data["tool_calls"]), "_reply": reply}
