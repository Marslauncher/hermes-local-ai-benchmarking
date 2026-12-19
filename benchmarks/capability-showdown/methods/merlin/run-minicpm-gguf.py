#!/usr/bin/env python3
"""Start a pinned private MiniCPM5 GGUF Metal route, qualify native Hermes, and run the matched suite."""
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
import datetime, hashlib, json, os, re, shutil, signal, socket, subprocess, sys, time

BASE = Path(os.environ['CAPABILITY_MAC_STAGE'])
RUNNER = BASE / 'runner/run-mac-hermes-merlin-cooldown.py'
WEIGHTS = BASE / 'minicpm-gguf/MiniCPM5-15B-A2.5B-Q4_K_M.gguf'
MODEL_ID = 'mac-minicpm5-15b-gguf'
MODEL_ALIAS = 'minicpm5-gguf-local'
HERMES_SOURCE = Path.home() / '.hermes/hermes-agent'
HERMES_PY = HERMES_SOURCE / 'venv/bin/python'
RUN_ID = os.environ.get('CAPABILITY_MERLIN_RUN_ID','g1')
if not re.fullmatch(r'[a-z0-9]{1,8}', RUN_ID):
    raise ValueError('Invalid short run identifier')
SCRATCH = Path('/private/tmp') / ('mc18-' + RUN_ID)
ALL_CASES = ('coding','agentic','websearch','troubleshooting','image_generation','dashboards','object_design')
CASES = os.environ.get('CAPABILITY_MERLIN_CASES',','.join(ALL_CASES)).split(',')
if not CASES or not all(c in ALL_CASES for c in CASES):
    raise ValueError('Invalid case list')
OUTPUT = SCRATCH / 'runs'
LOG = BASE / ('minicpm-gguf-server-' + RUN_ID + '.private.log')
ROUTE = BASE / ('minicpm-gguf-route-' + RUN_ID + '.json')
META = BASE / ('minicpm-gguf-meta-' + RUN_ID + '.json')
HTTP = build_opener(ProxyHandler({}))
MODEL_SHA = '658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523'
ARCHIVE_SHA = '933d0ac3a2725b55c5a672f616f2169a35ef071d559323f1de818e7eaeb99b3e'
ARCHIVE_BYTES = 17826253
REVISION = '87a9305f08205364d0b1c3fcee77ef72f6477501'
CONTEXT = 65536

def now():
    return datetime.datetime.now(datetime.UTC).isoformat()

def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')

def resources():
    out = subprocess.check_output(['/usr/bin/memory_pressure', '-Q'], text=True, timeout=10)
    match = re.search(r'free percentage:\s*(\d+)%', out)
    if not match:
        raise RuntimeError('Could not measure memory pressure')
    return {'memory_pressure_free_pct': int(match.group(1)), 'system_disk_free_bytes': shutil.disk_usage(Path.home()).free, 'external_disk_free_bytes': shutil.disk_usage(BASE).free}

def stop(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
    except ProcessLookupError:
        pass
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=5)

def get(url):
    with HTTP.open(url, timeout=5) as response:
        return json.load(response)

def verify(path, size, digest):
    if path.stat().st_size != size:
        raise RuntimeError('Pinned artifact size mismatch')
    with path.open('rb') as file:
        actual = hashlib.file_digest(file, 'sha256').hexdigest()
    if actual != digest:
        raise RuntimeError('Pinned artifact digest mismatch')

