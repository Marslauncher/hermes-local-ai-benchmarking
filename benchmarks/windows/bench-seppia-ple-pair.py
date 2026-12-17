"""Measure matched Windows PLE placement and prefill/decode I/O."""

import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import statistics
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, ProxyHandler, build_opener


class RawCounter(ctypes.Structure):
    _fields_ = [
        ("status", wintypes.DWORD), ("timestamp", wintypes.FILETIME),
        ("first", ctypes.c_int64), ("second", ctypes.c_int64),
        ("multiple", wintypes.DWORD),
    ]


class ProcessIo(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in (
        "reads", "writes", "other_ops", "bytes_read", "bytes_written", "other_bytes")]


def validate(status):
    if status:
        raise OSError(f"Windows counter status 0x{status & 0xffffffff:08x}")


class DiskCounters:
    def __init__(self, disk):
        library = ctypes.WinDLL("pdh")
        self.handle = wintypes.HANDLE()
        library.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_size_t,
                                          ctypes.POINTER(wintypes.HANDLE)]
        library.PdhAddEnglishCounterW.argtypes = [
            wintypes.HANDLE, wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(wintypes.HANDLE)]
        library.PdhCollectQueryData.argtypes = [wintypes.HANDLE]
        library.PdhGetRawCounterValue.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(RawCounter)]
        library.PdhCloseQuery.argtypes = [wintypes.HANDLE]
        validate(library.PdhOpenQueryW(None, 0, ctypes.byref(self.handle)))
        self.library = library
        self.handles = {}
        try:
            for key, name in (("physical_bytes", "Disk Read Bytes/sec"),
                              ("physical_reads", "Disk Reads/sec")):
                counter = wintypes.HANDLE()
                path = rf"\PhysicalDisk({disk})\{name}"
                validate(library.PdhAddEnglishCounterW(self.handle, path, 0, ctypes.byref(counter)))
                self.handles[key] = counter
            self.snapshot()
        except OSError:
            self.close()
            raise

    def snapshot(self):
        validate(self.library.PdhCollectQueryData(self.handle))
        totals = {}
        for key, handle in self.handles.items():
            raw = RawCounter()
            validate(self.library.PdhGetRawCounterValue(handle, None, ctypes.byref(raw)))
            if raw.status not in (0, 1):
                validate(raw.status)
            totals[key] = raw.first
        return totals

    def close(self):
        self.library.PdhCloseQuery(self.handle)


CLIENT = build_opener(ProxyHandler({}))
USAGE = {"include_usage": True}
CONTEXT = 16384
OUTPUT = 192


def synthetic_prompt(repeat):
    rows = []
    nodes = ("north", "south", "east", "west", "central", "edge")
    actions = ("drain", "wait", "verify", "retry", "reconcile", "sync")
    for index in range(105):
        rows.append(
            f"job-{index:03d} / {nodes[(7 * index + repeat) % 6]} / "
            f"{actions[(11 * index + 2 * repeat) % 6]} / "
            f"{(1297 * index + repeat * 409) % 9973} / receipt-{index * 83 + repeat:06d}"
        )
    return (
        f"Fixture {('amber', 'birch', 'cedar')[repeat]}-179.\n"
        "You are writing plain fictional operational logs. Continue the ledger by writing "
        "50 new rows, one per line, using the same slash-separated format and continuing "
        "job numbers from 105. Invent values that differ between rows. Output only the new "
        "rows. Do not use tools, code fences or prose.\n\n"
        + "\n".join(rows)
    )


