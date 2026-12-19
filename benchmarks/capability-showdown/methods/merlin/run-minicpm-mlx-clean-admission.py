#!/usr/bin/env python3
"""Run the official MiniCPM5 MLX checkpoint locally on Merlin using the matched Hermes suite."""
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler

BASE=Path(os.environ['CAPABILITY_MAC_STAGE'])
CACHE=Path(os.environ.get('CAPABILITY_MAC_CACHE',str(Path.home()/'Library/Caches/hermes-fleet-benchmark')))
RUNNER=BASE/'runner/run-mac-hermes-merlin-cooldown.py'
MODEL=BASE/'minicpm-model'
VENV=CACHE/'minicpm-vlm-085-venv'
HERMES_SOURCE=Path.home()/'.hermes/hermes-agent'
HERMES_PY=HERMES_SOURCE/'venv/bin/python'
RUN_ID=os.environ.get('CAPABILITY_MERLIN_RUN_ID','r2')
if not re.fullmatch(r'[a-z0-9]{1,8}',RUN_ID):raise ValueError('Invalid short run identifier')
SCRATCH=Path('/private/tmp')/('mc18-'+RUN_ID)
CASES=os.environ.get('CAPABILITY_MERLIN_CASES','agentic,websearch').split(',')
if not CASES or any(c not in ('coding','agentic','websearch','troubleshooting','image_generation','dashboards','object_design') for c in CASES):raise ValueError('Invalid case list')
OUTPUT=SCRATCH/'runs'
LOG=BASE/('minicpm-server-'+RUN_ID+'.private.log')
ROUTE=BASE/('minicpm-route-'+RUN_ID+'.json')
META=BASE/('minicpm-meta-'+RUN_ID+'.json')
HTTP=build_opener(ProxyHandler({}))

def now():return datetime.datetime.now(datetime.UTC).isoformat()

def write(p,data):
    p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')

def resources():
    p=subprocess.check_output(['/usr/bin/memory_pressure','-Q'],text=True,timeout=10)
    match=re.search(r'free percentage:\s*(\d+)%',p)
    if not match:raise RuntimeError('Could not measure memory pressure')
    return {'memory_pressure_free_pct':int(match.group(1)),'system_disk_free_bytes':shutil.disk_usage(Path.home()).free,'external_disk_free_bytes':shutil.disk_usage(BASE).free}

def stop(proc):
    if proc and proc.poll() is None:
        try:os.killpg(proc.pid,signal.SIGTERM)
        except ProcessLookupError:pass
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            proc.wait(timeout=5)

def get(url):
    with HTTP.open(url,timeout=5) as response:return json.load(response)

