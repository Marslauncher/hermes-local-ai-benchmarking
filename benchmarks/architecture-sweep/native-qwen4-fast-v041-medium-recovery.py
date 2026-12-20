#!/usr/bin/env python3
"""Exact 64,000-token native-only comparative qwen4_fast replay."""
import argparse
import datetime
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import runpy
import shutil
import socket
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
from urllib.request import Request, ProxyHandler, build_opener

import jinja2
import tokenizers


PIN = '647a9a616fe119fe7f925e8bbd88ac7c405d5cf4'
MODEL_PIN = '19470ce0e2f23c891123b288879d9396980a437e'
BRIDGE_SHA = 'de92cf9c2ef988b1737b78c0f0f2849824665932bf694d901c73e2ab0ae7a3fc'
EXE_SHA = 'f36181f77a782c1fddacaa177723b43a243e850269f8c0105814cf14f3b63d98'
PACKAGE_SHA = '99dc25233c8be89e76c4ef36c85222dbc19ff6e371ebca1ef83a9b2b172e4937'
HARNESS_SHA = '7b1e0c660cf308b02f53096e7f23ec50e5b988e6558d4ad99c057e42567c1d72'
NATIVE_FIXTURE_SHA = '598615a9b45a400f4a5ad24cc5c403f73bcc78d123b840b34bf11bfd87568ddf'
SHARED_SHA = '995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83'
LEDGER_SHA = '8865a718292a35f73e8a1574c45cf3d80499a40626d6eaea9a34d96d25cc4167'
TARGETS = {
    'ud_iq4_xs': (20583333184, 'a2d33a36cbafb7a7fc976e791622df6212c0ec713a7e38b07f48347726998633'),
    'iq3_xxs': (15040642368, '6e264dfdf96fd8486e46be767340aece189225e4cbec0c2c1e214ecc32d44215'),
}
ARTIFACTS = {
    'draft': (421546496, '315ed661c82d1be9ca05885bb631689ac075f2e732137939a26d355168d4d208'),
    'ple': (11520258240, '419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4'),
    'tokenizer.json': (13305274, 'acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e'),
    'chat_template.jinja': (11897, 'b197b4ac286fe3d94b5958305738eb4467f7fd0c'),
}
CONTEXT = 64000
ALIAS = 'mac-ai-qwen4'
WEB = build_opener(ProxyHandler({}))


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(path, size, digest):
    if path.stat().st_size != size:
        raise RuntimeError(f'File length differs: {path.name}')
    if len(digest) == 40:
        actual = hashlib.sha1(f'blob {size}\0'.encode() + path.read_bytes()).hexdigest()
    else:
        actual = sha(path)
    if actual != digest:
        raise RuntimeError(f'File identity differs: {path.name}')


def write(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def gpu():
    fields = ('memory.free', 'memory.used', 'utilization.gpu', 'temperature.gpu', 'power.draw', 'clocks.sm', 'clocks.mem')
    source = subprocess.check_output(['nvidia-smi.exe', '--query-gpu=' + ','.join(fields), '--format=csv,noheader,nounits'],
                                     text=True, timeout=10).strip().split(',')
    return dict(zip(fields, (float(value.strip()) for value in source), strict=True))


def ram():
    return round(float(subprocess.check_output(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                    '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024'], text=True, timeout=15).strip()))


