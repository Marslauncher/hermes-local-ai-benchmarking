import json
import pathlib
import statistics
import subprocess
import sys
import time
import urllib.request


def read_json(base_url, endpoint, payload=None):
    request = urllib.request.Request(
        base_url + endpoint,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def check_production():
    listing = read_json("http://127.0.0.1:8084", "/v1/models")
    model = next(item for item in listing["data"] if item["id"] == "mac-ai-qwen4")
    assert model["context_length"] == 524288, model
    return {"model": model["id"], "configured_context_tokens": model["context_length"]}


def timed_stream(base_url, model, prompt):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_completion_tokens": 96,
        "temperature": 0,
        "seed": 123,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    request = urllib.request.Request(
        base_url + "/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = time.perf_counter()
    first = None
    content = []
    usage = None
    finish_reason = None
    done = False
    with urllib.request.urlopen(request, timeout=30) as response:
        assert "text/event-stream" in response.headers["Content-Type"]
        for line in response:
            if not line.startswith(b"data: "):
                continue
            event = line[6:].strip()
            if event == b"[DONE]":
                done = True
                break
            event = json.loads(event)
            usage = event.get("usage") or usage
            for choice in event["choices"]:
                delta = choice.get("delta", {}).get("content") or ""
                if delta:
                    first = first or time.perf_counter()
                    content.append(delta)
                finish_reason = choice.get("finish_reason") or finish_reason
    finished = time.perf_counter()
    assert done and first is not None and finish_reason in {"stop", "length"}
    assert usage and usage["prompt_tokens"] > 0 and usage["completion_tokens"] > 0, usage
    assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], usage
    return {
        "prompt": prompt,
        "text": "".join(content),
        "usage": usage,
        "finish_reason": finish_reason,
        "sse_done": done,
        "ttft_s": round(first - started, 5),
        "wall_s": round(finished - started, 5),
        "sse_tokens_per_s_after_first": round((usage["completion_tokens"] - 1) / (finished - first), 2),
    }


def main(output, server_pid):
    base_url = "http://127.0.0.1:18184"
    model = "exl3-llama-1b-smoke"
    health = read_json(base_url, "/health")
    listing = read_json(base_url, "/v1/models")
    assert health["status"] == "ok" and health["model"] == model and health["speculative"] == "none"
    assert {item["id"] for item in listing["data"]} == {model}
    production = check_production()
    reply = read_json(
        base_url,
        "/v1/chat/completions",
        {
            "model": model,
            "messages": [{"role": "user", "content": "What is 2 + 2? Reply with the numeral only."}],
            "max_tokens": 16,
            "temperature": 0,
        },
    )
    text = reply["choices"][0]["message"]["content"]
    assert text is not None and text.strip().rstrip(".") == "4", reply
    assert reply["usage"]["completion_tokens"] > 0, reply
    prompts = [
        "Explain how a binary search works in six numbered sentences.",
        "Write a Python function that returns the middle element of an odd-length list, and explain it briefly.",
        "List six useful test cases for a function that merges two sorted lists.",
    ]
    runs = [timed_stream(base_url, model, prompt) for prompt in prompts]
    ps_result = subprocess.run(
        ["/bin/ps", "-o", "rss=", "-p", server_pid], capture_output=True, text=True, check=True
    )
    result = {
        "health": health,
        "models": listing,
        "production_during_test": production,
        "non_streaming_completion": {"text": text, "usage": reply["usage"], "finish_reason": reply["choices"][0]["finish_reason"]},
        "streaming_runs": runs,
        "median_stream_ttft_s": statistics.median(run["ttft_s"] for run in runs),
        "median_stream_tokens_per_s_after_first": statistics.median(run["sse_tokens_per_s_after_first"] for run in runs),
        "server_rss_kib_after_requests": int(ps_result.stdout.strip()),
    }
    output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), sys.argv[2])
