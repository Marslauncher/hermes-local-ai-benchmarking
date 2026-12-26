#!/usr/bin/env python3
"""Read-only, serial OpenAI protocol probes on an already isolated loopback server."""
import argparse
import datetime as dt
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import signal
import statistics
import sys
import time

GUARD_SHA = '36bde5348c5b43f1c8d058943afe9f4f583a9361340eeb24cc30dad77d3caed4'
DEADLINE_S = 3600
CAP = 32768
TOOL = {'type': 'function', 'function': {
    'name': 'lookup_ticket', 'description': 'Look up a synthetic ticket by its integer ID.',
    'parameters': {'type': 'object', 'properties': {'ticket_id': {'type': 'integer'}},
                   'required': ['ticket_id'], 'additionalProperties': False}}}


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


# Portable copy with the verified visible-passage-v1 check embedded.
"""Bounded detector for sustained, verbatim passages in a benchmark answer."""
# One instance per choice per new response. Feed only visible Unicode text.
# A trailing anchor supplies candidate periods, never sufficient on its own.
GUARD_ID = "visible-passage-v1"
class PassageWatch:
    STRIDE = 128
    ANCHOR = 64
    MAX_PERIOD = 2048
    MIN_SPAN = 2048
    MIN_COPIES = 5
    KEEP = MAX_PERIOD * MIN_COPIES + STRIDE

    def __init__(self):
        self.event = None
        self.count = 0
        self._tail = ""
        self._pending = ""

    def feed(self, text):
        if self.event:
            return True
        if not text:
            return False
        # Evaluate on a fixed character grid even for batched SSE deltas.
        text = self._pending + text
        end = len(text) // self.STRIDE * self.STRIDE
        for offset in range(0, end, self.STRIDE):
            self._tail = (self._tail + text[offset:offset + self.STRIDE])[-self.KEEP:]
            self.count += self.STRIDE
            if self.count >= self.MIN_SPAN and self._detect():
                self._pending = ""
                return True
        self._pending = text[end:]
        return False

    def _detect(self):
        tail = self._tail
        n = len(tail)
        anchor = tail[-self.ANCHOR:]
        left = max(0, n - self.ANCHOR - min(self.MAX_PERIOD, n // self.MIN_COPIES))
        stop = n - self.ANCHOR
        while True:
            pos = tail.rfind(anchor, left, stop)
            if pos < 0:
                return False
            period = n - self.ANCHOR - pos
            stop = pos + self.ANCHOR - 1
            span = max(self.MIN_SPAN, self.MIN_COPIES * period)
            if tail[-span:-period] != tail[-span + period:]:
                continue
            unit = tail[-period:]
            # Skip padding, separator rules, and multiples of short cycles.
            if len(set(unit)) < 12 or unit in (unit + unit)[1:-1]:
                return False
            start = n - span
            while start and tail[start - 1] == tail[start - 1 + period]:
                start -= 1
            self.event = dict(rule=GUARD_ID, period_chars=period,
                              confirmed_copies=(n-start)//period,
                              detected_at_chars=self.count,
                              observed_start_zero_based=self.count-n+start)
            return True


def get_watch():
    return PassageWatch


def cases():
    for i in range(3):
        expected = '\n\n'.join(f'def price_{i}_{n}(items):\n    return sum(item.units * item.price for item in items)' for n in range(18))
        prompt = 'Replace the function prefix total_ with price_ everywhere. Return exactly the source with no markdown, commentary, or formatting changes.\n\n' + expected.replace('price_', 'total_')
        yield f'edit-{i}', prompt, expected
    yield 'tool', ('Call lookup_ticket exactly once with ticket_id equal to the integer 7412. '
                   'Return the tool call only, without prose.'), None


def payload(model, effort, prompt, tool):
    body = dict(model=model, temperature=0, stream=True, max_tokens=CAP,
                messages=[dict(role='user', content=prompt)], stream_options={'include_usage': True})
    if effort != 'default':
        body['reasoning_effort'] = effort
    if tool:
        body['tools'] = [TOOL]  # Auto choice. Never execute any call.
    return json.dumps(body, allow_nan=False).encode()


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate property')
        out[key] = value
    return out


def tool_ok(calls):
    if set(calls) != {0}:
        return False
    v = calls[0]
    if v['type'] != 'function' or not v['id'].strip() or v['name'] != 'lookup_ticket':
        return False
    try:
        arg = json.loads(v['args'], object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return False
    return arg == {'ticket_id': 7412} and type(arg['ticket_id']) is int


def count(n):
    return n if type(n) is int and n >= 0 else None


def number(n):
    return n if type(n) in (int, float) and math.isfinite(n) and n >= 0 else None


class Repetition(Exception):
    pass


def parse(stream, expected, start, watch, row):
    chunks, calls, usage, timing = [], {}, {}, {}
    first = visible = tool_first = None
    finish = None
    thought = done = False
    size = 0
    for line in stream:
        now = time.monotonic() - start
        size += len(line)
        if size > 64 * 1024**2:
            raise ValueError('oversized stream')
        if not line.startswith(b'data:'):
            continue
        block = line[5:].strip()
        if block == b'[DONE]':
            done = True
            break
        obj = json.loads(block, object_pairs_hook=unique)
        if obj.get('error'):
            raise ValueError('server stream error')
        usage.update(obj.get('usage') or {})
        timing.update(obj.get('timings') or {})
        for item in obj.get('choices', []):
            if item.get('index', 0) != 0:
                raise ValueError('extra choice')
            delta = item.get('delta') or {}
            text = delta.get('content') or ''
            thinking = bool(delta.get('reasoning_content') or delta.get('reasoning'))
            parts = delta.get('tool_calls') or []
            thought |= thinking
            if first is None and (text or thinking or parts):
                first = now
            if text:
                if visible is None:
                    visible = now
                if watch.feed(text):
                    row.update(finish_reason='repetition_guard', guard_triggered=True)
                    raise Repetition()
                chunks.append(text)
            if parts and tool_first is None:
                tool_first = now
            for part in parts:
                idx = count(part.get('index', 0))
                if idx is None:
                    raise ValueError('invalid tool sequence')
                dest = calls.setdefault(idx, dict(id='', type='', name='', args=''))
                fn = part.get('function') or {}
                if part.get('id'):
                    dest['id'] += part['id']
                if part.get('type'):
                    dest['type'] += part['type']
                dest['name'] += fn.get('name') or ''
                dest['args'] += fn.get('arguments') or ''
            finish = item.get('finish_reason') or finish
    elapsed = time.monotonic() - start
    if not done or finish not in ('tool_calls', 'length', 'stop', 'content_filter'):
        raise ValueError('incomplete protocol')
    out = count(usage.get('completion_tokens'))
    prompt = count(usage.get('prompt_tokens'))
    cached = count((usage.get('prompt_tokens_details') or {}).get('cached_tokens'))
    if cached is None:
        cached = count(timing.get('cache_n'))
    fresh = count(timing.get('prompt_n'))
    if prompt is None and fresh is not None and cached is not None:
        prompt = fresh + cached
    reason = count((usage.get('completion_tokens_details') or {}).get('reasoning_tokens'))
    # A complete tool invocation can be buffered into one final chunk.
    observed = out / (elapsed - first) if expected is not None and out and first is not None and elapsed > first else None
    text = ''.join(chunks).strip()
    passed = (text == expected and not calls and finish == 'stop') if expected is not None else (
        tool_ok(calls) and not text and finish == 'tool_calls')
    row.update(status='passed' if passed else 'failed', passed=passed, finish_reason=finish,
               exact=passed, tool_calls=len(calls), answer_present=bool(text),
               wall_s=elapsed, first_token_s=first, first_visible_s=visible, first_tool_s=tool_first,
               input_tokens=prompt, cached_tokens=cached, output_tokens=out,
               reported_reasoning_tokens=reason, reasoning_observed=thought or bool(reason),
               decode_tok_s=observed, end_to_end_tok_s=out/elapsed if out and elapsed else None,
               provider_decode_tok_s=number(timing.get('predicted_per_second')),
               provider_decode_tokens=count(timing.get('predicted_n')),
               provider_prompt_tokens=count(timing.get('prompt_n')),
               provider_prompt_ms=number(timing.get('prompt_ms')),
               provider_decode_ms=number(timing.get('predicted_ms')),
               draft_tokens=count(usage.get('draft_n', timing.get('draft_n'))),
               accepted_draft_tokens=count(usage.get('draft_n_accepted', timing.get('draft_n_accepted'))))


def deadline(*_):
    raise TimeoutError()


def probe(opts, effort, spec, Watch):
    name, prompt, expected = spec
    body = payload(opts.model, effort, prompt, expected is None)
    row = dict(case=name, started_utc=utc(), request_sha256=sha(body), status='blocked',
               passed=False, guard_triggered=False)
    headers = {'Content-Type':'application/json', 'Accept':'text/event-stream',
               'Authorization':'Bearer '+os.environ.get('PROBE_LOOPBACK_KEY', 'benchmark-loopback')}
    if opts.splash:
        headers['X-oMLX-Cache'] = 'off'
    conn = http.client.HTTPConnection('127.0.0.1', opts.port, timeout=DEADLINE_S)
    start = time.monotonic()
    signal.alarm(DEADLINE_S)
    try:
        conn.request('POST', '/v1/chat/completions', body, headers)
        with conn.getresponse() as response:
            row['http_status'] = response.status
            if response.status != 200 or response.headers.get_content_type() != 'text/event-stream':
                raise ValueError('not an SSE response')
            parse(response, expected, start, Watch(), row)
    except Repetition:
        row.update(status='failed', error_type='repetition_guard')
    except (OSError, http.client.HTTPException, ValueError, AttributeError, TypeError,
            RecursionError, OverflowError) as error:
        row['error_type'] = type(error).__name__
    finally:
        signal.alarm(0)
        conn.close()
    row.setdefault('wall_s', time.monotonic()-start)
    row['off_conflict'] = effort in ('off','none') and bool(row.get('reasoning_observed'))
    return row


def save(path, record):
    tmp = path.with_name(path.name+'.part')
    with tmp.open('x') as fp:
        json.dump(record, fp, indent=2, allow_nan=False)
        fp.write('\n')
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--port', type=int, required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--effort', choices=['off','low','medium','high','default'], default='off')
    ap.add_argument('--splash', action='store_true', help='Off as none and request no oMLX prompt caching')
    opts = ap.parse_args()
    if not (1024 <= opts.port <= 65535):
        ap.error('choose the isolated server loopback port')
    os.umask(0o077)
    signal.signal(signal.SIGALRM, deadline)
    Watch = get_watch()
    effort = 'none' if opts.splash and opts.effort == 'off' else opts.effort
    rows = []
    data = dict(version='prefix-edits-3+tool-v1', harness_sha256=sha(Path(__file__).read_bytes()),
                protocol='splash' if opts.splash else 'permalloy', mode='direct_streaming',
                requested_effort=opts.effort, wire_effort=effort if effort!='default' else None,
                guard='visible-passage-v1', timeout_s=DEADLINE_S, max_tokens=CAP, temperature=0,
                concurrency=1, started_utc=utc(), state='running', cases=rows)
    with opts.out.open('x') as f:
        json.dump(data, f)
    for spec in cases():
        row = probe(opts, effort, spec, Watch)
        rows.append(row)
        save(opts.out, data)
        if row.get('error_type') or row['off_conflict']:
            break  # never retry, continue a partial answer, or race a cancellation
    edits = [r for r in rows if r['case'].startswith('edit-')]
    rates = [r['decode_tok_s'] for r in edits if r.get('decode_tok_s')]
    complete = len(rows)==4 and all(r['status']!='blocked' and not r['guard_triggered'] and not r['off_conflict'] for r in rows)
    passed = complete and all(r['passed'] for r in rows)
    data.update(state='complete' if complete else 'interrupted', passed=passed,
                exact_edits=sum(bool(r['passed']) for r in edits),
                median_edit_decode_tok_s=statistics.median(rates) if len(rates)==3 else None,
                tool_passed=next((r['passed'] for r in rows if r['case']=='tool'), None), ended_utc=utc())
    save(opts.out, data)
    print(json.dumps({k:data[k] for k in ['state','passed','exact_edits','median_edit_decode_tok_s','tool_passed']}))
    return 0 if passed else 1 if complete else 2


if __name__=='__main__':
    raise SystemExit(main())
