"""Offline checks for the public macOS scripts."""

import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
BUNDLE = ("mac-local-ai.sh", "mac-ai-splash.sh", "mac-ai-bench.py", "mac-ai-verify.py")
WORKER = "developer@worker.example"
PRIMARY = "developer@primary.example"
TEST_LINK = "10.42.0"
COORDINATOR = "192.0.2.10"


SHIM = r'''
import json
import os
from pathlib import Path
import subprocess
import sys

tool = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ["COMMAND_LOG"], "a", encoding="utf-8") as log:
    print(json.dumps([tool, args]), file=log)
if tool == "uname":
    print({"-s": "Darwin", "-m": "arm64"}[args[0]])
elif tool == "scutil":
    print("primary")
elif tool == "rdma_ctl":
    print("enabled")
elif tool == "ibv_devinfo":
    print("hca_id: rdma_en2\n  state: PORT_ACTIVE (4)")
elif tool == "ifconfig":
    if args == ["-a"]:
        print("    inet 192.0.2.10")
    elif args == ["en2", "inet"] and not os.environ.get("MISSING_ALIASES"):
        print("    inet 10.42.0.1")
elif tool == "sudo":
    assert "-n" in args and args[-1] == "alias"
    sys.exit(1)
elif tool == "ssh":
    assert "StrictHostKeyChecking=yes" in args and "BatchMode=yes" in args
    assert "-4" in args and "IdentitiesOnly=yes" in args
    assert os.environ["MAC_AI_SSH_KEY"] in args
    while args[0].startswith("-"):
        args = args[1:] if args[0] == "-4" else args[2:]
    host, *command = args
    assert host in ("developer@worker.example", "developer@primary.example")
    action = Path(command[0]).name
    if action == "scutil":
        same_host = os.environ.get("SAME_HOST")
        print("primary" if host == "developer@primary.example" or same_host else "worker")
    elif action == "rdma_ctl":
        print("enabled")
    elif action == "ibv_devinfo":
        print("hca_id: rdma_en4\n  state: PORT_ACTIVE (4)")
    elif action == "ifconfig":
        assert command[1:] == ["en4", "inet"]
        if not os.environ.get("MISSING_ALIASES"):
            print("    inet 10.42.0.2")
    elif action == "sudo":
        assert "-n" in command and command[-1] == "alias"
        sys.exit(1)
    elif "SSH_CONNECTION" in command[0]:
        print("192.0.2.10")
    elif ".worker-stage." in command[0]:
        sys.exit(subprocess.call(command[0], shell=True))
    elif command[0].endswith("' install") or command[0].endswith("' fetch pair"):
        print("offline fixture: skipped remote installs")
    else:
        raise AssertionError("Unexpected remote command")
else:
    raise AssertionError("Unexpected local command")
'''


