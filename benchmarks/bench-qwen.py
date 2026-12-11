#!/usr/bin/env python3
"""Compare pinned Qwen4 serving stacks using fresh loopback endpoints."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import statistics
import subprocess
import tempfile
import time
from urllib.error import URLError


here = Path(__file__).resolve().parent
scripts = here.parent / 'scripts'
bench_spec = importlib.util.spec_from_file_location('mac_ai_bench', scripts / 'mac-ai-bench.py')
bench = importlib.util.module_from_spec(bench_spec)
bench_spec.loader.exec_module(bench)
model = bench.MODELS['qwen4']
target = Path('models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf')
case_names = ('upstream-mtp4', 'unsloth-mtp4', 'unsloth-dflash2', 'splash-dflash2')
prompt_sizes = (('short', 14), ('medium', 65), ('long', 230))


def start_options(case, port, args):
    main = args.model or args.runtime / target
    if case == 'splash-dflash2':
        splash = args.assets / 'splash/splash-1.8.0-arm64-macos26'
        splash_draft = args.assets / 'models/Qwen4-35B-A3B-DFlash2'
        return [str(splash / 'python/bin/python3'), '-s', '-u', str(splash / 'install/launcher.py'), 'serve',
                '--model', 'unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL', '--model-dir', str(main),
                '--draft-model', str(splash_draft), '--language-only', '--host', '127.0.0.1',
                '--port', str(port), '--max-context', '64K', '--kv-format', 'int8', '--max-cache-disk', '4G',
                '--no-webui', '--offline', '--served-model-name', model, '--announce-served-name']

    binary = (args.runtime / 'llama-b13104/llama-server' if case == 'upstream-mtp4'
              else args.assets / 'unsloth-runtime/llama-b13121-mix-3cb2ae4/llama-server')
    options = [str(binary), '--model', str(main), '--alias', model,
               '--host', '127.0.0.1', '--port', str(port), '--ctx-size', '65536', '--parallel', '1',
               '--n-gpu-layers', 'all', '--flash-attn', 'on', '--jinja', '--no-webui', '--metrics',
               '--cache-type-k', 'q8_0', '--cache-type-v', 'q8_0', '--reasoning-effort', 'low']
    if case == 'unsloth-dflash2':
        gguf_draft = args.assets / 'models/Qwen4-35B-A3B-GGUF/MTP/dflash-Qwen4-35B-A3B-Q4_K_M.gguf'
        return [*options, '--spec-type', 'draft-dflash2', '--spec-draft-n-max', '7', '-md', str(gguf_draft)]
    return [*options, '--spec-type', 'draft-mtp', '--spec-draft-n-max', '4']


def check_health(base, process, log):
    deadline = time.monotonic() + 130
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f'Process exited {process.returncode}: {log.read_text(errors="replace")[-2000:]}')
        try:
            with bench.request(base + '/v1/models', timeout=2) as response:
                if any(item.get('id') == model for item in json.load(response).get('data', [])):
                    return
        except (URLError, TimeoutError):
            pass
        time.sleep(.5)
    raise RuntimeError(f'Timed out waiting for model API: {log.read_text(errors="replace")[-2000:]}')


def tool_call(base):
    request = {
        'model': model,
        'messages': [{'role': 'user', 'content': 'Use the lookup_note tool to find note code BLUE-PINE. Call the tool now.'}],
        'tools': [{'type': 'function', 'function': {'name': 'lookup_note', 'description': 'Look up a note code.',
                  'parameters': {'type': 'object', 'properties': {'code': {'type': 'string'}}, 'required': ['code']}}}],
        'tool_choice': 'auto', 'max_tokens': 96, 'temperature': 0,
        'chat_template_kwargs': {'enable_thinking': False}, 'reasoning_effort': 'off',
    }
    with bench.request(base + '/v1/chat/completions', request, timeout=40) as response:
        message = json.load(response)['choices'][0]['message']
    for call in message.get('tool_calls') or []:
        function = call['function']
        if function['name'] == 'lookup_note' and json.loads(function['arguments']).get('code') == 'BLUE-PINE':
            return True
    return False


def hermes_validation(port, folder, case, runtime):
    script = scripts / 'mac-local-ai.sh'
    mode = 'splash' if case == 'splash-dflash2' else 'qwen4'
    profile = 'mac-ai-research'
    env = dict(os.environ, HERMES_HOME=str(folder / 'hermes'), MAC_AI_ROOT=str(runtime),
               MAC_AI_HARNESS_PORT=str(port), MAC_AI_QWEN4_PORT=str(port), MAC_AI_SPLASH_PORT=str(port),
               PYTHONDONTWRITEBYTECODE='1')
    bench.shell_status(script, ['hermes-setup', mode, profile], env, folder / 'setup.log', 150)
    result = {}
    for name, validation in (
        ('tool_round_trip', lambda: bench.shell_status(script, ['smoke', mode], env, folder / 'tool.log', 80)),
        ('delegation', lambda: bench.shell_status(script, ['hermes-smoke', mode, '--profile', profile],
                                                  env, folder / 'delegation.log', 180)),
        ('coding', lambda: bench.test_coding_task(script, mode, profile, env, folder / 'coding-fixture')),
    ):
        start = time.monotonic()
        try:
            evidence = validation()
            result[name] = {'passed': True, 'seconds': round(time.monotonic() - start, 2), 'result': evidence}
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            result[name] = {'passed': False, 'seconds': round(time.monotonic() - start, 2), 'error': str(error)}
        print(f'Hermes {name}: {result[name]}', flush=True)
    return result


def run_case(case, port, args, lab):
    base = f'http://127.0.0.1:{port}'
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', port))
    log = lab / f'{case}.log'
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               SPLASH_DATA_DIR=str(lab / 'splash-state'), HF_HUB_CACHE=str(lab / 'hf-cache'))
    results = {'case': case, 'workloads': {}}
    print(f'Starting {case}', flush=True)
    with log.open('w') as file:
        process = subprocess.Popen(start_options(case, port, args), stdout=file, stderr=subprocess.STDOUT, env=env,
                                   start_new_session=True)
        try:
            check_health(base, process, log)
            bench.stream_completion(base, model, 'Reply with just OK.', 8)
            for label, functions in prompt_sizes:
                observations = []
                for index in range(args.repeats):
                    fixture = f'Fixture {index + 21 + functions}. Here is a synthetic Python repository.\n'
                    fixture += f'```python\n{bench.synthetic_code(functions)}\n```\n'
                    fixture += 'Write one numbered sentence for each of the first 30 functions until you finish all available functions.'
                    metrics, answer = bench.stream_completion(base, model, fixture, 128)
                    if metrics['completion_tokens'] < 32:
                        raise RuntimeError(f'{label}: response too short for decode measurement: {answer!r}')
                    observations.append(metrics)
                results['workloads'][label] = observations
                print(label, statistics.median(x['decode_tokens_per_second'] for x in observations),
                      statistics.median(x['first_token_seconds'] for x in observations), flush=True)
            results['tool_call'] = tool_call(base)
            if args.recall:
                try:
                    results['extended_recall'] = {'passed': True, **bench.test_far_context(base, model)}
                except (RuntimeError, OSError) as error:
                    results['extended_recall'] = {'passed': False, 'error': str(error)}
                print(f'Extended recall: {results["extended_recall"]}', flush=True)
            if args.hermes:
                folder = Path(tempfile.mkdtemp(prefix='hermes-validation-', dir=lab))
                try:
                    results['hermes'] = hermes_validation(port, folder, case, args.runtime)
                except (RuntimeError, subprocess.TimeoutExpired) as error:
                    results['hermes'] = {'error': str(error)}
            if case.startswith(('upstream', 'unsloth')):
                with bench.request(base + '/metrics', timeout=5) as response:
                    page = response.read().decode()
                matches = re.findall(r'^llamacpp:(spec_decode_num_(?:draft|accepted)_tokens_total) (\S+)', page, re.M)
                results['speculation'] = {key: float(value) for key, value in matches}
        finally:
            bench.stop_group(process)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', choices=case_names, nargs='+')
    parser.add_argument('--runtime', type=Path, default=Path('/Users/Shared/mac-local-ai'))
    parser.add_argument('--model', type=Path, help='first shard of the Qwen4 GGUF')
    parser.add_argument('--assets', type=Path, default=here.parent / '.bench-assets')
    parser.add_argument('--results', type=Path, default=here.parent / 'benchmark-runs',
                        help='parent for a fresh result directory')
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('--port', type=int, default=18084, help='first loopback port for consecutive cases')
    parser.add_argument('--recall', action='store_true')
    parser.add_argument('--hermes', action='store_true')
    args = parser.parse_args()
    if args.repeats < 1 or not 1024 <= args.port <= 65536 - len(args.cases):
        parser.error('Choose a positive repetition count and unprivileged loopback ports.')
    if len(args.cases) != len(set(args.cases)):
        parser.error('List each case at most once.')
    args.runtime = args.runtime.resolve()
    args.assets = args.assets.resolve()
    args.results.mkdir(parents=True, exist_ok=True)
    lab = Path(tempfile.mkdtemp(prefix='qwen-serving-', dir=args.results.resolve()))
    print(f'Results directory: {lab}', flush=True)
    failed = False
    for index, case in enumerate(args.cases):
        try:
            result = run_case(case, args.port + index, args, lab)
        except (OSError, RuntimeError, ValueError, KeyError) as error:
            print(f'{case}: {error}', flush=True)
            result = {'case': case, 'error': str(error)}
        bench.put_json(lab / f'{case}.json', result)
        checks = [result.get('tool_call')]
        if args.recall:
            checks.append(result.get('extended_recall', {}).get('passed'))
        if args.hermes:
            evidence = result.get('hermes', {})
            checks.extend(evidence.get(name, {}).get('passed') for name in ('tool_round_trip', 'delegation', 'coding'))
        failed |= not all(checks)
        print(f'{case}: result saved', flush=True)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
