#!/usr/bin/env python3
"""One isolated pending expansion trial, using reviewed resident Muse route and exact queue protocol."""
import contextlib,hashlib,importlib.util,json,msvcrt,os,re,sys,threading,time,subprocess
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import HTTPError

STAGE=Path(os.environ['CAPABILITY_EXACT_STAGE'])
BASE=Path(os.environ['CAPABILITY_SHOWDOWN_ROOT'])
SOURCE=STAGE/'source'
REV='364f6582025d4c9c85690e1030924699f175b02d'
ARCHIVE_SHA='bed591576149748b9b8bb4308a4ddb4e90fbc13740f9437e6dc2571e6938e1e1'
FIXTURE_REV='75654ed5c7d29e70df8ecfdfc33f850321bb3685'
EXPECTED={'prompt.txt':'e49ebe3a2545c8e7ae0107a8299aee302bbedfae4b59a7e88a0d615ccd409f97','example.json':'ff33149c17ff225f9afad70216ab5455217f1f64120f4f001e9247146e856796'}
HTTP=build_opener(ProxyHandler({}))
spec=importlib.util.spec_from_file_location('muse_route',BASE/'run-muse-hermes.py')
muse=importlib.util.module_from_spec(spec);spec.loader.exec_module(muse)
runner=muse.runner
base_case=muse.original_case
base_route=muse.muse_route

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')

def hermes_entry(host):
    assert host=='B'
    py=Path(os.environ['LOCALAPPDATA'])/'hermes/hermes-agent/venv/Scripts/python.exe'
    assert py.is_file() and digest(STAGE/'hermes-364f6582.zip')==ARCHIVE_SHA
    env=dict(os.environ,HERMES_HOME=str(STAGE/'isolated-env'),HERMES_INSTALL_STATE_DIR=str(STAGE/'isolated-env/install-state'),HERMES_DISABLE_LAZY_INSTALLS='1',PYTHONPATH=str(SOURCE),PYTHONDONTWRITEBYTECODE='1')
    code='import sys,openai,aiohttp,hermes_cli.main;print(sys.version.split()[0],openai.__version__,aiohttp.__version__,hermes_cli.main.__file__)'
    s=subprocess.check_output([str(py),'-B','-c',code],cwd=SOURCE,env=env,text=True,timeout=25).strip().split(maxsplit=3)
    assert Path(s[3]).resolve().is_relative_to(SOURCE.resolve())
    return [str(py),'-B','-m','hermes_cli.main'],SOURCE,REV,{'hermes_python':s[0],'hermes_openai_sdk':s[1],'hermes_aiohttp':s[2],'source_archive_sha256':ARCHIVE_SHA}

def route(model,host,port,model_dir):
    command,cwd,extra,meta=base_route(model,host,port,model_dir)
    command[command.index('--temp')+1]='0'
    command.extend(['--seed','42','--n-predict','4096'])
    meta.update(temperature=0,seed=42,max_output_per_request=4096,protocol='expansion native-v1 coding',fixture_commit=FIXTURE_REV,turn_limit=12,run_budget_s=420,outer_limit_s=425,runtime_flags=[Path(v).name if v.endswith('.gguf') else v for v in command[command.index('--alias'):]])
    return command,cwd,extra,meta

@contextlib.contextmanager
def proxy(endpoint,rows):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path!='/v1/models':
                self.send_error(404);return
            try:
                with HTTP.open(endpoint+self.path,timeout=10) as response: raw=response.read()
                self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(raw)
            except OSError:self.send_error(502)
        def do_POST(self):
            row={'verified':False,'complete':False}
            rows.append(row)
            try:
                if self.path!='/v1/chat/completions':
                    self.send_error(404);return
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<32*1024*1024:
                    self.send_error(413);return
                data=json.loads(self.rfile.read(n))
                if data.get('model')!=runner.ALIAS:
                    self.send_error(403);return
                data.update(temperature=0,seed=42,max_tokens=4096,chat_template_kwargs={'reasoning_effort':'medium','enable_thinking':True})
                for key in ('reasoning','reasoning_effort','max_completion_tokens'):data.pop(key,None)
                if data.get('stream'):data.setdefault('stream_options',{'include_usage':True})
                payload=json.dumps(data).encode()
                request=Request(endpoint+'/apply-template',data=payload,headers={'Content-Type':'application/json'})
                with HTTP.open(request,timeout=10) as response: rendered=json.load(response)['prompt']
                marker=re.search(r'Reasoning\s+strength\s*:?\s*(\d+)',rendered,re.I)
                row.update(temperature=data['temperature'],seed=data['seed'],max_tokens=data['max_tokens'],thinking_strength=int(marker[1]) if marker else None,template_digest=hashlib.sha256(rendered.encode()).hexdigest(),stream=bool(data.get('stream')))
                if not marker or marker[1]!='32':
                    self.send_error(422,'Medium template verification failed');return
                row['verified']=True
                request=Request(endpoint+self.path,data=payload,headers={'Content-Type':'application/json','Authorization':'Bearer local-bench'})
                try:response=HTTP.open(request,timeout=430)
                except HTTPError as err:
                    self.send_response(err.code);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(err.read(1048576));return
                with response:
                    self.send_response(response.status);self.send_header('Content-Type',response.headers.get('Content-Type','application/json'));self.end_headers()
                    if data.get('stream'):
                        for line in response:
                            if line.strip()==b'data: [DONE]':row['complete']=True
                            self.wfile.write(line);self.wfile.flush()
                    else:
                        self.wfile.write(response.read());row['complete']=True
            except (OSError,ValueError,KeyError,TypeError) as err:
                row['error_type']=type(err).__name__
                self.close_connection=True
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        server.daemon_threads=True
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:yield 'http://127.0.0.1:'+str(server.server_port)
        finally:server.shutdown();thread.join(timeout=5)

