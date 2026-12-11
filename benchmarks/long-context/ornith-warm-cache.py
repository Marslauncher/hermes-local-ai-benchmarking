#!/usr/bin/env python3
"""Measure shared-prefix reuse and exact recall on a running local Ornith endpoint."""

import argparse
from datetime import datetime, timezone
import hashlib
from itertools import takewhile
import json
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


CLIENT = build_opener(ProxyHandler({}), NoRedirect())
LEVELS = (16384, 32768)
TEMPLATE = {"enable_thinking": False, "preserve_thinking": True, "tool_call_format": "xml"}
COMPONENTS = ("parser", "indexer", "validator", "scheduler", "exporter", "renderer", "fixtures", "cache")


def requests(rows, label, padding=0):
    marker_rows = (1, rows // 2, rows - 2)
    markers = [f"AUD-{hashlib.sha256(f'{label}:{row}'.encode()).hexdigest()[:8].upper()}" for row in marker_rows]
    by_row = dict(zip(marker_rows, markers))
    ledger = [f"Synthetic release ledger {label}. Use this ledger as the source of truth."]
    for row in range(rows):
        label_code = by_row.get(row, f"REC-{(row * 7919 + 12345) % 1000003:07d}")
        ledger.append(f"Record {row:06d} | {COMPONENTS[row % len(COMPONENTS)]} | batch {(row * 73) % 9917:04d} | "
                      f"audit label {label_code} | staged after acceptance tests.")
    if padding:
        ledger.append("Archive checksum vocabulary:" + " verified" * padding)

    document = "\n".join(ledger)
    record_ids = ", ".join(f"{row:06d}" for row in marker_rows)
    questions = ("Initial review: prepare the release checklist.", "Edited review: prepare the rollback checklist.")
    messages = []
    for question in questions:
        task = (f"\n\n{question} First print the three exact audit labels for records {record_ids}, in that order. "
                "Then list 20 short numbered engineering checks, one per line.")
        messages.append([{"role": "user", "content": document + task}])
    return messages, markers


def render(tokenizer, messages):
    return [tokenizer.apply_chat_template(request, tokenize=True, return_dict=False,
                                          add_generation_prompt=True, **TEMPLATE) for request in messages]


def fit_fixture(tokenizer, target, label):
    def evaluate(rows, padding=0):
        messages, markers = requests(rows, label, padding)
        rendered = render(tokenizer, messages)
        common = sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], zip(*rendered)))
        return messages, markers, rendered, common

    low, high = 8, target // 8
    while low < high:
        middle = (low + high + 1) // 2
        # Leave room for introducing the padding line after the ledger.
        if evaluate(middle)[3] <= target - 24:
            low = middle
        else:
            high = middle - 1

    padding = target - evaluate(low)[3] - 5
    for _ in range(6):
        messages, markers, rendered, common = evaluate(low, padding)
        if common == target:
            return messages, markers, rendered, common
        padding += target - common
    raise ValueError(f"Expected an exact {target:,}-token shared prefix, measured {common:,}.")


def discover_model(base):
    with CLIENT.open(base + "/v1/models", timeout=10) as response:
        model_ids = [card["id"] for card in json.load(response)["data"]]
    if "mac-ai-ornith" in model_ids:
        return "mac-ai-ornith"
    if len(model_ids) == 1:
        return model_ids[0]
    raise ValueError("Select an Ornith endpoint model ID with --model.")


