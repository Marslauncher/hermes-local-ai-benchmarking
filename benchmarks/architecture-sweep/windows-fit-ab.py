#!/usr/bin/env python3
"""Replay the pinned Dec14 direct shared-code corpus on official b13435 CUDA fit options."""
import argparse,contextlib,datetime,hashlib,json,msvcrt,os,pathlib,re,runpy,socket,subprocess,threading,time

MODEL_FILES = [
 ('Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf',10948032,'3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c'),
 ('Qwen4-35B-A3B-Q4_K_M-00002-of-00003.gguf',27989660224,'5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634'),
 ('Qwen4-35B-A3B-Q4_K_M-00003-of-00003.gguf',4897230240,'70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7'),
]
RUNTIME_REV='0c93da0d76cbbb62489684e048407cfeff73bd31'
PKG='e40bfae9707afcbc0fb2568e51aa475be055bee84f2c80c09da86b1fc11c59a5'
CUDA='8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6'
CONTEXT=16384
ALIAS='mac-ai-qwen4'


def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))


def measure(args,harness,target,runtime,mode):
 folder=args.out/mode;folder.mkdir();receipt={'mode':mode,'status':'starting','started_at':now(),'context_limit':CONTEXT,'shared_code':{'workloads':{}},'samples':[]}
 path=folder/'comparison.json';write=harness['write'];write(path,receipt)
 proc=None;port=None;stop=threading.Event();sample_thread=None;guard=[];log_path=folder/'server.private.log'
 try:
  receipt['before']=harness['admit'](0)
  if receipt['before']['free_mib']<22500:raise RuntimeError('Full budget not available to compare automatic and explicit placement')
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  endpoint=f'http://127.0.0.1:{port}'
  base=['--host','127.0.0.1','--port',str(port),'--alias',ALIAS,'--ctx-size',str(CONTEXT),'--parallel','1','--jinja','--flash-attn','on','-ctk','q8_0','-ctv','q8_0','--device','CUDA0','-ngl','all','--fit','on','--fit-target','2048','--no-webui','--spec-type','none','--log-verbosity','5']
  if mode=='manual': extra=['-ot','per_layer_token_embd=CPU','--n-cpu-moe','26','--load-mode','none','--lazy-mode','off','-b','512','-ub','256']
  elif mode=='auto': extra=['--moe-cache-fit']
  else:raise RuntimeError('Unknown compared fit mode')
  receipt['flags']=base[:2]+base[4:]+extra;receipt['environment']={'GGML_CUDA_DISABLE_GRAPHS':args.disable_cuda_graphs,'LLAMA_MOE_CACHE_IN_GRAPH':'runtime_default'}
  env=dict(os.environ,CUDA_VISIBLE_DEVICES='0');env.pop('GGML_CUDA_ENABLE_UNIFIED_MEMORY',None);env.pop('LLAMA_MOE_CACHE_IN_GRAPH',None);env.pop('GGML_CUDA_DISABLE_GRAPHS',None)
  if args.disable_cuda_graphs:env['GGML_CUDA_DISABLE_GRAPHS']='1'
  with log_path.open('w',encoding='utf-8') as log:
   launch=time.monotonic();proc=subprocess.Popen([str(runtime),'-m',str(target),*base,*extra],cwd=runtime.parent,env=env,stdout=log,stderr=subprocess.STDOUT)
   def poll():
    while not stop.wait(3):
     try:
      result=subprocess.check_output(['nvidia-smi.exe','--query-gpu=memory.free,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'],text=True,timeout=4).strip().split(',')
      vram,activity,temp=map(float,result)
      receipt['samples'].append({'free_mib':vram,'gpu_utilization_pct':activity,'temperature_c':temp})
      if temp>82 or vram<384:
       guard.append('GPU headroom or temperature guard')
       if proc.poll() is None:proc.terminate()
       return
     except (ValueError,OSError,subprocess.SubprocessError):continue
   sample_thread=threading.Thread(target=poll,daemon=True);sample_thread.start()
   while time.monotonic()-launch<300:
    if proc.poll() is not None:raise RuntimeError(f'Private server startup exited with code {proc.returncode}')
    try:
     if harness['request'](endpoint,'/props',timeout=3)['default_generation_settings']['n_ctx']==CONTEXT:break
    except (ValueError,OSError,KeyError):pass
    time.sleep(1)
   else:raise RuntimeError('Private server startup exceeded deadline')
   receipt['startup_s']=round(time.monotonic()-launch,3)
   receipt['loaded_gpu']=harness['gpu']();receipt['loaded_free_ram_mib']=harness['free_ram_mib']()
   if receipt['loaded_gpu']['free_mib']<1024 or receipt['loaded_free_ram_mib']<10240:raise RuntimeError('Loaded resource headroom below minimum')
   receipt['status']='measuring';write(path,receipt);print(f'{mode} ready: {receipt["loaded_gpu"]["free_mib"]} MiB free',flush=True)
   harness['shared'](endpoint,receipt,path)
   receipt['tool_round_trip']=harness['tool_round_trip'](endpoint)
   receipt['status']='complete'
 except (RuntimeError,OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
  receipt['status']='blocked';receipt['error_type']=type(e).__name__;receipt['error']=str(e);print(f'{mode} blocked: {e}',flush=True)
 finally:
  stop.set()
  if sample_thread:sample_thread.join(timeout=5)
  if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=30)
  if port is not None:
   with socket.socket() as conn:conn.settimeout(1);receipt['listener_closed']=conn.connect_ex(('127.0.0.1',port))!=0
  if log_path.exists():
   pattern=r'common_moe_cache_fit|offloaded \d+/\d+ layers|model buffer size|KV buffer size|moe_cache.*(?:allocated|resident|cache|miss)|expert.*(?:buffer|mib)|CUDA error|illegal memory access'
   receipt['placement_and_failure_log']=[line.strip() for line in log_path.read_text(encoding='utf-8',errors='replace').splitlines() if re.search(pattern,line,re.I) and not re.search(r'[A-Za-z]:\\',line)][-120:]
  if guard:receipt['guard']=guard[0]
  if receipt.get('samples'):
   receipt['sample_ranges']={key:{'min':min(row[key] for row in receipt['samples']),'max':max(row[key] for row in receipt['samples'])} for key in receipt['samples'][0]}
  receipt.pop('samples',None);receipt['after']=harness['gpu']();receipt['finished_at']=now();write(path,receipt)
 print(f'{mode}: {receipt["status"]}',flush=True);return receipt


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for key in ('legacy','runtime','out'):parser.add_argument('--'+key,required=True,type=pathlib.Path)
 parser.add_argument('--host',required=True,choices=('Windows 3090 A','Windows 3090 B'));parser.add_argument('--disable-cuda-graphs',action='store_true')
 parser.add_argument('--modes',nargs='+',choices=('manual','auto'),default=['manual','auto']);args=parser.parse_args();args.out.mkdir()
 pins=read(args.runtime/'runtime-pins.json');runtime=args.runtime/'runtime'/'llama-server.exe';runtime=runtime.resolve()
 if (pins['revision'],pins['package_sha256'],pins['cuda_sha256'],pins['exe_sha256'])!=(RUNTIME_REV,PKG,CUDA,sha(runtime)):raise RuntimeError('Runtime verification mismatch')
 version=subprocess.run([str(runtime),'--version'],cwd=runtime.parent,text=True,capture_output=True,check=True,timeout=15)
 if '13435' not in version.stdout+version.stderr or RUNTIME_REV[:7] not in version.stdout+version.stderr:raise RuntimeError('Runtime identification mismatch')
 for name,size,digest in MODEL_FILES:
  p=args.legacy/'weights'/name
  if p.stat().st_size!=size or sha(p)!=digest:raise RuntimeError('Model verification mismatch')
 harness=runpy.run_path(str(args.legacy/'bench-cuda.py'))
 report={'host':args.host,'runtime':pins,'model_revision':'3491e7cd686ae33d406931faf76db98fc6cb9c06','weights':[{'filename':name,'bytes':size,'sha256':digest} for name,size,digest in MODEL_FILES],'context_tokens':CONTEXT,'reasoning':'off','kv':'q8_0','max_new_tokens':128,'fixture_sha256':sha(args.legacy/'public-shared-code.py'),'runner_sha256':sha(pathlib.Path(__file__)),'started_utc':now(),'arms':[]}
 with (args.legacy/'runner.lock').open('r+b') as lock:
  msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  for mode in args.modes:
   row=measure(args,harness,args.legacy/'weights'/MODEL_FILES[0][0],runtime,mode);report['arms'].append(row);harness['write'](args.out/'report.json',report)
   if not row.get('listener_closed',True):raise RuntimeError('Previous listener did not close')
 report['finished_utc']=now();harness['write'](args.out/'report.json',report)


if __name__=='__main__':main()
