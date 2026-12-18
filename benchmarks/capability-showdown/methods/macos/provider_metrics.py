"""Measure generated output across compatible provider responses without retaining text."""


EFFORTS = frozenset(("none", "off", "minimal", "low", "medium", "high", "xhigh", "max", "ultra"))


def effort(value):
    if isinstance(value, str) and value in EFFORTS:
        return "off" if value == "none" else value
    return None


def count(value):
    return value if type(value) is int and value >= 0 else None


def reported_reasoning_tokens(usage):
    values = set()
    for field in ("completion_tokens_details", "output_tokens_details"):
        details = usage.get(field)
        if isinstance(details, dict) and (value := count(details.get("reasoning_tokens"))) is not None:
            values.add(value)
    if (value := count(usage.get("reasoning_tokens"))) is not None:
        values.add(value)
    return next(iter(values)) if len(values) == 1 else None


def present_text(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return any(isinstance(part, dict) and part.get("type") in ("text", "output_text")
                   and present_text(part.get("text")) for part in value)
    return False


def tool_delta(piece):
    function = piece.get("function_call") or {}
    if function.get("name") or function.get("arguments"):
        return True
    for tool in piece.get("tool_calls") or ():
        function = tool.get("function") or {}
        if function.get("name") or function.get("arguments"):
            return True
    return False


class ProviderMeasurement:
    def __init__(self, body, started):
        self.started = started
        self.first_generated = None
        self.last_generated = None
        self.first_visible = None
        self.usage = {}
        self.timings = {}
        self.seen_output = False
        self.reasoning_channel_exposed = False
        self.reasoning_channel_observed = False
        self.reported_efforts = set()
        reasoning = body.get("reasoning")
        self.effort_sent = effort(body.get("reasoning_effort"))
        if self.effort_sent is None and isinstance(reasoning, dict):
            self.effort_sent = effort(reasoning.get("effort"))
        self.thinking_budget_sent = count(body.get("thinking_token_budget"))

    def record(self, event, arrived, *, stream=True):
        if isinstance(event.get("usage"), dict):
            for key, value in event["usage"].items():
                if isinstance(value, dict) and isinstance(self.usage.get(key), dict):
                    self.usage[key].update(value)
                elif value is not None:
                    self.usage[key] = value
        if isinstance(event.get("timings"), dict):
            self.timings.update(event["timings"])
        for metadata in (event, event.get("metadata"), event.get("timings")):
            if isinstance(metadata, dict) and (actual := effort(metadata.get("effective_reasoning_effort"))):
                self.reported_efforts.add(actual)
        for choice in event.get("choices") or ():
            piece = choice.get("delta" if stream else "message") or {}
            visible = present_text(piece.get("content"))
            reasoning_fields = ("reasoning_content", "reasoning")
            exposed = any(key in piece for key in reasoning_fields)
            reasoning = any(present_text(piece.get(key)) for key in reasoning_fields)
            text_delta = piece.get("content")
            generated = (bool(text_delta) or reasoning or tool_delta(piece))
            self.reasoning_channel_exposed |= exposed
            self.reasoning_channel_observed |= reasoning
            self.seen_output |= generated or exposed
            if stream and visible and self.first_visible is None:
                self.first_visible = arrived
            if stream and generated:
                if self.first_generated is None:
                    self.first_generated = arrived
                self.last_generated = arrived

    def result(self):
        first = self.first_generated
        last = self.last_generated
        output = count(self.usage.get("completion_tokens"))
        duration = last - first if first is not None and last > first else None
        timed = duration is not None and output is not None and output > 1
        engine_ms = self.timings.get("predicted_ms")
        engine_n = self.timings.get("predicted_n")
        return {
            "started": self.started,
            "first_token_s": first - self.started if first is not None else None,
            "first_visible_at": self.first_visible,
            "client_decode_window_s": duration if timed else None,
            "client_decode_tokens": output - 1 if timed else None,
            "input_tokens": count(self.usage.get("prompt_tokens")),
            "output_tokens": output,
            "reasoning_tokens": reported_reasoning_tokens(self.usage),
            "reasoning_channel_exposed": self.reasoning_channel_exposed if self.seen_output else None,
            "reasoning_channel_observed": self.reasoning_channel_observed if self.seen_output else None,
            "reasoning_effort_sent": self.effort_sent,
            "thinking_budget_sent": self.thinking_budget_sent,
            "reasoning_effective": next(iter(self.reported_efforts)) if len(self.reported_efforts) == 1 else None,
            "engine_decode_s": engine_ms / 1000 if type(engine_ms) in (int, float) and engine_ms > 0 else None,
            "engine_decode_tokens": engine_n if type(engine_n) is int and engine_n > 0 else None,
        }


def summarize(calls):
    def total(key):
        values = [row.get(key) for row in calls]
        return sum(values) if values and all(value is not None for value in values) else None

    def common(key):
        values = {row.get(key) for row in calls}
        return next(iter(values)) if len(values) == 1 else None

    def observed(key):
        states = {row.get(key) for row in calls}
        if True in states:
            return True
        return False if states == {False} else None

    duration = total("client_decode_window_s")
    tokens = total("client_decode_tokens")
    engine_seconds = total("engine_decode_s")
    engine_tokens = total("engine_decode_tokens")
    initial = min(calls, key=lambda row: row["started"]) if calls else None
    first = initial["first_token_s"] if initial else None
    visible = min((row["first_visible_at"] for row in calls if row["first_visible_at"] is not None), default=None)
    sent_levels = sorted({row["reasoning_effort_sent"] for row in calls if row["reasoning_effort_sent"] is not None})
    reported_levels = sorted({row["reasoning_effective"] for row in calls if row["reasoning_effective"] is not None})
    effective = common("reasoning_effective")
    return {
        "first_token_s": round(first, 3) if first is not None else None,
        "first_visible_token_s": round(visible - initial["started"], 3) if visible is not None else None,
        "decode_tok_s": round(tokens / duration, 2) if duration and tokens is not None else None,
        "engine_decode_tok_s": round(engine_tokens / engine_seconds, 2)
        if engine_seconds and engine_tokens is not None else None,
        "input_tokens": total("input_tokens"), "output_tokens": total("output_tokens"),
        "model_requests": len(calls),
        "reasoning_tokens": total("reasoning_tokens"),
        "reasoning_token_reports": sum(row["reasoning_tokens"] is not None for row in calls),
        "reasoning_channel_exposed": observed("reasoning_channel_exposed"),
        "reasoning_channel_observed": observed("reasoning_channel_observed"),
        "reasoning_effort_sent": common("reasoning_effort_sent"),
        "reasoning_effort_sent_levels": sent_levels,
        "reasoning_effective": effective,
        "reasoning_effective_reported_levels": reported_levels,
        "reasoning_effective_evidence": "provider_response" if effective is not None else None,
        "thinking_budget_sent_tokens": common("thinking_budget_sent"),
    }
