#!/usr/bin/env python3
"""Qualify a pinned standalone GGUF at 64K in the Windows fleet."""
import argparse,datetime,hashlib,json,msvcrt,os,pathlib,re,runpy,socket,sqlite3,statistics,subprocess,threading,time,urllib.request,shutil
CONTEXT=65536
ALIAS='local-architecture-bench'
RUNTIME_REV='0c93da0d76cbbb62489684e048407cfeff73bd31'
RUNNER_SHA='7b1e0c660cf308b02f53096e7f23ec50e5b988e6558d4ad99c057e42567c1d72'
FIXTURE_SHA='598615a9b45a400f4a5ad24cc5c403f73bcc78d123b840b34bf11bfd87568ddf'
WEB=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def chat(url,body,timeout=120):
 req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 with WEB.open(req,timeout=timeout) as res:return json.load(res)


def payload(mode,prompt,limit):
 data={'model':ALIAS,'messages':[{'role':'user','content':prompt}],'temperature':0,'seed':321,'max_tokens':limit}
 if mode=='off':data.update(reasoning_effort='off',chat_template_kwargs={'enable_thinking':False})
 return data


def stream(url,data):
 data.update(stream=True,stream_options={'include_usage':True});request=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 first=visible=last=None;parts=[];usage={};timings={};reasoning=False;done=False;began=time.perf_counter();finish=None
 with WEB.open(request,timeout=180) as res:
  for raw in res:
   stamp=time.perf_counter();line=raw.decode().strip()
   if line=='data: [DONE]':done=True;break
   if not line.startswith('data: '):continue
   event=json.loads(line[6:]);usage=event.get('usage') or usage;timings=event.get('timings') or timings
   for c in event.get('choices',[]):
    d=c.get('delta') or {};text=d.get('content') or '';thought=d.get('reasoning_content') or d.get('reasoning') or ''
    if text or thought or d.get('tool_calls'):
     first=first or stamp;last=stamp
    if text:visible=visible or stamp;parts.append(text)
    if thought:reasoning=True
    finish=c.get('finish_reason') or finish
 if not done or first is None or 'completion_tokens' not in usage:raise RuntimeError('Incomplete provider stream')
 rate=timings.get('predicted_per_second')
 if rate is None and last is not None and last>first:rate=(usage['completion_tokens']-1)/(last-first)
 rec={'prompt_tokens':usage.get('prompt_tokens'),'cached_prompt_tokens':(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),'completion_tokens':usage.get('completion_tokens'),'reasoning_tokens':(usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),'reasoning_channel_observed':reasoning,'first_token_seconds':round(first-began,3),'first_visible_seconds':round(visible-began,3) if visible else None,'request_seconds':round(time.perf_counter()-began,3),'decode_tokens_per_second':round(rate,3) if rate is not None else None,'visible_output':bool(''.join(parts).strip()),'finish_reason':finish,'server_timings':timings}
 return rec,''.join(parts)


