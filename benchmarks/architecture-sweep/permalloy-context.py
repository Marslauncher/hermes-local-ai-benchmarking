#!/usr/bin/env python3
"""Serial loopback Permalloy long-context test. Python 3 standard library.

A controller owns the selected executable, memory guard, port and server.
Test the same ledger twice with six distinct required mappings on each pass.
Use the same server and id_slot, no answer replay or forced cache operations.
No generated text, source prompts, addresses or file paths are persisted.

Timing definitions:
  provider_decode_tok_s   Permalloy predicted_per_second (includes stop if present)
  decode_tok_s            completion_tokens / (wall_s - first_token_s)
  stream_decode_tok_s     (completion_tokens - 1) / (last_delta_s - first_token_s)
  edit_decode_tok_s       estimated from first to last visible edit delta and
                          re-tokenized reference length, only for an exact edit
SSE deltas can contain multiple tokens. Only the provider sees token boundaries.
"""
import argparse
import bisect
import contextlib
import datetime
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import signal
import sys
import time

RUNTIME = '1f271380469ae04d461389d03a1b9ee9104951c8'
MODEL = '5b8788d17dd22efd7ba0b78c05ac2d02ce35a121'
DEADLINE = 3600
CONTEXTS = (65536, 131072, 262144, 524288)
# BEGIN original visible-passage-v1/stream_guard.py, SHA-256
# 18ca9214c836b995faf5d8dd4437770175df9fa2c3304f15d09bdacb22229fbd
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
# END original visible-passage-v1


class Problem(Exception):
    """Only literal diagnostics and numeric status, never server error bodies."""


def require(ok, reason):
    if not ok:
        raise Problem(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def encoded(body):
    return json.dumps(body, separators=(',', ':'), allow_nan=False).encode()


def save(out, result):
    temp = out / 'metrics.tmp'
    temp.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    temp.replace(out / 'metrics.json')


def parse_base(value):
    found = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})', value)
    require(found and 1024 <= int(found[1]) <= 65535, 'invalid_loopback_base')
    return int(found[1])


@contextlib.contextmanager
def request(port, route, data=None, timeout=180):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        conn.request('GET' if data is None else 'POST', route, data,
                     {'Content-Type': 'application/json', 'Connection': 'close'})
        with conn.getresponse() as response:
            require(response.status == 200, 'http_' + str(response.status))
            yield response
    finally:
        conn.close()


def tokenizer(port):
    def count(text, special=False):
        data = encoded({'content': text, 'parse_special': special})
        with request(port, '/tokenize', data) as response:
            ids = json.loads(response.read(16 * 1024 * 1024))['tokens']
            require(isinstance(ids, list) and all(type(i) is int and i >= 0 for i in ids),
                    'tokenizer_protocol')
            return len(ids)
    return count


def scaffolding(count, effort):
    # Mirror independent encode() calls of chat.zig Renderer.render with one
    # user message, no extra system message, tools, images or assistant history.
    special = ['<|im_start|>system\n', '<|im_end|>\n', '<|im_start|>user\n',
               '<|im_end|>\n', '<|im_start|>assistant\n', '<think>']
    if effort == 'off':
        special.append('</think>')
    return sum(count(s, True) for s in special) + count(f'Reasoning effort is set to {effort}.')


# Exact ledger rows from benchmarks/long-context/splash-context-bench.py.
FEATURES = ('parser', 'indexer', 'validator', 'scheduler', 'exporter', 'renderer', 'cache', 'fixtures')
VERBS = ('normalize', 'archive', 'inspect', 'validate', 'publish', 'summarize', 'verify', 'reconcile')


def code(index):
    return f'K{(index * 7919 + 12345) % 1000003:06d}Z'


def record(index):
    return (f'Item {index:06d}: component {FEATURES[index % len(FEATURES)]}; '
            f'action {VERBS[index // 7 % len(VERBS)]}; verified code {code(index)}; '
            f'review batch {(index * 73) % 9917:04d}; milestone {(index * 127) % 787:03d}.\n')


