#!/usr/bin/env python3
"""Run the fixed capability showdown using fresh native Hermes profiles on one Mac."""
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request
import argparse, json, os, re, shutil, signal, sqlite3, subprocess, sys, time
from provider_metrics import ProviderMeasurement, summarize

ROOT = Path(__file__).resolve().parent
CASE_IDS = ('coding','agentic','websearch','troubleshooting','image_generation','dashboards','object_design')
RESULT_FILES = {'coding': ('reconcile.py','test_reconcile.py'), 'agentic': ('report.json','actions.jsonl','state.json'), 'websearch': ('report.json','search-events.jsonl'), 'troubleshooting': ('report.json',), 'image_generation': ('artwork.svg','native-image.png','image-backend.json'), 'dashboards': ('dashboard.html',), 'object_design': ('design.json',)}
HTTP = build_opener(ProxyHandler({}))

def write(path, value):
    temp = path.with_suffix('.tmp'); temp.write_text(json.dumps(value, indent=2)+'\n', encoding='utf8'); temp.replace(path)

def now(): return datetime.now(timezone.utc).isoformat()

@contextmanager
def meter(endpoint, model, measurements, budget):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def do_GET(self):
            if self.path != '/v1/models': self.send_error(404); return
            try:
                with HTTP.open(endpoint+self.path, timeout=10) as r: body = r.read()
                self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(body)
            except OSError: self.send_error(502)
        def do_POST(self):
            if self.path != '/v1/chat/completions': self.send_error(404); return
            measure = None; complete = False; recorded = False
            try:
                length = int(self.headers.get('Content-Length','0'))
                if not 0 < length <= 32*1024*1024: self.send_error(413); return
                body = json.loads(self.rfile.read(length))
                if body.get('model') != model: self.send_error(403); return
                if body.get('stream'): body.setdefault('stream_options', {'include_usage':True})
                measure = ProviderMeasurement(body, time.monotonic())
                req = Request(endpoint+self.path, data=json.dumps(body).encode(), headers={'Content-Type':'application/json','Authorization':'Bearer local-bench'})
                try: response = HTTP.open(req, timeout=budget+15)
                except HTTPError as err:
                    self.send_response(err.code); self.send_header('Content-Type',err.headers.get('Content-Type','application/json')); self.end_headers(); self.wfile.write(err.read(1024*1024)); return
                with response:
                    self.send_response(response.status); self.send_header('Content-Type',response.headers.get('Content-Type','application/json')); self.end_headers()
                    if body.get('stream'):
                        for raw in response:
                            line = raw.strip()
                            if line == b'data: [DONE]':
                                complete = True
                                if not recorded: measurements.append({**measure.result(),'complete':True}); recorded=True
                            elif line.startswith(b'data: ') and not complete:
                                try: measure.record(json.loads(line[6:]),time.monotonic())
                                except (ValueError,TypeError,KeyError): pass
                            self.wfile.write(raw); self.wfile.flush()
                    else:
                        raw=response.read(); measure.record(json.loads(raw),time.monotonic(),stream=False); complete=True
                        measurements.append({**measure.result(),'complete':True}); recorded=True; self.wfile.write(raw)
            except (OSError, ValueError, TypeError, KeyError): self.close_connection=True
            finally:
                if measure is not None and not recorded: measurements.append({**measure.result(),'complete':complete})
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        server.daemon_threads=True; thread=Thread(target=server.serve_forever,daemon=True); thread.start()
        try: yield f'http://127.0.0.1:{server.server_port}'
        finally: server.shutdown(); thread.join(timeout=3)

def read_events(path):
    for line in path.read_text(errors='replace').splitlines():
        try: value=json.loads(line)
        except ValueError: continue
        if isinstance(value,dict): yield value