def native_smoke(endpoint):
    home = SCRATCH/'probe-home'
    case = SCRATCH/'probe-case'
    home.mkdir(mode=0o700)
    case.mkdir(mode=0o700)
    marker = 'ORBIT-417-CHECK'
    (case/'probe.txt').write_text(marker + '\n')
    (case/'prompt.txt').write_text('Use the read_file tool on probe.txt in the current working directory. Then reply with the exact contents of that file.\n')
    route = {'provider':'custom','base_url':endpoint+'/v1','api_mode':'chat_completions','api_key':'local-bench','fallback_providers':[]}
    cfg = {'model':{**route,'default':MODEL_ALIAS,'context_length':CONTEXT},'agent':{'reasoning_effort':'medium','run_budget_seconds':90},'terminal':{'backend':'local'},'platform_toolsets':{'cli':['terminal','file']},'fallback_providers':[],'mcp_servers':{},'plugins':{'enabled':[]},'gateway':{'unmanaged_idle_exit_seconds':30}}
    write(home/'config.yaml',cfg)
    env={k:os.environ[k] for k in ('PATH','HOME','USER','LOGNAME','LANG','LC_ALL','TMPDIR','SHELL') if k in os.environ}
    env.update(HERMES_HOME=str(home),HERMES_INSTALL_STATE_DIR=str(home/'install-state'),HERMES_DISABLE_LAZY_INSTALLS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',NO_PROXY='127.0.0.1,localhost',no_proxy='127.0.0.1,localhost',TMPDIR=str(SCRATCH/'tmp'),PATH=str(Path(sys.executable).parent)+os.pathsep+env.get('PATH','/usr/bin:/bin'))
    cli = [str(HERMES_PY),'-I','-c',f'import sys;sys.path.insert(0,{str(HERMES_SOURCE)!r});sys.dont_write_bytecode=True;import hermes_bootstrap;from hermes_cli.main import main;raise SystemExit(main())','chat','--cli','--oneshot','--ignore-rules','--format','stream-json','--in',str(case),'--reasoning','medium','--max-turns','6','-t','file,terminal','--query-file',str(case/'prompt.txt')]
    started = time.monotonic()
    with (SCRATCH/'probe.events.private.jsonl').open('wb') as stdout, (SCRATCH/'probe.private.log').open('wb') as stderr:
        proc = subprocess.Popen(cli, cwd=case, env=env, stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = proc.wait(timeout=120)
        except subprocess.TimeoutExpired:
            code = None
        finally:
            stop(proc)
    events = []
    for line in (SCRATCH/'probe.events.private.jsonl').read_text(errors='replace').splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    calls = [e.get('name') for e in events if e.get('type')=='tool_use']
    final = next((e for e in reversed(events) if e.get('type')=='result'), {})
    results = [e for e in events if e.get('type')=='tool_result']
    return {'wall_s':round(time.monotonic()-started,3),'exit_code':code,'tool_calls':calls,'tool_result_count':len(results),'tool_errors':sum(bool(e.get('is_error')) for e in results),'final_marker_exact':str(final.get('text','')).strip()==marker,'final_marker_present':marker in str(final.get('text','')),'passed':code==0 and 'read_file' in calls and any(not e.get('is_error') for e in results) and marker in str(final.get('text',''))}

def owned_profile_processes(home):
    # Select only processes explicitly inheriting this benchmark profile.
    # The raw process environment is never emitted or saved.
    flag = 'HERMES_HOME=' + str(home)
    text = subprocess.check_output(['/bin/ps','eww','-axo','pid=,command='], text=True)
    pattern = re.compile(r'(?:^|\s)' + re.escape(flag) + r'(?:\s|$)')
    return [int(line.split(maxsplit=1)[0]) for line in text.splitlines() if pattern.search(line) and int(line.split(maxsplit=1)[0]) != os.getpid()]

def wait_profile_cleanup(home):
    # Existing unmanaged gateway idle-exit is 30 seconds. Permit it to exit
    # normally, then clean only surviving processes bound to the exact profile.
    time.sleep(35)
    for pid in owned_profile_processes(home):
        try: os.kill(pid,signal.SIGTERM)
        except ProcessLookupError: pass
    for _ in range(10):
        survivors=owned_profile_processes(home)
        if not survivors: return
        time.sleep(1)
    for pid in survivors:
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: pass
    time.sleep(2)
    if owned_profile_processes(home):
        raise RuntimeError('Benchmark profile cleanup incomplete')

def main():
    SCRATCH.mkdir(mode=0o700)
    (SCRATCH/'tmp').mkdir(mode=0o700)
    archive = next(iter((BASE/'llama-b13468').glob('*.tar.gz')))
    verify(archive, ARCHIVE_BYTES, ARCHIVE_SHA)
    verify(WEIGHTS, 9115883936, MODEL_SHA)
    exe = next(iter((BASE/'llama-b13468').rglob('llama-server')))
    if not os.access(exe,os.X_OK):
        raise RuntimeError('Pinned server is not executable')
    version = subprocess.run([str(exe),'--version'],capture_output=True,text=True,timeout=30)
    version_text = version.stdout + version.stderr
    if version.returncode != 0 or '13468' not in version_text:
        raise RuntimeError('Unexpected llama.cpp binary version')
    with exe.open('rb') as file:
        exe_sha=hashlib.file_digest(file,'sha256').hexdigest()
    snapshot = resources()
    meta = {'runtime':'llama.cpp b13468 · Metal','runtime_revision':REVISION,'runtime_source':'https://github.com/ggml-org/llama.cpp/releases/tag/b13468','runtime_archive_sha256':ARCHIVE_SHA,'server_executable_sha256':exe_sha,
      'model_revision':'b88a7997e986940c7c55bb6f584ff73d2322ae66','model_source':'https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/tree/b88a7997e986940c7c55bb6f584ff73d2322ae66',
      'quant':'Official GGUF Q4_K_M','model_bytes':9115883936,'model_sha256':MODEL_SHA,'placement':'Standalone Apple M2 Pro; full Metal layer offload requested','kv':'Q8_0 K and V',
      'context_tokens':CONTEXT,'reasoning_effective':'Medium requested; effective MiniCPM5 reasoning strength unverified','memory_gib':32,'parallel':1,'batch':512,'ubatch':256}
    route = {**meta,'started_utc':now(),'pre_resources':snapshot,'status':'admission'}
    server = runner = None
    port = None
    try:
        if snapshot['memory_pressure_free_pct'] < 25 or snapshot['system_disk_free_bytes'] < 19*2**30:
            raise RuntimeError('Memory pressure or internal disk headroom insufficient for admission')
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',0))
            port=probe.getsockname()[1]
        endpoint=f'http://127.0.0.1:{port}'
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1',TMPDIR=str(SCRATCH/'tmp'))
        flags=['--ctx-size',str(CONTEXT),'--parallel','1','--jinja','--reasoning','on','--flash-attn','on','-ctk','q8_0','-ctv','q8_0','-ngl','all','--fit','off','-b','512','-ub','256','--no-ui','--offline','--log-verbosity','5','--temp','1','--top-p','0.95','--min-p','0']
        route['runtime_flags']=flags
        with LOG.open('wb') as out:
            start=time.monotonic()
            command=[str(exe),'-m',str(WEIGHTS),'--host','127.0.0.1','--port',str(port),'--alias',MODEL_ALIAS,*flags]
            server=subprocess.Popen(command,stdout=out,stderr=subprocess.STDOUT,env=env,start_new_session=True)
            ready=False
            while time.monotonic()-start<180 and server.poll() is None:
                state=resources()
                if state['memory_pressure_free_pct']<10 or state['system_disk_free_bytes']<19*2**30:
                    raise RuntimeError('Memory/disk guard during server admission')
                try:
                    health = get(endpoint+'/health')
                    models = get(endpoint+'/v1/models')['data']
                    if health.get('status') == 'ok' and any(m.get('id')==MODEL_ALIAS for m in models):
                        ready=True
                        break
                except (OSError,ValueError,KeyError):
                    pass
                time.sleep(2)
            if not ready:
                raise RuntimeError('Private llama.cpp route did not report readiness and model ID')
            boot_log=LOG.read_text(errors='replace')
            match = re.search(r'offloaded\s+(\d+)/(\d+)\s+layers to GPU',boot_log)
            if not match or match[1]!=match[2]:
                raise RuntimeError('Full layer offload evidence missing')
            context = re.search(r'\bn_ctx(?:_per_seq|_slot)?\s*=\s*65536\b',boot_log)
            if not context or not re.search(r'(?i)metal.*(model buffer|gpu|device)',boot_log):
                raise RuntimeError('64K or Metal evidence missing')
            route.update(status='ready',load_s=round(time.monotonic()-start,3),loaded_resources=resources(),actual_served_model_alias=MODEL_ALIAS,context_evidence={'effective_context_tokens':65536,'metal_full_layer_offload':True,'offloaded_layers':int(match[1]),'total_layers':int(match[2])})
            meta['placement']='Standalone Apple M2 Pro; all '+match[1]+' layers verified offloaded to Metal'
            route['placement']=meta['placement']
            try:
                req=Request(endpoint+'/apply-template',data=json.dumps({'messages':[{'role':'user','content':'Check template.'}],'add_generation_prompt':True,'reasoning_effort':'medium'}).encode(),headers={'Content-Type':'application/json'})
                with HTTP.open(req,timeout=10) as response:
                    rendered=json.load(response)
                prompt=rendered.get('prompt',rendered.get('text','')) if isinstance(rendered,dict) else rendered
                route['reasoning_template_evidence']={'thinking_open_at_generation':isinstance(prompt,str) and prompt.rstrip().endswith('<think>'),'numeric_effort_mapping_verified':False}
                if route['reasoning_template_evidence']['thinking_open_at_generation']:
                    meta['reasoning_effective']='Thinking enabled; Medium strength mapping unverified; prompt opens think segment'
                    route['reasoning_effective']=meta['reasoning_effective']
            except (OSError,ValueError,TypeError):
                route['reasoning_template_evidence']={'apply_template_probe_available':False,'enable_thinking_flag':True}
            route['typed_native_smoke']=native_smoke(endpoint)
            write(ROUTE,route)
            print('MERLIN_GGUF_ADMISSION',json.dumps(route,separators=(',',':')),flush=True)
            if not route['typed_native_smoke']['passed']:
                raise RuntimeError('Native Hermes tool probe did not complete')
            wait_profile_cleanup(SCRATCH/'probe-home')
            write(META,meta)
            OUTPUT.mkdir(parents=True,exist_ok=True)
            args=[sys.executable,str(RUNNER),'--model-id',MODEL_ID,'--host','Mac C','--served-model',MODEL_ALIAS,'--endpoint',endpoint,'--server-log',str(LOG),'--meta',str(META),'--output',str(OUTPUT),'--hermes-python',str(HERMES_PY),'--hermes-source',str(HERMES_SOURCE),'--deadline','300','--cases',*CASES]
            runner=subprocess.Popen(args,env=env,start_new_session=True)
            low=0
            while runner.poll() is None:
                if server.poll() is not None:
                    raise RuntimeError('Private llama.cpp server exited during suite')
                state=resources()
                low=low+1 if state['memory_pressure_free_pct']<10 else 0
                if low>=3 or state['system_disk_free_bytes']<19*2**30:
                    raise RuntimeError('Sustained memory/disk guard during suite')
                time.sleep(5)
            statuses={}
            for cid in CASES:
                rec=OUTPUT/MODEL_ID/cid/'receipt.json'
                if rec.is_file():
                    statuses[cid]=json.loads(rec.read_text()).get('status')
            route.update(status='completed_cases' if runner.returncode==0 and all(s!='blocked' for s in statuses.values()) and len(statuses)==len(CASES) else 'incomplete_cases',runner_exit=runner.returncode,case_statuses=statuses)
    except BaseException as exc:
        route.update(status='blocked',error_type=type(exc).__name__,error=str(exc).splitlines()[0])
        raise
    finally:
        stop(runner)
        stop(server)
        listener_closed=True
        if port is not None:
            with socket.socket() as probe:
                probe.settimeout(2)
                listener_closed=probe.connect_ex(('127.0.0.1',port))!=0
        route.update(ended_utc=now(),post_resources=resources(),listener_closed=listener_closed,owned_server_stopped=server is None or server.poll() is not None)
        write(ROUTE,route)
        print('MERLIN_LIFECYCLE_DONE',json.dumps(route,separators=(',',':')),flush=True)

if __name__=='__main__':
    main()
