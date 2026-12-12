#!/usr/bin/env python3
"""Compare local chat endpoints on the same synthetic repository task."""

import argparse
import ast
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import ProxyHandler, Request, build_opener


CLIENT = build_opener(ProxyHandler({}))
LEVELS = (1024, 4096, 16384, 32768, 65536, 131072, 262144, 524288, 1048576)
FAMILIES = (
    ("catalog", "transform", "records"),
    ("warehouse", "coalesce", "shipments"),
    ("reconciliation", "group", "entries"),
    ("dispatch", "partition", "routes"),
    ("reporting", "collect", "changes"),
    ("archive", "classify", "events"),
)

FIRST_FILE = """--- docs/inventory-schema.md ---
# Inventory import
Contract record: INV-SCHEMA-714A
Each CSV adapter yields dictionaries with 'sku' and 'quantity'. The SKU is a
string. Strip its leading/trailing whitespace and convert it to uppercase.
Skip blank or non-string SKUs. Quantities are signed decimal integer strings
or Python integers. Skip malformed quantities and booleans.
"""

MIDDLE_FILE = """--- tests/test_inventory_merge.py ---
# Acceptance record: INV-TESTS-892C
def test_merge_inventory():
    rows = [
        {"sku": " bolt ", "quantity": 5},
        {"sku": "BOLT", "quantity": "-2"},
        {"sku": "bolt", "quantity": "x"},
        {"sku": "washer", "quantity": "+4"},
        {"sku": " WASHER ", "quantity": -4},
        {"sku": "hex", "quantity": True},
        {"sku": "cap", "quantity": 2.5},
        {"quantity": 8},
        {},
    ]
    assert merge_inventory(rows) == {"BOLT": 3}
    assert merge_inventory([]) == {}
"""

LAST_FILE = """--- inventory/core.py ---
# Change request: INV-FIX-431E
def merge_inventory(rows):
    totals = {}
    for row in rows:
        totals[row["sku"]] = int(row["quantity"])
    return totals

--- Issue ---
Fix merge_inventory to follow the contract and acceptance example. Combine
repeated normalized SKUs, skip invalid rows, and omit SKUs whose final total
is zero. Keep the existing signature and use only the Python standard library.
Return one fenced Python block containing the replacement function. After
the block, cite the three record IDs from the provided repository and give
six one-line review notes explaining edge cases and coverage.
"""

MARKERS = ("INV-SCHEMA-714A", "INV-TESTS-892C", "INV-FIX-431E")
MIN_OUTPUT = 32


def file_record(index):
    family, verb, noun = FAMILIES[index % len(FAMILIES)]
    form = index // len(FAMILIES) % 3
    if form == 0:
        return (
            f"--- {family}/jobs/{verb}_{noun}_{index:05d}.py ---\n"
            f'"""Map pending {noun} into an ordered staging batch."""\n'
            f"def {verb}_{noun}_{index:05d}(rows, limit=64):\n"
            "    accepted = []\n"
            "    for record in rows:\n"
            "        if record.get('state') != 'pending':\n"
            "            continue\n"
            "        accepted.append((record['id'], record['updated_at']))\n"
            "    return sorted(accepted, key=lambda row: row[1])[:limit]\n"
        )
    if form == 1:
        return (
            f"--- tests/{family}/test_{verb}_{noun}_{index:05d}.py ---\n"
            f"def test_{verb}_ignores_complete_{noun}_{index:05d}(runner):\n"
            "    records = [{'id': 'fallback', 'state': 'complete', 'updated_at': 4},\n"
            "               {'id': 'active', 'state': 'pending', 'updated_at': 1}]\n"
            "    batch = runner(records, limit=10)\n"
            "    assert len(batch) == 1\n"
            "    assert batch[0] == ('active', 1)\n"
        )
    return (
        f"--- docs/{family}/{verb}-{noun}-{index:05d}.md ---\n"
        f"# {verb.capitalize()} {noun}\n"
        "The scheduler batches pending entries in oldest-update order. The "
        "worker leaves completed entries in place so they remain available "
        "to the daily audit. During a rollback, replay the last committed "
        "batch and check the staging count before enabling the publisher.\n"
    )