def case(model,host,case_id,model_dir,endpoint,log,meta,launcher,source,revision,server):
    boot=log.read_text(encoding='utf8',errors='replace')
    offload=re.findall(r'offloaded\s+(\d+)/(\d+)\s+layers to GPU',boot)
    if ('53','53') not in offload or ('6','6') not in offload:raise RuntimeError('Required full target/draft CUDA placement evidence absent')
    props=runner.get_json(endpoint,'/props')
    ctx=props.get('default_generation_settings',{}).get('n_ctx')
    if int(ctx or 0)!=65536:raise RuntimeError('Required 65,536 context absent')
    meta.update(placement='Full verified CUDA target 53/53, draft 6/6',target_layers_offloaded=53,draft_layers_offloaded=6,effective_context_tokens=65536,fixture_sha256=EXPECTED if case_id=='coding' else {},reasoning_effective='Medium rendered strength32',temperature=0,seed=42,max_output_per_request=4096)
    rows=[]
    with proxy(endpoint,rows) as local:
        base_case(model,host,case_id,model_dir,local,log,meta,launcher,source,revision,server)
    scope=model_dir/case_id
    write(scope/'provider-boundary.json',{'requests':rows,'all_wire_controls_verified':bool(rows) and all(r['verified'] for r in rows)})
    p=scope/'receipt.json';r=json.loads(p.read_text(encoding='utf8'))
    r.update(provider_request_count=len(rows),verified_provider_requests=sum(x['verified'] for x in rows),completed_provider_requests=sum(x['complete'] for x in rows),protocol_turn_limit=runner.MAX_TURNS,protocol_budget_s=runner.DEADLINE,protocol_outer_s=runner.OUTER)
    if not rows or not all(x['verified'] for x in rows):
        r.update(status='blocked',score=None,blocker='Missing or failed wire protocol verification')
    runner.export_case(model_dir,case_id,r)

def main():
    for n,sha in EXPECTED.items():
        if digest(BASE/'suite/cases/coding'/n)!=sha:raise RuntimeError('Pinned coding fixture mismatch')
    assert muse.MODEL_REV=='916bf4e6737f6e99751310a7d4c569f21da516aa'
    assert muse.RUNTIME_REV=='87a9305f08205364d0b1c3fcee77ef72f6477501'
    runner.DEADLINE=420;runner.OUTER=425;runner.MAX_TURNS=12;runner.CONTINUE_FROM=None
    runner.hermes_entry=hermes_entry
    runner.llama_route=route
    muse.original_case=case
    runner.run_case=muse.run_case_after_native_probe
    os.environ['CAPABILITY_MUSE_KV']='f16';os.environ['CAPABILITY_MUSE_DFLASH']='1'
    hermes_entry('B')
    local=Path(os.environ['LOCALAPPDATA'])/'HermesBench'
    matched=local/'matched-gpu.lock'
    with matched.open('x',encoding='ascii') as marker:
        marker.write(str(os.getpid()))
    try:
        lock_path=runner.BASE/'cuda-dec14/runner.lock'
        with lock_path.open('a+b') as lock:
            lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            try:
                dest=STAGE/'scored';dest.mkdir()
                runner.run_model(muse.MODEL,'B',['coding'],dest)
            finally:
                lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
    finally:
        if matched.is_file() and matched.read_text(encoding='ascii')==str(os.getpid()):matched.unlink()

if __name__=='__main__':main()