def task(n, turn):
    indices = [1 + turn] + [j * n // 5 + turn for j in range(1, 5)] + [n - 4 + 2 * turn]
    # Same 18-function edit as the short benchmark. No model code is executed.
    edit = '\n\n'.join(f'def price_{turn}_{j}(items):\n    return sum(item.units * item.price for item in items)'
                       for j in range(18))
    requested = ', '.join(f'{i:06d}' for i in indices)
    suffix = (f'\nFrom the project ledger, return the verified codes for these six item IDs: {requested}.\n'
              'Write six lines in that order, each containing the six-digit item ID, an equals sign, '
              'and its verified code. No spaces, bullets, headings or commentary.\n'
              'On the next line write EDIT alone. Starting on the following line, copy the Python '
              'source below exactly, replacing the function prefix total_ with price_ everywhere. '
              'Preserve indentation and blank lines. No markdown or other text.\n\n'
              + edit.replace('price_', 'total_'))
    return suffix, indices, edit


def fit(count, ctx, effort):
    overhead = scaffolding(count, effort)
    n, target = ctx // 40, ctx * 949 // 1000
    for _ in range(7):
        ledger = 'Synthetic project ledger\n' + ''.join(record(i) for i in range(n))
        jobs = [task(n, turn) for turn in range(2)]
        prompts = [ledger + job[0] for job in jobs]
        counts = [count(prompt) + overhead for prompt in prompts]
        if all(94 * ctx <= 100 * size <= 95 * ctx for size in counts):
            require(len({code(i) for _, ids, _ in jobs for i in ids}) == 12, 'needle_collision')
            # Same maximum on both turns. Leave space for one terminal token.
            cap = min(32768, ctx - max(counts) - 1)
            require(cap >= 1024, 'insufficient_output_room')
            turns = []
            for prompt, size, (_, indices, edit) in zip(prompts, counts, jobs):
                edit_count = count(edit)
                require(edit_count >= 256, 'short_edit_fixture')
                turns.append((prompt, size, indices, edit, edit_count))
            return n, digest(ledger.encode()), overhead, cap, turns
        n = round(n * target / max(counts))
        require(24 <= n <= ctx // 8, 'unexpected_token_density')
    raise Problem('input_fit_failed')


def score(answer, indices, edit):
    # An item is earned only once, only with its own verified code. Conflicting
    # or duplicate rows invalidate that item. Report formatting separately.
    text = answer.strip()
    matches = re.findall(r'(?m)^[ \t]*(\d{6})[ \t]*=[ \t]*([^\s]+)[ \t]*$', text)
    pairs = [(f'{i:06d}', code(i)) for i in indices]
    passed = [[v for k, v in matches if k == key] == [value] for key, value in pairs]
    required = '\n'.join(k + '=' + v for k, v in pairs)
    edit_ok = text == edit or text.endswith('\n' + edit)
    return dict(expected=6, retrieved=sum(passed), needle_pass=passed,
                exact_format_and_recall=text.startswith(required + '\nEDIT\n'),
                edit_exact=edit_ok, exact_response=text == required + '\nEDIT\n' + edit)


def numeric(value):
    return value if type(value) in (float, int) and math.isfinite(value) and value >= 0 else None


def integer(value):
    return value if type(value) is int and value >= 0 else None


def per_second(n, start, end):
    return n / (end - start) if n and n > 0 and start is not None and end is not None and end > start else None


def receive(stream, start, row, indices, edit, edit_tokens):
    guard = PassageWatch()
    usage, timing, chunks, offsets, stamps = {}, {}, [], [], []
    first = visible = last = finish = None
    chars = thought_chars = size = 0
    for raw in stream:
        t = time.monotonic() - start
        size += len(raw)
        require(size <= 64 * 1024**2, 'oversized_stream')
        if not raw.startswith(b'data:'):
            continue
        event = raw[5:].strip()
        if event == b'[DONE]':
            break
        data = json.loads(event)
        require('error' not in data, 'server_stream_error')
        usage.update(data.get('usage') or {})
        timing.update(data.get('timings') or {})
        for choice in data.get('choices', []):
            delta = choice.get('delta') or {}
            require(choice.get('index', 0) == 0 and not delta.get('tool_calls'), 'unexpected_choice')
            thought = delta.get('reasoning_content') or delta.get('reasoning') or ''
            text = delta.get('content') or ''
            if thought or text:
                first = first if first is not None else t
                last = t
            thought_chars += len(thought)
            if text:
                visible = visible if visible is not None else t
                if guard.feed(text):
                    row.update(status='failed', finish_reason='repetition_guard', guard_triggered=True,
                               first_token_s=first, first_visible_s=visible, wall_s=t,
                               retrieved=0, expected=6, edit_exact=False, exact_response=False)
                    return
                chars += len(text)
                offsets.append(chars)
                stamps.append(t)
                chunks.append(text)
            finish = choice.get('finish_reason') or finish
    else:
        raise Problem('stream_missing_done')

    wall = time.monotonic() - start
    require(finish in ('length', 'stop'), 'unexpected_finish')
    out = integer(usage.get('completion_tokens'))
    prompt = integer(usage.get('prompt_tokens'))
    cached = integer((usage.get('prompt_tokens_details') or {}).get('cached_tokens'))
    reasons = integer((usage.get('completion_tokens_details') or {}).get('reasoning_tokens'))
    n = integer(timing.get('predicted_n'))
    fresh = integer(timing.get('prompt_n'))
    require(None not in (prompt, cached, out, fresh, n, reasons), 'missing_token_counts')
    require(cached == integer(timing.get('cache_n')) and fresh + cached == prompt
            and n - out in (0, 1) and 0 <= reasons <= out, 'inconsistent_token_counts')
    text = ''.join(chunks)
    grade = score(text, indices, edit)
    edit_start = edit_end = None
    if grade['edit_exact']:
        end = len(text.rstrip())
        edit_start = stamps[bisect.bisect_right(offsets, end - len(edit))]
        edit_end = stamps[bisect.bisect_left(offsets, end)]
    row.update(grade)
    row.update(status='measured', finish_reason=finish, hit_output_limit=finish == 'length',
               first_token_s=first, first_visible_s=visible, last_delta_s=last, wall_s=wall,
               input_tokens=prompt, cached_input_tokens=cached, fresh_input_tokens=fresh,
               cache_fraction=cached / prompt, input_count_verified=prompt == row['counted_input_tokens'],
               output_tokens=out, reported_reasoning_tokens=reasons, nonreasoning_tokens=out - reasons,
               reasoning_observed=bool(thought_chars or reasons),
               provider_prompt_ms=numeric(timing.get('prompt_ms')),
               provider_prefill_tok_s=numeric(timing.get('prompt_per_second')),
               provider_decode_tokens=n, provider_decode_ms=numeric(timing.get('predicted_ms')),
               provider_decode_tok_s=numeric(timing.get('predicted_per_second')),
               decode_tok_s=per_second(out, first, wall),
               stream_decode_tok_s=per_second(out - 1, first, last),
               end_to_end_tok_s=per_second(out, 0, wall),
               edit_reference_tokens=edit_tokens, edit_first_s=edit_start, edit_last_s=edit_end,
               edit_decode_tok_s=per_second(edit_tokens - 1, edit_start, edit_end),
               draft_tokens=integer(usage.get('draft_n', timing.get('draft_n'))),
               accepted_draft_tokens=integer(usage.get('draft_n_accepted', timing.get('draft_n_accepted'))))
    require(row['input_count_verified'], 'chat_template_count_mismatch')


def timeout(*_):
    raise TimeoutError()


def serve(args, result):
    port = parse_base(args.base)
    with request(port, '/v1/models', timeout=10) as response:
        model, = json.loads(response.read(65536))['data']
        require(model['id'] == args.model and model['owned_by'] == 'permalloy', 'wrong_server')
    log = args.out.parent / 'server.log'
    if log.is_file() and not log.is_symlink():
        data = log.read_text(errors='replace')
        marker = 'profile fast (lossy):' if args.profile == 'fast' else 'profile exact:'
        require(marker in data and f'on {args.base}/v1 ({args.ctx} token context' in data, 'wrong_server_log')
        result['profile_context_log_verified'] = True
    n, sha, overhead, cap, turns = fit(tokenizer(port), args.ctx, args.effort)
    result.update(ledger_entries=n, ledger_sha256=sha, chat_overhead_tokens=overhead,
                  max_tokens=cap, status='running')
    for turn, (prompt, counted, indices, edit, edit_tokens) in enumerate(turns):
        body = encoded(dict(model=args.model, messages=[dict(role='user', content=prompt)], id_slot=0,
                            temperature=0, seed=321, max_tokens=cap, stream=True,
                            stream_options={'include_usage': True}, reasoning_effort=args.effort))
        row = dict(turn=('initial', 'followup')[turn], status='running', started_utc=now(),
                   counted_input_tokens=counted, input_fraction=counted / args.ctx,
                   request_sha256=digest(body), ledger_index_fractions=[i / n for i in indices],
                   guard_triggered=False)
        result['cases'].append(row)
        save(args.out, result)
        print(row['turn'], 'counted', counted, 'max_output', cap, flush=True)
        started = time.monotonic()
        signal.alarm(DEADLINE)
        try:
            with request(port, '/v1/chat/completions', body, DEADLINE) as stream:
                receive(stream, started, row, indices, edit, edit_tokens)
        except Exception:
            row.update(status='blocked', elapsed_s=time.monotonic() - started)
            raise
        finally:
            signal.alarm(0)
        row['finished_utc'] = now()
        save(args.out, result)
        print(row['turn'], row['status'], 'recall', row['retrieved'], 'edit', row['edit_exact'], flush=True)
        if row['guard_triggered']:
            result['status'] = 'guard_stopped'
            return 2
    initial, followup = result['cases']
    result.update(status='complete', cold_verified=initial['cached_input_tokens'] == 0,
                  warm_reuse_verified=followup['cache_fraction'] >= 0.90,
                  retrieved=sum(row['retrieved'] for row in result['cases']), expected=12,
                  exact_edits=sum(row['edit_exact'] for row in result['cases']))
    return 0


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--base', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--ctx', type=int, choices=CONTEXTS, required=True)
    parser.add_argument('--profile', choices=('fast', 'exact'), required=True)
    parser.add_argument('--effort', choices=('off', 'low'), required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    signal.signal(signal.SIGALRM, timeout)
    result = dict(schema=1, fixture='project-ledger-six-unique-edit-v1', status='calibrating',
                  started_utc=now(), context_tokens=args.ctx, runtime_revision=RUNTIME,
                  model_revision=MODEL, quant='GSQ-RCO-IQ3_XXS', profile=args.profile,
                  profile_context_log_verified=False, reasoning_requested=args.effort,
                  stream_guard=GUARD_ID, temperature=0, seed=321, slot=0, timeout_s=DEADLINE,
                  cases=[])
    try:
        args.out.mkdir(mode=0o700)
    except OSError:
        print('Output must be a new directory under an existing writable parent.', file=sys.stderr)
        return 2
    save(args.out, result)
    try:
        rc = serve(args, result)
    except Exception as exc:
        # Never serialize server response bodies, exception traces, URLs or models.
        result.update(status='blocked', reason=str(exc) if isinstance(exc, Problem) else type(exc).__name__)
        print('blocked', result['reason'], flush=True)
        rc = 2
    result['finished_utc'] = now()
    save(args.out, result)
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
