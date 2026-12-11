#!/usr/bin/env python3
"""Run the Qwen4 512-token prefill and 128-token decode microbenchmarks."""

import argparse
from contextlib import contextmanager
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import time


HERE = Path(__file__).resolve().parent
MODEL_FILE = 'models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf'


def add_options(parser):
    parser.add_argument('--runtime', type=Path, default=Path('/Users/Shared/mac-local-ai'))
    parser.add_argument('--model', type=Path, help='first shard of the Qwen4 GGUF')
    parser.add_argument('--results', type=Path, default=HERE.parents[1] / 'benchmark-runs',
                        help='parent for a fresh result directory')
    parser.add_argument('--peer', help='explicit SSH alias or user@host for the authorized worker')
    parser.add_argument('--ssh-key', type=Path, help='an existing SSH identity (kept outside the repo)')
    parser.add_argument('--rpc-address', type=ipaddress.IPv4Address,
                        help='dedicated private IPv4 address already configured on the worker')
    parser.add_argument('--rpc-port', type=int, default=50552)
    parser.add_argument('--worker-binary', type=Path,
                        default=Path('/Users/Shared/mac-local-ai/llama-b13104/ggml-rpc-server'))


def validate_options(parser, args, *, split, executable):
    args.runtime = args.runtime.resolve()
    args.binary = args.runtime / 'llama-b13104'
    args.model = (args.model or args.runtime / MODEL_FILE).resolve()
    if not args.model.is_file() or not os.access(args.binary / executable, os.X_OK):
        parser.error(f'The target GGUF and b13104 {executable} must be installed locally.')
    if not split:
        return
    if not args.peer or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*', args.peer):
        parser.error('A split test requires --peer with an existing authorized SSH alias or user@host.')
    address = args.rpc_address
    if (address is None or not address.is_private or address.is_loopback or address.is_unspecified
            or address.is_multicast or address.is_reserved):
        parser.error('A split test requires --rpc-address on the worker’s private Thunderbolt interface.')
    if not 1024 <= args.rpc_port <= 65535 or not args.worker_binary.is_absolute():
        parser.error('Use an unprivileged --rpc-port and an absolute --worker-binary path on the worker.')
    args.endpoint = f'{address}:{args.rpc_port}'
    args.ssh = ['/usr/bin/ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                '-o', 'ConnectTimeout=5', '-o', 'ControlMaster=no', '-o', 'ControlPath=none']
    if args.ssh_key:
        if not args.ssh_key.is_file():
            parser.error('--ssh-key must point to an existing identity.')
        args.ssh.extend(['-i', str(args.ssh_key.resolve()), '-o', 'IdentitiesOnly=yes'])


def log_directory(args, prefix):
    args.results.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=args.results.resolve()))


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=6)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for_port_release(args, *, attempts):
    command = f'/usr/sbin/lsof -nP -iTCP:{args.rpc_port} -sTCP:LISTEN'
    for _ in range(attempts):
        result = subprocess.run([*args.ssh, args.peer, command], capture_output=True, text=True, timeout=12)
        if result.returncode == 1 and not result.stdout and not result.stderr:
            return
        if attempts > 1:
            time.sleep(1)
    raise RuntimeError(f'Could not verify the worker port is free: {result.stdout} {result.stderr}')


def rpc_environment(mode):
    environment = os.environ.copy()
    environment.pop('GGML_RPC_NO_RDMA', None)
    environment['GGML_RPC_DEBUG'] = '1'
    if mode == 'tcp':
        environment['GGML_RPC_NO_RDMA'] = '1'
    return environment


@contextmanager
def worker(args, logs, *, transport, label):
    wait_for_port_release(args, attempts=1)
    options = ['GGML_RPC_DEBUG=1']
    if transport == 'tcp':
        options.append('GGML_RPC_NO_RDMA=1')
    remote = shlex.join([
        '/usr/bin/perl', '-e', 'alarm shift; exec @ARGV', '220', '/usr/bin/env', '-u', 'GGML_RPC_NO_RDMA',
        *options, str(args.worker_binary), '-d', 'MTL0', '-H', str(args.rpc_address), '-p', str(args.rpc_port),
    ])
    worker_log = logs / f'worker-{label}.log'
    with worker_log.open('w') as destination:
        process = subprocess.Popen([*args.ssh, '-tt', args.peer, 'exec ' + remote], stdin=subprocess.DEVNULL,
                                   stdout=destination, stderr=subprocess.STDOUT)
        try:
            for _ in range(80):
                output = worker_log.read_text(errors='replace')
                if process.poll() is not None:
                    raise RuntimeError(f'Worker exited early: {output[-2000:]}')
                if 'starting rpc server' in output.lower() or 'listening' in output.lower():
                    break
                time.sleep(.25)
            else:
                raise RuntimeError(f'Worker did not start: {output[-2000:]}')
            yield
        finally:
            stop_process(process)
            wait_for_port_release(args, attempts=5)


def verify_transport(text, expected):
    handshakes = set(re.findall(r'handshake ok:[^\n]*transport:\s*(\w+)', text))
    if handshakes != {expected.upper()}:
        raise RuntimeError(f'Expected only {expected.upper()} handshakes, got {sorted(handshakes)}.')
    for name, pattern in (('local Metal', r'MTL\d+\s+model buffer size\s*=\s*([\d.]+)'),
                          ('remote Metal', r'RPC\d+\[[^\n]+?\]\s+model buffer size\s*=\s*([\d.]+)')):
        sizes = [float(size) for size in re.findall(pattern, text)]
        if not any(sizes):
            raise RuntimeError(f'No nonzero {name} model buffer was recorded.')


def run_bench(args, logs, mode):
    options = [str(args.binary / 'llama-bench'), '-m', str(args.model), '--offline', '-p', '512', '-n', '128',
               '-b', '512', '-ub', '512', '-ngl', '-1', '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
               '-r', '3', '-v', '-o', 'json']
    if mode != 'solo':
        options.extend(['--rpc', args.endpoint, '-sm', 'layer', '-ts', '1/1', '-lm', 'none'])
    result_file = logs / f'{mode}.json'
    client_log = logs / f'{mode}.log'
    with result_file.open('w') as stdout, client_log.open('w') as stderr:
        result = subprocess.run(options, stdout=stdout, stderr=stderr, env=rpc_environment(mode), timeout=180)
    text = client_log.read_text(errors='replace')
    if result.returncode:
        raise RuntimeError('\n'.join(text.splitlines()[-35:]))
    if mode != 'solo':
        verify_transport(text, mode)
    for row in json.loads(result_file.read_text()):
        print({key: row[key] for key in ('n_prompt', 'n_gen', 'avg_ts', 'stddev_ts')}, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_options(parser)
    parser.add_argument('--mode', choices=('solo', 'rdma', 'tcp'), action='append',
                        help='repeat for multiple modes (default: solo)')
    args = parser.parse_args()
    modes = tuple(dict.fromkeys(args.mode or ['solo']))
    validate_options(parser, args, split=any(mode != 'solo' for mode in modes), executable='llama-bench')
    logs = log_directory(args, 'qwen-rpc-')
    print(f'Results directory: {logs}', flush=True)
    for mode in modes:
        print(f'Running {mode}', flush=True)
        if mode == 'solo':
            run_bench(args, logs, mode)
        else:
            with worker(args, logs, transport=mode, label=mode):
                run_bench(args, logs, mode)


if __name__ == '__main__':
    main()
