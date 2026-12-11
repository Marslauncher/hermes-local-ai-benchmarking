#!/usr/bin/env python3
"""Probe one already-running local llama.cpp endpoint with synthetic context."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


CLIENT = build_opener(ProxyHandler({}), LocalOnly())
LEVELS = (640, 61800, 124500)


def request(base, route, body=None, timeout=15):
    data = json.dumps(body, separators=(',', ':')).encode() if body is not None else None
    return CLIENT.open(Request(base + route, data, {'Content-Type': 'application/json'}), timeout=timeout)


def get_json(base, route, body=None):
    with request(base, route, body) as response:
        return json.load(response)


def build_fixture(rows, label, model):
    sentinels = {index: 'LGR-' + hashlib.sha256(f'{label}:{index}'.encode()).hexdigest()[:8].upper()
                 for index in (1, rows // 2, rows - 2)}
    components = ('parser', 'ledger', 'scheduler', 'validator', 'renderer', 'exporter', 'indexer', 'queue')
    lines = [f'Synthetic release ledger. Fixture {label}.']
    for index in range(rows):
        code = sentinels.get(index, f'REC-{(index * 7919 + 12345) % 1000003:07d}')
        component = components[index % len(components)]
        lines.append(f'Record {index:06d}: verify the {component}; batch {(index * 73) % 9917:04d}; '
                     f'audit label {code}; state accepted after tests.')
    records = ', '.join(f'{index:06d}' for index in sentinels)
    lines.append(f'First give the exact audit labels from records {records}, in that order. '
                 'Then give 30 numbered checks for handing over this software release. Use one sentence per check.')
    messages = [{'role': 'user', 'content': '\n'.join(lines)}]
    return {'model': model, 'messages': messages, 'reasoning_effort': 'off',
            'chat_template_kwargs': {'enable_thinking': False}}, list(sentinels.values())


def fit_prompt(base, target, label, model):
    rows = max(8, target // 31)
    tolerance = max(40, target // 1000)
    for _ in range(6):
        chat, expected = build_fixture(rows, label, model)
        rendered = get_json(base, '/apply-template', chat)['prompt']
        tokens = get_json(base, '/tokenize', {'content': rendered, 'add_special': True, 'parse_special': True})['tokens']
        if not tokens:
            raise RuntimeError('llama.cpp returned no IDs for the rendered prompt.')
        actual = len(tokens)
        if abs(actual - target) <= tolerance:
            return chat, tokens, expected
        rows = max(8, rows + round((target - actual) * rows / actual))
    raise RuntimeError(f'Could not fit the {target:,}-token workload, last count was {actual:,}.')


def completion_stream(base, route, body, timeout):
    start = time.monotonic()
    first = last = None
    first_chunk_count = None
    text = []
    final = usage = timings = {}
    done = False
    last_progress = start
    with request(base, route, body, timeout) as response:
        for raw in response:
            line = raw.decode().strip()
            if line == 'data: [DONE]':
                done = True
                break
            if not line.startswith('data:'):
                continue
            event = json.loads(line[5:].lstrip())
            now = time.monotonic()
            if event.get('error'):
                raise RuntimeError(str(event['error']))
            usage = event.get('usage') or usage
            timings = event.get('timings') or timings
            progress = event.get('prompt_progress')
            if progress and now - last_progress >= 20:
                print(f'Processing {progress.get("processed", "?")}/{progress.get("total", "?")} tokens', flush=True)
                last_progress = now
            if event.get('stop') is True:
                final = event
                done = True
            choices = event.get('choices') or []
            chunk = choices[0].get('delta', {}).get('content') if choices else event.get('content')
            if chunk:
                if first is None:
                    first = now
                    first_chunk_count = event.get('tokens_predicted')
                last = now
                text.append(chunk)
    if not done or first is None:
        raise RuntimeError('The token stream ended before visible output and a terminal event arrived.')
    if final.get('truncated'):
        raise RuntimeError('llama.cpp truncated the request.')
    input_tokens = final.get('tokens_evaluated', usage.get('prompt_tokens'))
    output_tokens = final.get('tokens_predicted', usage.get('completion_tokens'))
    if not isinstance(input_tokens, int) or not isinstance(output_tokens, int) or output_tokens < 1:
        raise RuntimeError('The final response did not report valid prompt and output counts.')
    return {
        'endpoint': route,
        'input_tokens': input_tokens,
        'output_tokens': output_tokens,
        'cached_input_tokens': timings.get('cache_n', (usage.get('prompt_tokens_details') or {}).get('cached_tokens')),
        'first_token_seconds': round(first - start, 3),
        'request_seconds': round(time.monotonic() - start, 3),
        'client_decode_tokens_per_second': round((output_tokens - (first_chunk_count or 1)) / (last - first), 2)
        if last > first else None,
        'server_prefill_tokens_per_second': timings.get('prompt_per_second'),
        'server_decode_tokens_per_second': timings.get('predicted_per_second'),
        'server_timings': timings,
    }, ''.join(text)


def measure(base, chat, tokens, output_tokens, timeout):
    settings = {'stream': True, 'return_progress': True, 'cache_prompt': False, 'temperature': 0, 'seed': 321}
    try:
        return completion_stream(base, '/completion', {**settings, 'prompt': tokens, 'n_predict': output_tokens,
                                 'response_fields': ['stop', 'tokens_evaluated', 'tokens_predicted', 'timings',
                                                     'truncated', 'content']}, timeout)
    except HTTPError as error:
        if error.code not in (404, 405, 501):
            raise
        error.close()
    return completion_stream(base, '/v1/chat/completions', {**settings, **chat, 'max_tokens': output_tokens,
                             'stream_options': {'include_usage': True}}, timeout)


def write_json(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(result, file, indent=2)
            file.write('\n')
            file.flush()
            os.fsync(file.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def error_text(error):
    if isinstance(error, HTTPError):
        with error:
            return f'HTTP {error.code}: {error.read(2048).decode(errors="replace")}'
    return str(error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path, help='JSON result file')
    parser.add_argument('--label', default='qwen4')
    parser.add_argument('--port', type=int, default=18083)
    parser.add_argument('--model', default='mac-ai-qwen4')
    parser.add_argument('--levels', nargs='+', type=int, choices=LEVELS, default=list(LEVELS[:2]))
    parser.add_argument('--output-tokens', type=int, default=128)
    parser.add_argument('--timeout', type=int, default=240, help='socket read timeout in seconds')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or args.output_tokens < 1 or args.timeout < 1:
        parser.error('Port must be in 1–65535, and output tokens and timeout must be positive.')
    base = f'http://127.0.0.1:{args.port}'
    result = {'label': args.label, 'model': args.model, 'endpoint': base,
              'started_utc': datetime.now(timezone.utc).isoformat(), 'samples': []}
    try:
        models = get_json(base, '/v1/models')['data']
        card = next((row for row in models if row['id'] == args.model), None)
        if card is None:
            raise RuntimeError(f'Model {args.model!r} is absent from /v1/models.')
        context = card.get('context_length') or card.get('max_model_len')
        if not context:
            context = get_json(base, '/props')['default_generation_settings']['n_ctx']
        result['context_limit'] = context
        for level in args.levels:
            sample = {'target_input_tokens': level}
            result['samples'].append(sample)
            if level + args.output_tokens > context:
                raise RuntimeError(f'Target input {level:,} and output {args.output_tokens:,} exceed context {context:,}.')
            chat, tokens, expected = fit_prompt(base, level, f'context-v1-{level}', args.model)
            sample['rendered_input_tokens'] = len(tokens)
            if len(tokens) + args.output_tokens > context:
                raise RuntimeError('The rendered prompt and output reservation exceed the endpoint context.')
            observed, answer = measure(base, chat, tokens, args.output_tokens, args.timeout)
            sample.update(observed)
            sample['sentinels'] = {code: code in answer for code in expected}
            sample['passed'] = observed['input_tokens'] == len(tokens) and all(sample['sentinels'].values())
            write_json(args.result, result)
            print(f'{observed["input_tokens"]:,} input · {observed["first_token_seconds"]:.3f} s TTFT · '
                  f'{observed["server_decode_tokens_per_second"] or observed["client_decode_tokens_per_second"]} tok/s · '
                  f'{sum(sample["sentinels"].values())}/{len(expected)} labels', flush=True)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        result['error'] = error_text(error)
        write_json(args.result, result)
        print(result['error'], flush=True)
        return 1
    return 0 if all(sample['passed'] for sample in result['samples']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