def sample(process, disk):
    result = ProcessIo()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetProcessIoCounters.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessIo)]
    kernel.GetProcessIoCounters.restype = wintypes.BOOL
    if not kernel.GetProcessIoCounters(int(process._handle), ctypes.byref(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    return {"process_bytes": result.bytes_read, "process_reads": result.reads, **disk.snapshot()}


def delta(before, after):
    totals = {key: after[key] - amount for key, amount in before.items()}
    if min(totals.values()) < 0:
        raise RuntimeError("Read counters moved backward")
    return totals


def measure(url, process, disk, repeat):
    prompt = synthetic_prompt(repeat)
    payload = {"model": "seppia-ple-benchmark", "messages": [{"role": "user", "content": prompt}],
               "max_tokens": OUTPUT, "temperature": 0, "top_p": 1, "seed": 42,
               "stream": True, "stream_options": USAGE, "thinking": False,
               "chat_template_kwargs": {"enable_thinking": False}}
    request = Request(url + "/v1/chat/completions", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    baseline = disk.snapshot()
    time.sleep(0.4)
    idle = delta(baseline, disk.snapshot())
    first = first_counts = usage = None
    words = []
    finish = None
    before = sample(process, disk)
    begin = time.perf_counter()
    with CLIENT.open(request, timeout=90) as response:
        for line in response:
            if not line.startswith(b"data: "):
                continue
            body = line[6:].strip()
            if body == b"[DONE]":
                break
            item = json.loads(body)
            if item.get("error"):
                raise RuntimeError("Server returned an SSE error")
            usage = item.get("usage") or usage
            for choice in item.get("choices", []):
                content = choice.get("delta", {}).get("content")
                if content:
                    if first is None:
                        first = time.perf_counter()
                        first_counts = sample(process, disk)
                    words.append(content)
                finish = choice.get("finish_reason") or finish
    completed = time.perf_counter()
    after = sample(process, disk)
    if first_counts is None or not usage or not finish:
        raise RuntimeError("SSE response missing text, completion usage, or a final status")
    text = "".join(words)
    output = usage["completion_tokens"]
    return {"repeat": repeat + 1, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "output_sha256": hashlib.sha256(text.encode()).hexdigest(), "usage": usage,
            "finish": finish, "ttft_s": round(first - begin, 6),
            "client_decode_tok_s": round(max(0, output - 1) / (completed - first), 4),
            "wall_s": round(completed - begin, 6), "idle_physical_400ms": idle,
            "to_first_visible_token": delta(before, first_counts),
            "after_first_visible_token": delta(first_counts, after)}


def wait_ready(url, process):
    limit = time.monotonic() + 90
    while time.monotonic() < limit:
        if process.poll() is not None:
            raise RuntimeError(f"Seppia exited before admission ({process.returncode})")
        try:
            with CLIENT.open(url + "/v1/models", timeout=1.25) as response:
                if json.load(response)["data"][0]["id"] == "seppia-ple-benchmark":
                    return
        except (OSError, URLError, IndexError, KeyError):
            pass
        time.sleep(0.5)
    raise TimeoutError("Seppia did not advertise the matched route")


def hash_file(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def arm(args, mode, disk):
    dir_path = args.output / mode
    dir_path.mkdir()
    output = {"requested_ple_io": mode, "requested_cache": "off", "samples": []}
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        port = server.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    common = ["serve", str(args.model), "--host", "127.0.0.1", "--port", str(port),
              "--model-id", "seppia-ple-benchmark", "--device", "0", "--ctx", str(CONTEXT),
              "--vram-budget", "22gb", "--quant", "kv=int8", "--embed-host", "on",
              "--vision", "off", "--kv-disk", "off", "--kv-host-budget", "off",
              "--drafter", "none", "--qcache-dir", str(args.output / "qcache"),
              "--ple-io", mode, "--ple-cache", "off"]
    env = {key: val for key, val in os.environ.items() if not key.upper().startswith("SEPPIA_")}
    env["PATH"] = os.pathsep.join((str(args.bin.parent), env["PATH"]))
    log_out, log_err = dir_path / "stdout.private.log", dir_path / "stderr.private.log"
    with log_out.open("wb") as stdout, log_err.open("wb") as stderr:
        process = subprocess.Popen([str(args.bin), *common], cwd=args.bin.parent, env=env,
                                   stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
        try:
            wait_ready(url, process)
            print(f"{mode} route admitted", flush=True)
            for index in range(3):
                row = measure(url, process, disk, index)
                output["samples"].append(row)
                print(f"{mode} repeat {index + 1}: {row['client_decode_tok_s']} tok/s", flush=True)
        except (RuntimeError, OSError, ValueError) as error:
            output["error"] = str(error)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)
    with socket.socket() as probe:
        probe.settimeout(0.25)
        output["listener_closed"] = probe.connect_ex(("127.0.0.1", port)) != 0
    keep = re.compile(r"PLE|unbuffered|fp8|drafter|embed|vram|\[seppia:perf\]", re.I)
    selected = []
    for log in (log_out, log_err):
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if keep.search(line):
                selected.append(
                    re.sub(r"(?i)[A-Z]:[\\/]+Users[\\/].*?[\\/]HermesBench[\\/]",
                           "[benchmark]/", line)
                )
    (dir_path / "placement.txt").write_text("\n".join(selected) + "\n", encoding="utf-8")
    output["placement_lines"] = [
        line for line in selected if re.search(r"unbuffered|PLE io=|pinned host|kv fp8", line, re.I)
    ]
    perf = re.compile(r"kv_format=(\S+).*?reused=(\d+) prefilled=(\d+) generated=(\d+).*?"
                      r"prefill=([\d.]+)s decode=([\d.]+)s.*?vram=([\d.]+)")
    for row, match in zip(output["samples"], (perf.search(line) for line in selected if perf.search(line))):
        kv, reused, prefill, tokens, prefill_s, decode_s, vram = match.groups()
        row["engine_timing"] = {"kv": kv, "reused": int(reused), "prefilled": int(prefill),
                                "generated": int(tokens), "prefill_s": float(prefill_s),
                                "decode_s": float(decode_s), "vram_gib": float(vram),
                                "decode_tok_s": round(int(tokens) / float(decode_s), 4)}
    timings = [row.get("engine_timing") for row in output["samples"]]
    if timings and all(timings):
        output["median_engine_decode_tok_s"] = statistics.median(t["decode_tok_s"] for t in timings)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("bin", "model", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--disk", required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    disk = DiskCounters(args.disk)
    try:
        arms = []
        for mode in ("ram", "direct"):
            arms.append(arm(args, mode, disk))
            if not arms[-1]["listener_closed"]:
                raise RuntimeError("Prior private listener remains active")
            time.sleep(1)
    finally:
        disk.close()
    report = {"context_tokens": CONTEXT, "max_output_tokens": OUTPUT, "draft": "none",
              "host_and_disk_kv": "off", "requested_kv": "int8", "physical_disk": args.disk,
              "runtime_sha256": hash_file(args.bin), "arms": arms}
    report["matching_output_hashes"] = sum(
        one["output_sha256"] == two["output_sha256"]
        for one, two in zip(*(arm["samples"] for arm in arms))
    )
    (args.output / "receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
