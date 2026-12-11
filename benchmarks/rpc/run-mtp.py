#!/usr/bin/env python3
"""Time matched short Qwen4 MTP4 chat prompts on one Mac and optionally over RDMA."""

import argparse
import importlib.util
import json
from pathlib import Path
import socket
import statistics
import subprocess
import time
from urllib.error import URLError


HERE = Path(__file__).resolve().parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rpc = load_module('rpc_bench', HERE / 'run-split.py')
api = load_module('mac_ai_bench', HERE.parents[1] / 'scripts/mac-ai-bench.py')


def check_health(address, process, log_path):
    for _ in range(180):
        if process.poll() is not None:
            raise RuntimeError(log_path.read_text(errors='replace')[-5000:])
        try:
            with api.request(f'{address}/health', timeout=2) as response:
                if json.load(response).get('status') == 'ok':
                    return
        except (URLError, TimeoutError):
            pass
        time.sleep(.5)
    raise RuntimeError(f'Timed out starting the server: {log_path.read_text(errors="replace")[-5000:]}')


def run_server_case(args, logs, mode, *, split):
    address = f'http://127.0.0.1:{args.port}'
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', args.port))
    options = [
        str(args.binary / 'llama-server'), '--model', str(args.model), '--alias', api.MODELS['qwen4'],
        '--host', '127.0.0.1', '--port', str(args.port), '--ctx-size', '4096', '--parallel', '1',
        '--n-gpu-layers', 'all', '--flash-attn', 'on', '--jinja', '--no-webui', '--metrics',
        '--cache-type-k', 'q8_0', '--cache-type-v', 'q8_0', '--spec-type', 'draft-mtp',
        '--spec-draft-n-max', '4', '--reasoning-effort', 'low', '--verbose',
    ]
    env = dict(rpc.rpc_environment('rdma'), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    if split:
        options.extend(['--rpc', args.endpoint, '--split-mode', 'layer', '--tensor-split', '1,1', '--load-mode', 'none'])
    print(f'Running {mode}', flush=True)
    log_path = logs / f'{mode}.log'
    with log_path.open('w') as log:
        server = subprocess.Popen(options, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            check_health(address, server, log_path)
            if split:
                rpc.verify_transport(log_path.read_text(errors='replace'), 'rdma')
            api.stream_completion(address, api.MODELS['qwen4'], 'Reply with just OK.', 8)
            samples = []
            for index in range(3):
                prompt = (
                    f'Fixture {index + 1}. Here is a synthetic Python repository.\n'
                    f'```python\n{api.synthetic_code(14)}\n```\n'
                    'Write a numbered sentence about what each of the first fourteen functions does.'
                )
                sample, _ = api.stream_completion(address, api.MODELS['qwen4'], prompt, 128)
                samples.append(sample)
                print({key: sample[key] for key in ('completion_tokens', 'first_token_seconds',
                                                    'decode_tokens_per_second')}, flush=True)
            with api.request(f'{address}/metrics', timeout=5) as response:
                metrics = {line.split()[0]: float(line.split()[1]) for line in response.read().decode().splitlines()
                           if line.startswith(('llamacpp:spec_decode_num_draft_tokens_total ',
                                               'llamacpp:spec_decode_num_accepted_tokens_total '))}
            api.put_json(logs / f'{mode}.json', {'samples': samples, 'metrics': metrics})
            accepted = metrics.get('llamacpp:spec_decode_num_accepted_tokens_total', 0)
            drafted = metrics.get('llamacpp:spec_decode_num_draft_tokens_total', 0)
            if not 0 < accepted <= drafted:
                raise RuntimeError('Expected nonzero speculative acceptance counters.')
            print(f'{mode} median decode: {statistics.median(x["decode_tokens_per_second"] for x in samples)} '
                  f'tok/s; {metrics}', flush=True)
        finally:
            rpc.stop_process(server)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    rpc.add_options(parser)
    parser.add_argument('--port', type=int, default=18083, help='loopback chat server port')
    parser.add_argument('--split', action='store_true', help='also run the RDMA split with the authorized worker')
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Use an unprivileged loopback port.')
    rpc.validate_options(parser, args, split=args.split, executable='llama-server')
    logs = rpc.log_directory(args, 'qwen-mtp4-')
    print(f'Results directory: {logs}', flush=True)
    run_server_case(args, logs, 'solo-mtp4', split=False)
    if args.split:
        # Give the split case a different loopback port to avoid a race with TIME_WAIT.
        args.port = api.free_port()
        with rpc.worker(args, logs, transport='rdma', label='rdma-mtp4'):
            run_server_case(args, logs, 'split-rdma-mtp4', split=True)


if __name__ == '__main__':
    main()
