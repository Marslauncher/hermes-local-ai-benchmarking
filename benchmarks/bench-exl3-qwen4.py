#!/usr/bin/env python3
"""Compare native MTP and ordinary decode in a pinned Qwen4 EXL3 server."""

import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener


RUNTIME_COMMIT = '399ca6b02c6c5fda347d6d63cda7cd14bee5ba38'
MODEL_COMMIT = '4b07b1e7bfd866da9dfba015050ce1fc77465528'
PLE_SHA256 = '419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4'
MODEL_ID = 'qwen4-exl3'
CLIENT = build_opener(ProxyHandler({}))
FIXTURES = (('short', 20), ('medium', 180), ('long', 1435))


def load_ledger():
    path = Path(__file__).parent / 'long-context/splash-context-bench.py'
    spec = importlib.util.spec_from_file_location('context_ledger', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def request(base, path, body=None, timeout=240):
    payload = json.dumps(body).encode() if body is not None else None
    headers = {'Content-Type': 'application/json'} if payload is not None else {}
    return CLIENT.open(Request(base + path, data=payload, headers=headers), timeout=timeout)


def read_json(base, path, body=None, timeout=240):
    with request(base, path, body, timeout) as response:
        return json.load(response)


def validate_model(model_path, ple):
    index = json.loads((model_path / 'model.safetensors.index.json').read_text())['weight_map']
    available = set()
    for path in sorted(model_path.glob('*.safetensors')):
        with path.open('rb') as stream:
            header_size = struct.unpack('<Q', stream.read(8))[0]
            if not 1 <= header_size <= 100_000_000:
                raise ValueError(f'Unexpected safetensors header in {path.name}')
            header = json.loads(stream.read(header_size))
        actual = set(header) - {'__metadata__'}
        documented = {key for key, filename in index.items() if filename == path.name}
        if actual != documented:
            raise ValueError(f'Model index mismatch for {path.name}')
        available.update(actual)
    missing = set(index) - available
    if not available or any('.ple.ple_embedding.ngram_embedding.' not in key for key in missing):
        raise ValueError('The staged checkpoint is missing non-PLE tensors.')
    with ple.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != PLE_SHA256:
            raise ValueError('Use the IQ4_NL sidecar from the pinned stock Qwen4 GGUF.')
    return {'retained_tensors': len(available), 'omitted_bf16_ple_tensors': len(missing)}


def serve(launcher_args):
    import mlx.core as mx
    from mlx_exl3 import cli
    from mlx_exl3.models.qwen4_moe import Qwen4MoeModel

    attach = Qwen4MoeModel.attach_ple_mmap
    create = cli.create_app
    attached = {}

    def checked_attach(model, path):
        count = attach(model, path)
        layers = model.model.language_model.layers
        expected = sum(layer.ple is not None for layer in layers)
        if not expected or count != expected:
            raise RuntimeError(f'EXL3 attached {count} of {expected} expected PLE tables.')
        attached.update({'attached': count, 'expected': expected})
        return count

    def measured_app(*args, **kwargs):
        app = create(*args, **kwargs)

        @app.get('/bench/metal')
        def metal_memory():
            return {'active_bytes': mx.get_active_memory(), 'peak_bytes': mx.get_peak_memory(),
                    'cache_bytes': mx.get_cache_memory(), 'ple': attached}
        return app

    Qwen4MoeModel.attach_ple_mmap = checked_attach
    cli.create_app = measured_app
    return cli.main(launcher_args)


def measure(base, prompt, expected, suffix=''):
    body = {
        'model': MODEL_ID, 'messages': prompt['messages'], 'temperature': 0, 'seed': 321,
        'chat_template_kwargs': {'enable_thinking': False, 'reasoning_effort': 'off'},
        'max_tokens': 192, 'stream': True, 'stream_options': {'include_usage': True},
    }
    if suffix:
        body['messages'][0]['content'] = suffix + body['messages'][0]['content']
    started = time.monotonic()
    first = last = None
    answer = []
    usage = {}
    done = False
    with request(base, '/v1/chat/completions', body, timeout=420) as response:
        for raw in response:
            line = raw.decode().strip()
            if line == 'data: [DONE]':
                done = True
                break
            if not line.startswith('data: '):
                continue
            event = json.loads(line[6:])
            usage = event.get('usage') or usage
            for choice in event.get('choices', []):
                if content := choice.get('delta', {}).get('content'):
                    last = time.monotonic()
                    if first is None:
                        first = last
                    answer.append(content)
    if not done or first is None or not usage.get('completion_tokens'):
        raise RuntimeError('EXL3 did not complete the streaming response with usable counts.')
    content = ''.join(answer)
    count = usage['completion_tokens']
    return {'input_tokens': usage['prompt_tokens'], 'output_tokens': count,
            'first_token_s': round(first-started, 3), 'wall_s': round(time.monotonic()-started, 3),
            'decode_tok_s': round((count-1)/(last-first), 2) if last > first else None,
            'retrieved': sum(code in content for code in expected), 'expected': len(expected),
            'output_sha256': hashlib.sha256(content.encode()).hexdigest(),
            'metal': read_json(base, '/bench/metal', timeout=8)}


def check_tools(base):
    tools = [{'type': 'function', 'function': {'name': 'lookup_fixture',
              'description': 'Read the test code for a named fixture.',
              'parameters': {'type': 'object', 'properties': {'name': {'type': 'string'}},
                             'required': ['name']}}}]
    body = {'model': MODEL_ID, 'tools': tools, 'temperature': 0, 'max_tokens': 128,
            'chat_template_kwargs': {'enable_thinking': False, 'reasoning_effort': 'off'},
            'messages': [{'role': 'user', 'content': 'Use lookup_fixture for the fixture named inventory. '
                          'After the tool replies, return its value exactly.'}]}
    first = read_json(base, '/v1/chat/completions', body, timeout=45)['choices'][0]
    message = first['message']
    calls = message.get('tool_calls') or []
    expected_call = any(item['function']['name'] == 'lookup_fixture' and
                        json.loads(item['function']['arguments']) == {'name': 'inventory'} for item in calls)
    if not expected_call:
        return {'structured_call': False, 'tool_value_returned': False, 'finish': first['finish_reason']}
    nonce = 'EXL3-FIXTURE-81275'
    body['messages'] += [message] + [
        {'role': 'tool', 'tool_call_id': item['id'], 'name': item['function']['name'],
         'content': json.dumps({'code': nonce})} for item in calls]
    second = read_json(base, '/v1/chat/completions', body, timeout=45)['choices'][0]['message']
    return {'structured_call': True, 'tool_value_returned': nonce in (second.get('content') or ''),
            'finish': first['finish_reason']}


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def check_hermes(hermes, base, result):
    route = {'provider': 'custom', 'base_url': base + '/v1', 'api_mode': 'chat_completions',
             'api_key': 'mac-ai-loopback'}
    settings = {'model': {**route, 'default': MODEL_ID, 'context_length': 65536},
                'agent': {'reasoning_effort': 'low', 'run_budget_seconds': 90},
                'delegation': {**route, 'model': MODEL_ID, 'max_concurrent_children': 1},
                'gateway': {'unmanaged_idle_exit_seconds': 2}, 'fallback_providers': []}
    with tempfile.TemporaryDirectory(prefix='exl3-hermes-') as directory:
        work = Path(directory)
        home = work / 'hermes'
        home.mkdir(mode=0o700)
        (home / 'config.yaml').write_text(json.dumps(settings))
        primary, worker = 'ELM-846314', 'ELM-369825'
        (work / 'primary.txt').write_text(primary + '\n')
        (work / 'worker.txt').write_text(worker + '\n')
        env = {name: os.environ[name] for name in ('HOME', 'PATH', 'LANG', 'LC_ALL', 'USER', 'TMPDIR')
               if name in os.environ}
        env.update(HERMES_HOME=str(home), HERMES_DISABLE_LAZY_INSTALLS='1',
                   NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost')
        command = [str(hermes), 'chat', '--cli', '--oneshot', '--ignore-rules',
                   '--format', 'stream-json', '--in', str(work), '--reasoning', 'low',
                   '--max-turns', '12', '-t', 'file,delegation', '-q',
                   'Read primary.txt with read_file. Use delegate_task to have one child read worker.txt '
                   'with read_file and return its code. Report both codes. Keep both files unchanged.']
        started = time.monotonic()
        timed_out = False
        with (result / 'hermes.private.log').open('w') as error_log:
            proc = subprocess.Popen(command, cwd=work, env=env, start_new_session=True,
                                    stdout=subprocess.PIPE, stderr=error_log, text=True)
            try:
                output, _ = proc.communicate(timeout=110)
            except subprocess.TimeoutExpired:
                timed_out = True
                stop(proc)
                output, _ = proc.communicate()
            finally:
                stop(proc)
        events = []
        for line in output.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
        (result / 'hermes.private.jsonl').write_text(output)
        tool_codes = {}
        for tool, code in [('read_file', primary), ('delegate_task', worker)]:
            tool_codes[tool] = any(e.get('type') == 'tool_result' and e.get('name') == tool
                                   and not e.get('is_error') and code in str(e.get('output', ''))
                                   for e in events)
        returned_both = any(e.get('type') == 'result' and e.get('exit_code') == 0
                            and primary in e.get('text', '') and worker in e.get('text', '')
                            for e in events)
        return {**tool_codes, 'returned_both': returned_both, 'cli_exit_code': proc.returncode,
                'timed_out': timed_out, 'wall_s': round(time.monotonic()-started, 3)}


@contextmanager
def running_server(args, mode, base, result):
    command = [sys.executable, str(Path(__file__).resolve()), 'serve', str(args.model),
               '--host', '127.0.0.1', '--port', str(args.port), '--model-id', MODEL_ID,
               '--speculative', mode, '--draft-tokens', '2']
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               MLX_EXL3_PLE_GGUF=str(args.ple), PYTHONDONTWRITEBYTECODE='1')
    with (result / f'{mode}-server.log').open('w') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    health = read_json(base, '/health', timeout=2)
                except (OSError, URLError, ValueError):
                    time.sleep(1)
                    continue
                if health.get('model') != MODEL_ID or health.get('speculative') != mode:
                    raise RuntimeError('EXL3 health response did not match the requested test arm.')
                break
            else:
                raise RuntimeError(f'{mode} server failed to start. See its private server log.')
            yield health
        finally:
            stop(process)


def save(result, report):
    staged = result / '.results.json.tmp'
    staged.write_text(json.dumps(report, indent=2) + '\n')
    staged.replace(result / 'results.json')


def run(args):
    result = args.result.resolve()
    result.mkdir(parents=True, exist_ok=False)
    base = f'http://127.0.0.1:{args.port}'
    ledger = load_ledger()
    records = [ledger.record(i) for i in range(1450)]
    report = {'host': args.host_label, 'runtime_commit': RUNTIME_COMMIT, 'model_commit': MODEL_COMMIT,
              'ple_sha256': PLE_SHA256, 'checkpoint': validate_model(args.model, args.ple), 'arms': {}}
    helper = args.runtime_root / 'mac-ai-splash.sh'
    prior = subprocess.check_output([str(helper), 'suspend'], text=True, timeout=20).strip() == 'suspended'
    try:
        for mode in ('none', 'mtp'):
            try:
                with running_server(args, mode, base, result) as health:
                    arm = report['arms'][mode] = {'health': health, 'cases': {}}
                    for label, count in FIXTURES:
                        prompt, expected = ledger.prompt(records, count, 'mlx-exl3-' + label)
                        # Independent cold prompts within each runtime, identical across the two arms.
                        sample = measure(base, prompt, expected, suffix=f'Run label {label}.\n')
                        arm['cases'][label] = sample
                        print(f'{mode} {label}: {sample["input_tokens"]:,} input, '
                              f'{sample["decode_tok_s"]} tok/s, {sample["retrieved"]}/3 recall', flush=True)
                        save(result, report)
                    arm['tools'] = check_tools(base)
                    save(result, report)
                    if mode == 'mtp' and args.hermes is not None:
                        arm['hermes'] = check_hermes(args.hermes.resolve(), base, result)
                        save(result, report)
            except (OSError, RuntimeError, ValueError) as error:
                report['arms'].setdefault(mode, {})['error'] = str(error)
                print(f'{mode} failed: {error}', flush=True)
                save(result, report)
    finally:
        if prior:
            subprocess.run([str(helper), 'start'], check=True, timeout=125)
    return int(any('error' in arm for arm in report['arms'].values()))


if __name__ == '__main__':
    if sys.argv[1:2] == ['serve']:
        raise SystemExit(serve(sys.argv[1:]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    parser.add_argument('--model', required=True, type=Path)
    parser.add_argument('--ple', required=True, type=Path)
    parser.add_argument('--runtime-root', type=Path, default=Path('/Users/Shared/mac-local-ai'))
    parser.add_argument('--host-label', default='primary')
    parser.add_argument('--port', type=int, default=18184)
    parser.add_argument('--hermes', type=Path, help='direct installed Hermes CLI for the MTP integration check')
    opts = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    raise SystemExit(run(opts))
