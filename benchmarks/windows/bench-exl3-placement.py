"""Measure the existing EXL3 fixture with RAM or unbuffered Windows PLE reads."""

import ctypes as c
from ctypes import wintypes as wt
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import time


class IoCounters(c.Structure):
    _fields_ = [(name, c.c_uint64) for name in (
        "read_operations", "write_operations", "other_operations",
        "read_bytes", "write_bytes", "other_bytes",
    )]


class PdhRaw(c.Structure):
    _fields_ = [("status", wt.DWORD), ("timestamp", wt.FILETIME),
                ("first", c.c_longlong), ("second", c.c_longlong), ("count", wt.DWORD)]


class Counters:
    def __init__(self):
        self.k32 = c.WinDLL("kernel32", use_last_error=True)
        self.k32.GetCurrentProcess.restype = wt.HANDLE
        self.k32.GetProcessIoCounters.argtypes = [wt.HANDLE, c.POINTER(IoCounters)]
        self.handle = self.k32.GetCurrentProcess()
        self.counter = wt.HANDLE()
        self.query = wt.HANDLE()
        self.pdh = c.WinDLL("pdh")
        disk_instance = os.environ.get("HERMES_PLE_DISK_INSTANCE")
        if disk_instance:
            path = rf"\PhysicalDisk({disk_instance})\Disk Read Bytes/sec"
            if (self.pdh.PdhOpenQueryW(None, 0, c.byref(self.query))
                    or self.pdh.PdhAddEnglishCounterW(self.query, c.c_wchar_p(path), 0, c.byref(self.counter))):
                raise RuntimeError("Windows could not open the selected physical-disk throughput counter")

    def poll(self):
        io = IoCounters()
        if not self.k32.GetProcessIoCounters(self.handle, c.byref(io)):
            raise c.WinError(c.get_last_error())
        result = {"process_read_bytes": io.read_bytes, "process_read_operations": io.read_operations}
        if self.counter:
            raw = PdhRaw()
            if (self.pdh.PdhCollectQueryData(self.query)
                    or self.pdh.PdhGetRawCounterValue(self.counter, None, c.byref(raw)) or raw.status not in (0, 1)):
                raise RuntimeError("Windows could not collect raw physical-disk counters")
            result["drive_read_bytes_all_processes"] = raw.first
        return result


def delta(after, before):
    return {key: after[key] - value for key, value in before.items()}


def main():
    fixture_path = Path(os.environ["HERMES_PLE_FIXTURE"])
    fixture = runpy.run_path(str(fixture_path))
    measure = Counters()
    from exllamav3.modules.row_table import RowTable

    open_table = RowTable.open
    backing = []

    def record_backing(table, *args, **kwargs):
        open_table(table, *args, **kwargs)
        backing.append({"key": table.key, "on_disk": table.on_disk,
                        "rows": table.num_rows, "store_count": len(table.stores)})

    RowTable.open = record_backing

    def run_prompt(generator, tokenizer, prompt, output):
        formatted = ("<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n"
                     f"<|im_start|>user\n{prompt}<|im_end|>\n"
                     "<|im_start|>assistant\n<think></think>")
        input_ids = tokenizer.encode(formatted, encode_special_tokens=True)
        job = fixture["Job"](
            input_ids=input_ids, max_new_tokens=output,
            stop_conditions=[tokenizer.eos_token_id, tokenizer.single_id("<|im_end|>")],
            sampler=fixture["GreedySampler"](), seed=321,
        )
        begin = measure.poll()
        start = time.perf_counter()
        first_token = first_io = final = None
        generator.enqueue(job)
        while generator.num_remaining_jobs():
            for item in generator.iterate():
                if item["stage"] != "streaming":
                    continue
                if first_token is None and ("token_ids" in item or item.get("text")):
                    first_token = time.perf_counter()
                    first_io = measure.poll()
                if item["eos"]:
                    final = item
        wall_time = time.perf_counter() - start
        end = measure.poll()
        if final is None:
            raise AssertionError("The model produced no terminal result")
        length = final["new_tokens"]
        generation_s = final["time_generate"]
        completion = final["full_completion"]
        return {
            "prompt_tokens": final["prompt_tokens"], "cached_input_tokens": final["cached_tokens"],
            "generated_tokens": length,
            "first_streamed_token_s": None if first_token is None else first_token - start,
            "prefill_s": final["time_prefill"], "wall_s": wall_time,
            "decode_tok_s": (length - 1) / generation_s if length > 1 and generation_s > 0 else None,
            "accepted_draft_tokens": final.get("accepted_draft_tokens"),
            "rejected_draft_tokens": final.get("rejected_draft_tokens"),
            "response_sha256": hashlib.sha256(completion.encode()).hexdigest(),
            "finish_reason": final.get("eos_reason"),
            "io_to_first_token": None if first_io is None else delta(first_io, begin),
            "io_after_first_token": None if first_io is None else delta(end, first_io),
        }, completion

    runner = fixture["main"]
    global_namespace = runner.__wrapped__.__globals__
    global_namespace["run_prompt"] = run_prompt
    runner()
    result_path = Path(sys.argv[sys.argv.index("--out") + 1])
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result["lookup_tables"] = backing
    result["physical_drive_counters_collected"] = bool(measure.counter)
    engram_tables = [row for row in backing if row["rows"] > 1_000_000]
    if not engram_tables or any(row["on_disk"] == result["engram_in_host_ram"] for row in engram_tables):
        raise RuntimeError("No usable n-gram backing evidence for the requested arm")
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