def fixture(record_count, nonce):
    midpoint = record_count // 2
    return "".join((
        f"Repository snapshot {nonce}\n", FIRST_FILE,
        "".join(file_record(i) for i in range(midpoint)),
        MIDDLE_FILE, "".join(file_record(i) for i in range(midpoint, record_count)), LAST_FILE,
    ))


def request(url, timeout, body=None):
    payload = json.dumps(body, separators=(",", ":")).encode() if body is not None else None
    return CLIENT.open(Request(url, payload, {"Content-Type": "application/json"}), timeout=timeout)


def api_base(value):
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise argparse.ArgumentTypeError("Use an HTTP(S) chat endpoint without credentials.")
    path = parsed.path.rstrip("/")
    for suffix in ("/v1/chat/completions", "/v1"):
        if path.endswith(suffix):
            path = path[:-len(suffix)]
            break
    if parsed.query or parsed.fragment:
        raise argparse.ArgumentTypeError("The endpoint must not contain a query or fragment.")
    return urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def token_count(value):
    match = re.fullmatch(r"([0-9]+)([kKmM]?)", value)
    if not match or int(match[1]) == 0:
        raise argparse.ArgumentTypeError("Use a positive token count such as 16K, 512K, or 1M.")
    return int(match[1]) * {"": 1, "k": 1024, "m": 1048576}[match[2].lower()]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def decode_body(model, prompt, max_tokens):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "seed": 321,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if "qwen" in model.lower():
        body["reasoning_effort"] = "off"
    return body


def configured_context(args):
    try:
        with request(args.endpoint + "/v1/models", min(10, args.request_timeout)) as response:
            card = next((item for item in json.load(response)["data"] if item.get("id") == args.model), {})
        for key in ("context_length", "max_model_len", "max_context_length"):
            value = card.get(key)
            if isinstance(value, int) and value > 0:
                return value
    except (URLError, OSError, ValueError, KeyError):
        pass
    try:
        with request(args.endpoint + "/props", min(5, args.request_timeout)) as response:
            value = json.load(response)["default_generation_settings"]["n_ctx"]
        return value if isinstance(value, int) and value > 0 else None
    except (URLError, OSError, ValueError, KeyError):
        return None


def stream(args, body, label=None):
    payload = {**body, "stream": True, "stream_options": {"include_usage": True}}
    start = time.monotonic()
    first = last = first_visible = last_progress = None
    usage, answer, finish = {}, [], None
    saw_done = False
    with request(args.endpoint + "/v1/chat/completions", args.request_timeout, payload) as response:
        for raw in response:
            line = raw.decode().strip()
            if line == "data: [DONE]":
                saw_done = True
                break
            if not line.startswith("data:"):
                continue
            event = json.loads(line[5:].lstrip())
            if event.get("error"):
                raise RuntimeError(str(event["error"]))
            usage = event.get("usage") or usage
            now = time.monotonic()
            for choice in event.get("choices", []):
                delta = choice.get("delta") or {}
                content = delta.get("content")
                reasoning = delta.get("reasoning_content") or delta.get("reasoning")
                finish = choice.get("finish_reason") or finish
                if content or reasoning:
                    first = now if first is None else first
                    last = now
                    if content:
                        first_visible = now if first_visible is None else first_visible
                        answer.append(content)
            if label and now - (last_progress or start) >= 60:
                print(f"{label}: {now - start:.0f}s elapsed", flush=True)
                last_progress = now
    tokens = usage.get("completion_tokens")
    input_tokens = usage.get("prompt_tokens")
    if not (saw_done or finish) or not isinstance(tokens, int) or not isinstance(input_tokens, int):
        raise RuntimeError("Streaming response did not report complete input/output token usage.")
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
    if isinstance(tokens, int) and tokens >= MIN_OUTPUT and first is not None and last > first:
        decode = round((tokens - 1) / (last - first), 2)
    else:
        decode = None
    return {
        "input_tokens": input_tokens,
        "output_tokens": tokens,
        "cached_input_tokens": cached,
        "ttft_s": round(first - start, 3) if first is not None else None,
        "first_visible_s": round(first_visible - start, 3) if first_visible is not None else None,
        "wall_s": round(time.monotonic() - start, 3),
        "decode_tok_s": decode,
        "finish_reason": finish,
    }, "".join(answer)


