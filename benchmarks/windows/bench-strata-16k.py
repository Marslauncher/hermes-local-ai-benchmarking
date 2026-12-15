#!/usr/bin/env python3
"""Run the shared-code fixture, cold recall and typed tool check through Strata."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import statistics
import sys
import time

FIXTURE = "995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83"
MODEL = "qwen4-35b-a3b-liqdmetal-4kxl"
ENDPOINT = "http://127.0.0.1:18453"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=(MODEL, "qwen4-35b-a3b-compact"))
    parser.add_argument("--output", type=Path, required=True)
    ns = parser.parse_args()
    model = ns.model
    import os
    fixture = Path(os.environ["LOCALAPPDATA"]) / "HermesBench" / "cuda-dec14" / "public-shared-code.py"
    if hashlib.sha256(fixture.read_bytes()).hexdigest() != FIXTURE:
        raise ValueError("The public shared-code fixture has an unexpected SHA-256")
    public = runpy.run_path(str(fixture))
    public["MODELS"]["qwen4"] = model
    stream = public["stream_completion"]
    synthetic_code = public["synthetic_code"]

    def json_request(tail, body=None):
        started = time.perf_counter()
        with public["request"](ENDPOINT + tail, body, timeout=180) as response:
            result = json.load(response)
        return result, round(time.perf_counter() - started, 3)

    cards, _ = json_request("/v1/models")
    card = next((x for x in cards["data"] if x["id"] == model), None)
    if not card or card["context_length"] != 16384:
        raise RuntimeError("Expected the pinned Strata model and a verified 16,384-token slot")
    if ns.output.exists():
        raise FileExistsError(ns.output)
    result = {
        "started_utc": datetime.now(timezone.utc).isoformat(), "model": model,
        "context_tokens": card["context_length"], "fixture_sha256": FIXTURE,
        "temperature": 0, "seed": 321, "output_limit": 128,
        "shared_code": {"workloads": {}},
    }
    workloads = result["shared_code"]["workloads"]
    stream(ENDPOINT, model, "Reply with just OK.", 8)
    for name, size in public["WORKLOADS"].items():
        row = {"samples": []}
        workloads[name] = row
        for repeat in range(3):
            prompt = (
                f"Benchmark input {name}-{repeat}-cuda-dec14. Here is a synthetic Python repository.\n"
                f"```python\n{synthetic_code(size)}\n```\n"
                "For each of the first 30 functions, write one numbered sentence describing what it does. "
                "Keep writing one sentence per function until you have all 30."
            )
            metrics, content = stream(ENDPOINT, model, prompt, 128)
            metrics["visible_output"] = bool(content.strip())
            metrics["reliable_decode_sample"] = metrics["completion_tokens"] >= 32
            row["samples"].append(metrics)
            print(f"{name} {repeat + 1}/3: {metrics['prompt_tokens']} input, "
                  f"{metrics['cached_prompt_tokens']} cached, {metrics['completion_tokens']} output, "
                  f"TTFT {metrics['first_token_seconds']} s, decode {metrics['decode_tokens_per_second']} tok/s",
                  flush=True)
            public["put_json"](ns.output, result)
        row["medians"] = {}
        for key in ("prompt_tokens", "cached_prompt_tokens", "completion_tokens", "first_token_seconds",
                    "request_seconds", "prefill_tokens_per_second", "decode_tokens_per_second"):
            values = [sample[key] for sample in row["samples"] if sample[key] is not None and
                      (key != "decode_tokens_per_second" or sample["reliable_decode_sample"])]
            row["medians"][key] = round(statistics.median(values), 3) if values else None
        public["put_json"](ns.output, result)

    needle = "RECALL-E71D20DBFA84"
    prompt = (f"The deployment identifier is {needle}. Remember it.\n"
              f"{synthetic_code(public['WORKLOADS']['long'])}\n"
              "What is the deployment identifier stated before the source code? Return just the identifier.")
    metrics, answer = stream(ENDPOINT, model, prompt, 48)
    result["shared_code"]["long_context_recall"] = {
        **metrics, "passed": needle in answer, "exact_only": needle == answer.strip(),
    }
    public["put_json"](ns.output, result)

    tool = {"type": "function", "function": {
        "name": "lookup_stock", "description": "Look up a synthetic inventory row by SKU.",
        "parameters": {"type": "object", "properties": {"sku": {"type": "string"}}, "required": ["sku"]},
    }}
    messages = [{"role": "user", "content": "Use lookup_stock to check item SAMPLE-042. State its quantity."}]
    params = {
        "model": model, "messages": messages, "tools": [tool], "temperature": 0, "max_tokens": 128,
        "chat_template_kwargs": {"enable_thinking": False}, "reasoning_effort": "off",
    }
    first, first_s = json_request("/v1/chat/completions", params)
    assistant = first["choices"][0]["message"]
    calls = assistant.get("tool_calls") or []
    valid = (len(calls) == 1 and calls[0].get("type") == "function" and
             calls[0]["function"]["name"] == "lookup_stock" and
             json.loads(calls[0]["function"]["arguments"]) == {"sku": "SAMPLE-042"})
    tool_result = {"name_and_arguments_valid": valid, "correct_final": False, "first_wall_s": first_s,
                   "first_usage": first.get("usage")}
    if valid:
        messages.extend([assistant, {"role": "tool", "tool_call_id": calls[0]["id"], "content": '{"quantity": 2718}'}])
        final, final_s = json_request("/v1/chat/completions", params)
        message = final["choices"][0]["message"]
        tool_result.update({
            "correct_final": "2718" in (message.get("content") or "").replace(",", "") and not message.get("tool_calls"),
            "final_wall_s": final_s, "final_usage": final.get("usage"),
        })
    result["tool_round_trip"] = tool_result
    result["finished_utc"] = datetime.now(timezone.utc).isoformat()
    public["put_json"](ns.output, result)
    print(json.dumps({"recall": result["shared_code"]["long_context_recall"]["exact_only"],
                      "tool_round_trip": tool_result}), flush=True)
    if not result["shared_code"]["long_context_recall"]["exact_only"] or not tool_result["correct_final"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
