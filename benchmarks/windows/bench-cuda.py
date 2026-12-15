#!/usr/bin/env python3
"""Run matched GGUF controls on a single, idle Windows CUDA workstation."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import runpy
import socket
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
ALIAS = "mac-ai-qwen4"
MIN_LOADED_RAM_MIB = 10240
FIXTURE_DIGESTS = {
    "public-shared-code.py": "995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83",
    "public-repo-context.py": "97bb4ee622192e49abd819c340d40feb3445c12e3d737da83cf99a513c881ba5",
    "public-context-ledger.py": "8865a718292a35f73e8a1574c45cf3d80499a40626d6eaea9a34d96d25cc4167",
}
for fixture, digest in FIXTURE_DIGESTS.items():
    if hashlib.sha256((ROOT / fixture).read_bytes()).hexdigest() != digest:
        raise RuntimeError(f"Public fixture failed its pinned digest: {fixture}")
FIXTURES = runpy.run_path(str(ROOT / "public-shared-code.py"))
SYNTHETIC_CODE = FIXTURES["synthetic_code"]
RUN_SHARED = FIXTURES["stream_completion"]
REPO = ROOT / "public-repo-context.py"
LEDGER = runpy.run_path(str(ROOT / "public-context-ledger.py"))


def now():
    return datetime.now(timezone.utc).isoformat()


def gpu():
    output = subprocess.check_output([
        "nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free,utilization.gpu",
        "--format=csv,noheader,nounits",
    ], text=True, timeout=10)
    rows = [line.split(",") for line in output.strip().splitlines()]
    if len(rows) != 1:
        raise RuntimeError("This comparison requires one visible NVIDIA GPU.")
    name, driver, total, free, activity = (value.strip() for value in rows[0])
    return {"gpu": name, "driver": driver, "total_mib": int(total), "free_mib": int(free),
            "gpu_utilization_pct": int(activity)}


def free_ram_mib():
    result = subprocess.check_output([
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024",
    ], text=True, timeout=15)
    return round(float(result.strip()))


def admit(cache_mib):
    selected = gpu()
    selected["free_ram_mib"] = free_ram_mib()
    if "RTX 3090" not in selected["gpu"]:
        raise RuntimeError(f"Expected RTX 3090: {selected}")
    required_vram = max(8500, 6144 + cache_mib)
    if selected["free_mib"] < required_vram or selected["free_ram_mib"] < 32768 or selected["gpu_utilization_pct"] > 20:
        raise RuntimeError(f"Insufficient idle GPU/host memory for matched Q4_K_M tests: {selected}")
    return selected


def write(path, body):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def request(endpoint, tail, body=None, timeout=8):
    with FIXTURES["request"](endpoint + tail, body, timeout=timeout) as response:
        return json.load(response)


@contextmanager
def server(weights, context, logs, cache_mib, cpu_expert_layers):
    executable = Path((ROOT / "runtime.ready").read_text(encoding="ascii").strip())
    devices = subprocess.run([str(executable), "--list-devices"], text=True, capture_output=True, timeout=30)
    if devices.returncode or "CUDA" not in devices.stdout + devices.stderr or "RTX 3090" not in devices.stdout + devices.stderr:
        raise RuntimeError("Portable llama.cpp did not identify the RTX 3090 CUDA backend.")
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        port = reserve.getsockname()[1]
    endpoint = f"http://127.0.0.1:{port}"
    flags = ["--host", "127.0.0.1", "--port", str(port), "--alias", ALIAS, "--ctx-size", str(context),
             "--parallel", "1", "--jinja", "--flash-attn", "on", "-ctk", "q8_0", "-ctv", "q8_0",
             "--device", "CUDA0", "-ngl", "all", "--fit", "on", "--fit-target", "2048",
             "-ot", "per_layer_token_embd=CPU",
             "-b", "512", "-ub", "256", "--no-webui"]
    if cpu_expert_layers:
        flags.extend(["--n-cpu-moe", str(cpu_expert_layers), "--load-mode", "none", "--lazy-mode", "off"])
    elif cache_mib:
        flags.append("--cpu-moe")
        flags.extend(["--moe-cache-mib", str(cache_mib), "--load-mode", "none", "--lazy-mode", "off"])
    else:
        flags.extend(["--cpu-moe", "--load-mode", "mmap", "--lazy-mode", "on"])
    with logs.open("w", encoding="utf-8") as log:
        # Use the documented host-scheduled cache route for reliable SM86 prefill.
        env = dict(os.environ, LLAMA_MOE_CACHE_IN_GRAPH="0")
        process = subprocess.Popen([str(executable), "-m", str(weights), *flags], cwd=executable.parent,
                                   env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"Benchmark server exited with code {process.returncode} during startup.")
                try:
                    model = request(endpoint, "/v1/models", timeout=3)["data"][0]["id"]
                    observed = request(endpoint, "/props", timeout=3)["default_generation_settings"]["n_ctx"]
                    if model == ALIAS and observed == context:
                        break
                except (OSError, KeyError, ValueError, IndexError):
                    pass
                time.sleep(2)
            else:
                raise RuntimeError("Benchmark server timed out before model and context became ready.")
            yield endpoint
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=30)


def shared(endpoint, report, path, short_only=False):
    RUN_SHARED(endpoint, ALIAS, "Reply with just OK.", 8)
    for name, size in FIXTURES["WORKLOADS"].items():
        if short_only and name != "short":
            continue
        row = {"samples": []}
        report["shared_code"]["workloads"][name] = row
        for repeat in range(3):
            prompt = (
                f"Benchmark input {name}-{repeat}-cuda-dec14. Here is a synthetic Python repository.\n"
                f"```python\n{SYNTHETIC_CODE(size)}\n```\n"
                "For each of the first 30 functions, write one numbered sentence describing what it does. "
                "Keep writing one sentence per function until you have all 30."
            )
            sample, answer = RUN_SHARED(endpoint, ALIAS, prompt, 128)
            sample["visible_output"] = bool(answer.strip())
            sample["reliable_decode_sample"] = sample["completion_tokens"] >= 32
            row["samples"].append(sample)
            print(f"{name} {repeat + 1}/3 | {sample['prompt_tokens']} input | "
                  f"{sample['decode_tokens_per_second']} tok/s | {sample['first_token_seconds']}s TTFT", flush=True)
            write(path, report)
        keys = ("prompt_tokens", "first_token_seconds", "request_seconds", "prefill_tokens_per_second",
                "decode_tokens_per_second")
        row["medians"] = {}
        for key in keys:
            values = [sample[key] for sample in row["samples"] if sample[key] is not None and
                      (key != "decode_tokens_per_second" or sample["reliable_decode_sample"])]
            row["medians"][key] = round(statistics.median(values), 3) if values else None
        row["host_free_mib_after_tier"] = free_ram_mib()
        write(path, report)
        if row["host_free_mib_after_tier"] < MIN_LOADED_RAM_MIB:
            raise RuntimeError("Host headroom fell during inference; remaining measurements were deferred.")
    if short_only:
        return
    needle = "RECALL-E71D20DBFA84"
    prompt = (f"The deployment identifier is {needle}. Remember it.\n"
              f"{SYNTHETIC_CODE(FIXTURES['WORKLOADS']['long'])}\n"
              "What is the deployment identifier stated before the source code? Return just the identifier.")
    metrics, answer = RUN_SHARED(endpoint, ALIAS, prompt, 48)
    report["shared_code"]["long_context_recall"] = {"passed": needle in answer,
                                                    "prompt_tokens": metrics["prompt_tokens"]}


def tool_round_trip(endpoint):
    tool = {"type": "function", "function": {
        "name": "lookup_stock", "description": "Look up a synthetic inventory row by SKU.",
        "parameters": {"type": "object", "properties": {"sku": {"type": "string"}}, "required": ["sku"]},
    }}
    messages = [{"role": "user", "content": "Use lookup_stock to check item SAMPLE-042. State its quantity."}]
    payload = {"model": ALIAS, "messages": messages, "tools": [tool], "temperature": 0, "max_tokens": 128,
               "chat_template_kwargs": {"enable_thinking": False}, "reasoning_effort": "off"}
    first = request(endpoint, "/v1/chat/completions", payload, timeout=90)["choices"][0]["message"]
    calls = first.get("tool_calls") or []
    if len(calls) != 1:
        return {"name_and_arguments_valid": False, "correct_final": False}
    call = calls[0]
    function = call["function"]
    if function["name"] != "lookup_stock" or json.loads(function["arguments"]) != {"sku": "SAMPLE-042"}:
        return {"name_and_arguments_valid": False, "correct_final": False}
    messages.extend([first, {"role": "tool", "tool_call_id": call["id"], "content": '{"quantity": 2718}'}])
    final = request(endpoint, "/v1/chat/completions", payload, timeout=90)["choices"][0]["message"]
    content = (final.get("content") or "").replace(",", "")
    return {"name_and_arguments_valid": True, "correct_final": "2718" in content and not final.get("tool_calls")}


def ledger(endpoint, context):
    target = int(context * 0.95)
    records = [LEDGER["record"](index) for index in range(target // 30)]
    count = len(records) // 2
    for _ in range(5):
        body, expected = LEDGER["prompt"](records, count, f"cuda-dec14-{context}")
        text = body["messages"][0]["content"]
        # Reserve room for the server's chat prompt template and requested completion.
        observed = len(request(endpoint, "/tokenize", {"content": text}, timeout=60)["tokens"])
        if abs(observed - target) <= max(80, target // 200):
            break
        count = max(16, min(len(records), int(count * target / observed)))
    else:
        raise RuntimeError(f"Ledger calibration could not reach {target} raw input tokens.")
    cold = LEDGER["stream"](endpoint, body, expected, "cold ledger")
    edited, expected = LEDGER["prompt"](records, count, f"cuda-dec14-{context}", followup=True)
    warm = LEDGER["stream"](endpoint, edited, expected, "warm ledger")
    return {"cold": cold, "warm": warm}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=int, default=65536, choices=(16384, 65536, 131072))
    parser.add_argument("--arm", choices=("qwen", "selfforge"), required=True)
    parser.add_argument("--quick", action="store_true", help="measure shared-code and tool calls before long-context work")
    parser.add_argument("--short-only", action="store_true", help="limit the quick smoke to short shared-code and typed tool calls")
    parser.add_argument("--moe-cache-mib", type=int, choices=(0, 8192, 12288), default=8192)
    parser.add_argument("--cpu-expert-layers", type=int, choices=(0, 18, 22, 26, 30), default=0)
    parser.add_argument("--native-repeats", type=int, choices=(0, 1, 3), default=0)
    args = parser.parse_args()
    if args.cpu_expert_layers and args.moe_cache_mib:
        parser.error("Use partial resident experts or cache for a measured arm.")
    model = (ROOT / f"{args.arm}.ready").read_text(encoding="ascii").strip()
    directory = ROOT / f"{args.arm}-{args.context}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    directory.mkdir()
    path = directory / "comparison.json"
    report = {"arm": args.arm, "started_at": now(), "status": "starting", "context_limit": args.context,
              "quick": args.quick, "short_only": args.short_only, "moe_cache_mib": args.moe_cache_mib,
              "moe_cache_in_graph": False,
              "cpu_expert_layers": args.cpu_expert_layers or "all",
              "both_weight_sets_ready_at_start": (ROOT / "weights.ready").is_file(),
              "shared_code": {"workloads": {}}, "runtime": "llama.cpp b13265 CUDA 12.4"}
    try:
        if args.arm == "selfforge":
            other_lane = ROOT / "external-exl3-running"
            deadline = time.monotonic() + 2400
            while other_lane.is_file():
                if time.monotonic() >= deadline:
                    raise RuntimeError("EXL3 still owns the CUDA benchmark slot.")
                time.sleep(5)
        report["before"] = admit(args.moe_cache_mib)
        write(path, report)
        with server(ROOT / "weights" / model, args.context, directory / "server.log", args.moe_cache_mib,
                    args.cpu_expert_layers) as endpoint:
            report["loaded_gpu"] = gpu()
            report["loaded_free_ram_mib"] = free_ram_mib()
            if report["loaded_gpu"]["free_mib"] < 2048 or report["loaded_free_ram_mib"] < MIN_LOADED_RAM_MIB:
                raise RuntimeError("Server loaded without sufficient headroom for measurements.")
            shared(endpoint, report, path, args.short_only)
            report["tool_round_trip"] = tool_round_trip(endpoint)
            write(path, report)
            report["status"] = "complete"
            if not args.quick:
                levels = ["3K", "10K"]
                if args.context >= 65536:
                    levels.append("64K")
                if args.context >= 131072:
                    levels.append("128K")
                output = directory / "repository.json"
                run = subprocess.run([
                    sys.executable, str(REPO), "--endpoint", endpoint, "--model", ALIAS,
                    "--levels", *levels, "--out", str(output), "--repeats", "3", "--request-timeout", "420",
                ], timeout=3000)
                report["repository_status"] = run.returncode
                try:
                    report["ledger"] = ledger(endpoint, args.context)
                except (OSError, RuntimeError, ValueError, KeyError) as error:
                    report["ledger_error"] = str(error)
                if run.returncode != 0:
                    report["status"] = "repository check incomplete"
            if args.native_repeats:
                report["native_hermes"] = []
                native = runpy.run_path(str(ROOT / "native-hermes.py"))
                for trial in native["native_trials"](endpoint, ALIAS, args.context, directory, args.native_repeats):
                    report["native_hermes"].append(trial)
                    print(f"Hermes {trial['fixture']} {trial['repeat']}: {trial['passed']} in {trial['wall_s']}s", flush=True)
                    write(path, report)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as error:
        report["status"] = "blocked"
        report["error"] = str(error)
        print(report["error"], flush=True)
    finally:
        report["finished_at"] = now()
        report["after"] = gpu()
        write(path, report)
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
