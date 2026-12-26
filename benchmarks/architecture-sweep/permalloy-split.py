#!/usr/bin/env python3
"""Local diagnostic. Route a 512K ledger through four serial 128K requests.

Use an isolated single-slot server under the existing host controller. It owns
memory monitoring, admission, endpoint lifetime and teardown. A fresh directory
receives only measurements and digests. This is a range-partitioned workload,
with separate attention windows. No answer or prior model turn is sent to the model.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import signal
import sys
import time
import types

# Verified completed reuse-exact-512/off receipt on the original host. Embed
# only fixture provenance so the controller need not ship private receipts.
REFERENCE = '5737e0d45fb05a993a65b8a070bcd3fc81f52b7cf7086c908625bdf672b96fca'
N = 12122
LEDGER = '227afb8a23518324f3d1b0b14b604baa1e25e634c31074a53ca3aaf1fdd41898'
PROBE = 'db8444811f26f1aef00e0517ca0fb197ec9a6accce90320231bb9ee7207576b1'
CTX = 131072
HEADER = 'Synthetic project ledger\n'
SOURCE = Path(__file__).resolve().with_name('permalloy-context.py')
if not SOURCE.exists():
    SOURCE = SOURCE.with_name('longprobe.py')
if SOURCE.resolve() != SOURCE or hashlib.sha256(SOURCE.read_bytes()).hexdigest() != PROBE:
    raise SystemExit('Missing or changed longprobe.py')
lp = types.SimpleNamespace(**runpy.run_path(str(SOURCE)))


def blocks():
    # Identical source ledger, no index or answer cache. No row content is
    # inspected by the router. First and last numeric keys are inclusive.
    ranges = [(N * i // 4, N * (i + 1) // 4 - 1) for i in range(4)]
    parts = [(lo, hi, ''.join(lp.record(j) for j in range(lo, hi + 1))) for lo, hi in ranges]
    sha = hashlib.sha256(HEADER.encode())
    for _, _, body in parts:
        sha.update(body.encode())
    lp.require(sha.hexdigest() == LEDGER, 'source_fixture_changed')
    return parts


def route(parts, turn):
    suffix, ids, edit = lp.task(N, turn)
    edit_instructions = suffix[suffix.index('On the next line write EDIT alone.'):]
    jobs = []
    for i, (lo, hi, records) in enumerate(parts):
        keys = [k for k in ids if lo <= k <= hi]
        lp.require(len(keys) in (1, 2), 'unexpected_key_layout')
        query = ', '.join(f'{k:06d}' for k in keys)
        if len(keys) == 1:
            text = f'\nFrom the project ledger, return the verified code for this item ID: {query}.\nWrite one line'
        else:
            text = f'\nFrom the project ledger, return the verified codes for these two item IDs: {query}.\nWrite two lines in that order, each'
        text += (' containing the six-digit item ID, an equals sign, and its verified code. '
                 'No spaces, bullets, headings or commentary.')
        if i == 3:
            text += '\n' + edit_instructions
        jobs.append((lo, hi, keys, HEADER + records + text))
    lp.require([k for _, _, keys, _ in jobs for k in keys] == ids, 'routing_or_order_error')
    return ids, edit, jobs


def plan(count, effort):
    overhead = lp.scaffolding(count, effort)
    parts = blocks()
    turns = []
    for turn in (0, 1):
        ids, edit, jobs = route(parts, turn)
        counts = [count(prompt) + overhead for _, _, _, prompt in jobs]
        turns.append((ids, edit, count(edit), jobs, counts))
    largest = max(max(t[-1]) for t in turns)
    limit = min(32768, CTX - largest - 1)
    lp.require(limit >= 1024, 'four_blocks_exceed_128k_headroom')
    lp.require(all(t[2] >= 256 for t in turns), 'short_edit_fixture')
    return turns, limit, overhead


def visible_stream(stream, chunks):
    # Preserve original parser, guard, token and timing checks. Only keep visible
    # text transiently to apply the original grader in the original order.
    for raw in stream:
        yield raw
        if raw.startswith(b'data:'):
            event = raw[5:].strip()
            if event != b'[DONE]':
                for choice in json.loads(event).get('choices', []):
                    text = (choice.get('delta') or {}).get('content')
                    if text:
                        chunks.append(text)


def received(stream, started, row, keys, edit, edit_count):
    chunks = []
    lp.receive(visible_stream(stream, chunks), started, row, keys, edit, edit_count)
    row['expected'] = len(keys)
    if row['guard_triggered']:
        return ''
    answer = ''.join(chunks).strip()
    if not row['edit_requested']:
        # The original grader always expects an edit. For lookup-only blocks
        # retain its per-key decisions and require exactly the ordered lines.
        for name in ('edit_exact', 'edit_first_s', 'edit_last_s', 'edit_reference_tokens', 'edit_decode_tok_s'):
            row.pop(name, None)
        labels = [int(x) for x in re.findall(r'(?m)^(\d{6})=K\d{6}Z$', answer)]
        row['exact_format_and_recall'] = (row['retrieved'] == len(keys)
                                         and len(answer.splitlines()) == len(keys) and labels == keys)
        row['exact_response'] = row['exact_format_and_recall']
    return answer


def grade_turn(answers, ids, edit, requests):
    # Never repair output, reorder rows, fill a missing code or transfer a
    # lookup from a non-owning block. The full grader also rejects duplicates.
    merged = lp.score('\n'.join(answers), ids, edit)
    local = [ok for r in requests for ok in r['needle_pass']]
    lp.require(len(local) == len(ids) == 6, 'incomplete_lookup_checks')
    merged['needle_pass'] = [a and b for a, b in zip(local, merged['needle_pass'])]
    merged['retrieved'] = sum(merged['needle_pass'])
    merged['edit_exact'] = requests[-1]['edit_exact'] and merged['edit_exact']
    for k in ('exact_format_and_recall', 'exact_response'):
        merged[k] = merged[k] and all(r[k] for r in requests)
    return merged


def aggregate(rows, wall, origin='start_offset_s'):
    # Weighted rates over disjoint intervals, never an average of rates.
    def total(key):
        return sum(r[key] for r in rows) if all(r.get(key) is not None for r in rows) else None

    def first(key):
        return next((r[origin] + r[key] for r in rows if r.get(key) is not None), None)

    result = {key: total(key) for key in (
        'counted_input_tokens', 'input_tokens', 'cached_input_tokens', 'fresh_input_tokens',
        'output_tokens', 'reported_reasoning_tokens', 'nonreasoning_tokens',
        'provider_prompt_ms', 'provider_decode_ms', 'provider_decode_tokens',
        'draft_tokens', 'accepted_draft_tokens')}
    decode_s = (sum(r['wall_s'] - r['first_token_s'] for r in rows)
                if all(r.get('first_token_s') is not None for r in rows) else None)
    result.update(wall_s=wall, requests_wall_s=total('wall_s'),
                  first_token_s=first('first_token_s'), first_visible_s=first('first_visible_s'),
                  input_count_verified=all(r['input_count_verified'] for r in rows),
                  cache_fraction=result['cached_input_tokens'] / result['input_tokens'],
                  hit_output_limit=any(r['hit_output_limit'] for r in rows),
                  reasoning_observed=any(r['reasoning_observed'] for r in rows),
                  end_to_end_tok_s=lp.per_second(result['output_tokens'], 0, wall),
                  decode_tok_s=lp.per_second(result['output_tokens'], 0, decode_s),
                  provider_decode_tok_s=lp.per_second(1000 * result['provider_decode_tokens'], 0,
                                                      result['provider_decode_ms']),
                  provider_prefill_tok_s=lp.per_second(1000 * result['fresh_input_tokens'], 0,
                                                       result['provider_prompt_ms']))
    return result


def run_turn(args, result, port, current, planned, run_start):
    ids, edit, edit_count, jobs, counts = planned
    answers = []
    rows = current['requests']
    begin = time.monotonic()
    for i, (lo, hi, keys, prompt) in enumerate(jobs):
        body = lp.encoded(dict(model=args.model, messages=[dict(role='user', content=prompt)],
                               id_slot=0, temperature=0, seed=321, max_tokens=result['max_tokens'],
                               stream=True, stream_options={'include_usage': True},
                               reasoning_effort=args.effort))
        row = dict(block=i + 1, first_index=lo, last_index=hi, entries=hi + 1 - lo,
                   expected=len(keys), edit_requested=i == 3, counted_input_tokens=counts[i],
                   input_fraction=counts[i] / CTX, request_sha256=lp.digest(body),
                   status='running', guard_triggered=False, started_utc=lp.now())
        rows.append(row)
        lp.save(args.out, result)
        started = time.monotonic()
        row['start_offset_s'] = started - begin
        row['run_offset_s'] = started - run_start
        signal.alarm(lp.DEADLINE)
        try:
            with lp.request(port, '/v1/chat/completions', body, lp.DEADLINE) as stream:
                answers.append(received(stream, started, row, keys, edit, edit_count))
        except Exception:
            row.update(status='blocked', elapsed_s=time.monotonic() - started)
            current.update(status='blocked', wall_s=time.monotonic() - begin)
            raise
        finally:
            signal.alarm(0)
        row['finished_utc'] = lp.now()
        lp.save(args.out, result)
        print(current['turn'], i + 1, row['status'], row['retrieved'], '/', len(keys), flush=True)
        if row['guard_triggered']:
            current.update(status='guard_stopped', wall_s=time.monotonic() - begin)
            return False
    current.update(grade_turn(answers, ids, edit, rows))
    current.update(aggregate(rows, time.monotonic() - begin))
    current.update(status='measured', edit_decode_tok_s=rows[-1]['edit_decode_tok_s'],
                   edit_reference_tokens=edit_count, ledger_index_fractions=[k / N for k in ids],
                   finished_utc=lp.now())
    return True


def serve(args, result):
    start = time.monotonic()
    port = lp.parse_base(args.base)
    with lp.request(port, '/v1/models', timeout=10) as response:
        model, = json.loads(response.read(65536))['data']
        lp.require(model['id'] == args.model and model['owned_by'] == 'permalloy', 'wrong_server')
    log = args.out.parent / 'server.log'
    if log.is_file() and not log.is_symlink():
        with log.open('r', errors='replace') as f:
            data = f.read(65536)
        marker = 'profile fast (lossy):' if args.profile == 'fast' else 'profile exact:'
        lp.require(marker in data and f'on {args.base}/v1 ({CTX} token context' in data, 'wrong_server_log')
        result['profile_context_log_verified'] = True
    turns, cap, overhead = plan(lp.tokenizer(port), args.effort)
    result.update(max_tokens=cap, chat_overhead_tokens=overhead,
                  max_block_input=max(max(t[-1]) for t in turns), block_inputs=[t[-1] for t in turns],
                  calibration_s=time.monotonic() - start, status='running')
    begin = time.monotonic()
    for label, planned in zip(('initial', 'followup'), turns):
        current = dict(turn=label, status='running', started_utc=lp.now(), requests=[])
        result['cases'].append(current)
        if not run_turn(args, result, port, current, planned, begin):
            result['status'] = 'guard_stopped'
            return 2
        lp.save(args.out, result)
    requests = [r for case in result['cases'] for r in case['requests']]
    result.update(aggregate(requests, time.monotonic() - begin, 'run_offset_s'))
    # Top-level first-token clocks are relative to the start of the first turn.
    result.update(status='complete', expected=12, retrieved=sum(c['retrieved'] for c in result['cases']),
                  exact_edits=sum(c['edit_exact'] for c in result['cases']), total_with_setup_s=time.monotonic() - start)
    return 0


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--base', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--ctx', type=int, choices=(CTX,), required=True)
    parser.add_argument('--profile', choices=('fast', 'exact'), required=True)
    parser.add_argument('--effort', choices=('off', 'low'), required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    signal.signal(signal.SIGALRM, lp.timeout)
    result = dict(schema=1, fixture='project-ledger-four-range-diagnostic-v1',
                  source_fixture='project-ledger-six-unique-edit-v1', source_receipt_sha256=REFERENCE,
                  source_context_tokens=524288, context_tokens=CTX, ledger_entries=N,
                  ledger_sha256=LEDGER, runtime_revision=lp.RUNTIME, model_revision=lp.MODEL,
                  longprobe_sha256=PROBE, quant='GSQ-RCO-IQ3_XXS', profile=args.profile,
                  profile_context_log_verified=False, reasoning_requested=args.effort,
                  stream_guard=lp.GUARD_ID, timeout_s=lp.DEADLINE, temperature=0, seed=321,
                  slot=0, blocks_per_turn=4, started_utc=lp.now(), status='calibrating', cases=[])
    try:
        args.out.mkdir(mode=0o700)
    except OSError:
        print('A fresh output directory under an existing writable parent is required.', file=sys.stderr)
        return 2
    lp.save(args.out, result)
    try:
        rc = serve(args, result)
    except Exception as exc:
        result.update(status='blocked', reason=str(exc) if isinstance(exc, lp.Problem) else type(exc).__name__)
        print('blocked', result['reason'], flush=True)
        rc = 2
    result['finished_utc'] = lp.now()
    lp.save(args.out, result)
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
