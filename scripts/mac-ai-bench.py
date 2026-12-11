#!/usr/bin/env python3
"""Measure standalone inference and a two-Mac MLX cluster."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, Request, build_opener

CLIENT = build_opener(ProxyHandler({}))
MODELS = {"solo": "mac-ai-nanbeige", "pair": "mac-ai-ornith",
          "moe": "mac-ai-ornith35", "qwen4": "mac-ai-qwen4"}
WORKLOADS = {"short": 8, "medium": 65, "long": 230}
PREFILL_PROGRESS = re.compile(r": keepalive (\d+)/(\d+)")


def request(url, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    return CLIENT.open(Request(url, data, {"Content-Type": "application/json"}), timeout=timeout)


def check_model(url, model):
    with request(f"{url}/v1/models", timeout=5) as response:
        cards = json.load(response)["data"]
    card = next((card for card in cards if card.get("id") == model), {})
    context = card.get("context_length", 0)
    if card and model == MODELS["qwen4"] and not context:
        with request(f"{url}/props", timeout=5) as response:
            context = json.load(response)["default_generation_settings"]["n_ctx"]
    if context < 64000:
        raise RuntimeError(f"{url} did not advertise the expected model {model} and context.")


def stream_completion(url, model, prompt, output_tokens):
    body = {
        "model": model, "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "seed": 321, "max_tokens": output_tokens,
        "stream": True, "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if model == MODELS["qwen4"]:
        body["reasoning_effort"] = "off"
    started = time.perf_counter()
    first = last = prefill_start = prefill_end = prefill_count = None
    usage = {}
    timings = {}
    content = []
    saw_done = False
    with request(f"{url}/v1/chat/completions", body, timeout=180) as response:
        for raw in response:
            now = time.perf_counter()
            line = raw.decode().strip()
            progress = PREFILL_PROGRESS.fullmatch(line)
            if progress:
                processed, total = map(int, progress.groups())
                if processed == 0:
                    prefill_start = now
                if processed == total:
                    prefill_end, prefill_count = now, total
            if line == "data: [DONE]":
                saw_done = True
                break
            if not line.startswith("data: "):
                continue
            event = json.loads(line.removeprefix("data: "))
            usage = event.get("usage") or usage
            timings = event.get("timings") or timings
            for choice in event.get("choices", []):
                delta = choice.get("delta", {})
                if delta.get("content") or delta.get("reasoning") or delta.get("reasoning_content"):
                    if first is None:
                        first = now
                    last = now
                    content.append(delta.get("content") or "")
    if not saw_done or first is None or not usage.get("completion_tokens"):
        raise RuntimeError("An incomplete stream cannot be used as a benchmark sample.")
    decode_seconds = last - first
    prefill_tps = None
    if prefill_start is not None and prefill_end is not None and prefill_end > prefill_start:
        prefill_tps = round(prefill_count / (prefill_end - prefill_start), 2)
    metrics = {
        "prompt_tokens": usage["prompt_tokens"],
        "cached_prompt_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        "completion_tokens": usage["completion_tokens"],
        "first_token_seconds": round(first - started, 3),
        "request_seconds": round(time.perf_counter() - started, 3),
        "prefill_tokens_per_second": prefill_tps,
        "decode_tokens_per_second": round((usage["completion_tokens"] - 1) / decode_seconds, 2)
        if decode_seconds > 0 else None,
    }
    if prefill_count is not None:
        metrics["measured_prefill_tokens"] = prefill_count
    if timings:
        metrics["server_timings"] = timings
        if prefill_tps is None and timings.get("prompt_per_second"):
            metrics["prefill_tokens_per_second"] = round(timings["prompt_per_second"], 2)
    return metrics, "".join(content)


def synthetic_code(repetitions):
    return "\n".join(
        f"def compute_case_{index:04d}(values):\n"
        "    total = sum(value for value in values if value >= 0)\n"
        "    return {'count': len(values), 'positive_total': total}\n"
        for index in range(repetitions)
    )


def put_json(path, data):
    if path is not None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n")
        temporary.replace(path)


def benchmark(url, model, output, repeats):
    check_model(url, model)
    stamp = datetime.now(timezone.utc).isoformat()
    result = {"model": model, "started_utc": stamp, "workloads": {}}
    stream_completion(url, model, "Reply with just OK.", 8)
    for name, size in WORKLOADS.items():
        samples = []
        for repeat in range(repeats):
            # A unique label before the synthetic repository prevents prefix reuse.
            prompt = (
                f"Benchmark input {secrets.token_hex(12)}. Here is a synthetic Python repository.\n"
                f"```python\n{synthetic_code(size)}\n```\n"
                "For each of the first 30 functions, write one numbered sentence describing what it does. "
                "Keep writing one sentence per function until you have all 30."
            )
            metrics, _ = stream_completion(url, model, prompt, 128)
            metrics["reliable_decode_sample"] = metrics["completion_tokens"] >= 32
            samples.append(metrics)
            print(f"{model} {name} {repeat + 1}/{repeats}: "
                  f"{metrics['prompt_tokens']} input, {metrics['completion_tokens']} output, "
                  f"first token {metrics['first_token_seconds']} s, "
                  f"prefill {metrics['prefill_tokens_per_second']} tok/s, "
                  f"decode {metrics['decode_tokens_per_second']} tok/s", file=sys.stderr, flush=True)
        keys = ("prompt_tokens", "first_token_seconds", "request_seconds",
                "prefill_tokens_per_second", "decode_tokens_per_second")
        medians = {}
        for key in keys:
            values = [sample[key] for sample in samples if sample[key] is not None and
                      (key != "decode_tokens_per_second" or sample["reliable_decode_sample"])]
            medians[key] = round(statistics.median(values), 3) if values else None
        result["workloads"][name] = {"samples": samples, "medians": medians}
        put_json(output, result)

    # A known value before the long body checks that the long prefill can still be read.
    needle = "RECALL-" + secrets.token_hex(6).upper()
    prompt = (
        f"The deployment identifier is {needle}. Remember it.\n"
        f"{synthetic_code(WORKLOADS['long'])}\n"
        "What is the deployment identifier stated before the source code? Return just the identifier."
    )
    metrics, answer = stream_completion(url, model, prompt, 48)
    result["long_context_recall"] = {"passed": needle in answer, "prompt_tokens": metrics["prompt_tokens"]}
    put_json(output, result)
    if not result["long_context_recall"]["passed"]:
        raise RuntimeError("The model did not retrieve the identifier from the long prompt.")
    return result


def rdma_rank():
    import mlx.core as mx

    group = mx.distributed.init(backend="jaccl", strict=True)
    rank = group.rank()
    if group.size() != 2:
        raise RuntimeError("Expected two JACCL ranks.")
    options = {"group": group, "stream": mx.cpu}
    one = mx.array(1)
    barrier = lambda: mx.distributed.all_sum(one, **options).item()
    if barrier() != 2:
        raise RuntimeError("JACCL barrier has an incorrect result.")

    def transfer(buffer, sender):
        if rank == sender:
            return mx.distributed.send(buffer, 1 - sender, **options)
        return mx.distributed.recv_like(buffer, sender, **options)

    buffer = mx.full((4096,), 119, dtype=mx.uint8, stream=mx.cpu)
    mx.eval(buffer)
    for _ in range(4):
        mx.eval(transfer(buffer, 0))
        mx.eval(transfer(buffer, 1))
    barrier()
    start = time.perf_counter()
    for _ in range(40):
        mx.eval(transfer(buffer, 0))
        mx.eval(transfer(buffer, 1))
    barrier()
    rtt_us = 1e6 * (time.perf_counter() - start) / 40

    size = 8 * 1024**2
    buffer = mx.full((size,), 119, dtype=mx.uint8, stream=mx.cpu)
    mx.eval(buffer)
    measurements = {}
    for sender in (0, 1):
        sample = transfer(buffer, sender)
        mx.eval(sample)
        if rank != sender and not (sample == 119).all().item():
            raise RuntimeError("RDMA payload did not match.")
        barrier()
        start = time.perf_counter()
        for _ in range(24):
            mx.eval(transfer(buffer, sender))
        barrier()
        seconds = time.perf_counter() - start
        label = "rank0_to_rank1" if sender == 0 else "rank1_to_rank0"
        measurements[label] = round(size * 24 / seconds / 1e9, 3)
    if rank == 0:
        print("RDMA_RESULT " + json.dumps({
            "transport": "JACCL RDMA", "message_bytes": size, "messages_per_direction": 24,
            "round_trip_4_KiB_microseconds": round(rtt_us, 2),
            "decimal_GB_per_second": measurements,
        }), flush=True)
    print(f"RDMA_OK_RANK_{rank}", flush=True)


def shell_status(script, arguments, env, logfile, timeout):
    with logfile.open("w") as log:
        child = subprocess.Popen(["/bin/bash", str(script), *arguments], env=env,
                                 stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            status = child.wait(timeout=timeout)
        finally:
            stop_group(child)
    if status:
        raise RuntimeError(f"{arguments[0]} exited {status}. See {logfile}.")


def stop_group(child):
    if child.poll() is not None:
        return
    for signum, grace in ((signal.SIGINT, 10), (signal.SIGTERM, 5), (signal.SIGKILL, 5)):
        try:
            os.killpg(child.pid, signum)
            child.wait(timeout=grace)
            return
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            continue
    raise RuntimeError(f"Temporary test process group {child.pid} did not stop.")


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def test_server(script, mode, option, env, logfile):
    alias = MODELS[mode]
    port = free_port()
    env = {**env, f"MAC_AI_{mode.upper()}_PORT": str(port), "MAC_AI_HARNESS_PORT": str(port)}
    args = ["serve", mode] + ([option] if option else [])
    url = f"http://127.0.0.1:{port}"
    with logfile.open("w") as log:
        child = subprocess.Popen(["/bin/bash", str(script), *args], env=env,
                                 stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                if child.poll() is not None:
                    raise RuntimeError(f"MLX launcher exited {child.returncode}. See {logfile}.")
                try:
                    check_model(url, alias)
                    break
                except OSError:
                    time.sleep(1)
            else:
                raise TimeoutError(f"The server did not start. See {logfile}.")
            yield url, env
        finally:
            stop_group(child)


def test_far_context(url, model):
    needle = "INVENTORY-" + secrets.token_hex(8).upper()
    prompt = (f"The audit code is {needle}.\n{synthetic_code(1470)}\n"
              "What was the audit code in the first line? Reply with the exact code.")
    metrics, answer = stream_completion(url, model, prompt, 48)
    if metrics["prompt_tokens"] < 50000 or needle not in answer:
        raise RuntimeError(f"The extended context check failed at {metrics['prompt_tokens']} input tokens.")
    return metrics


def test_speculative_decode(url, option):
    with request(f"{url}/metrics") as response:
        samples = dict(line.split() for line in response.read().decode().splitlines()
                       if line.startswith("llamacpp:spec_decode_num_") and "{" not in line)
    try:
        drafted = int(float(samples["llamacpp:spec_decode_num_draft_tokens_total"]))
        accepted = int(float(samples["llamacpp:spec_decode_num_accepted_tokens_total"]))
    except KeyError as error:
        raise RuntimeError("The server did not expose its speculative-decoding counters.") from error
    if option == "mtp-on" and not 0 < accepted <= drafted:
        raise RuntimeError("The MTP server recorded no accepted speculative tokens.")
    if option == "mtp-off" and (drafted or accepted):
        raise RuntimeError("The MTP control unexpectedly drafted tokens.")
    return {"drafted_tokens": drafted, "accepted_tokens": accepted,
            "acceptance_fraction": round(accepted / drafted, 4) if drafted else None}


def test_coding_task(script, mode, profile, env, directory):
    directory.mkdir()
    (directory / "inventory.py").write_text(
        'def stock_totals(lines):\n'
        '    totals = {}\n'
        '    for line in lines:\n'
        '        sku, quantity = line.split(",")\n'
        '        totals[sku] = int(quantity)\n'
        '    return totals\n', encoding="utf-8")
    tests = (
        'import unittest\nfrom inventory import stock_totals\n\n'
        'class StockTests(unittest.TestCase):\n'
        '    def test_repeated_and_normalized(self):\n'
        '        self.assertEqual(stock_totals([" A01,2", "a01, 3", "B07,-1"]), '
        '{"A01": 5, "B07": -1})\n'
    )
    test_file = directory / "test_inventory.py"
    test_file.write_text(tests, encoding="utf-8")
    prompt = (
        "Fix stock_totals in inventory.py. Each input is a comma-separated SKU and integer quantity. "
        "Normalize SKUs by stripping outer whitespace and uppercasing them. Sum repeated SKUs. "
        "Ignore blank lines, empty SKUs, malformed rows with the wrong number of fields, and invalid integers. "
        "Keep signed quantities, the existing function signature, and the test file. "
        "Use tools to edit the implementation in this working directory and run python3 -m unittest -v. "
        "Report the changes and test result. Work within this fixture and do not use the network."
    )
    log = directory.parent / f"{directory.name}.log"
    shell_status(script, ["hermes-primary", mode, "--profile", profile, "--", "chat",
                           "--cli", "--oneshot", "--in", str(directory), "-t", "file,terminal",
                           "--format", "stream-json", "-q", prompt], env, log, 900)
    if test_file.read_text(encoding="utf-8") != tests:
        raise RuntimeError("The coding agent modified the supplied test fixture.")
    result = subprocess.run([sys.executable, "-m", "unittest", "-v"], cwd=directory,
                            text=True, capture_output=True, timeout=15)
    if result.returncode:
        raise RuntimeError(f"The edited code did not pass the fixture tests. See {log}.")
    acceptance = (
        'from inventory import stock_totals\n'
        'assert stock_totals([]) == {}\n'
        'assert stock_totals(["\u0020", "bad", ",4", "x,invalid", "x,4,9", "x,+4", "X,-4", "y,-2"]) '
        '== {"X": 0, "Y": -2}\n'
    )
    result = subprocess.run([sys.executable, "-c", acceptance], cwd=directory,
                            text=True, capture_output=True, timeout=15)
    if result.returncode:
        raise RuntimeError(f"The edited code failed independent acceptance cases. See {log}.")
    return {"visible_tests": "passed", "independent_acceptance": "passed"}


def mac_memory():
    result = {}
    for key, args in {
        "memory_pressure": ["/usr/bin/memory_pressure", "-Q"],
        "swap": ["/usr/sbin/sysctl", "-n", "vm.swapusage"],
    }.items():
        sample = subprocess.run(args, text=True, capture_output=True, timeout=10)
        if sample.returncode == 0:
            result[key] = sample.stdout.strip().splitlines()[-1]
    return result


def suite(script, target, directory, repeats):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    summary = {"target": target, "created_utc": datetime.now(timezone.utc).isoformat(), "checks": {}}
    output = directory / "summary.json"

    def check(name, operation):
        started = time.monotonic()
        print(f"Running {name}", file=sys.stderr, flush=True)
        try:
            detail = operation()
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            result = {"status": "failed", "error": str(error)}
            print(f"{name}: {error}", file=sys.stderr, flush=True)
        else:
            result = {"status": "passed", **(detail or {})}
        result["seconds"] = round(time.monotonic() - started, 2)
        summary["checks"][name] = result
        put_json(output, summary)
        return result["status"] == "passed"

    base_env = dict(os.environ)
    # Avoid using any live Hermes identity or starting its messaging gateways.
    with tempfile.TemporaryDirectory(prefix="mac-ai-suite-hermes-", ignore_cleanup_errors=True) as hermes_home:
        base_env["HERMES_HOME"] = hermes_home
        if target == "pair":
            def test_rdma():
                log = directory / "rdma.log"
                shell_status(script, ["rdma-probe"], base_env, log, 140)
                text = log.read_text()
                entry = re.search(r"RDMA_RESULT ({.*})", text)
                if entry is None or not all(f"RDMA_OK_RANK_{rank}" in text for rank in (0, 1)):
                    raise RuntimeError("Both ranks did not finish the bandwidth test.")
                return json.loads(entry[1])
            if not check("rdma", test_rdma):
                return 1
        variants = {
            "pair": (("pipeline", "pair", "pipeline"), ("tensor", "pair", "tensor")),
            "solo": (("solo", "solo", None),),
            "moe-all": (("dense-baseline", "solo", None), ("ornith35", "moe", None),
                        ("qwen4-mtp-off", "qwen4", "mtp-off"), ("qwen4-mtp-on", "qwen4", "mtp-on")),
        }[target]
        selection = os.environ.get("MAC_AI_MOE_VARIANTS") if target == "moe-all" else None
        if selection:
            selected = set(selection.split(","))
            if selected - {label for label, _, _ in variants}:
                raise ValueError("Unknown MAC_AI_MOE_VARIANTS value.")
            variants = tuple(row for row in variants if row[0] in selected)
        for label, mode, option in variants:
            def run_model():
                memory_before = mac_memory() if target == "moe-all" else None
                with test_server(script, mode, option, base_env, directory / f"{label}-server.log") as (url, env):
                    check(f"{label}-api", lambda: shell_status(
                        script, ["smoke", mode], env, directory / f"{label}-api.log", 540))
                    check(f"{label}-throughput", lambda: {
                        "report": f"{label}-throughput.json",
                        "long_context_recall": benchmark(
                            url, MODELS[mode], directory / f"{label}-throughput.json", repeats
                        )["long_context_recall"],
                    })
                    if target == "moe-all" and mode != "solo":
                        check(f"{label}-extended-context", lambda: test_far_context(url, MODELS[mode]))
                    if mode == "qwen4":
                        check(f"{label}-speculation", lambda: test_speculative_decode(url, option))
                    profile = f"mac-ai-test-{label}"
                    configured = check(f"{label}-hermes-setup", lambda: shell_status(
                        script, ["hermes-setup", mode, profile], env, directory / f"{label}-hermes-setup.log", 120))
                    if configured:
                        check(f"{label}-hermes", lambda: shell_status(
                            script, ["hermes-smoke", mode, "--profile", profile],
                            env, directory / f"{label}-hermes.log", 900))
                        if target == "moe-all":
                            check(f"{label}-coding", lambda: test_coding_task(
                                script, mode, profile, env, directory / f"{label}-coding"))
                    if memory_before is not None:
                        return {"memory_before": memory_before, "memory_after": mac_memory()}
            check(f"{label}-server", run_model)
    print(f"Report: {output}", file=sys.stderr)
    return int(any(item["status"] == "failed" for item in summary["checks"].values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("rdma-rank", help="Run only under the two-rank MLX launcher")
    server = commands.add_parser("benchmark", help="Measure a running loopback MLX server")
    server.add_argument("url")
    server.add_argument("model", choices=MODELS.values())
    server.add_argument("report", nargs="?", type=Path)
    series = commands.add_parser("suite", help="Start temporary local servers and run all checks")
    series.add_argument("mode", choices=("solo", "pair", "moe-all"))
    series.add_argument("script", type=Path)
    series.add_argument("result_dir", type=Path)
    args = parser.parse_args()
    if args.command == "rdma-rank":
        rdma_rank()
        return 0
    repeats = int(os.environ.get("MAC_AI_BENCH_REPEATS", "3"))
    if not 1 <= repeats <= 10:
        parser.error("MAC_AI_BENCH_REPEATS must be between 1 and 10")
    if args.command == "benchmark":
        result = benchmark(args.url, args.model, args.report, repeats)
        if args.report is None:
            print(json.dumps(result, indent=2))
        return 0
    return suite(args.script.resolve(), args.mode, args.result_dir, repeats)


if __name__ == "__main__":
    raise SystemExit(main())