def main():
    SCRATCH.mkdir(mode=0o700)
    (SCRATCH/'tmp').mkdir(mode=0o700)
    verified=json.loads((BASE/'minicpm-model-pins.json').read_text())
    assert verified['revision']=='233b013dd0f63b6797f6df964957da157bc35287'
    assert any(x.get('sha256')=='ca6168b04de886fe174293a7d00181f6931d54683daace054a024837663943d1' for x in verified['files'])
    context=65536
    deps=subprocess.check_output([str(VENV/'bin/python'),'-c','import importlib.metadata as m;print(m.version("mlx"),m.version("mlx-vlm"),m.version("transformers"));import mlx.core as mx;assert mx.metal.is_available()'],text=True).strip().split()
    snapshot=resources()
    meta={'runtime':'MLX-VLM '+deps[1]+' · MLX '+deps[0]+' · Metal', 'runtime_revision':'PyPI mlx-vlm '+deps[1], 'mlx_version':deps[0], 'transformers_version':deps[2],
          'model_revision':verified['revision'],'model_source':'https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-MLX/tree/'+verified['revision'],
          'quant':'Official MLX affine 4bit / group128','model_bytes':9220689496,'model_sha256':'ca6168b04de886fe174293a7d00181f6931d54683daace054a024837663943d1',
          'placement':'standalone Apple M2 Pro Metal unified memory','kv':'8-bit affine group64','context_tokens':context,'reasoning_effective':'Thinking enabled; MiniCPM template supports binary thinking, Medium level mapping not independently verified','memory_gib':32,'prefill_step_size':512,'max_num_seqs':1,'server_default_max_output_tokens':32768}
    route={**meta,'started_utc':now(),'pre_resources':snapshot,'status':'admission'}
    server=runner=None;port=None
    try:
        if snapshot['memory_pressure_free_pct']<25 or snapshot['system_disk_free_bytes']<19*2**30:
            raise RuntimeError('Memory pressure or internal disk headroom insufficient for admission')
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
        endpoint=f'http://127.0.0.1:{port}'
        env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1',HF_HOME=str(BASE/'cache/hf'),TMPDIR=str(SCRATCH/'tmp'))
        command=[str(VENV/'bin/python'),'-m','mlx_vlm.server','--model',str(MODEL),'--host','127.0.0.1','--port',str(port),'--max-tokens','32768','--max-kv-size',str(context),'--kv-bits','8','--kv-quant-scheme','uniform','--kv-group-size','64','--quantized-kv-start','0','--prefill-step-size','512','--max-num-seqs','1','--enable-thinking','--log-level','INFO']
        with LOG.open('wb') as out:
            start=time.monotonic();server=subprocess.Popen(command,stdout=out,stderr=subprocess.STDOUT,env=env,start_new_session=True)
            ready=None;model_id=None
            while time.monotonic()-start<180 and server.poll() is None:
                state=resources()
                if state['memory_pressure_free_pct']<10 or state['system_disk_free_bytes']<19*2**30:raise RuntimeError('Memory/disk guard during server admission')
                try:
                    health=get(endpoint+'/health');models=get(endpoint+'/v1/models').get('data',[])
                    if models and health.get('status')=='healthy' and health.get('model_ready') and not health.get('preload_in_progress'):
                        if health.get('effective_context_limit')!=context:raise RuntimeError('The provider did not confirm the required effective context limit')
                        selected=next((m for m in models if m.get('id')==health.get('loaded_model')),None)
                        if selected is None:selected=next((m for m in models if m.get('loaded')),None)
                        if selected:model_id=selected['id'];ready=health;break
                except (OSError,ValueError,KeyError): pass
                time.sleep(2)
            if not model_id:raise RuntimeError('Private MLX-VLM route did not report readiness and model ID')
            route.update(status='ready',load_s=round(time.monotonic()-start,3),loaded_resources=resources(),actual_served_model_alias='local MiniCPM checkpoint',context_evidence={k:ready.get(k) for k in ('loaded_context_size','configured_context_limit','effective_context_limit','loaded_tool_parser','model_ready')})
            write(META,meta);write(ROUTE,route)
            print('MERLIN_MINICPM_READY',json.dumps(route,separators=(',',':')),flush=True)
            OUTPUT.mkdir(parents=True,exist_ok=True)
            args=[sys.executable,str(RUNNER),'--model-id','mac-minicpm5-15b','--host','Mac C','--served-model',model_id,'--endpoint',endpoint,'--server-log',str(LOG),'--meta',str(META),'--output',str(OUTPUT),'--hermes-python',str(HERMES_PY),'--hermes-source',str(HERMES_SOURCE),'--deadline','300','--cases',*CASES]
            runner=subprocess.Popen(args,env=env,start_new_session=True)
            low=0
            while runner.poll() is None:
                if server.poll() is not None:raise RuntimeError('Private MLX server exited during suite')
                state=resources()
                low=low+1 if state['memory_pressure_free_pct']<10 else 0
                if low>=3 or state['system_disk_free_bytes']<19*2**30:raise RuntimeError('Sustained memory/disk guard during suite')
                time.sleep(5)
            statuses={}
            for cid in CASES:
                rec=OUTPUT/'mac-minicpm5-15b'/cid/'receipt.json'
                if rec.is_file():statuses[cid]=json.loads(rec.read_text()).get('status')
            route.update(status='completed_cases' if runner.returncode==0 and all(x!='blocked' for x in statuses.values()) and len(statuses)==len(CASES) else 'incomplete_cases',runner_exit=runner.returncode,case_statuses=statuses)
    except BaseException as exc:
        route.update(status='blocked',error_type=type(exc).__name__,error=str(exc).splitlines()[0]);raise
    finally:
        stop(runner);stop(server)
        listener_closed=True
        if port is not None:
            with socket.socket() as probe:
                probe.settimeout(2);listener_closed=probe.connect_ex(('127.0.0.1',port))!=0
        route.update(ended_utc=now(),post_resources=resources(),listener_closed=listener_closed,owned_server_stopped=server is None or server.poll() is not None)
        write(ROUTE,route);print('MERLIN_LIFECYCLE_DONE',json.dumps(route,separators=(',',':')),flush=True)

if __name__=='__main__': main()