def api(endpoint, path, body=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(endpoint + path, data, {'Content-Type': 'application/json'})
    with WEB.open(request, timeout=timeout) as response:
        return json.load(response)


def request_body(prompt, cap, reasoning='off'):
    return {
        'model': ALIAS, 'messages': [{'role': 'user', 'content': prompt}],
        'temperature': 0, 'seed': 321, 'reasoning_effort': reasoning,
        'chat_template_kwargs': {'enable_thinking': reasoning != 'off'},
        'max_tokens': cap,
    }


def stream(endpoint, body):
    body = {**body, 'stream': True, 'stream_options': {'include_usage': True}}
    request = Request(endpoint + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    started = time.perf_counter()
    first = visible = last = None
    usage = {}
    timing = {}
    content = []
    reasoning_observed = False
    done = False
    finish = None
    with WEB.open(request, timeout=180) as response:
        for raw in response:
            line = raw.decode().strip()
            stamp = time.perf_counter()
            if line == 'data: [DONE]':
                done = True
                break
            if not line.startswith('data: '):
                continue
            event = json.loads(line[6:])
            if event.get('error'):
                raise RuntimeError('Provider returned a stream error')
            usage = event.get('usage') or usage
            timing = event.get('timings') or timing
            for choice in event.get('choices', []):
                delta = choice.get('delta') or {}
                text = delta.get('content') or ''
                thought = delta.get('reasoning_content') or delta.get('reasoning') or ''
                if text or thought or delta.get('tool_calls'):
                    first = first or stamp
                    last = stamp
                if text:
                    visible = visible or stamp
                    content.append(text)
                reasoning_observed |= bool(thought)
                finish = choice.get('finish_reason') or finish
    if not done or first is None or not usage.get('completion_tokens'):
        raise RuntimeError('Incomplete provider stream')
    elapsed = time.perf_counter() - started
    result = {
        'prompt_tokens': usage.get('prompt_tokens'),
        'cached_prompt_tokens': (usage.get('prompt_tokens_details') or {}).get('cached_tokens'),
        'completion_tokens': usage['completion_tokens'],
        'reasoning_tokens': (usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),
        'reasoning_observed': reasoning_observed,
        'visible_output': bool(''.join(content).strip()),
        'first_token_seconds': round(first - started, 3),
        'first_visible_seconds': round(visible - started, 3) if visible is not None else None,
        'request_seconds': round(elapsed, 3),
        'decode_tokens_per_second': timing.get('decode_tokens_per_second'),
        'client_decode_tokens_per_second': round((usage['completion_tokens'] - 1) / (last - first), 3) if last and last > first else None,
        'prefill_tokens_per_second': timing.get('prefill_tokens_per_second'),
        'spec_avg_accept': timing.get('spec_avg_accept'),
        'finish_reason': finish,
    }
    return result, ''.join(content)


def typed_tools(endpoint):
    data = request_body('Use lookup_stock to check item SAMPLE-042. State its quantity.', 1024)
    data['tools'] = [{'type': 'function', 'function': {'name': 'lookup_stock',
        'description': 'Look up a synthetic inventory row by SKU.',
        'parameters': {'type': 'object', 'properties': {'sku': {'type': 'string'}}, 'required': ['sku']}}}]
    start = time.perf_counter()
    first = api(endpoint, '/v1/chat/completions', data, 120)['choices'][0]['message']
    calls = first.get('tool_calls') or []
    ok = False
    if len(calls) == 1:
        fn = calls[0]['function']
        ok = fn['name'] == 'lookup_stock' and json.loads(fn['arguments']) == {'sku': 'SAMPLE-042'}
    if not ok:
        return {'name_and_arguments_valid': False, 'correct_final': False, 'tool_count': len(calls)}
    data['messages'] += [first, {'role': 'tool', 'tool_call_id': calls[0]['id'], 'content': '{"quantity":2718}'}]
    final = api(endpoint, '/v1/chat/completions', data, 120)['choices'][0]['message']
    correct = bool(re.search(r'(?<!\d)2,?718(?!\d)', final.get('content') or '')) and not final.get('tool_calls')
    return {'name_and_arguments_valid': True, 'correct_final': correct, 'wall_seconds': round(time.perf_counter() - start, 3)}


def native_trial(namespace, endpoint, output):
    fixtures = runpy.run_path(str(namespace['SOURCE']))
    hermes = shutil.which('hermes.exe')
    if not hermes:
        raise RuntimeError('Installed Hermes CLI missing')
    result = namespace['run_trial'](hermes, endpoint, ALIAS, CONTEXT, output,
                                    fixtures['FIXTURES']['dependency-stages'], fixtures['write_fixture'])
    events = list(namespace['stream_events'](output / 'events.jsonl'))
    final = next((event for event in reversed(events) if event.get('type') == 'result'), {})
    results = [event for event in events if event.get('type') == 'tool_result']
    result.update(visible_final_answer=bool(str(final.get('text', '')).strip()),
                  reasoning_requested='medium', reasoning_effective='high', deadline_seconds=180, fixture='dependency-stages',
                  tool_result_count=len(results), tool_errors=sum(bool(e.get('is_error')) for e in results))
    state = output / 'hermes' / 'state.db'
    if state.is_file():
        try:
            with sqlite3.connect(state.resolve().as_uri() + '?mode=ro', uri=True) as db:
                cols = {col[1] for col in db.execute('PRAGMA table_info(sessions)')}
                keys = [key for key in ('input_tokens', 'output_tokens', 'reasoning_tokens', 'api_call_count') if key in cols]
                if keys:
                    result['usage'] = dict(zip(keys, db.execute('SELECT ' + ', '.join(f'sum({key})' for key in keys) + ' FROM sessions').fetchone()))
                    if result['usage'].get('output_tokens') and result['wall_s']:
                        result['end_to_end_tok_s'] = result['usage']['output_tokens'] / result['wall_s']
        except sqlite3.Error as error:
            result['usage_collection_error'] = type(error).__name__
    return result


def log_text(path):
    return path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''


def timing_records(text):
    pattern = re.compile(r'\[gen\]\s+(?:stream|sync|anthropic[^ ]*|responses[^ ]*)\s+prompt=(\d+)\s+comp=(\d+)\s+prefill=([\d.]+) tok/s\s+decode=([\d.]+) tok/s\s+accept=([\d.]+)x\s+finish=(\w+)')
    result = []
    for line in text.splitlines():
        found = pattern.search(line)
        if found:
            prompt, output, prefill, decode, accept, finish = found.groups()
            result.append({'prompt_tokens': int(prompt), 'output_tokens': int(output),
                           'prefill_tok_s': float(prefill), 'decode_tok_s': float(decode),
                           'spec_avg_accept': float(accept), 'finish_reason': finish})
    return result


def placement_lines(text):
    expression = re.compile(r'Experts resident:|Loaded PLE |embed_tokens .*zero-copy|Loaded DFlash2 drafter|Ready! max_seq=|HybridPrefixCache initialized|Wave 9 Hybrid Offload ON|WDDM-WARN|\[prefix-cache\] reused=', re.I)
    return [line.strip() for line in text.splitlines() if expression.search(line) and not re.search(r'[A-Za-z]:\\|/Users/', line)]


def telemetry(endpoint):
    d = api(endpoint, '/v1/telemetry')
    fields = ('status', 'track', 'max_seq', 'mode', 'sampling_enabled', 'default_reasoning_effort',
              'default_temp', 'default_top_k', 'default_top_p', 'vram_used_mb', 'vram_total_mb', 'last_finish_reason')
    return {key: d[key] for key in fields if key in d}


def direct_cases(endpoint, shared, repeat, record, dest):
    cases = {}
    for tier, count in shared['WORKLOADS'].items():
        prompt = (f'Benchmark input {tier}-{repeat}-cuda-dec14. Here is a synthetic Python repository.\n'
                  f'```python\n{shared["synthetic_code"](count)}\n```\n'
                  'For each of the first 30 functions, write one numbered sentence describing what it does. '
                  'Keep writing one sentence per function until you have all 30.')
        metric, _ = stream(endpoint, request_body(prompt, 128))
        cases[tier] = metric
        record['direct'] = cases
        write(dest, record)
        print(tier, 'decode', metric['decode_tokens_per_second'], 'TTFT', metric['first_token_seconds'], flush=True)
    prompt, answer = stream(endpoint, request_body(
        'The deployment identifier is RECALL-E71D20DBFA84. Remember it.\n'
        + shared['synthetic_code'](shared['WORKLOADS']['long'])
        + '\nWhat is the deployment identifier stated before the source code? Return just the identifier.', 48))
    record['direct_recall'] = {**prompt, 'passed': 'RECALL-E71D20DBFA84' in answer}
    record['typed_tool_round_trip'] = typed_tools(endpoint)
    write(dest, record)


def ledger_cases(endpoint, ledger, tokenizer, record, dest):
    records = [ledger['record'](index) for index in range(4000)]
    lo, hi = 16, len(records)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        body, _ = ledger['prompt'](records, mid, 'qwen4-fast-64k')
        token_count = len(tokenizer.encode(body['messages'][0]['content'], add_special_tokens=False).ids)
        if token_count <= 60000:
            lo = mid
        else:
            hi = mid - 1
    results = {}
    for name, followup in (('cold', False), ('warm', True)):
        body, expected = ledger['prompt'](records, lo, 'qwen4-fast-64k', followup=followup)
        body['model'] = ALIAS
        metric, answer = stream(endpoint, body)
        results[name] = {**metric, 'recall_correct': sum(code in answer for code in expected), 'recall_total': len(expected)}
        record['ledger_60k'] = results
        write(dest, record)
        print('ledger', name, metric['prompt_tokens'], metric['decode_tokens_per_second'], results[name]['recall_correct'], flush=True)


def trial(args, namespace, shared, ledger, tokenizer, mode, repeat, case):
    case.mkdir()
    dest = case / 'result.json'
    log_path = case / 'server.private.log'
    record = {'mode': mode, 'repeat': repeat, 'status': 'admitting', 'started_utc': now(),
              'gpu_before': gpu(), 'free_ram_mib_before': ram()}
    write(dest, record)
    server = None
    monitor = None
    stop = threading.Event()
    samples = []
    guard = []
    port = None
    try:
        if record['gpu_before']['memory.free'] < 22500 or record['gpu_before']['utilization.gpu'] > 12 or record['free_ram_mib_before'] < 32768:
            raise RuntimeError('Idle GPU or RAM headroom below admission gate')
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        endpoint = f'http://127.0.0.1:{port}'
        engine_flags = ['--model', str(args.model), '--ple-gguf', str(args.ple), '--dflash', str(args.draft),
                        '--max-seq', str(CONTEXT), '--kv', 'int8', '--prefix-cache-slots', str(args.prefix_slots),
                        '--ple-io', 'ram', '--vram-reserve-mb', '768', '--serve-stdin']
        engine = [str(args.engine), *engine_flags]
        # The pinned Windows bridge uses shlex with POSIX disabled.
        command = [sys.executable, '-B', '-u', str(args.audit_bridge), '--bridge', str(args.bridge), '--host', '127.0.0.1', '--port', str(port),
                   '--models-dir', str(args.model_root), '--tokenizer', str(args.tokenizer), '--track', args.track,
                   '--max-seq', str(CONTEXT), '--kv', 'int8', '--mode', mode, '--model-id', ALIAS,
                   '--reasoning-effort', 'high', '--thinking-budget', str(args.thinking_budget),
                   '--max-tokens', str(CONTEXT), '--allow-sampling', '--engine-cmd', subprocess.list2cmdline(engine)]
        record['flags'] = {'engine': ['--model', '<pinned target>', '--ple-gguf', '<pinned host PLE>', '--dflash', '<pinned draft>', *engine_flags[6:]],
                           'bridge': ['--host', '127.0.0.1', '--track', args.track, '--max-seq', str(CONTEXT), '--kv', 'int8',
                                      '--mode', mode, '--reasoning-effort', 'high', '--thinking-budget', str(args.thinking_budget),
                                      '--max-tokens', str(CONTEXT), '--allow-sampling']}
        env = {key: value for key, value in os.environ.items() if not key.startswith('QWEN4_')}
        env.update(CUDA_VISIBLE_DEVICES='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', PYTHONUTF8='1',
                   PATH=str(args.engine.parent) + os.pathsep + os.environ['PATH'])
        with log_path.open('wb') as output:
            started = time.monotonic()
            server = subprocess.Popen(command, cwd=args.bridge.parent, env=env, stdout=output, stderr=subprocess.STDOUT)
            def observe():
                while not stop.wait(3):
                    try:
                        sample = gpu()
                        samples.append(sample)
                        if sample['memory.free'] < 512 or sample['temperature.gpu'] > 82:
                            guard.append('Memory or thermal guard triggered')
                            if server.poll() is None:
                                subprocess.run(['taskkill.exe', '/PID', str(server.pid), '/T', '/F'],
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
                            return
                    except (OSError, ValueError, subprocess.SubprocessError):
                        continue
            monitor = threading.Thread(target=observe, daemon=True)
            monitor.start()
            while time.monotonic() - started < 240:
                if server.poll() is not None:
                    raise RuntimeError('Bridge or engine exited during admission')
                try:
                    state = telemetry(endpoint)
                    if (state.get('max_seq') == CONTEXT and state.get('mode') == mode and state.get('sampling_enabled') is True
                            and state.get('default_reasoning_effort') == 'high'):
                        break
                except (OSError, ValueError, KeyError):
                    pass
                time.sleep(1)
            else:
                raise RuntimeError('Bridge readiness deadline')
            record['startup_s'] = round(time.monotonic() - started, 3)
            record['telemetry'] = state
            record['gpu_loaded'] = gpu()
            record['free_ram_mib_loaded'] = ram()
            record['placement'] = placement_lines(log_text(log_path))
            if record['gpu_loaded']['memory.free'] < 768 or record['free_ram_mib_loaded'] < 10240:
                raise RuntimeError('Loaded GPU/RAM headroom below guard')
            if not any('Loaded PLE' in line for line in record['placement']) or not any('Experts resident:' in line for line in record['placement']):
                raise RuntimeError('Actual PLE and expert placement proof missing')
            record['status'] = 'measuring'
            write(dest, record)
            print(mode, repeat, 'ready', record['gpu_loaded']['memory.free'], 'MiB free', flush=True)
            record['native'] = native_trial(namespace, endpoint, case / 'native')
            native_log = log_text(log_path)
            record['native_provider_requests'] = timing_records(native_log)
            decode = [row for row in record['native_provider_requests'] if row['decode_tok_s'] > 0]
            if decode:
                record['native_weighted_decode_tok_s'] = round(sum(row['output_tokens'] for row in decode) /
                    sum(row['output_tokens'] / row['decode_tok_s'] for row in decode), 3)
            record['native_prefix_cache'] = [line for line in placement_lines(native_log) if '[prefix-cache]' in line]
            write(dest, record)
            print('native', record['native']['passed'], record['native']['wall_s'], record.get('native_weighted_decode_tok_s'), flush=True)
            record['native_request_metadata'] = [json.loads(line.split('[request-metadata] ', 1)[1]) for line in native_log.splitlines() if '[request-metadata] ' in line]
            rows = record['native_request_metadata']
            record['reasoning_template_proof'] = {'expected': 'high', 'observed_requests': len(rows),
                'verified_requests': sum(row.get('rendered_reasoning_effort') == 'high' and row.get('starts_in_reasoning') is True for row in rows),
                'wire_efforts': sorted({str(row.get('request_reasoning_effort')) for row in rows})}
            record['reasoning_template_proof']['all_verified'] = bool(rows) and record['reasoning_template_proof']['verified_requests'] == len(rows)
            record['status'] = 'complete' if record['native']['passed'] and record['native']['visible_final_answer'] else 'quality_incomplete'
            if not record['reasoning_template_proof']['all_verified']:
                record['status'] = 'reasoning_unverified'
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        record['status'] = 'blocked'
        record['error_type'] = type(error).__name__
        record['error'] = str(error)
        print(error, flush=True)
    finally:
        stop.set()
        if monitor:
            monitor.join(timeout=5)
        if server is not None and server.poll() is None:
            subprocess.run(['taskkill.exe', '/PID', str(server.pid), '/T', '/F'], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=15)
            server.wait(timeout=15)
        if port is not None:
            # Windows may release the listener shortly after the process tree exits.
            # Check a bounded interval rather than declaring failure on the first poll.
            for _ in range(40):
                with socket.socket() as probe:
                    probe.settimeout(1)
                    record['listener_closed'] = probe.connect_ex(('127.0.0.1', port)) != 0
                if record['listener_closed']:
                    break
                time.sleep(0.25)
            if not record['listener_closed']:
                record['status'] = 'teardown_incomplete'
        record['placement_and_cache_lines'] = placement_lines(log_text(log_path))
        if guard:
            record['guard'] = guard[0]
        if samples:
            record['gpu_sample_ranges'] = {key: {'min': min(row[key] for row in samples),
                                                'max': max(row[key] for row in samples)} for key in samples[0]}
        record['gpu_after'] = gpu()
        record['finished_utc'] = now()
        write(dest, record)
    print(mode, repeat, record['status'], flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('engine', 'bridge', 'model', 'draft', 'ple', 'tokenizer', 'model-root', 'legacy', 'harness', 'lock', 'out'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--audit-bridge', required=True, type=Path)
    parser.add_argument('--host', required=True, choices=('Windows 3090 A', 'Windows 3090 B'))
    parser.add_argument('--track', choices=tuple(TARGETS), default='ud_iq4_xs')
    parser.add_argument('--repeats', type=int, choices=(1, 2, 3), default=3)
    parser.add_argument('--modes', nargs='+', choices=('nospec', 'hybrid'), default=['hybrid'])
    parser.add_argument('--prefix-slots', type=int, choices=(0, 1, 4), default=4)
    parser.add_argument('--thinking-budget', type=int, default=0)
    parser.add_argument('--native-python', type=Path, required=True, help='Verified existing compatible Python, isolated source launcher for missing PM dependency environment')
    args = parser.parse_args()
    args.out.mkdir()
    if sha(args.engine) != EXE_SHA or sha(args.bridge) != BRIDGE_SHA:
        raise RuntimeError('Pinned engine or bridge differs')
    verify(args.model, *TARGETS[args.track])
    verify(args.draft, *ARTIFACTS['draft'])
    verify(args.ple, *ARTIFACTS['ple'])
    for name in ('tokenizer.json', 'chat_template.jinja'):
        verify(args.tokenizer / name, *ARTIFACTS[name])
    source = args.harness.read_bytes()
    if hashlib.sha256(source).hexdigest() != HARNESS_SHA or source.count(b'stderr=stderr, timeout=195') != 1:
        raise RuntimeError('Pinned native harness differs')
    namespace = {'__file__': str(args.harness)}
    for old, new in ((b'stderr=stderr, timeout=195', b'stderr=stderr, timeout=180'),
                     (b'"reasoning_effort": "low"', b'"reasoning_effort": "medium"'),
                     (b'"--reasoning", "low"', b'"--reasoning", "medium"')):
        if source.count(old) != 1:
            raise RuntimeError('Unexpected pinned native harness adaptation location')
        source = source.replace(old, new)
    exec(compile(source, str(args.harness), 'exec'), namespace)
    shared_path = args.legacy / 'public-shared-code.py'
    ledger_path = args.legacy / 'public-context-ledger.py'
    if sha(namespace['SOURCE']) != NATIVE_FIXTURE_SHA or sha(shared_path) != SHARED_SHA or sha(ledger_path) != LEDGER_SHA:
        raise RuntimeError('Pinned synthetic fixture differs')
    shared = runpy.run_path(str(shared_path))
    ledger = runpy.run_path(str(ledger_path))
    tokenizer = tokenizers.Tokenizer.from_file(str(args.tokenizer / 'tokenizer.json'))
    hermes = shutil.which('hermes.exe')
    checkout = Path(hermes).resolve().parent.parent / 'hermes-agent'
    revision = subprocess.check_output(['git', '-C', str(checkout), 'rev-parse', 'HEAD'], text=True, timeout=15).strip()
    # Reuse the installed source and its existing 3.11 libraries, with the native
    # CLI's lazy install disabled and a trial-owned install state as intended for
    # isolated source launches. This branch does not repair production.
    launcher_code = ("import sys,os,pathlib,runpy; root=pathlib.Path(os.environ['HERMES_BENCH_SOURCE']); "
                     "sys.path[:0]=[str(root),str(root/'venv'/'Lib'/'site-packages')]; "
                     "runpy.run_module('hermes_cli.main',run_name='__main__',alter_sys=True)")
    probe_code = ("import sys,os,pathlib; root=pathlib.Path(os.environ['HERMES_BENCH_SOURCE']); "
                  "sys.path[:0]=[str(root),str(root/'venv'/'Lib'/'site-packages')]; "
                  "import openai,aiohttp,hermes_cli.main; "
                  "assert pathlib.Path(hermes_cli.main.__file__).resolve().is_relative_to(root.resolve()); "
                  "print(sys.version.split()[0],openai.__version__,aiohttp.__version__)")
    probe_env = dict(os.environ, HERMES_BENCH_SOURCE=str(checkout), HERMES_DISABLE_LAZY_INSTALLS='1',
                     HERMES_HOME=str(args.out/'launcher-probe'), HERMES_INSTALL_STATE_DIR=str(args.out/'launcher-probe'/'install-state'))
    versions = subprocess.check_output([str(args.native_python), '-I', '-S', '-B', '-c', probe_code], env=probe_env,
                                       text=True, timeout=30).strip().split()
    if len(versions) != 3:
        raise RuntimeError('Native source interpreter import proof failed')
    def isolated_source_launcher(_hermes, home):
        return [str(args.native_python), '-I', '-S', '-B', '-c', launcher_code], {
            'HERMES_BENCH_SOURCE': str(checkout), 'HERMES_INSTALL_STATE_DIR': str(home/'install-state'),
            'HERMES_DISABLE_LAZY_INSTALLS': '1'}
    namespace['isolated_launcher'] = isolated_source_launcher
    report = {'host': args.host, 'context_tokens': CONTEXT, 'kv': 'INT8', 'prefix_cache_slots_requested': args.prefix_slots,
              'thinking_budget_tokens': args.thinking_budget, 'native_reasoning_requested': 'medium', 'native_reasoning_effective': 'high (bridge alias)', 'track': args.track,
              'model_revision': MODEL_PIN, 'target': {'bytes': TARGETS[args.track][0], 'sha256': TARGETS[args.track][1]},
              'artifacts': {key: {'bytes': data[0], 'sha256' if len(data[1]) == 64 else 'git_blob_oid': data[1]} for key, data in ARTIFACTS.items()},
              'runtime_release': 'v0.4.1', 'runtime_revision': PIN, 'package_sha256': PACKAGE_SHA, 'exe_sha256': EXE_SHA,
              'bridge_sha256': BRIDGE_SHA, 'metadata_wrapper_sha256': sha(args.audit_bridge), 'comparison_scope': 'Native only, exact 64000 context, Medium requested and High effective per pinned alias. Same immutable fixture/deadline and sampler. No explicit server thinking cap. Metadata wrapper checks only fixed rendered effort marker and changes no generation semantics.', 'native_runner_sha256': HARNESS_SHA, 'native_fixture_sha256': NATIVE_FIXTURE_SHA,
              'shared_fixture_sha256': SHARED_SHA, 'ledger_fixture_sha256': LEDGER_SHA,
              'hermes_revision': revision, 'native_launcher': {'mode': 'isolated native source launcher, existing legacy 3.11 libraries', 'python': versions[0], 'openai': versions[1], 'aiohttp': versions[2]}, 'python_version': sys.version.split()[0], 'tokenizers_version': tokenizers.__version__,
              'jinja2_version': jinja2.__version__, 'started_utc': now(), 'trials': [], 'skipped_repeats': []}
    blocked = set()
    with args.lock.open('r+b') as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        for repeat in range(1, args.repeats + 1):
            modes = args.modes if repeat % 2 else list(reversed(args.modes))
            for mode in modes:
                if mode in blocked:
                    report['skipped_repeats'].append({'mode': mode, 'repeat': repeat, 'reason': 'Repeated admission prevented by prior blocker'})
                    continue
                result = trial(args, namespace, shared, ledger, tokenizer, mode, repeat, args.out / f'{repeat}-{mode}')
                report['trials'].append(result)
                write(args.out / 'report.json', report)
                if result['status'] == 'teardown_incomplete':
                    raise RuntimeError('Cannot resume with previous listener alive')
                if result['status'] == 'blocked' and not result.get('native'):
                    blocked.add(mode)
    report['finished_utc'] = now()
    write(args.out / 'report.json', report)


if __name__ == '__main__':
    main()
