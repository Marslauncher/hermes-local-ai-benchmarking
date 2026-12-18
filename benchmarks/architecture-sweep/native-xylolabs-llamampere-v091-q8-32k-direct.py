#!/usr/bin/env python3
"""Compare direct Xylolabs 32K Q8 KV baseline and MTP3, preserving native Hermes admission floor."""
import argparse
from datetime import datetime, timezone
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
from threading import Event, Thread
import time
from urllib.request import build_opener, ProxyHandler

REV = '4b9f97b8dfdef0a8ab95b4bc22293dac5bfc462e'
PAIRS = {
    'target': ('Qwen4-35B-A3B-24GB-VRAM-FULL.gguf', 21424199264, 'd4190078a44418aca3f7573ee8e8446904e7d03d0763d098b7907cd6feb20d0d'),
    'draft': ('mtp-Qwen4-35B-A3B-Q4_K_M.gguf', 1303576544, 'ef4f78f67a203efeeec9027e971a1407fd34d7efd067dc4a4c86baa567b071a8'),
}
EXE_SHA = 'ba211b9d6201c8afe5138810e882d926bf77999b63e47e565c0813f527c97a64'
PIN = 'eb035d1442fcf5068c5104d55a38a25d3cd510cf'
RELEASE_ASSET_SHA = '6567f8be78880eb9b468f49da5ab0def7883a6ad7263563b3c033ff062d64177'
RUNNER_SHA = '7b1e0c660cf308b02f53096e7f23ec50e5b988e6558d4ad99c057e42567c1d72'
FIXTURE_SHA = '598615a9b45a400f4a5ad24cc5c403f73bcc78d123b840b34bf11bfd87568ddf'
CONTEXT = 32768
ALIAS = 'mac-ai-qwen4'
KV = 'q8_0'
WEB = build_opener(ProxyHandler({}))


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def gpu():
    keys = ('memory.free', 'memory.used', 'utilization.gpu', 'power.draw', 'clocks.sm', 'clocks.mem', 'temperature.gpu')
    result = subprocess.check_output(['nvidia-smi.exe', '--query-gpu=' + ','.join(keys), '--format=csv,noheader,nounits'], text=True, timeout=8)
    return dict(zip(keys, (float(value.strip()) for value in result.strip().split(',')), strict=True))


