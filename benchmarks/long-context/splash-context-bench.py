#!/usr/bin/env python3
"""Measure near-full Splash windows with a growing, synthetic project transcript."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import statistics
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


CLIENT = build_opener(ProxyHandler({}))
MODEL = 'mac-ai-qwen4'
GGUF_MODEL = 'unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL'
GGUF_REVISION = '3260a77'
DRAFT_REVISION = 'c5a9152'
WORKLOADS = (65536, 131072, 262144, 524288, 1048576)
FEATURES = ('parser', 'indexer', 'validator', 'scheduler', 'exporter', 'renderer', 'cache', 'fixtures')
VERBS = ('normalize', 'archive', 'inspect', 'validate', 'publish', 'summarize', 'verify', 'reconcile')


def request(url, body=None, timeout=10):
    content = json.dumps(body, separators=(',', ':')).encode() if body is not None else None
    return CLIENT.open(Request(url, content, {'Content-Type': 'application/json'}), timeout=timeout)


def get_json(url, body=None, timeout=10):
    with request(url, body, timeout) as response:
        return json.load(response)


def cmd(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=15)
    return result.stdout.strip() if result.returncode == 0 else None


def vm():
    swap = cmd('/usr/sbin/sysctl', '-n', 'vm.swapusage') or ''
    used = re.search(r'used = ([\d.]+)([KMG])', swap)
    pressure = cmd('/usr/bin/memory_pressure', '-Q') or ''
    free = re.search(r'free percentage: (\d+)%', pressure)
    return {'swap_used_mib': float(used[1]) * {'K': 1/1024, 'M': 1, 'G': 1024}[used[2]] if used else None,
            'memory_free_percent': int(free[1]) if free else None}


def snapshot(base):
    info = get_json(base + '/status', timeout=4)
    sections = ('memory_plan', 'cache', 'disk', 'kv_spill', 'state', 'streamed_experts', 'streamed_table')
    selected = {key: info[key] for key in sections if key in info}
    metrics = info.get('metrics', {})
    if isinstance(metrics, dict):
        selected['metrics'] = {k: val for k, val in metrics.items()
                               if any(term in k for term in ('draft', 'spill', 'evict', 'reus', 'resident', 'expert'))}
    selected['system'] = vm()
    return selected


def code(index):
    return f'K{(index * 7919 + 12345) % 1000003:06d}Z'


def record(index):
    return (f'Item {index:06d}: component {FEATURES[index % len(FEATURES)]}; '
            f'action {VERBS[index // 7 % len(VERBS)]}; verified code {code(index)}; '
            f'review batch {(index * 73) % 9917:04d}; milestone {(index * 127) % 787:03d}.\n')


def prompt(records, n, label, followup=False):
    indices = (1, n // 2, n - 4)
    salt = 'context-window-bench-' + label
    final = (f'From the project ledger, first give the three verified codes for items '
             f'{indices[0]:06d}, {indices[1]:06d}, and {indices[2]:06d}, in that order. '
             'Then write a numbered checklist of 30 software handoff tasks, each on its own line. '
             + ('Use active voice throughout.' if followup else 'Use clear action verbs throughout.'))
    body = {'model': MODEL, 'messages': [{'role': 'user', 'content': 'Synthetic project ledger\n' + ''.join(records[:n]) + final}],
            'reasoning_effort': 'off', 'chat_template_kwargs': {'enable_thinking': False}, 'temperature': 0,
            'seed': 321, 'max_tokens': 192, 'cache_salt': salt}
    return body, [code(index) for index in indices]


def count(base, body):
    return get_json(base + '/v1/chat/completions/count_tokens', body, timeout=120)['input_tokens']


def fit_prompt(base, records, target, tokens_per_record, label):
    n = min(len(records), max(16, int((target - 100) / tokens_per_record)))
    for _ in range(5):
        body, expected = prompt(records, n, label)
        actual = count(base, body)
        if abs(actual - target) <= max(80, target // 1000):
            return n, body, expected, actual
        step = int((target - actual) / tokens_per_record)
        n = min(len(records), max(16, n + step))
    if abs(actual - target) > max(200, target // 100):
        raise RuntimeError(f'Unable to build a {target:,}-token fixture (last count {actual:,}).')
    return n, body, expected, actual


def stream(base, body, expected, description):
    body = {**body, 'stream': True, 'stream_options': {'include_usage': True}, 'return_progress': True}
    started = time.monotonic()
    first = last = None
    usage, timings, output = {}, {}, []
    done = False
    last_update = started
    with request(base + '/v1/chat/completions', body, timeout=240) as response:
        for raw in response:
            line = raw.decode().strip()
            if line == 'data: [DONE]':
                done = True
                break
            if not line.startswith('data: '):
                continue
            event = json.loads(line[6:])
            if 'error' in event:
                raise RuntimeError(str(event['error']))
            now = time.monotonic()
            progress = event.get('prompt_progress')
            if progress and now - last_update >= 40:
                print(f'{description}: filling {progress.get("processed", "?")}/{progress.get("total", "?")} tokens', flush=True)
                last_update = now
            usage = event.get('usage') or usage
            timings = event.get('timings') or timings
            for choice in event.get('choices', []):
                text = choice.get('delta', {}).get('content')
                if text:
                    if first is None:
                        first = now
                    last = now
                    output.append(text)
    if not done or first is None or 'completion_tokens' not in usage:
        raise RuntimeError('Incomplete streaming response.')
    context = usage['prompt_tokens']
    tokens = usage['completion_tokens']
    cached = usage.get('prompt_tokens_details') or {}
    answer = ''.join(output)
    metrics = {'input_tokens': context, 'output_tokens': tokens, 'cached_input_tokens': cached.get('cached_tokens', 0),
               'prompt_token_details': cached, 'first_token_s': round(first - started, 3),
               'wall_s': round(time.monotonic() - started, 3),
               'decode_tok_s': round((tokens - 1) / (last - first), 2) if last > first else None,
               'server_prefill_tok_s': timings.get('prompt_per_second'), 'timings': timings,
               'retrieved': sum(item in answer for item in expected), 'expected': len(expected)}
    print(f'{description}: {context:,} input, {metrics["cached_input_tokens"]:,} cached, '
          f'{tokens} output at {metrics["decode_tok_s"]} tok/s, TTFT {metrics["first_token_s"]} s, '
          f'recall {metrics["retrieved"]}/{len(expected)}', flush=True)
    return metrics


def write(result_dir, data):
    target = result_dir / 'results.json'
    stage = result_dir / '.results.json.tmp'
    stage.write_text(json.dumps(data, indent=2) + '\n')
    stage.replace(target)


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def readiness(base, process, context, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f'Splash exited before startup: {process.returncode}. See server log.')
        try:
            models = get_json(base + '/v1/models', timeout=3)['data']
        except (URLError, OSError, ValueError):
            time.sleep(1)
            continue
        card = next((row for row in models if row.get('id') == MODEL), None)
        if card:
            actual = card.get('context_length')
            if actual != context:
                raise RuntimeError(f'Splash advertised {actual}, requested {context}.')
            return actual
        time.sleep(1)
    raise RuntimeError(f'Splash did not advertise its model within {timeout} seconds.')


def options(args):
    runtime = args.root / 'splash-1.8.0-arm64-macos26'
    target = args.model_path or args.root / 'models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf'
    draft = args.root / 'models/qwen4-dflash2-c5a9152'
    command = [str(runtime / 'python/bin/python3'), '-s', '-u', str(runtime / 'install/launcher.py'), 'serve',
               '--model', args.model_id, '--model-dir', str(target),
               '--draft-model', str(draft), '--language-only', '--host', '127.0.0.1', '--port', str(args.port),
               '--max-context', str(args.context), '--kv-format', args.kv, '--max-cache-disk', '24G',
               '--max-concurrent-requests', '1', '--request-timeout', '7200s', '--no-webui', '--offline',
               '--served-model-name', MODEL, '--announce-served-name']
    if args.expert_memory:
        command += ['--expert-memory', args.expert_memory]
    return command


def run(args):
    result_dir = args.result.resolve()
    result_dir.mkdir(parents=True, exist_ok=True)
    base = f'http://127.0.0.1:{args.port}'
    env = dict(os.environ, SPLASH_DATA_DIR=str(args.root / 'splash-state'), HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1')
    helper = args.root / 'mac-ai-splash.sh'
    prior_service = False
    if not args.keep_service:
        prior_service = subprocess.check_output([str(helper), 'suspend'], text=True, timeout=20).strip() == 'suspended'
    report = {'host': socket.gethostname(), 'started_utc': datetime.now(timezone.utc).isoformat(), 'kv_format': args.kv,
              'runtime': 'Splash 1.8.0', 'model_id': args.model_id,
              'model_revision': args.model_revision or (GGUF_REVISION if args.model_path is None else None),
              'draft_revision': DRAFT_REVISION,
              'expert_memory': args.expert_memory or 'auto', 'requested_context': args.context, 'levels': {}, 'short_control': []}
    fixture_salt = secrets.token_hex(8)
    report['fixture_salt'] = fixture_salt
    try:
        with (result_dir / 'server.log').open('w') as log:
            process = subprocess.Popen(options(args), env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                report['advertised_context'] = readiness(base, process, args.context, args.startup_timeout)
                report['startup'] = snapshot(base)
                write(result_dir, report)
                print(f'{report["host"]}: {args.context:,}-token Splash endpoint, {args.kv}, experts {report["expert_memory"]}', flush=True)
                records = [record(i) for i in range(44000 if args.context > 262144 else 18000)]
                for sample in range(3):
                    short, expected = prompt(records, 20, f'{fixture_salt}-short-{sample}')
                    report['short_control'].append(stream(base, short, expected, f'short {sample+1}/3'))
                    write(result_dir, report)
                calibration, _ = prompt(records, 400, 'calibration')
                tokens_per_record = count(base, calibration) / 400
                for level in args.levels:
                    target = 61800 if level == 65536 else int(level * .95)
                    data = {'target_input_tokens': target}
                    report['levels'][str(level)] = data
                    try:
                        label = f'{fixture_salt}-growing'
                        n, body, expected, actual = fit_prompt(base, records, target, tokens_per_record, label)
                        data['counted_input_tokens'] = actual
                        if args.expert_memory:
                            data['status_before'] = snapshot(base)
                        data['extension'] = stream(base, body, expected, f'{level:,} growing prefix')
                        if args.expert_memory:
                            data['status_after_extension'] = snapshot(base)
                        write(result_dir, report)
                        warm, expected = prompt(records, n, label, followup=True)
                        data['warm'] = stream(base, warm, expected, f'{level:,} warm follow-up')
                        warm_rates = [data[key]['decode_tok_s'] for key in ('extension', 'warm')
                                      if data[key]['output_tokens'] >= 64 and data[key]['decode_tok_s']]
                        data['median_decode_tok_s'] = statistics.median(warm_rates) if warm_rates else None
                        data['system_after'] = snapshot(base)
                        write(result_dir, report)
                    except (OSError, ValueError, RuntimeError) as error:
                        detail = error.read().decode(errors='replace')[:800] if isinstance(error, HTTPError) else str(error)
                        data['error'] = detail
                        write(result_dir, report)
                        print(f'{level:,} failed: {detail}', flush=True)
                        if process.poll() is not None:
                            break
            finally:
                stop(process)
    finally:
        if prior_service:
            subprocess.run([str(helper), 'start'], check=True, timeout=125)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    parser.add_argument('--root', type=Path, default=Path('/Users/Shared/mac-local-ai'))
    parser.add_argument('--port', type=int, default=18110)
    parser.add_argument('--context', type=int, choices=WORKLOADS, default=1048576)
    parser.add_argument('--levels', nargs='*', type=int, choices=(*WORKLOADS, 8192))
    parser.add_argument('--kv', choices=('int8', 'nvfp4'), default='int8')
    parser.add_argument('--model-id', default=GGUF_MODEL, help='repository ID for a custom local checkpoint')
    parser.add_argument('--model-path', type=Path, help='local GGUF file or MLX checkpoint directory')
    parser.add_argument('--model-revision', help='source snapshot revision recorded in benchmark results')
    parser.add_argument('--startup-timeout', type=int, default=180, help='seconds to wait for the test model')
    parser.add_argument('--expert-memory', metavar='SIZE')
    parser.add_argument('--keep-service', action='store_true', help='leave the default service active only when safe')
    args = parser.parse_args()
    if args.levels is None:
        args.levels = [size for size in WORKLOADS if size <= args.context]
    if not 1 <= args.port <= 65535 or any(size > args.context for size in args.levels):
        parser.error('Choose a valid port and sweep levels at or below the advertised context.')
    if args.startup_timeout < 1:
        parser.error('The startup timeout must be positive.')
    if args.model_id != GGUF_MODEL and args.model_path is None:
        parser.error('A custom model ID requires --model-path.')
    if args.model_path is not None:
        args.model_path = args.model_path.resolve()
        if not args.model_path.exists():
            parser.error('The requested model path does not exist.')
    def terminate(*_):
        raise SystemExit(143)
    signal.signal(signal.SIGTERM, terminate)
    run(args)
