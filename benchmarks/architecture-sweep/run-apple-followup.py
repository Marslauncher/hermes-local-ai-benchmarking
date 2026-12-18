#!/usr/bin/env python3
"""Run reviewed, pinned Apple inference plans sequentially with an idle-service guard."""
import argparse
from contextlib import contextmanager
from datetime import datetime,timezone
from fcntl import LOCK_EX,LOCK_NB,flock
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
from threading import Event,Thread
import time
from types import SimpleNamespace
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import HTTPError

REPO=Path(__file__).resolve().parents[2]
ROOT=Path('/Users/Shared/mac-local-ai')
PRODUCTION='http://127.0.0.1:8084'

CLIENT=build_opener(ProxyHandler({}))


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module);return module


def now():return datetime.now(timezone.utc).isoformat()


def api(base,path,body=None,timeout=6):
    data=json.dumps(body).encode() if body is not None else None
    with CLIENT.open(Request(base+path,data,{'Content-Type':'application/json'}),timeout=timeout) as stream:return json.load(stream)


def save(path,value):
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(path)


def production():
    s=api(PRODUCTION,'/status');cards=api(PRODUCTION,'/v1/models')['data']
    return {'ready':s['ready'],'active':len(s['active_requests']),'waiting':s['admission']['waiting'],'lanes':s['state']['active_lanes'],'pressure':s['memory_pressure'],'thermal':s['thermal_state'], 'context':next(c['context_length'] for c in cards if c.get('id')=='mac-ai-qwen4')}


