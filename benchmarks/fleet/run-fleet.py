#!/usr/bin/env python3
"""Run matched, synthetic fleet cases on a local OpenAI-compatible model."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import ipaddress
import json
import os
from pathlib import Path
from subprocess import TimeoutExpired
from time import monotonic
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4

from cases import CASES
from fixture_tools import Fixture, TrialBlocked
from native_hermes import trial as native_trial


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


CLIENT = build_opener(ProxyHandler({}), NoRedirect())


def local_endpoint(text):
    url = urlsplit(text)
    try:
        is_local = ipaddress.ip_address(url.hostname).is_loopback
        port = url.port
    except (TypeError, ValueError) as error:
        raise argparse.ArgumentTypeError("Use a numeric loopback address and an explicit port.") from error
    if (not is_local or port is None or url.scheme != "http" or url.username is not None
            or url.path not in ("", "/", "/v1", "/v1/") or url.query or url.fragment):
        raise argparse.ArgumentTypeError("Use a plain HTTP loopback inference endpoint with no credentials.")
    return f"http://{url.netloc}"


def request(base, path, body=None, *, timeout=10):
    data = None if body is None else json.dumps(body).encode()
    return CLIENT.open(Request(base + path, data, {"Content-Type": "application/json"}), timeout=timeout)


def system_context(options):
    with request(options.endpoint, "/v1/models", timeout=min(options.timeout, 10)) as response:
        cards = json.load(response)["data"]
    card = next((row for row in cards if row.get("id") == options.model), None)
    if card is None:
        raise TrialBlocked("model_not_advertised")
    for field in ("context_length", "max_context_length", "max_model_len"):
        context = card.get(field)
        if type(context) is int and context > 0:
            if options.context and context != options.context:
                raise TrialBlocked("context_mismatch")
            return context, "advertised"
    return options.context, "operator-supplied" if options.context else "unavailable"


def streaming_reply(options, messages, declarations, deadline):
    body = {"model": options.model, "messages": messages, "stream": True,
            "stream_options": {"include_usage": True}, "temperature": 0,
            "seed": 321, "max_tokens": options.max_output,
            "tools": [{"type": "function", "function": {**{key: tool[key] for key in ("name", "description")},
                                                         "parameters": tool["inputSchema"]}}
                      for tool in declarations]}
    if options.reasoning == "off":
        body["chat_template_kwargs"] = {"enable_thinking": False}
    if options.reasoning != "default":
        body["reasoning_effort"] = options.reasoning
    start = monotonic()
    first = last = None
    pieces = []
    calls = {}
    usage = {}
    finished = False
    finish_reason = None
    counters = {}
    remaining = deadline - start
    if remaining <= 0:
        raise TimeoutError("The fixture ran out of its total time budget.")
    with request(options.endpoint, "/v1/chat/completions", body, timeout=remaining) as response:
        for raw in response:
            now = monotonic()
            if now > deadline:
                raise TimeoutError("The fixture ran out of its total time budget.")
            raw = raw.strip()
            if not raw.startswith(b"data: "):
                continue
            payload = raw[6:]
            if payload == b"[DONE]":
                finished = True
                break
            event = json.loads(payload)
            if "error" in event:
                raise TrialBlocked("server_stream_error")
            if isinstance(event.get("usage"), dict):
                usage.update(event["usage"])
            if isinstance(event.get("timings"), dict):
                counters.update(event["timings"])
            for choice in event.get("choices", []):
                finish_reason = choice.get("finish_reason") or finish_reason
                delta = choice.get("delta") or {}
                content = delta.get("content") or ""
                if content:
                    pieces.append(content)
                output = bool(content or delta.get("reasoning_content") or delta.get("reasoning"))
                for item in delta.get("tool_calls") or []:
                    call = calls.setdefault(item.get("index", 0), {
                        "id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                    call["id"] += item.get("id") or ""
                    function = item.get("function") or {}
                    for field in ("name", "arguments"):
                        call["function"][field] += function.get(field) or ""
                    output |= bool(function.get("arguments") or function.get("name"))
                if output:
                    if first is None:
                        first = now
                    last = now
    if not finished:
        raise TrialBlocked("incomplete_stream")
    input_count = usage.get("prompt_tokens")
    output_count = usage.get("completion_tokens")
    input_count = input_count if type(input_count) is int and input_count >= 0 else None
    output_count = output_count if type(output_count) is int and output_count >= 0 else None
    engine_ms = counters.get("predicted_ms")
    engine_n = counters.get("predicted_n")
    rate_window = last - first if first is not None and last > first else None
    fallback = rate_window is not None and output_count is not None and output_count > 1
    return {
        "content": "".join(pieces), "calls": [call for _, call in sorted(calls.items())], "finish_reason": finish_reason,
        "input_tokens": input_count, "output_tokens": output_count,
        "first_token_s": first - start if first is not None else None,
        "client_decode_window_s": rate_window if fallback else None,
        "client_decode_tokens": output_count - 1 if fallback else None,
        "engine_decode_s": engine_ms / 1000 if type(engine_ms) in (int, float) and engine_ms > 0 else None,
        "engine_decode_tokens": engine_n if type(engine_n) is int and engine_n > 0 else None,
    }


def summarize(calls):
    def total(key):
        values = [row.get(key) for row in calls]
        return sum(values) if values and all(value is not None for value in values) else None

    duration = total("client_decode_window_s")
    tokens = total("client_decode_tokens")
    engine_seconds = total("engine_decode_s")
    engine_tokens = total("engine_decode_tokens")
    first = calls[0]["first_token_s"] if calls else None
    return {
        "first_token_s": round(first, 3) if first is not None else None,
        "decode_tok_s": round(tokens / duration, 2) if duration and tokens is not None else None,
        "engine_decode_tok_s": round(engine_tokens / engine_seconds, 2)
        if engine_seconds and engine_tokens is not None else None,
        "input_tokens": total("input_tokens"), "output_tokens": total("output_tokens"),
        "model_requests": len(calls),
    }


def direct_trial(options, fixture, identifier):
    messages = [
        {"role": "system", "content": f"Fixture session {identifier}. Use only the supplied synthetic tools."},
        {"role": "user", "content": fixture.prompt(fixture.case.title)},
    ]
    traces = []
    deadline = monotonic() + options.timeout
    answer = None
    for _ in range(options.max_turns):
        row = streaming_reply(options, messages, fixture.tools(), deadline)
        traces.append(row)
        if not row["calls"]:
            if row["finish_reason"] == "length":
                raise TrialBlocked("output_token_limit")
            answer = row["content"]
            break
        if len(row["calls"]) > 8 or any(not call["id"] for call in row["calls"]):
            raise TrialBlocked("invalid_tool_call_batch")
        messages.append({"role": "assistant", "content": row["content"] or None, "tool_calls": row["calls"]})
        for call in row["calls"]:
            function = call["function"]
            try:
                args = json.loads(function["arguments"])
            except ValueError:
                args = None
            content = fixture.call(function["name"], args)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(content)})
    if not answer:
        raise TrialBlocked("tool_turn_limit_or_empty_reply")
    return {**fixture.score(answer), **summarize(traces), "tool_calls": len(fixture.attempts), "_reply": answer}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def save(report, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(path.name + ".tmp")
    scratch.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    scratch.replace(path)


def capture_reply(receipt, row, answer):
    limit = 8192
    capture = answer if len(answer) <= limit else answer[:limit // 2] + answer[-limit // 2:]
    receipt.write(json.dumps({"case": row["case"], "repeat": row["repeat"], "report_shape": row["report_shape"],
                              "reply_chars": len(answer), "truncated": len(answer) > limit,
                              "reply": capture}, ensure_ascii=True) + "\n")
    receipt.flush()


def execute(options, replies=None):
    fixture_digest = sha256()
    for name in ("cases.py", "fixture_tools.py"):
        fixture_digest.update(Path(__file__).with_name(name).read_bytes())
    report = {
        "schema_version": 1, "host": options.host, "model": options.model, "model_revision": options.model_revision,
        "runtime": options.runtime, "runtime_revision": options.runtime_revision,
        "mode": "native_hermes" if options.hermes else "fixture_http",
        "context_tokens": None, "started_utc": timestamp(), "reasoning": options.reasoning,
        "max_output_tokens": options.max_output, "repeats": options.repeats, "results": [],
        "fixture_sha256": fixture_digest.hexdigest(),
    }
    try:
        report["context_tokens"], report["context_source"] = system_context(options)
        options.resolved_context = report["context_tokens"]
    except (OSError, URLError, KeyError, TypeError, ValueError) as error:
        blocker = str(error) if isinstance(error, TrialBlocked) else type(error).__name__
        report.update({"status": "blocked", "blocker": blocker, "finished_utc": timestamp()})
        save(report, options.output)
        return 2
    save(report, options.output)
    for name in options.case or CASES:
        case = CASES[name]
        for index in range(1, options.repeats + 1):
            started = monotonic()
            fixture = Fixture(case)
            row = {"case": name, "category": case.title, "repeat": index}
            try:
                identifier = uuid4().hex
                row.update(native_trial(options, name, fixture, identifier, request, summarize)
                           if options.hermes else direct_trial(options, fixture, identifier))
                answer = row.pop("_reply")
                if replies:
                    capture_reply(replies, row, answer)
                row["status"] = "passed" if row["passed"] else "failed"
            except (OSError, URLError, KeyError, ValueError, TypeError, TimeoutExpired) as error:
                blocker = str(error) if isinstance(error, TrialBlocked) else type(error).__name__
                row.update({"status": "blocked", "passed": False, "blocker": blocker,
                            "accuracy_score": None, "function_score": None, "decode_tok_s": None,
                            "first_token_s": None, "input_tokens": None, "output_tokens": None,
                            "tool_calls": len(fixture.attempts)})
            row["wall_s"] = round(monotonic() - started, 3)
            output = row.get("output_tokens")
            row["end_to_end_tok_s"] = round(output / row["wall_s"], 2) if output is not None and row["wall_s"] else None
            report["results"].append(row)
            save(report, options.output)
            print(f"{name} #{index}: {row['status']}", flush=True)
    report["finished_utc"] = timestamp()
    report["status"] = "complete" if all(row["status"] != "blocked" for row in report["results"]) else "partial"
    save(report, options.output)
    return int(report["status"] != "complete")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, type=local_endpoint)
    for key in ("model", "model-revision", "runtime", "host"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--runtime-revision")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", action="append", choices=CASES)
    parser.add_argument("--reasoning", choices=("default", "off", "low", "medium", "high"), default="off")
    parser.add_argument("--context", type=int)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--max-output", type=int, default=1024)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--max-turns", type=int, default=12)
    parser.add_argument("--hermes", type=Path, help="Optional local Hermes CLI or interpreter executable.")
    parser.add_argument("--hermes-arg", action="append", default=[], help="Argument placed after the Hermes launcher.")
    parser.add_argument("--hermes-source", type=Path, help="Optional local source parent for a Python module launcher.")
    parser.add_argument("--include-replies", type=Path,
                        help="Optional private JSONL diagnostics outside this checkout, bounded per response.")
    options = parser.parse_args()
    if min(options.repeats, options.max_output, options.timeout, options.max_turns, options.context or 1) <= 0:
        parser.error("Timing, token and repeat controls must be positive.")
    if options.output.exists():
        parser.error("Choose a new result path for this run.")
    if options.hermes and not options.hermes.is_file():
        parser.error("The supplied Hermes executable was not found.")
    if options.include_replies is None:
        return execute(options)
    diagnostics = options.include_replies.resolve()
    repo = Path(__file__).resolve().parents[2]
    if diagnostics.is_relative_to(repo) or diagnostics == options.output.resolve():
        parser.error("Reply diagnostics must be separate from the report and outside the repository checkout.")
    diagnostics.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(diagnostics, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        parser.error("Choose a new diagnostics file.")
    with os.fdopen(descriptor, "w", encoding="utf-8") as replies:
        return execute(options, replies)


if __name__ == "__main__":
    raise SystemExit(cli())