def ram():
    return float(subprocess.check_output(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024'], text=True, timeout=15).strip())


def clean_telemetry(lines):
    fields = []
    for line in lines:
        if re.search(r'offloaded \d+/\d+ layers|(?:model|KV|RS|recurrent) buffer size|[KV] \([qf]\d', line):
            fields.append(line.strip())
    return fields


def actual_cuda(fields, draft):
    offloaded = re.findall(r'offloaded (\d+)/(\d+) layers', '\n'.join(fields))
    expected = 2 if draft else 1
    if len(offloaded) != expected or any(a != b for a, b in offloaded):
        return False
    model = [line for line in fields if 'model buffer size' in line]
    kv = [line for line in fields if 'KV buffer size' in line]
    format_lines = [line for line in fields if 'K (q8_0)' in line and 'V (q8_0)' in line]
    resident = model + kv + [line for line in fields if re.search(r'\b(?:RS|recurrent) buffer size', line)]
    return len(model) == expected and len(kv) == expected * 2 and len(format_lines) == expected * 2 and all('CUDA0' in line for line in resident)


def native_trial(namespace, endpoint, output):
    fixture_path = namespace['SOURCE']
    fixtures = runpy.run_path(str(fixture_path))
    hermes = shutil.which('hermes.exe')
    if not hermes:
        raise RuntimeError('Installed Hermes Agent unavailable')
    result = namespace['run_trial'](hermes, endpoint, ALIAS, CONTEXT, output,
                                    fixtures['FIXTURES']['dependency-stages'], fixtures['write_fixture'])
    events = list(namespace['stream_events'](output / 'events.jsonl'))
    final = next((event for event in reversed(events) if event.get('type') == 'result'), {})
    result.update(visible_final_answer=bool(str(final.get('text', '')).strip()), reasoning='low',
                  deadline_seconds=180, fixture='dependency-stages')
    state = output / 'hermes' / 'state.db'
    if state.is_file():
        with sqlite3.connect(state.resolve().as_uri() + '?mode=ro', uri=True) as db:
            cols = {col[1] for col in db.execute('PRAGMA table_info(sessions)')}
            counters = [key for key in ('input_tokens','output_tokens','reasoning_tokens','api_call_count') if key in cols]
            if counters:
                result['usage'] = dict(zip(counters, db.execute('SELECT ' + ', '.join(f'sum({key})' for key in counters) + ' FROM sessions').fetchone()))
                generated = result['usage'].get('output_tokens')
                if generated and result['wall_s']:
                    result['end_to_end_tok_s'] = generated / result['wall_s']
    return result


def server_timings(log):
    # Retain timing-only log records for each provider request. Exact first-visible SSE latency is unavailable from this source.
    result = []
    for line in log.splitlines():
        if re.search(r'prompt eval time|(?<!prompt )eval time|draft acceptance|draft.*n_gen_drafts|draft.*n_acc_drafts', line, re.I) and not re.search(r'[A-Za-z]:\\', line):
            result.append(line.strip())
    return result


def trial(args, namespace, shared_harness, case, mode, repeat):
    case.mkdir()
    record = {'mode': mode, 'repeat': repeat, 'status': 'starting', 'started_utc': now(), 'before': gpu(), 'host_ram_free_before_mib': ram()}
    dest = case / 'result.json'
    process = None
    stop = Event()
    samples = []
    probe = None
    reason = []
    port = None
    logfile = case / 'server.private.log'
    try:
        if record['before']['memory.free'] < 22500 or record['before']['utilization.gpu'] > 9 or record['host_ram_free_before_mib'] < 32000:
            raise RuntimeError('Idle GPU or RAM headroom below the prior admission gate')
        with socket.socket() as lease:
            lease.bind(('127.0.0.1', 0))
            port = lease.getsockname()[1]
        endpoint = f'http://127.0.0.1:{port}'
        flags = ['--host','127.0.0.1','--port',str(port),'--alias',ALIAS,'--ctx-size',str(CONTEXT),'--parallel','1','--jinja','--flash-attn','on',
                 '-ctk',KV,'-ctv',KV,'--device','CUDA0','--fit','off','-b','512','-ub','256','-t','16','--no-webui','--load-mode','none','--lazy-mode','off','--moe-arena','off','--moe-cache','off','--kv-tier','off','-lv','5']
        placement = ['-ngl','99','-ot',r'per_layer_token_embd\.weight=CUDA0,token_embd\.weight=CUDA0']
        drafting = mode == 'mtp3'
        if drafting:
            flags += ['-md',str(args.weights / PAIRS['draft'][0]),'--spec-type','draft-mtp','--spec-draft-n-max','3','-devd','CUDA0','-ngld','99',
                      '-otd',r'per_layer_token_embd\.weight=CUDA0,token_embd\.weight=CUDA0','-ctkd',KV,'-ctvd',KV]
        record['flags_without_private_paths']=[flag if flag not in (str(args.weights / PAIRS['draft'][0]),str(port)) else ('<local-draft>' if flag!=str(port) else '<private-port>') for flag in flags+placement]
        env = dict(os.environ, CUDA_VISIBLE_DEVICES='0')
        env.pop('GGML_CUDA_ENABLE_UNIFIED_MEMORY', None)
        with logfile.open('w', encoding='utf-8') as log:
            process = subprocess.Popen([str(args.server),'-m',str(args.weights / PAIRS['target'][0]),*flags,*placement], cwd=args.server.parent, env=env, stdout=log, stderr=subprocess.STDOUT)
            def monitor():
                while not stop.wait(2):
                    try:
                        snapshot = gpu()
                    except (OSError, ValueError, subprocess.SubprocessError):
                        continue
                    samples.append(snapshot)
                    if snapshot['temperature.gpu'] > 82 or snapshot['memory.free'] < (384 if drafting else 256):
                        reason.append('GPU capacity or temperature guard')
                        if process.poll() is None:
                            process.terminate()
                        break
            probe = Thread(target=monitor, daemon=True)
            probe.start()
            ready = time.monotonic()
            while time.monotonic() - ready < 180:
                if process.poll() is not None:
                    raise RuntimeError('Private server exited during admission')
                try:
                    with WEB.open(endpoint + '/props', timeout=2) as response:
                        if json.load(response)['default_generation_settings']['n_ctx'] == CONTEXT:
                            break
                except (OSError, ValueError, KeyError):
                    pass
                time.sleep(1)
            else:
                raise RuntimeError('Private server readiness deadline')
            record['startup_s'] = round(time.monotonic() - ready, 3)
            record['actual_buffers'] = clean_telemetry(logfile.read_text(encoding='utf-8',errors='replace').splitlines())
            record['loaded'] = gpu()
            if not actual_cuda(record['actual_buffers'], drafting) or record['loaded']['memory.free'] < (750 if drafting else 1100):
                raise RuntimeError('Full CUDA target, draft (when enabled) and Q8 KV placement evidence or free-memory threshold failed')
            record['status'] = 'testing'
            write(dest, record)
            print(f'{mode} repeat {repeat}: ready with {record["loaded"]["memory.free"]} MiB free', flush=True)
            record['native'] = {'status':'blocked_before_request','reason':'Installed Hermes custom endpoint minimum is 64000 tokens; actual slot is 32768. Source guard verified. No override or native inference attempted.','passed':False,'visible_final_answer':False,'reasoning_requested':None}
            record['native_provider_timing_lines'] = server_timings(logfile.read_text(encoding='utf-8',errors='replace'))
            record['shared_code'] = {'workloads':{}}
            shared_harness['shared'](endpoint,record,dest)
            record['tool_round_trip'] = shared_harness['tool_round_trip'](endpoint)
            direct_ok=record['shared_code']['long_context_recall']['passed'] and all(record['tool_round_trip'].get(k) for k in ('name_and_arguments_valid','correct_final'))
            record['status'] = 'direct_complete_native_blocked' if direct_ok else 'direct_quality_incomplete'
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        record['status'] = 'blocked'
        record['error_type'] = type(error).__name__
        record['error'] = str(error)
    finally:
        stop.set()
        if probe is not None:
            probe.join(timeout=5)
        if process is not None and process.poll() is None:
            process.terminate()
            process.wait(timeout=15)
        if port is not None:
            with socket.socket() as connection:
                connection.settimeout(1)
                record['listener_closed'] = connection.connect_ex(('127.0.0.1',port)) != 0
        if samples:
            record['gpu_ranges'] = {key: {'min': min(item[key] for item in samples), 'max': max(item[key] for item in samples)} for key in samples[0]}
        if logfile.is_file():
            all_timing_lines = server_timings(logfile.read_text(encoding='utf-8',errors='replace'))
            if 'native_provider_timing_lines' in record:
                record['provider_timing_lines']=record.pop('native_provider_timing_lines')
                record['direct_provider_timing_lines']=all_timing_lines[len(record['provider_timing_lines']):]
            else:
                record['provider_timing_lines']=all_timing_lines
        if reason:
            record['guard'] = reason[0]
        record['after'] = gpu()
        record['finished_utc'] = now()
        if not record.get('listener_closed', True):
            record['status'] = 'teardown_incomplete'
        write(dest, record)
    print(f'{mode} repeat {repeat}: {record["status"]}', flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('weights','server','harness','lock','out'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--host', required=True, choices=('Windows 3090 A','Windows 3090 B'))
    parser.add_argument('--repeats', type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.repeats <= 3:
        parser.error('repeats must be between one and three')
    args.out.mkdir()
    runtime = args.server.resolve()
    if sha(runtime) != EXE_SHA:
        raise RuntimeError('Server launcher identity mismatch')
    version = subprocess.run([str(runtime),'--version'],cwd=runtime.parent,text=True,capture_output=True,check=True,timeout=15)
    if '15656' not in version.stdout + version.stderr or 'bcc2a60d4' not in version.stdout + version.stderr:
        raise RuntimeError('Runtime version pin mismatch')
    for role,(name,size,expected) in PAIRS.items():
        path = args.weights / name
        if path.stat().st_size != size or sha(path) != expected:
            raise RuntimeError(f'{role} weight pin mismatch')
    source = args.harness.read_bytes()
    if hashlib.sha256(source).hexdigest() != RUNNER_SHA or source.count(b'stderr=stderr, timeout=195') != 1:
        raise RuntimeError('Native runner identity mismatch')
    namespace = {'__file__':str(args.harness)}
    exec(compile(source.replace(b'stderr=stderr, timeout=195',b'stderr=stderr, timeout=180'), str(args.harness), 'exec'),namespace)
    if sha(namespace['SOURCE']) != FIXTURE_SHA:
        raise RuntimeError('Native fixture identity mismatch')
    hermes = shutil.which('hermes.exe')
    checkout = Path(hermes).resolve().parent.parent / 'hermes-agent'
    revision = subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True,timeout=10).strip()
    if revision not in ('3c4aac36a707bfee49c2001d2362e4d36e4bfe0e','5ba2a34cf409732fc43af21b10ddf0ed2d3817f2'):
        raise RuntimeError('Hermes historical control revision changed')
    report = {'host':args.host, 'started_utc':now(), 'context_tokens':CONTEXT, 'kv':KV, 'model_revision':REV,
              'model_files':{name:{'filename':filename,'bytes':size,'sha256':digest} for name,(filename,size,digest) in PAIRS.items()},
              'runtime_build':'llamAmpere v0.9.1 Windows CUDA 12, build 15656 bcc2a60d4','runtime_release_asset_sha256':RELEASE_ASSET_SHA,'configuration_note':'The 64K Q8 MTP3 candidate did not satisfy GPU headroom. Recovery uses the matched 32,768-token Q8 KV slot and disables host expert arena/cache and KV tiering on both baseline and MTP3; no comparison of 32K against 64K as if same context.', 'runtime_revision':PIN, 'runtime_executable_sha256':EXE_SHA,
              'hermes_revision':revision, 'native_runner_sha256':RUNNER_SHA, 'fixture_sha256':FIXTURE_SHA, 'trials':[]}
    shared_harness=runpy.run_path(str(args.lock.parent/'bench-cuda.py'))
    record_scope='Matched synthetic direct HTTP Off. Native Hermes custom route 64000-token minimum prevents real native inference at this 32768-token slot.'
    report['workload_scope']=record_scope
    blocked_modes = {}
    report['unexecuted_after_admission_failure'] = []
    with args.lock.open('r+b') as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        for repeat in range(1,args.repeats+1):
            modes = ('baseline','mtp3') if repeat % 2 else ('mtp3','baseline')
            for mode in modes:
                if mode in blocked_modes:
                    report['unexecuted_after_admission_failure'].append({'repeat':repeat,'mode':mode,'reason':blocked_modes[mode]})
                    continue
                record = trial(args,namespace,shared_harness,args.out / f'{repeat}-{mode}',mode,repeat)
                report['trials'].append(record)
                if record['status']=='blocked' and not record.get('native'):
                    blocked_modes[mode]=record.get('error','Admission blocked')
                write(args.out / 'report.json',report)
                if record['status'] == 'teardown_incomplete':
                    raise RuntimeError('Unsafe to proceed with a listener still open')
    report['finished_utc'] = now()
    write(args.out / 'report.json',report)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