def load_benchmark():
    spec = importlib.util.spec_from_file_location("mac_ai_bench", SCRIPTS / "mac-ai-bench.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PortableShell(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="mac-ai-offline-")
        self.addCleanup(directory.cleanup)
        folder = Path(directory.name)
        self.fixture = folder
        self.source = folder / "source"
        self.bin = folder / "bin"
        self.root = folder / "install"
        self.source.mkdir()
        self.bin.mkdir()
        (self.root / "venv/bin").mkdir(parents=True)
        (self.root / "venv/bin/python").symlink_to(sys.executable)
        self.ssh_key = folder / "offline-test-identity"
        self.ssh_key.touch()
        self.command_log = folder / "commands.jsonl"
        self.env = {
            **os.environ,
            "MAC_AI_ROOT": str(self.root),
            "MAC_AI_WORKER_SSH": WORKER,
            "MAC_AI_SSH_KEY": str(self.ssh_key),
            "MAC_AI_LINK_PREFIX": TEST_LINK,
            "COMMAND_LOG": str(self.command_log),
        }
        self.env.pop("MISSING_ALIASES", None)
        self.env.pop("SAME_HOST", None)
        substitutions = {
            "/usr/sbin/scutil": "scutil", "/usr/bin/ssh": "ssh",
            "/usr/bin/rdma_ctl": "rdma_ctl", "/usr/bin/ibv_devinfo": "ibv_devinfo",
            "/sbin/ifconfig": "ifconfig", "/usr/bin/sudo": "sudo",
        }
        shell = (SCRIPTS / "mac-local-ai.sh").read_text(encoding="utf-8")
        for actual, name in substitutions.items():
            shell = shell.replace(actual, str(self.bin / name))
        for flag in ("-s", "-m"):
            shell = shell.replace(f"$(uname {flag})", f"$({self.bin / 'uname'} {flag})")
        shim = self.bin / "shim.py"
        shim.write_text(f"#!{sys.executable}\n" + SHIM, encoding="utf-8")
        shim.chmod(0o700)
        for name in (*substitutions.values(), "uname"):
            (self.bin / name).symlink_to(shim)
        for name in BUNDLE:
            source = SCRIPTS / name
            target = self.source / name
            target.write_bytes(shell.encode() if name == BUNDLE[0] else source.read_bytes())

    def command(self, *args, **env):
        return subprocess.run(
            ["/bin/bash", str(self.source / BUNDLE[0]), *args],
            env={**self.env, **env}, capture_output=True, text=True, timeout=15,
        )

    def run_successfully(self, *args):
        result = self.command(*args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def recorded_commands(self):
        return [json.loads(line) for line in self.command_log.read_text().splitlines()]

    def test_worker_requires_explicit_target(self):
        result = self.command("worker-config", MAC_AI_WORKER_SSH="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Set MAC_AI_WORKER_SSH", result.stderr)
        self.assertTrue(all(tool != "ssh" for tool, _ in self.recorded_commands()))

    def test_local_worker_is_rejected(self):
        result = self.command("worker-config", SAME_HOST="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("distinct LocalHostName", result.stderr)
        self.assertFalse((self.root / "jaccl.json").exists())

    def test_alias_preserving_worker_config(self):
        self.run_successfully("worker-config")
        with (self.root / "jaccl.json").open() as file:
            self.assertEqual(json.load(file), {"backend": "jaccl", "hosts": [
                {"ssh": "127.0.0.1", "ips": [COORDINATOR], "rdma": [None, "rdma_en2"]},
                {"ssh": WORKER, "ips": [f"{TEST_LINK}.2"], "rdma": ["rdma_en4", None]},
            ]})
        self.assertNotIn("bridge0", self.command_log.read_text())
        self.assertTrue(all(tool != "sudo" for tool, _ in self.recorded_commands()))

    def test_missing_aliases_explain_both_commands(self):
        result = self.command("worker-config", MISSING_ALIASES="1")
        self.assertNotEqual(result.returncode, 0)
        for interface, suffix in (("en2", 1), ("en4", 2)):
            self.assertIn(f"ifconfig {interface} inet {TEST_LINK}.{suffix} netmask 255.255.255.252 alias",
                          result.stderr)
        self.assertFalse((self.root / "jaccl.json").exists())
        self.assertNotIn("bridge0", self.command_log.read_text())

    def test_pair_config_uses_verified_explicit_hosts(self):
        self.run_successfully("pair-config", PRIMARY, WORKER)
        self.assertIn(PRIMARY, self.command_log.read_text())
        self.assertIn(WORKER, (self.root / "jaccl.json").read_text())

    def test_worker_entire_bundle_is_installed(self):
        self.run_successfully("worker-install", "--runtime-only")
        for name in BUNDLE:
            installed = self.root / name
            self.assertEqual(installed.read_bytes(), (self.source / name).read_bytes())
            self.assertEqual(stat.S_IMODE(installed.stat().st_mode), 0o700)
        self.assertEqual(list(self.root.glob(".worker-stage.*")), [])

    def test_worker_refuses_destination_link(self):
        protected = self.fixture / "protected"
        protected.write_text("untouched", encoding="utf-8")
        (self.root / BUNDLE[1]).symlink_to(protected)
        result = self.command("worker-install", "--runtime-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.root / BUNDLE[1]).is_symlink())
        self.assertEqual(protected.read_text(), "untouched")
        self.assertFalse((self.root / BUNDLE[0]).exists())
        self.assertEqual(list(self.root.glob(".worker-stage.*")), [])


class BenchmarkProtocol(unittest.TestCase):
    def test_splash_window_comes_from_model_card(self):
        bench = load_benchmark()
        card = {"id": "mac-ai-qwen4", "owned_by": "splash", "context_length": 65536}
        with patch.object(bench, "request", return_value=io.StringIO(json.dumps({"data": [card]}))) as call:
            bench.check_model("http://127.0.0.1:8084", "mac-ai-qwen4")
            call.assert_called_once_with("http://127.0.0.1:8084/v1/models", timeout=5)

    def test_llama_falls_back_to_props(self):
        bench = load_benchmark()
        card = {"id": "mac-ai-qwen4"}
        props = {"default_generation_settings": {"n_ctx": 65536}}
        responses = [io.StringIO(json.dumps(payload)) for payload in ({"data": [card]}, props)]
        with patch.object(bench, "request", side_effect=responses) as call:
            bench.check_model("http://127.0.0.1:8083", "mac-ai-qwen4")
            self.assertEqual([item.args[0] for item in call.call_args_list], [
                "http://127.0.0.1:8083/v1/models", "http://127.0.0.1:8083/props",
            ])

    def test_stream_requires_done(self):
        bench = load_benchmark()
        reply = 'data: {"choices": [{"delta": {"content": "result"}}]}\n'
        reply += 'data: {"choices": [], "usage": {"prompt_tokens": 330, "completion_tokens": 3}}\n'
        with patch.object(bench, "request", return_value=io.BytesIO(reply.encode())):
            with self.assertRaisesRegex(RuntimeError, "incomplete stream"):
                bench.stream_completion("http://127.0.0.1", "model", "prompt", 128)
        with patch.object(bench, "request", return_value=io.BytesIO((reply + "data: [DONE]\n").encode())):
            metrics, answer = bench.stream_completion("http://127.0.0.1", "model", "prompt", 128)
        self.assertEqual(answer, "result")
        self.assertEqual(metrics["prompt_tokens"], 330)


if __name__ == "__main__":
    unittest.main()
