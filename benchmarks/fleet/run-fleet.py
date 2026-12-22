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
from provider_metrics import ProviderMeasurement, effort, summarize


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


CLIENT = build_opener(ProxyHandler({}), NoRedirect())
DIRECT_TEMPERATURE = 0
DIRECT_SEED = 321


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
    metadata = card.get("reasoning")
    if isinstance(metadata, dict):
        levels = metadata.get("efforts")
        options.route_reasoning = {
            "efforts": list(dict.fromkeys(level for value in levels if (level := effort(value))))
            if isinstance(levels, list) else None,
            "default": effort(metadata.get("default")),
            "thinks": metadata.get("thinks") if type(metadata.get("thinks")) is bool else None,
        }
    for field in ("context_length", "max_context_length", "max_model_len"):
        context = card.get(field)
        if type(context) is int and context > 0:
            if options.context and context != options.context:
                raise TrialBlocked("context_mismatch")
            return context, "advertised"
    return options.context, "operator-supplied" if options.context else "unavailable"


def streaming_reply(options, messages, declarations, deadline):
    body = {"model": options.model, "messages": messages, "stream": True,
            "stream_options": {"include_usage": True}, "temperature": DIRECT_TEMPERATURE,
            "seed": DIRECT_SEED, "max_tokens": options.max_output,
            "tools": [{"type": "function", "function": {**{key: tool[key] for key in ("name", "description")},
                                                         "parameters": tool["inputSchema"]}}
                      for tool in declarations]}
    if options.reasoning == "off":
        body["chat_template_kwargs"] = {"enable_thinking": False}
    if options.reasoning != "default":
        body["reasoning_effort"] = options.reasoning
    if options.thinking_budget is not None:
        body["thinking_token_budget"] = options.thinking_budget
    start = monotonic()
    measurement = ProviderMeasurement(body, start)
    pieces = []
    calls = {}
    finished = False
    finish_reason = None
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
            measurement.record(event, now)
            for choice in event.get("choices", []):
                finish_reason = choice.get("finish_reason") or finish_reason
                delta = choice.get("delta") or {}
                content = delta.get("content") or ""
                if content:
                    pieces.append(content)
                for item in delta.get("tool_calls") or []:
                    call = calls.setdefault(item.get("index", 0), {
                        "id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                    call["id"] += item.get("id") or ""
                    function = item.get("function") or {}
                    for field in ("name", "arguments"):
                        call["function"][field] += function.get(field) or ""
    if not finished:
        raise TrialBlocked("incomplete_stream")
    return {
        "content": "".join(pieces), "calls": [call for _, call in sorted(calls.items())], "finish_reason": finish_reason,
        **measurement.result(),
    }


def blocked(reason, traces):
    error = TrialBlocked(reason)
    error.measured = summarize(traces)
    return error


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
                raise blocked("output_token_limit", traces)
            answer = row["content"]
            break
        if len(row["calls"]) > 8 or any(not call["id"] for call in row["calls"]):
            raise blocked("invalid_tool_call_batch", traces)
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
        raise blocked("tool_turn_limit_or_empty_reply", traces)
    return {**fixture.score(answer), **summarize(traces), "tool_calls": len(fixture.attempts), "_reply": answer}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def finalize_reasoning(options, report):
    if not any(row.get("model_requests") for row in report["results"]):
        return
    try:
        with request(options.endpoint, "/status", timeout=min(options.timeout, 5)) as response:
            status = json.load(response)
    except (OSError, ValueError, TypeError):
        return
    if not isinstance(status, dict) or not isinstance(status.get("reasoning_effort_aliases"), dict):
        return
    aliases = {sent: actual for key, value in status["reasoning_effort_aliases"].items()
               if (sent := effort(key)) and (actual := effort(value))}
    override = effort(status.get("reasoning_effort"))
    report["reasoning_route_status"] = {"aliases": aliases, "override": override}
    for row in report["results"]:
        if row.get("reasoning_effective") is not None or not row.get("model_requests"):
            continue
        requested = row.get("reasoning_effort_sent")
        reported = row.get("reasoning_effective_reported_levels", [])
        if override:
            resolved = aliases.get(override, override)
            evidence = "server_override"
        elif requested in aliases:
            resolved = aliases[requested]
            evidence = "server_alias"
        else:
            continue
        if not reported or reported == [resolved]:
            row.update(reasoning_effective=resolved, reasoning_effective_evidence=evidence)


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
        "reasoning_requested": options.reasoning, "thinking_budget_tokens": options.thinking_budget,
        "max_output_tokens": options.max_output, "repeats": options.repeats, "results": [],
        "fixture_sha256": fixture_digest.hexdigest(), "max_turns": options.max_turns,
        "timeout_s": options.timeout,
    }
    if not options.hermes:
        report.update(temperature=DIRECT_TEMPERATURE, seed=DIRECT_SEED)
    try:
        report["context_tokens"], report["context_source"] = system_context(options)
        if caps := getattr(options, "route_reasoning", None):
            report["reasoning_advertised"] = caps
        options.resolved_context = report["context_tokens"]
        context = options.resolved_context
        if context and options.default_output and context < 40960:
            options.max_output = max(1, context // 2)
            report["max_output_tokens"] = options.max_output
        if context and options.max_output >= context:
            raise TrialBlocked("no_room_for_prompt")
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
                            "accuracy_score": None, "function_score": None,
                            "tool_calls": len(fixture.attempts)})
                row.update(getattr(error, "measured", summarize([])))
            row["wall_s"] = round(monotonic() - started, 3)
            output = row.get("output_tokens")
            row["end_to_end_tok_s"] = round(output / row["wall_s"], 2) if output is not None and row["wall_s"] else None
            report["results"].append(row)
            save(report, options.output)
            print(f"{name} #{index}: {row['status']}", flush=True)
    report["finished_utc"] = timestamp()
    report["status"] = "complete" if all(row["status"] != "blocked" for row in report["results"]) else "partial"
    finalize_reasoning(options, report)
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
    parser.add_argument("--reasoning", choices=("default", "off", "low", "medium", "high", "xhigh"), default="off")
    parser.add_argument("--thinking-budget", type=int,
                        help="Optional provider thinking-token budget per request, separate from --max-output.")
    parser.add_argument("--context", type=int)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--max-output", type=int, help="Generated tokens per call, up to 32768 by default.")
    parser.add_argument("--timeout", type=float, default=7200)
    parser.add_argument("--max-turns", type=int, default=64)
    parser.add_argument("--hermes", type=Path, help="Optional local Hermes CLI or interpreter executable.")
    parser.add_argument("--hermes-arg", action="append", default=[], help="Argument placed after the Hermes launcher.")
    parser.add_argument("--hermes-source", type=Path, help="Optional local source parent for a Python module launcher.")
    parser.add_argument("--include-replies", type=Path,
                        help="Optional private JSONL diagnostics outside this checkout, bounded per response.")
    options = parser.parse_args()
    options.default_output = options.max_output is None
    if options.default_output:
        options.max_output = 32768
    if min(options.repeats, options.max_output, options.timeout, options.max_turns, options.context or 1) <= 0:
        parser.error("Timing, token and repeat controls must be positive.")
    if options.thinking_budget is not None and options.thinking_budget < 0:
        parser.error("The thinking budget must be non-negative.")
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