def usage(home, final):
    count={}; raw=final.get('tokens') or {}; keys=('input_tokens','output_tokens','reasoning_tokens','cache_read_tokens','cache_write_tokens','api_call_count')
    if isinstance(raw,dict): count={k:raw.get(k,raw.get(k.replace('_tokens',''))) for k in keys}
    try:
        state=home/'state.db'
        if state.is_file():
            with sqlite3.connect(state.resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
                fields={c[1] for c in db.execute('PRAGMA table_info(sessions)')}; available=[k for k in keys if k in fields]
                if available:
                    row=db.execute('SELECT '+', '.join(f'sum({k})' for k in available)+' FROM sessions').fetchone(); count.update({k:v for k,v in zip(available,row) if v is not None})
    except (sqlite3.Error,OSError): pass
    return count

def log_metrics(text, measured):
    splash=re.findall(r'Done · request \d+ · .*?output ([\d,]+) · [^\n]*?([\d.]+) tok/s',text)
    llama=re.findall(r'(?m)^((?![^\n]*prompt eval time)[^\n]*?eval time\s*=\s*[\d.]+\s*ms\s*/\s*(\d+)\s*tokens\s*\([^\n]+?([\d.]+)\s*tokens per second\))',text)
    rates=[(int(n.replace(',','')),float(rate)) for n,rate in splash if float(rate)>0] or [(int(n),float(rate)) for _,n,rate in llama if float(rate)>0]
    if rates: return {'decode_tok_s':round(sum(n for n,r in rates)/sum(n/r for n,r in rates),3),'provider_decode_requests':len(rates),'decode_measurement':'provider log token-weighted active decode'}
    complete=[r for r in measured if r.get('complete')]; tokens=sum(r['engine_decode_tokens'] or 0 for r in complete); secs=sum(r['engine_decode_s'] or 0 for r in complete)
    if tokens and secs: return {'decode_tok_s':round(tokens/secs,3),'provider_decode_requests':sum(bool(r['engine_decode_s']) for r in complete),'decode_measurement':'provider response engine timing'}
    timed=[r for r in complete if r['client_decode_window_s'] and r['client_decode_tokens']]
    return {'decode_tok_s':round(sum(r['client_decode_tokens'] for r in timed)/sum(r['client_decode_window_s'] for r in timed),3) if timed else None,'provider_decode_requests':len(timed),'decode_measurement':'client streaming token window (TTFT excluded)' if timed else 'unavailable'}

def terminate(proc):
    if proc.poll() is None:
        try: os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError: pass
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try: os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            proc.wait(timeout=5)

def run_case(a, cid, meta, command):
    out=a.output/a.model_id/cid
    if (out/'receipt.json').is_file(): return
    if out.exists(): raise RuntimeError('Existing incomplete attempt: move it to a separate recovery directory first')
    out.mkdir(parents=True); case=out/'case'; shutil.copytree(ROOT/'suite/cases'/cid,case,ignore=shutil.ignore_patterns('__pycache__'))
    home=out/'hermes'; home.mkdir(mode=0o700)
    clean={k:os.environ[k] for k in ('PATH','HOME','USER','LOGNAME','LANG','LC_ALL','TMPDIR','SHELL') if k in os.environ}
    clean.update(HERMES_HOME=str(home),HERMES_INSTALL_STATE_DIR=str(home/'install-state'),HERMES_DISABLE_LAZY_INSTALLS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',NO_PROXY='127.0.0.1,localhost',no_proxy='127.0.0.1,localhost',PATH=str(Path(sys.executable).parent)+os.pathsep+clean.get('PATH','/usr/bin:/bin'))
    offset=a.server_log.stat().st_size if a.server_log and a.server_log.is_file() else 0
    measured=[]; started=now(); begin=time.monotonic(); timed_out=False; exit_code=None
    with meter(a.endpoint,a.served_model,measured,a.deadline) as endpoint:
        route={'provider':'custom','base_url':endpoint+'/v1','api_mode':'chat_completions','api_key':'local-bench','fallback_providers':[]}
        cfg={'model':{**route,'default':a.served_model,'context_length':65536},'agent':{'reasoning_effort':'medium','run_budget_seconds':a.deadline},'delegation':{**route,'model':a.served_model,'backend':'default','max_concurrent_children':1},'terminal':{'backend':'local'},'platform_toolsets':{'cli':['terminal','file']},'fallback_providers':[],'mcp_servers':{},'plugins':{'enabled':[]},'gateway':{'unmanaged_idle_exit_seconds':30}}
        write(home/'config.yaml',cfg)
        tools='file,terminal,delegation' if cid=='agentic' else 'file,terminal'
        cmd=[*command,'chat','--cli','--oneshot','--ignore-rules','--format','stream-json','--in',str(case),'--reasoning','medium','--max-turns','20','-t',tools,'--query-file',str(case/'prompt.txt')]
        with (out/'events.private.jsonl').open('wb') as stdout,(out/'hermes.private.log').open('wb') as stderr:
            proc=subprocess.Popen(cmd,cwd=case,env=clean,stdout=stdout,stderr=stderr,start_new_session=True)
            try: exit_code=proc.wait(timeout=a.deadline+30)
            except subprocess.TimeoutExpired: timed_out=True; terminate(proc)
            finally: terminate(proc)
    elapsed=round(time.monotonic()-begin,3); stream=list(read_events(out/'events.private.jsonl')); final=next((e for e in reversed(stream) if e.get('type')=='result'),{})
    tool_calls=Counter(e.get('name','unknown') for e in stream if e.get('type')=='tool_use'); tool_results=[e for e in stream if e.get('type')=='tool_result']
    totals=usage(home,final); complete=[r for r in measured if r.get('complete')]
    stats=summarize(complete) if complete else {}; text=''
    if a.server_log and a.server_log.is_file():
        with a.server_log.open('rb') as f: f.seek(offset); text=f.read().decode(errors='replace')
    for key in ('input_tokens','output_tokens','reasoning_tokens','cache_read_tokens'):
        if totals.get(key) is None and stats.get(key) is not None: totals[key]=stats[key]
    proof=stats.get('reasoning_effective') or meta.get('reasoning_effective','Medium requested; effective provider level unverified')
    result={**meta,'model_id':a.model_id,'category':cid,'host':a.host,'started_utc':started,'ended_utc':now(),'status':'timeout' if timed_out else 'complete' if exit_code==0 and final and final.get('exit_code',0)==0 else 'incomplete','score':None,'wall_s':elapsed,'cli_exit_code':exit_code,'reasoning_requested':'Medium','reasoning_effective':proof,'run_budget_s':a.deadline,'tool_calls':dict(tool_calls),'tool_errors':sum(bool(e.get('is_error')) for e in tool_results),'visible_final_answer':bool(str(final.get('text','')).strip()),'generated_artifacts':[x for x in RESULT_FILES[cid] if (case/x).is_file()],**totals,**log_metrics(text,measured),'first_token_s':stats.get('first_token_s'),'reasoning_effort_sent':stats.get('reasoning_effort_sent'),'provider_requests':len(measured),'provider_completed_requests':len(complete),'e2e_tok_s':round(totals['output_tokens']/elapsed,3) if totals.get('output_tokens') else None}
    if not measured and not result['generated_artifacts']: result['status']='blocked'; result['blocker']='Hermes did not reach the selected provider'
    write(out/'provider-boundary.json',{'counts_only':True,'requests':measured,'provider_log_decode':log_metrics(text,measured)})
    answer=str(final.get('text','')).strip()
    if answer and len(answer.encode())<1048576:
        answer=answer.replace(str(case),'<case>').replace(str(home),'<private-profile>')
        if not re.search(r'(?i)(?:/Users/[^ /]+/|/private/tmp/|\bsk-[a-z0-9_-]{12,}|Bearer\s+[a-z0-9_.-]{12,})',answer): (out/'final-answer.txt').write_text(answer,encoding='utf8')
    write(out/'receipt.json',result)
    print('CASE_READY',a.model_id,cid,result['status'],elapsed,result.get('decode_tok_s'),len(measured),flush=True)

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

def wait_provider_idle(endpoint):
    # llama.cpp exposes its active slot state. Other engines may omit it.
    for _ in range(30):
        try:
            with HTTP.open(endpoint+'/slots',timeout=5) as response:
                slots=json.load(response)
        except HTTPError as err:
            if err.code==404: return
            raise
        if not isinstance(slots,list): return
        if not any(slot.get('is_processing',False) for slot in slots): return
        time.sleep(2)
    raise RuntimeError('Provider slot did not become idle after case cleanup')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--model-id',required=True);p.add_argument('--host',required=True);p.add_argument('--served-model',required=True);p.add_argument('--endpoint',required=True);p.add_argument('--server-log',type=Path);p.add_argument('--meta',type=Path,required=True);p.add_argument('--output',type=Path,default=ROOT/'runs');p.add_argument('--cases',nargs='+',choices=CASE_IDS,default=CASE_IDS);p.add_argument('--deadline',type=int,default=300,choices=(300,600,900));p.add_argument('--hermes-python',type=Path,required=True);p.add_argument('--hermes-source',type=Path,required=True);a=p.parse_args()
    a.output=a.output.absolute(); meta=json.loads(a.meta.read_text()); revision=subprocess.check_output(['git','-C',str(a.hermes_source),'rev-parse','HEAD'],text=True).strip(); deps=subprocess.check_output([str(a.hermes_python),'-I','-c','import sys,openai,aiohttp;print(sys.version.split()[0],openai.__version__,aiohttp.__version__)'],text=True).split()
    meta.update(hermes_revision=revision,hermes_python=deps[0],hermes_openai_sdk=deps[1],hermes_aiohttp=deps[2],context_tokens=65536,provider='custom',reported_model=a.served_model,harness='native Hermes CLI')
    command=[str(a.hermes_python),'-I','-c',f'import sys;sys.path.insert(0,{str(a.hermes_source)!r});sys.dont_write_bytecode=True;import hermes_bootstrap;from hermes_cli.main import main;raise SystemExit(main())']
    with HTTP.open(a.endpoint+'/v1/models',timeout=10) as r: models=json.load(r)['data']
    if not any(m.get('id')==a.served_model for m in models): raise RuntimeError('Selected model not advertised by server')
    for cid in a.cases:
        run_case(a,cid,meta,command)
        wait_profile_cleanup(a.output/a.model_id/cid/'hermes')
        if meta.get('runtime','').startswith('llama.cpp'): wait_provider_idle(a.endpoint)
if __name__=='__main__': main()