def stream(base, model, messages, max_tokens, timeout):
    payload = {"model": model, "messages": messages, "temperature": 0, "top_p": 1,
               "max_tokens": max_tokens, "stream": True, "stream_options": {"include_usage": True},
               "chat_template_kwargs": TEMPLATE}
    req = Request(base + "/v1/chat/completions", json.dumps(payload).encode(), {"Content-Type": "application/json"})
    start = time.monotonic()
    first = last = None
    content, usage = [], {}
    done = False
    finish_reason = None
    reasoning = False
    with CLIENT.open(req, timeout=timeout) as response:
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data:"):
                continue
            event = line[5:].lstrip()
            if event == "[DONE]":
                done = True
                break
            event = json.loads(event)
            if event.get("error"):
                raise RuntimeError(str(event["error"]))
            usage = event.get("usage") or usage
            for choice in event.get("choices", []):
                finish_reason = choice.get("finish_reason") or finish_reason
                delta = choice.get("delta") or {}
                thought = delta.get("reasoning_content") or delta.get("reasoning")
                text = delta.get("content")
                if text or thought:
                    last = time.monotonic()
                    if first is None:
                        first = last
                    reasoning |= bool(thought)
                if text:
                    content.append(text)

    if not done or first is None or not content:
        raise RuntimeError("The stream did not return content and a terminal event.")
    input_tokens = usage.get("prompt_tokens")
    output_tokens = usage.get("completion_tokens")
    details = usage.get("prompt_tokens_details") or {}
    cached = details.get("cached_tokens", usage.get("cached_tokens"))
    if not all(isinstance(count, int) for count in (input_tokens, output_tokens, cached)):
        raise RuntimeError("The endpoint did not report input, output, and cached token counts.")
    if not 0 <= cached <= input_tokens or output_tokens < 1:
        raise RuntimeError("The endpoint reported invalid token counts.")
    return {
        "input_tokens": input_tokens, "cached_input_tokens": cached, "output_tokens": output_tokens,
        "first_token_seconds": round(first - start, 3), "request_seconds": round(time.monotonic() - start, 3),
        "decode_tokens_per_second": round((output_tokens - 1) / (last - first), 2) if last > first else None,
        "finish_reason": finish_reason, "reasoning_observed": reasoning,
    }, "".join(content)


def write(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(result, file, indent=2)
            file.write("\n")
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path, help="JSON result file")
    parser.add_argument("--arm", required=True, help="Serving arm label for the report")
    parser.add_argument("--model-path", required=True, type=Path, help="Local checkpoint with the pinned tokenizer")
    parser.add_argument("--model", help="Override the model ID discovered from /v1/models")
    parser.add_argument("--port", default=8081, type=int)
    parser.add_argument("--levels", nargs="+", type=int, choices=LEVELS, default=LEVELS)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--first-trial", type=int, default=1, help="First fixture number for a fresh-server repeat")
    parser.add_argument("--max-tokens", type=int, default=96)
    parser.add_argument("--timeout", type=int, default=600, help="Socket read timeout in seconds")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or min(args.repeats, args.first_trial, args.timeout) < 1 or args.max_tokens < 32:
        parser.error("Use a valid port, positive trial numbers and timeout, and an output cap of at least 32 tokens.")

    base = f"http://127.0.0.1:{args.port}"
    result = {"arm": args.arm, "model": "Ornith-1.5-122B-MLX-4bit", "started_utc": datetime.now(timezone.utc).isoformat(),
              "fixture": "ornith-ledger-v1", "output_cap_tokens": args.max_tokens, "samples": []}
    try:
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(args.model_path, local_files_only=True, trust_remote_code=False)
        model_id = args.model or discover_model(base)
        stream(base, model_id, [{"role": "user", "content": "Warm-up request. Name a fruit."}], 32, args.timeout)
        for level in args.levels:
            for trial in range(args.first_trial, args.first_trial + args.repeats):
                messages, markers, rendered, shared = fit_fixture(tokenizer, level, f"{level:05x}-{trial:03x}")
                prefix_bytes = json.dumps(rendered[0][:shared], separators=(",", ":")).encode()
                sample = {"shared_prefix_tokens": shared, "trial": trial,
                          "prefix_sha256": hashlib.sha256(prefix_bytes).hexdigest(), "requests": {}}
                result["samples"].append(sample)
                for name, message, ids in zip(("cold", "edited"), messages, rendered):
                    record, answer = stream(base, model_id, message, args.max_tokens, args.timeout)
                    record.update({"rendered_input_tokens": len(ids), "recall_found": sum(code in answer for code in markers),
                                   "recall_total": len(markers), "answer_sha256": hashlib.sha256(answer.encode()).hexdigest()})
                    sample["requests"][name] = record
                    write(args.result, result)
                    print(f"{args.arm} · {level:,} shared · trial {trial} {name} · {record['cached_input_tokens']:,} cached · "
                          f"{record['first_token_seconds']:.3f} s TTFT · {record['decode_tokens_per_second']} tok/s · "
                          f"recall {record['recall_found']}/{record['recall_total']}", flush=True)
    except (OSError, ValueError, KeyError, RuntimeError, ImportError) as error:
        if isinstance(error, HTTPError):
            with error:
                result["error"] = f"HTTP {error.code}: {error.read(1024).decode(errors='replace')}"
        else:
            result["error"] = str(error)
        write(args.result, result)
        print(result["error"], flush=True)
        return 1

    return 0 if all(r["input_tokens"] == r["rendered_input_tokens"] and r["recall_found"] == r["recall_total"]
                    for sample in result["samples"] for r in sample["requests"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