def quality_tools(url,reasoning,cap):
 variants=[]
 for label in ('original','card_off','card_thinking','card_thinking_forced_tool'):
  data=payload(reasoning,'Use lookup_stock to check item SAMPLE-042. State its quantity. After the tool supplies its result, give the final plain-text answer without calling it again.',cap)
  if label=='card_off':data.update(temperature=0.7,top_p=0.8,top_k=20,min_p=0.0,presence_penalty=1.5,repeat_penalty=1.0)
  if label.startswith('card_thinking'):
   data.pop('reasoning_effort',None);data.update(temperature=1.0,top_p=0.95,min_p=0.0,chat_template_kwargs={'enable_thinking':True})
  data['tools']=[{'type':'function','function':{'name':'lookup_stock','description':'Look up a synthetic inventory row by SKU.','parameters':{'type':'object','properties':{'sku':{'type':'string'}},'required':['sku']}}}]
  if label=='card_thinking_forced_tool':data['tool_choice']='required'
  start=time.monotonic();first_choice=chat(url,data)['choices'][0];first=first_choice['message'];calls=first.get('tool_calls') or [];row={'variant':label, 'tool_count':len(calls),'initial_finish_reason':first_choice.get('finish_reason'),'reasoning_requested':'thinking' if label.startswith('card_thinking') else 'off','raw_tool_marker_visible':'<function' in (first.get('content') or ''),'initial_reasoning_observed':bool(first.get('reasoning_content') or first.get('reasoning'))}
  try:passed=len(calls)==1 and calls[0]['function']['name']=='lookup_stock' and json.loads(calls[0]['function']['arguments'])=={'sku':'SAMPLE-042'}
  except (TypeError,KeyError,ValueError):passed=False
  row.update(name_and_arguments_valid=passed,correct_final=False)
  if not passed:variants.append(row);continue
  assistant=first
  tool={'role':'tool','tool_call_id':calls[0]['id'],'content':'{"quantity":2718}'}
  tool['name']='lookup_stock'
  data['messages'] += [assistant,tool]
  if label=='card_thinking_forced_tool':data['tool_choice']='auto'
  try:
   last=chat(url,data)['choices'][0];final=last['message'];visible=final.get('content') or '';thought=final.get('reasoning_content') or final.get('reasoning') or '';row.update(correct_final=bool(re.search(r'(?<!\d)2,?718(?!\d)',visible)) and not final.get('tool_calls'),final_visible=bool(visible.strip()),final_reasoning_present=bool(thought),expected_quantity_in_reasoning='2718' in thought,final_tool_count=len(final.get('tool_calls') or []),final_finish_reason=last.get('finish_reason'),wall_s=round(time.monotonic()-start,3))
  except (OSError,ValueError,KeyError) as error:row['error_type']=type(error).__name__
  variants.append(row)
 return {'name_and_arguments_valid':any(v['name_and_arguments_valid'] for v in variants),'correct_final':any(v['correct_final'] for v in variants),'variants':variants}


def native_trial(harness_path,url,out):
 src=harness_path.read_bytes()
 if hashlib.sha256(src).hexdigest()!=RUNNER_SHA or src.count(b'stderr=stderr, timeout=195')!=1:raise RuntimeError('Historical native benchmark harness differs')
 ns={'__file__':str(harness_path)};exec(compile(src.replace(b'stderr=stderr, timeout=195',b'stderr=stderr, timeout=180'),str(harness_path),'exec'),ns)
 if sha(ns['SOURCE'])!=FIXTURE_SHA:raise RuntimeError('Historical fixture digest differs')
 fixtures=runpy.run_path(str(ns['SOURCE']));hermes=shutil.which('hermes.exe')
 if not hermes:raise RuntimeError('Hermes CLI unavailable')
 checkout=pathlib.Path(hermes).resolve().parent.parent/'hermes-agent';revision=subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True,timeout=15).strip()
 result=ns['run_trial'](hermes,url,ALIAS,CONTEXT,out,fixtures['FIXTURES']['dependency-stages'],fixtures['write_fixture'])
 events=list(ns['stream_events'](out/'events.jsonl'));final=next((e for e in reversed(events) if e.get('type')=='result'),{});results=[e for e in events if e.get('type')=='tool_result']
 result.update(hermes_revision=revision,reasoning_requested='low',visible_final_answer=bool(str(final.get('text','')).strip()),tool_result_count=len(results),tool_errors=sum(bool(e.get('is_error')) for e in results))
 state=out/'hermes'/'state.db'
 if state.is_file():
  with sqlite3.connect(state.resolve().as_uri()+'?mode=ro',uri=True) as db:
   cols={row[1] for row in db.execute('PRAGMA table_info(sessions)')};keys=[k for k in ('input_tokens','output_tokens','reasoning_tokens','api_call_count') if k in cols]
   if keys:result['usage']=dict(zip(keys,db.execute('SELECT '+', '.join(f'sum({k})' for k in keys)+' FROM sessions').fetchone()))
 if result.get('usage',{}).get('output_tokens') and result['wall_s']:result['end_to_end_tok_s']=result['usage']['output_tokens']/result['wall_s']
 return result