def count_prompt(args, prompt):
    body = decode_body(args.model, prompt, args.output_tokens)
    route = args.endpoint + "/v1/chat/completions/count_tokens"
    with request(route, args.request_timeout, body) as response:
        count = json.load(response)["input_tokens"]
    if not isinstance(count, int) or count <= 0:
        raise ValueError("Token counting route returned an invalid count.")
    return count


def calibrate(args):
    calibration_files = len(FAMILIES) * 3

    def probe(records):
        prompt = fixture(records, "calibration-" + secrets.token_hex(6))
        body = decode_body(args.model, prompt, 1)
        return stream(args, body)[0]["input_tokens"]

    prompts = [fixture(records, "count-only-" + secrets.token_hex(6)) for records in (0, calibration_files)]
    try:
        a, b = (count_prompt(args, prompt) for prompt in prompts)
        if b > a:
            return "chat count_tokens route", a, (b - a) / calibration_files
    except (ValueError, URLError, OSError, KeyError):
        pass
    a, b = probe(0), probe(calibration_files)
    if b <= a:
        raise RuntimeError("Calibration did not register the additional repository files.")
    return "two short usage probes, one output token each", a, (b - a) / calibration_files


def fit_request(args, calibration, target, nonce):
    method, base_size, record_size = calibration
    record_count = max(0, int((target - base_size) / record_size))
    prompt = fixture(record_count, nonce)
    if method == "chat count_tokens route":
        for _ in range(3):
            actual = count_prompt(args, prompt)
            if (target - max(24, target // 500)) <= actual <= target or record_count == 0:
                return prompt, record_count
            step = int((target - actual) / record_size)
            if step == 0:
                if actual <= target:
                    break
                step = -1
            record_count = max(0, record_count + step)
            prompt = fixture(record_count, nonce)
    return prompt, record_count


def assess(answer):
    patch = re.search(r"```(?:python|py)?\s*\n(.*?)```", answer, flags=re.DOTALL | re.IGNORECASE)
    has_function = False
    parseable = False
    if patch:
        try:
            tree = ast.parse(patch[1])
            parseable = True
            has_function = any(
                isinstance(node, ast.FunctionDef) and node.name == "merge_inventory"
                and [argument.arg for argument in node.args.args] == ["rows"]
                and not (node.args.posonlyargs or node.args.kwonlyargs or node.args.vararg or node.args.kwarg
                         or node.args.defaults)
                for node in tree.body
            )
        except (SyntaxError, ValueError, RecursionError):
            pass
    return {
        "record_ids_found": sum(marker in answer for marker in MARKERS),
        "record_ids_expected": len(MARKERS),
        "parseable_python_block": parseable,
        "required_function_signature": has_function,
    }


def write_report(path, report):
    target = path.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = target.with_suffix(target.suffix + ".tmp")
    stage.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    stage.replace(target)


def error_text(error):
    if isinstance(error, HTTPError):
        detail = error.read(4096).decode("utf-8", errors="replace").strip()
        return f"HTTP {error.code}: {detail or error.reason}"
    return str(error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", type=api_base, required=True, help="OpenAI-compatible server or chat URL")
    parser.add_argument("--model", required=True, help="local model ID served by the endpoint")
    parser.add_argument("--levels", nargs="+", metavar="TOKENS", help="nominal context tiers, separated by spaces or commas")
    parser.add_argument("--out", type=Path, required=True, help="write incremental JSON results here")
    parser.add_argument("--request-timeout", type=float, default=1200, help="HTTP read timeout in seconds (default 1200)")
    parser.add_argument("--context-limit", type=token_count, help="override the detected serving window")
    parser.add_argument("--output-tokens", type=int, default=384, help="maximum completion tokens (default 384)")
    parser.add_argument("--repeats", type=int, default=1, help="requests per tier (default 1)")
    args = parser.parse_args()
    try:
        levels = sorted({token_count(part) for value in args.levels for part in value.split(",")}) if args.levels else LEVELS
    except argparse.ArgumentTypeError as error:
        parser.error(str(error))
    if not 64 <= args.output_tokens <= 8192:
        parser.error("--output-tokens must be in 64..8192")
    if not 1 <= args.repeats <= 10 or not 0 < args.request_timeout <= 7200:
        parser.error("--repeats must be in 1..10 and --request-timeout in (0,7200]")

    context_limit = args.context_limit or configured_context(args)
    report = {
        "schema_version": 1,
        "fixture": "inventory-merge-repository-v1",
        "model": args.model,
        "started_utc": utc_now(),
        "client_settings": {
            "nominal_context_tiers_tokens": levels,
            "serving_context_limit_tokens": context_limit,
            "temperature": 0,
            "reasoning": "thinking-disabled request",
            "request_timeout_s": args.request_timeout,
            "max_output_tokens": args.output_tokens,
            "minimum_sustained_output_tokens": MIN_OUTPUT,
            "repeats_per_tier": args.repeats,
            "prompt_cache": "fresh nonce before all repository files in each request",
            "decode_metric": "output tokens after first emission divided by first-to-last emission time",
        },
        "samples": [],
    }
    write_report(args.out, report)
    try:
        calibration = calibrate(args)
    except (RuntimeError, ValueError, URLError, OSError, KeyError) as error:
        report["calibration_error"] = error_text(error)
        report["finished_utc"] = utc_now()
        write_report(args.out, report)
        print(f"Calibration failed: {report['calibration_error']}", flush=True)
        return 1
    report["calibration"] = {
        "method": calibration[0], "base_input_tokens": calibration[1],
        "input_tokens_per_file": round(calibration[2], 3),
    }
    for level in levels:
        limit = min(level, context_limit) if context_limit else level
        target = min(int(level * 0.9), limit - args.output_tokens - max(32, int(limit * 0.01)))
        common = {"level_tokens": level, "target_input_tokens": target}
        if context_limit and level > context_limit:
            report["samples"].append({**common, "status": "above_serving_context"})
        elif target < calibration[1]:
            report["samples"].append({**common, "status": "fixture_exceeds_tier"})
        else:
            for trial in range(1, args.repeats + 1):
                row = {**common, "trial": trial}
                try:
                    prompt, files = fit_request(args, calibration, target, secrets.token_hex(8))
                    row["additional_repository_files"] = files
                    metrics, answer = stream(args, decode_body(args.model, prompt, args.output_tokens), f"{level:,} tier")
                    status = "measured" if metrics["decode_tok_s"] is not None else "short_or_unmeasurable_output"
                    row.update(metrics, status=status, checks=assess(answer),
                               answer_sha256=sha256(answer.encode()).hexdigest())
                    print(f"{level:,} tier / trial {trial}: {metrics['input_tokens']:,} input, "
                          f"{metrics['output_tokens']} output, {metrics['decode_tok_s']} tok/s, "
                          f"TTFT {metrics['ttft_s']}s ({status})", flush=True)
                except (RuntimeError, ValueError, URLError, OSError, KeyError) as error:
                    row.update(status="request_failed", error=error_text(error))
                    print(f"{level:,} tier / trial {trial}: {row['error']}", flush=True)
                report["samples"].append(row)
                write_report(args.out, report)
        write_report(args.out, report)
    report["finished_utc"] = utc_now()
    write_report(args.out, report)
    return 0 if any(row["status"] == "measured" for row in report["samples"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