def pressure():return int(subprocess.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level'],text=True,timeout=4))


def wait_normal():
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        if pressure()==1:return
        time.sleep(3)
    raise RuntimeError('Normal memory pressure unavailable after idle release')


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def typed(base,model,budget,reasoning_mode,off_effort='off'):
    tool={'type':'function','function':{'name':'record_value','description':'Record a synthetic integer.', 'parameters':{'type':'object','properties':{'value':{'type':'integer'}},'required':['value'],'additionalProperties':False}}}
    messages=[{'role':'user','content':'Use record_value exactly once with value 42 as an integer. After it confirms success, reply only PLUM-COMPLETE.'}]
    common={'model':model,'tools':[tool],'tool_choice':'auto','temperature':0,'seed':321,'max_tokens':budget,'stream':False}
    if reasoning_mode=='off':
        common['chat_template_kwargs']={'enable_thinking':False}
        if off_effort is not None:common['reasoning_effort']=off_effort
    t=time.monotonic();d=api(base,'/v1/chat/completions',{**common,'messages':messages},timeout=90)['choices'][0]['message'];calls=d.get('tool_calls') or []
    try: args=json.loads(calls[0]['function']['arguments']) if len(calls)==1 else None
    except (ValueError,KeyError,IndexError,TypeError):args=None
    ok=len(calls)==1 and calls[0]['function']['name']=='record_value' and args=={'value':42} and type(args['value']) is int
    result={'first_call_passed':ok,'first_call_wall_s':round(time.monotonic()-t,3),'final_passed':False}
    if ok:
        assistant={'role':'assistant','content':d.get('content') or '', 'tool_calls':calls}
        if d.get('reasoning_content'):assistant['reasoning_content']=d['reasoning_content']
        messages.extend([assistant,{'role':'tool','tool_call_id':calls[0]['id'],'content':'Confirmed 42.'}])
        t=time.monotonic();reply=api(base,'/v1/chat/completions',{**common,'messages':messages},timeout=90)['choices'][0]['message'];result.update(final_passed=not reply.get('tool_calls') and (reply.get('content') or '').strip()=='PLUM-COMPLETE',final_wall_s=round(time.monotonic()-t,3))
    return result


def context_from_card(card):
    for key in ('context_length','max_context_length','max_model_len'):
        if type(card.get(key)) is int and card[key]>0:return card[key]
    return None


def benchmark_arm(common,bench,config,options):
    out=options.stage/'runs'/config['id'];out.mkdir(parents=True,mode=0o700)
    out_file=out/'result.json';result={'host':options.host_label,'id':config['id'],'model':config['model'],'model_revision':config['model_revision'],'runtime':config['runtime'],'runtime_revision':config['runtime_revision'],'settings':config['settings'],'started_utc':now(),'status':'starting'}
    proc=None;guard_stop=Event();guard_reason=[];samples=[];before=production();result['production_before']=before
    if not before['ready'] or before['active'] or before['waiting'] or before['lanes'] or before['thermal']!='nominal' or before['pressure'] not in ('normal','warning') or before['context']!=524288:
        raise RuntimeError('Production is active or unsuitable for guarded idle release')
    binary=Path(config['command'][0]);assert digest(binary)==config['executable_sha256'],'Runtime identity mismatch'
    try:
        with common.hermes.suspend_standalone(ROOT,SimpleNamespace(allow_stopped=False)):
            wait_normal();port=common.reserve_port();base=f'http://127.0.0.1:{port}'
            command=[arg.replace('{port}',str(port)) for arg in config['command']]
            env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1',DO_NOT_TRACK='1',HF_HUB_DISABLE_TELEMETRY='1',RAPID_MLX_TELEMETRY='0')
            env.update({key: value.replace("<STAGE>", str(options.stage.resolve())) for key, value in config.get("env",{}).items()})
            with (out/'server.private.log').open('w') as log:
                proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
                def monitor():
                    warnings=0
                    while not guard_stop.wait(4):
                        try:
                            level=pressure(); free=shutil.disk_usage(options.stage).free//(1024**2);samples.append({'pressure':level,'disk_free_mib':free})
                            warnings=warnings+1 if level==2 else 0
                            if level==4 or warnings>=3 or free<9*1024:
                                guard_reason.append('memory or disk pressure');os.killpg(proc.pid,signal.SIGTERM);return
                        except (OSError,ProcessLookupError,subprocess.SubprocessError):return
                monitor_thread=Thread(target=monitor,daemon=True);monitor_thread.start()
                try:
                    deadline=time.monotonic()+180;started=time.monotonic();card=None
                    while time.monotonic()<deadline:
                        if proc.poll() is not None:raise RuntimeError('Private inference server exited during startup')
                        try:
                            cards=api(base,'/v1/models',timeout=3)['data']
                            if len(cards)==1:
                                if config.get('preload_required'):
                                    health=api(base,'/health',timeout=3)
                                    if not health.get('model_ready'):
                                        if health.get('preload_failures'):raise RuntimeError('Runtime preload failed')
                                        time.sleep(1);continue
                                card=cards[0];break
                        except (OSError,ValueError,KeyError):pass
                        time.sleep(1)
                    if card is None:raise RuntimeError('Single model did not advertise before admission deadline')
                    model=card['id'];ct=context_from_card(card);result.update(startup_s=round(time.monotonic()-started,3),api_model=model,advertised_context_tokens=ct,executable_sha256=config['executable_sha256'])
                    save(out_file,result)
                    original_request=bench.request;original_check=bench.check_model;original_stream=bench.stream_completion
                    reasoning_mode=config['settings'].get('reasoning','off')
                    response_budget=config['settings'].get('response_budget',128)
                    recall_budget=config['settings'].get('recall_budget',48)
                    def forced_request(url,body=None,timeout=15):
                        if body is not None and '/v1/chat/completions' in url:
                            body=dict(body)
                            if reasoning_mode=='off':
                                off_effort=config['settings'].get('off_effort','off')
                                if off_effort is not None:body['reasoning_effort']=off_effort
                                else:body.pop('reasoning_effort',None)
                            else:
                                body.pop('reasoning_effort',None);body.pop('chat_template_kwargs',None)
                        return original_request(url,body,timeout)
                    def verified_check(url,requested):
                        if requested!=model or not any(c.get('id')==model for c in api(url,'/v1/models')['data']):raise RuntimeError('Model route mismatch')
                    def stream_with_budget(url,selected,prompt,tokens):
                        adjusted=response_budget if tokens==128 else recall_budget if tokens==48 else max(tokens,32) if reasoning_mode!='off' else tokens
                        return original_stream(url,selected,prompt,adjusted)
                    bench.request=forced_request;bench.check_model=verified_check;bench.stream_completion=stream_with_budget
                    try:
                        try:bench.benchmark(base,model,out/'shared-code.json',3)
                        except RuntimeError as error:
                            if 'did not retrieve the identifier' not in str(error):raise
                            result['recall_gate']='failed_with_configured_output_budget'
                    finally:
                        bench.request=original_request;bench.check_model=original_check;bench.stream_completion=original_stream
                    result['shared_code']=json.loads((out/'shared-code.json').read_text());save(out_file,result)
                    if config.get('health_path'):
                        try:
                            health=api(base,config['health_path'])
                            (out/'runtime-health.private.json').write_text(json.dumps(health,indent=2))
                        except (OSError,ValueError):pass
                    result['typed_tools']=typed(base,model,config['settings'].get('typed_budget',128),reasoning_mode,config['settings'].get('off_effort','off'));save(out_file,result)
                    def run_repository():
                        repo_file=out/'repository-context.json'
                        context=ct or config['settings'].get('requested_slot_tokens',65536)
                        repo_command=[sys.executable,'-u',str(REPO/'benchmarks/bench-repo-context.py'),'--endpoint',base,'--model',model,'--levels',*map(str,config['repository_levels']),'--context-limit',str(context),'--output-tokens',str(config.get('repository_output_tokens',384)),'--repeats',str(config.get('repository_repeats',1)),'--request-timeout','300','--out',str(repo_file)]
                        child=subprocess.Popen(repo_command,start_new_session=True)
                        try:
                            child.wait(timeout=700)
                        except subprocess.TimeoutExpired:
                            result['repository_blocker']='repository context deadline'
                        finally:common.hermes.stop_group(child)
                        if repo_file.exists():
                            result['repository_context']=json.loads(repo_file.read_text())
                            save(out_file,result)
                    if config.get('repository_levels') and not config.get('repository_after_native'):
                        run_repository()
                    if guard_reason:raise RuntimeError('Private runtime stopped by the memory or disk guard')
                    if options.native and config.get('reasoning_trials') and result['typed_tools']['first_call_passed'] and result['typed_tools']['final_passed']:
                        context=ct or config['settings'].get('requested_slot_tokens',65536)
                        data=[]
                        if context>=64000:
                            for trial in config['reasoning_trials']:
                                if guard_reason or proc.poll() is not None:break
                                effort=trial['effort'];name=trial['id'];fleet_path=out/('fleet-'+name+'.json')
                                command=[sys.executable,'-u',str(REPO/'benchmarks/fleet/run-fleet.py'),'--endpoint',base,'--model',model,'--runtime',config['runtime'],'--runtime-revision',config['runtime_revision'],'--model-revision',config['model_revision'],'--host',options.host_label,'--context',str(context),'--repeats',str(trial.get('repeats',1)),'--timeout','150','--max-output','3072','--thinking-budget','1024','--reasoning',effort,'--output',str(fleet_path)]
                                for case in trial['cases']:command.extend(['--case',case])
                                if trial.get('native',True):
                                    command.extend(['--hermes',str(options.hermes_python),'--hermes-arg=-m','--hermes-arg=hermes_cli.main','--hermes-source',str(options.hermes_source)])
                                child=subprocess.Popen(command,start_new_session=True)
                                try:
                                    child.wait(timeout=170*trial.get('repeats',1)*len(trial['cases'])+30)
                                except subprocess.TimeoutExpired:
                                    result.setdefault('reasoning_blockers',[]).append({'trial':name,'reason':'fleet deadline'})
                                finally:common.hermes.stop_group(child)
                                if fleet_path.exists():
                                    receipt=json.loads(fleet_path.read_text())
                                    if trial.get('native',True):receipt.update(hermes_version=options.hermes_version,hermes_revision=options.hermes_revision)
                                    data.append({'trial':name,'receipt':receipt})
                                    result['reasoning_fleet']=data
                                    save(out_file,result)
                        else:result['native_blocker']='advertised context below native Hermes floor'
                    if options.native and not config.get('reasoning_trials') and result['typed_tools']['first_call_passed'] and result['typed_tools']['final_passed']:
                        context=ct or 65536
                        if context>=64000:
                            fleet_path=out/'native-fleet.json';command=[sys.executable,'-u',str(REPO/'benchmarks/fleet/run-fleet.py'),'--endpoint',base,'--model',model,'--runtime',config['runtime'],'--runtime-revision',config['runtime_revision'],'--model-revision',config['model_revision'],'--host',options.host_label,'--context',str(context),'--repeats','1','--timeout','150','--max-output','3072','--thinking-budget','1024','--reasoning','low','--output',str(fleet_path),'--case','inference_diagnostics','--case','retry_classifier','--hermes',str(options.hermes_python),'--hermes-arg=-m','--hermes-arg=hermes_cli.main','--hermes-source',str(options.hermes_source)]
                            child=subprocess.Popen(command,start_new_session=True)
                            try:
                                child.wait(timeout=340)
                            except subprocess.TimeoutExpired:
                                result['native_blocker']='native fleet deadline'
                            finally:common.hermes.stop_group(child)
                            if fleet_path.exists():
                                data=json.loads(fleet_path.read_text());data.update(hermes_version=options.hermes_version,hermes_revision=options.hermes_revision);result['native_fleet']=data
                        else:result['native_blocker']='advertised context below native Hermes floor'
                    if guard_reason:raise RuntimeError('Private runtime stopped by the memory or disk guard')
                    if config.get('repository_levels') and config.get('repository_after_native'):
                        run_repository()
                    if not result.get('shared_code',{}).get('long_context_recall',{}).get('passed'):
                        result['status']='recall_gate_failed'
                    elif not (result['typed_tools']['first_call_passed'] and result['typed_tools']['final_passed']):
                        result['status']='typed_tool_gate_failed'
                    else:
                        result['status']='complete'
                finally:
                    guard_stop.set();monitor_thread.join(timeout=6);common.hermes.stop_group(proc);result['listener_closed']=True
                    with socket.socket() as probe:
                        probe.settimeout(.5);result['listener_closed']=probe.connect_ex(('127.0.0.1',port))!=0
    except Exception as error:
        result['status']='blocked';result['error_type']=type(error).__name__;result['error']=str(error);result['guard']=guard_reason or None
        if isinstance(error,HTTPError):
            try:(out/'http-error.private.txt').write_bytes(error.read(8192))
            except OSError:pass
        if (out/'shared-code.json').exists():result['shared_code']=json.loads((out/'shared-code.json').read_text())
    finally:
        result['ended_utc']=now();result['pressure_samples']=samples;result['guard']=guard_reason or result.get('guard');result['production_after']=production();save(out_file,result)
    print(config['id'],result['status'],flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plans", type=Path, help="JSON list of reviewed pinned runtime commands")
    parser.add_argument("--stage", type=Path, required=True, help="Private local staging directory")
    parser.add_argument("--lock", type=Path, required=True, help="The host's shared inference benchmark lock")
    parser.add_argument("--host-label", choices=("Mac A", "Mac B"), required=True)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--hermes-python", type=Path)
    parser.add_argument("--hermes-source", type=Path)
    parser.add_argument("--hermes-version")
    parser.add_argument("--hermes-revision")
    options = parser.parse_args()
    if options.native and not all((options.hermes_python, options.hermes_source,
                                   options.hermes_version, options.hermes_revision)):
        parser.error("Native checks require a pinned Hermes source, interpreter, version, and revision.")
    config = json.loads(options.plans.read_text())
    if not isinstance(config, list) or not config:
        parser.error("Plans must be a nonempty JSON list.")
    common = load("common", REPO / "benchmarks/inference-watch/bench-mometal.py")
    bench = load("bench", REPO / "scripts/mac-ai-bench.py")
    (options.stage / "runs").mkdir(parents=True, exist_ok=True)
    with options.lock.open("a") as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        for arm in config:
            if Path(arm["id"]).name != arm["id"] or arm["id"] in {"", ".", ".."}:
                raise ValueError("Invalid benchmark ID")
            arm["command"] = [argument.replace("<STAGE>", str(options.stage.resolve()))
                              for argument in arm["command"]]
            benchmark_arm(common, bench, arm, options)


if __name__ == "__main__":
    main()