def run(args):
 args.out.mkdir();runtime=(args.runtime/'runtime'/'llama-server.exe').resolve();pins=json.loads((args.runtime/'runtime-pins.json').read_text(encoding='utf-8-sig'))
 if pins['revision']!=RUNTIME_REV or sha(runtime)!=pins['exe_sha256']:raise RuntimeError('Runtime identity differs')
 if args.model.stat().st_size!=args.bytes or sha(args.model)!=args.sha:raise RuntimeError('Model artifact identity differs')
 old=runpy.run_path(str(args.legacy/'bench-cuda.py'));write=old['write'];record={'host':args.host,'model_source':args.repository,'model_revision':args.revision,'model_file':args.model.name,'model_bytes':args.bytes,'model_sha256':args.sha,'runtime':pins,'context_tokens':CONTEXT,'kv':args.kv,'reasoning_requested_direct':args.reasoning,'reasoning_note':'Always-thinking model; Off is unsupported.' if args.reasoning=='always' else 'Off requested; verify no separate reasoning output.','placement_requested':'CUDA full','direct_output_cap':args.output_cap or (512 if args.reasoning=='always' else 128),'recall_output_cap':args.recall_cap or (256 if args.reasoning=='always' else 48),'tool_output_cap':args.tool_cap or 1024,'status':'starting','started_utc':utc(),'workloads':{},'fixture_sha256':sha(args.legacy/'public-shared-code.py')}
 out=args.out/'comparison.json';write(out,record);proc=None;monitor=None;stop=threading.Event();samples=[];failure=[];port=None;log=args.out/'server.private.log'
 with (args.legacy/'runner.lock').open('r+b') as lock:
  msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  try:
   record['before']=old['admit'](0)
   if record['before']['free_mib']<22500:raise RuntimeError('Full-fit GPU headroom unavailable')
   with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
   url=f'http://127.0.0.1:{port}'
   flags=['--host','127.0.0.1','--port',str(port),'--alias',ALIAS,'--ctx-size',str(CONTEXT),'--parallel','1','--jinja','--flash-attn','on','-ctk',args.kv,'-ctv',args.kv,'--device','CUDA0','-ngl','all','--fit','off','--load-mode','none','--lazy-mode','off','-ot',r'^token_embd\.weight$=CUDA0','-b','512','-ub','256','-t','16','--no-webui','--spec-type','none','--log-verbosity','5','--min-p','0','--temp','1','--top-p','0.95']
   record['flags']=flags[:2]+flags[4:];env=dict(os.environ,CUDA_VISIBLE_DEVICES='0');env.pop('GGML_CUDA_ENABLE_UNIFIED_MEMORY',None);env.pop('GGML_CUDA_DISABLE_GRAPHS',None)
   if args.graph_off:env['GGML_CUDA_DISABLE_GRAPHS']='1'
   record['cuda_graphs_disabled']=args.graph_off
   with log.open('w',encoding='utf-8') as f:
    started=time.monotonic();proc=subprocess.Popen([str(runtime),'-m',str(args.model),*flags],cwd=runtime.parent,env=env,stdout=f,stderr=subprocess.STDOUT)
    def poll():
     while not stop.wait(3):
      try:
       free,use,temp=map(float,subprocess.check_output(['nvidia-smi.exe','--query-gpu=memory.free,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'],text=True,timeout=6).strip().split(','));samples.append((free,use,temp))
       if free<512 or temp>82:
        failure.append('GPU guard');
        if proc.poll() is None:proc.terminate()
        return
      except (ValueError,OSError,subprocess.SubprocessError):continue
    monitor=threading.Thread(target=poll,daemon=True);monitor.start()
    while time.monotonic()-started<240:
     if proc.poll() is not None:raise RuntimeError(f'Server exited during startup ({proc.returncode})')
     try:
      if old['request'](url,'/props')['default_generation_settings']['n_ctx']==CONTEXT:break
     except (OSError,ValueError,KeyError):pass
     time.sleep(1)
    else:raise RuntimeError('64K admission exceeded deadline')
    record['startup_s']=round(time.monotonic()-started,3);record['loaded_gpu']=old['gpu']();record['loaded_ram_mib']=old['free_ram_mib']();text=log.read_text(encoding='utf-8',errors='replace')
    record['buffer_lines']=[line.strip() for line in text.splitlines() if re.search('offloaded [0-9]+/[0-9]+ layers|(?:model|KV|RS|recurrent) buffer size',line,re.I) and not re.search(r'[A-Za-z]:\\',line)]
    resident=[re.search(r'\b([\w_]+)\s+(?:model|KV|RS|recurrent) buffer size\s*=\s*([\d.]+) MiB',line) for line in record['buffer_lines']];resident=[(m.group(1),float(m.group(2))) for m in resident if m and float(m.group(2))>0.01]
    if not resident or any(device!='CUDA0' for device,_ in resident) or record['loaded_gpu']['free_mib']<900:raise RuntimeError('Requested full target and cache CUDA placement not verified')
    record['status']='testing';write(out,record);print(args.model.name,'64K full CUDA ready',flush=True)
    for tier,count in ([] if args.tool_only else old['FIXTURES']['WORKLOADS'].items()):
     rows=[];record['workloads'][tier]=rows
     for repeat in range(3):
      prompt=f'Benchmark input {tier}-{repeat}-cuda-dec14. Here is a synthetic Python repository.\n```python\n{old["SYNTHETIC_CODE"](count)}\n```\nFor each of the first 30 functions, write one numbered sentence describing what it does. Keep writing one sentence per function until you have all 30.'
      result,_=stream(url,payload(args.reasoning,prompt,record['direct_output_cap']));rows.append(result);write(out,record);print(tier,repeat+1,result['decode_tokens_per_second'],result['visible_output'],flush=True)
    needle='RECALL-E71D20DBFA84';prompt=f'The deployment identifier is {needle}. Remember it.\n{old["SYNTHETIC_CODE"](old["FIXTURES"]["WORKLOADS"]["long"])}\nWhat is the deployment identifier stated before the source code? Return just the identifier.'
    result,answer=stream(url,payload(args.reasoning,prompt,record['recall_output_cap']));record['recall']={**result,'passed':needle in answer};record['tool_round_trip']=quality_tools(url,args.reasoning,record['tool_output_cap']);write(out,record)
    if args.tool_only or (record['recall']['passed'] and all(record['tool_round_trip'].get(k) for k in ('name_and_arguments_valid','correct_final'))):
     record['native']=native_trial(args.legacy/'native-hermes-architecture-pinned.py',url,args.out/'native');record['status']='complete' if record['native']['passed'] and record['native']['visible_final_answer'] and record['tool_round_trip']['correct_final'] and record['recall']['passed'] else 'quality_incomplete'
    else:record['status']='direct_quality_incomplete'
  except (RuntimeError,OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
   record['status']='blocked';record['error_type']=type(error).__name__;record['error']=str(error);print(error,flush=True)
  finally:
   stop.set()
   if monitor:monitor.join(timeout=5)
   if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=30)
   if port is not None:
    with socket.socket() as conn:conn.settimeout(1);record['listener_closed']=conn.connect_ex(('127.0.0.1',port))!=0
   if samples:record['gpu_sample_range']={'vram_free_min_mib':min(x[0] for x in samples),'temperature_peak_c':max(x[2] for x in samples)}
   if failure:record['guard']=failure[0]
   record['after']=old['gpu']();record['finished_utc']=utc();write(out,record)
 print(record['status'],flush=True)


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('model','legacy','runtime','out'):p.add_argument('--'+n,type=pathlib.Path,required=True)
 for n in ('host','repository','revision','sha'):p.add_argument('--'+n,required=True)
 p.add_argument('--bytes',type=int,required=True);p.add_argument('--kv',choices=('q8_0','q4_0'),default='q8_0');p.add_argument('--reasoning',choices=('always','off'),required=True);p.add_argument('--graph-off',action='store_true');p.add_argument('--output-cap',type=int);p.add_argument('--recall-cap',type=int);p.add_argument('--tool-cap',type=int);p.add_argument('--tool-only',action='store_true');run(p.parse_args())
