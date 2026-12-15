"""Regression tests for synthetic fixture grading and local HTTP timing."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep
import unittest

from cases import CASES
from fixture_tools import Fixture, RETRY_EXAMPLES, assess_code, parse_response, response_shape


RETRY_CODE = """def decision(status, attempts, budget):
    if 200 <= status <= 299:
        return "ok"
    if status in (408, 429) or 500 <= status <= 599:
        if attempts < budget:
            return "retry"
        return "exhausted"
    return "drop"
"""


@contextmanager
def sample_backend():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"data":[{"id":"fixture-model","context_length":65536}]}')

        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            messages = request["messages"]
            user = next(item["content"] for item in messages if item["role"] == "user")
            case = next(item for item in CASES.values() if item.title in user)
            turn = sum(entry["role"] == "tool" for entry in messages)
            actions = [("inspect_fixture", {"record": key}) for key in case.evidence]
            actions.extend(("simulate_step", {"step": step}) for step in case.actions)
            if case.code:
                actions.append(("check_python", {"source": RETRY_CODE}))
            if turn < len(actions):
                tool, args = actions[turn]
                tool = next(row["function"]["name"] for row in request["tools"]
                            if row["function"]["name"].endswith(tool))
                chunks = [
                    {"tool_calls": [{"id": f"mock{turn}", "index": 0, "type": "function",
                                     "function": {"name": tool, "arguments": ""}}]},
                    {"tool_calls": [{"index": 0, "function": {"arguments": json.dumps(args)}}]},
                ]
                reason = "tool_calls"
            else:
                report = ("Completed the fixture.\n\n"
                          "\x60\x60\x60json\n" + json.dumps({"summary": "Synthetic answer.",
                                                              "checkpoints": case.expected}) + "\n\x60\x60\x60")
                chunks = [{"content": report[:8]}, {"content": report[8:]}]
                reason = "stop"
            self.send_response(200)
            if not request.get("stream"):
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                message = {"role": "assistant", "content": report if reason == "stop" else None}
                if reason == "tool_calls":
                    message["tool_calls"] = [{"id": f"mock{turn}", "type": "function",
                                              "function": {"name": tool, "arguments": json.dumps(args)}}]
                self.wfile.write(json.dumps({"id": f"mock-{turn}", "created": 1, "model": "fixture-model",
                                            "object": "chat.completion",
                                            "choices": [{"index": 0, "message": message, "finish_reason": reason}],
                                            "usage": {"prompt_tokens": 500, "completion_tokens": 20}}).encode())
                return
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for part in chunks:
                event = {"choices": [{"index": 0, "delta": part, "finish_reason": None}]}
                self.wfile.write(b"data: " + json.dumps(event).encode() + b"\n\n")
                self.wfile.flush()
                sleep(0.002)
            event = {"choices": [{"index": 0, "delta": {}, "finish_reason": reason}],
                     "usage": {"prompt_tokens": 500, "completion_tokens": 20}}
            self.wfile.write(b"data: " + json.dumps(event).encode() + b"\n\ndata: [DONE]\n\n")

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


class FleetTests(unittest.TestCase):
    def test_guarded_python_coding(self):
        self.assertEqual(assess_code(RETRY_CODE), len(RETRY_EXAMPLES))
        with self.assertRaises(ValueError):
            assess_code('def decision(status, attempts, budget):\n    return __import__("os").getcwd()\n')

    def test_order_followup_and_no_mutation(self):
        fixture = Fixture(CASES["inference_diagnostics"])
        self.assertIn("operator_followup", fixture.call("inspect_fixture", {"record": "route"}))
        self.assertNotIn("operator_followup", fixture.call("inspect_fixture", {"record": "timing"}))
        self.assertIn("error", fixture.call("simulate_step", {"step": "verify_health"}))
        self.assertEqual(fixture.state()["simulated_steps"], [])
        self.assertIn("error", fixture.call("navigate_external", {"url": "https://example.com"}))
        self.assertEqual(parse_response("not JSON"), {})

    def test_report_wrappers_and_conflicts(self):
        valid = '{"summary":"Ready","checkpoints":{"status_404":"drop"}}'
        wrapper = "## Results\n\n\x60\x60\x60json\n" + valid + "\n\x60\x60\x60\nDone."
        self.assertEqual(response_shape(valid)[1], "bare_json")
        self.assertEqual(response_shape(wrapper), (json.loads(valid), "wrapped_json"))
        extra = '{"checkpoints":{"status_404":"retry"}}'
        self.assertEqual(response_shape(wrapper + "\nCorrection:\n" + extra),
                         ({}, "ambiguous_checkpoint_objects"))
        self.assertEqual(response_shape('{"checkpoints":{"status_404":"drop","status_404":"retry"}}'),
                         ({}, "duplicate_checkpoint_keys"))
        fixture = Fixture(CASES["retry_classifier"])
        score = fixture.score('Final assessment: {"checkpoints":["drop"]}')
        self.assertEqual(score["report_shape"], "invalid_checkpoints")
        self.assertFalse(score["passed"])
        self.assertFalse(any(score["accuracy_checks"].values()))

    def test_checkpoint_vocabulary_preserves_objective_choices(self):
        positions = set()
        for case in CASES.values():
            prompt = Fixture(case).prompt(case.title)
            for key, values in case.choices.items():
                ordered = sorted(values)
                self.assertGreaterEqual(len(set(ordered)), 3)
                self.assertIn(case.expected[key], ordered)
                self.assertIn(f"- {key} = {', '.join(ordered)}", prompt)
                positions.add(ordered.index(case.expected[key]))
            for key in set(case.expected) - case.choices.keys():
                self.assertNotIn(f"- {key} =", prompt)
        self.assertGreater(len(positions), 2)
        report = Fixture(CASES["runner_incident"]).score(
            '{"checkpoints":{"job":"j17","cause":"premature_lease_expiry","retry_cap":"1"}}'
        )
        self.assertEqual(report["accuracy_checks"], {"job": False, "cause": True, "retry_cap": False})

    def test_real_http_protocol_through_mock(self):
        driver = Path(__file__).with_name("run-fleet.py")
        with TemporaryDirectory() as folder, sample_backend() as backend:
            output = Path(folder) / "result.json"
            command = [sys.executable, str(driver), "--endpoint", backend, "--model", "fixture-model",
                       "--model-revision", "synthetic", "--runtime", "mock", "--host", "Mock host",
                       "--output", str(output), "--timeout", "15"]
            trial = subprocess.run(command, capture_output=True, timeout=20)
            self.assertEqual(trial.returncode, 0, trial.stderr.decode())
            report = json.loads(output.read_text())
            self.assertEqual(set(row["case"] for row in report["results"]), set(CASES))
            self.assertEqual(report["context_tokens"], 65536)
            for row in report["results"]:
                self.assertTrue(row["passed"], row)
                self.assertEqual(row["report_shape"], "wrapped_json")
                self.assertTrue(row["decode_tok_s"] > 0)
                self.assertTrue(row["wall_s"] >= row["first_token_s"])
            self.assertNotIn("Synthetic answer.", output.read_text())
            diagnostics = Path(folder) / "private.jsonl"
            single = Path(folder) / "result-private-opt-in.json"
            command[command.index(str(output))] = str(single)
            opt_in = subprocess.run(command + ["--case", "retry_classifier", "--include-replies", str(diagnostics)],
                                    capture_output=True, timeout=15)
            self.assertEqual(opt_in.returncode, 0, opt_in.stderr.decode())
            self.assertIn("Synthetic answer.", json.loads(diagnostics.read_text())["reply"])
            self.assertNotIn("Synthetic answer.", single.read_text())
            command[command.index(backend)] = "http://192.0.2.1:1"
            denied = subprocess.run(command, capture_output=True, timeout=5)
            self.assertEqual(denied.returncode, 2)
            self.assertIn(b"loopback", denied.stderr)


if __name__ == "__main__":
    unittest.main()
