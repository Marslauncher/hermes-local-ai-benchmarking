#!/usr/bin/env python3
"""Add the official Muse Glimmer 1.5 QAD/DFlash2 route to the matched Hermes Windows runner."""
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('capability_runner',root/'run-local-hermes-recovery.py')
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

MODEL='muse-glimmer-15'
MODEL_REV='916bf4e6737f6e99751310a7d4c569f21da516aa'
RUNTIME_REV='87a9305f08205364d0b1c3fcee77ef72f6477501'
TARGET='Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf'
DRAFT='dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf'
TARGET_SHA='ded20b3bb3e98b9872a53e6e4c59b4b2e4c77d793c9559ac5c534d415addeb91'
DRAFT_SHA='f60ab6dee1087d830cea161e8b9aa0190fe4e1dd857a78caa892aa2664f461d2'
BIN_SHA='69409c9bc524b81140e5ea00151855740554eb2f8a993b93cd18a0e5a3e105a9'
CUDART_SHA='8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6'
EXE_SHA='995f66222bbfe5118c35ebc4e4850e8569ac630770dfc80bc86acd95b14c7aa3'

def muse_route(model, host, port, model_dir):
    if model != MODEL:
        raise ValueError('Unsupported Muse route')
    stage=Path(os.environ.get('CAPABILITY_MUSE_STAGE', str(runner.BROOT/'muse-glimmer-15-capability')))
    target,draft=stage/TARGET,stage/DRAFT
    runner.verify(target,15686273440,TARGET_SHA)
    runner.verify(draft,1883980192,DRAFT_SHA)
    runner.verify(stage/'llama-b13468-bin-win-cuda-12.4-x64.zip',395365030,BIN_SHA)
    runner.verify(stage/'cudart-llama-bin-win-cuda-12.4-x64.zip',391443627,CUDART_SHA)
    binaries=list((stage/'runtime-b13468').rglob('llama-server.exe'))
    if len(binaries)!=1:
        raise RuntimeError('Expected exactly one pinned llama-server executable')
    exe=binaries[0]
    runner.verify_sha(exe,EXE_SHA)
    kv=os.environ.get('CAPABILITY_MUSE_KV','f16')
    if kv not in ('f16','q8_0','q4_0','q4_1'):
        raise ValueError('Unsupported explicit KV format')
    dflash=os.environ.get('CAPABILITY_MUSE_DFLASH','1')=='1'
    command=[str(exe),'-m',str(target),'--host','127.0.0.1','--port',str(port),'--alias',runner.ALIAS,
             '--ctx-size',str(runner.CONTEXT),'--parallel','1','--jinja','--flash-attn','on',
             '-ctk',kv,'-ctv',kv,'--device','CUDA0','-ngl','999','--fit','off','--no-webui','--no-mmproj',
             '-b','512','-ub','256','-t','16','-ot',r'^token_embd\.weight$=CUDA0',
             '--temp','1','--top-p','0.95','--top-k','64','--min-p','0',
             '--reasoning-effort','medium','--chat-template-kwargs',json.dumps({'reasoning_effort':'medium'}),'--log-verbosity','5']
    if dflash:
        command += ['--model-draft',str(draft),'--spec-type','draft-dflash','--spec-draft-n-max','15','-ngld','999']
    else:
        command += ['--spec-type','none']
    meta={'runtime':'llama.cpp b13468 CUDA 12.4'+(' · DFlash2' if dflash else ''),
          'runtime_revision':RUNTIME_REV,'runtime_exe_sha256':runner.digest(exe),
          'runtime_archive_sha256':BIN_SHA,'runtime_cudart_archive_sha256':CUDART_SHA,
          'model_revision':MODEL_REV,'model_source':'https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/'+MODEL_REV,
          'target_file':TARGET,'target_bytes':15686273440,'target_sha256':TARGET_SHA,
          'draft_file':DRAFT if dflash else None,'draft_bytes':1883980192 if dflash else None,
          'draft_sha256':DRAFT_SHA if dflash else None,'quant':'Official QAD INT4 → Q4_K',
          'placement':'full CUDA target and drafter requested' if dflash else 'full CUDA target requested',
          'kv':kv.upper(),'context_tokens':runner.CONTEXT,'reasoning_effective':'Medium explicitly configured in chat template; Hermes Medium requested',
          'speculative_decoding':'DFlash2, maximum 15 draft tokens' if dflash else 'disabled',
          'temperature':1.0,'top_p':0.95,'top_k':64,'min_p':0.0,'vision_projector_loaded':False}
    return command,exe.parent,{},meta

original_case=runner.run_case

def run_case_after_native_probe(model,host,case_id,model_dir,endpoint,log_path,meta,launcher,source,revision,server):
    # A short independent Hermes tool call qualifies the newly released route. It is not part
    # of the seven scored fixtures, nor included in their throughput logs.
    control=model_dir/'native-route-smoke.json'
    if not control.exists() and not runner.CONTINUE_FROM:
        # Render a fixed synthetic request without generating tokens; capture only the learned
        # strength numeral, not the prompt body. A Medium request maps to strength 32 in 1.5.
        template_proof={'requested_effort':'medium','numeric_strength':None,'verified':False}
        body=json.dumps({'messages':[{'role':'user','content':'Synthetic route check.'}],
                         'reasoning_effort':'medium'}).encode('utf-8')
        try:
            req=runner.Request(endpoint+'/apply-template',data=body,headers={'Content-Type':'application/json'})
            with runner.WEB.open(req,timeout=10) as response:
                rendered=json.load(response).get('prompt','')
            strength=re.search(r'Reasoning\s+strength\s*:?\s*(\d+)',rendered,re.I)
            if strength:
                template_proof['numeric_strength']=int(strength.group(1))
                template_proof['verified']=int(strength.group(1))==32
        except Exception as exc:
            template_proof['error_type']=type(exc).__name__
        runner.write(model_dir/'reasoning-template-proof.json',template_proof)
        if template_proof['verified']:
            meta['reasoning_effective']='Medium, actual rendered learned strength 32 (not a reasoning-token cap)'
        probe='native_route_smoke'
        fixture_root=model_dir/'probe-fixture'
        folder=fixture_root/'cases'/probe
        folder.mkdir(parents=True,exist_ok=True)
        marker='MUSE-NATIVE-TOOL-VERIFIED-7319'
        (folder/'probe.txt').write_text(marker,encoding='utf-8')
        (folder/'prompt.txt').write_text('Use the read_file tool to open probe.txt in the current directory. Reply with only the exact contents of that file after the tool returns.',encoding='utf-8')
        previous=(runner.SUITE,runner.DEADLINE,runner.OUTER,runner.MAX_TURNS)
        try:
            runner.SUITE=fixture_root
            runner.DEADLINE,runner.OUTER,runner.MAX_TURNS=90,120,6
            runner.RESULT_FILES[probe]=()
            original_case(model,host,probe,model_dir,endpoint,log_path,meta,launcher,source,revision,server)
        finally:
            runner.SUITE,runner.DEADLINE,runner.OUTER,runner.MAX_TURNS=previous
            runner.RESULT_FILES.pop(probe,None)
        rec=json.loads((model_dir/probe/'receipt.json').read_text(encoding='utf-8'))
        answer=model_dir/probe/'final-answer.txt'
        proof={'status':rec.get('status'),'tool_calls':rec.get('tool_calls') or {},'visible_final':rec.get('visible_final_answer'),
               'marker_matched':answer.is_file() and answer.read_text(encoding='utf-8').strip()==marker,
               'reasoning_requested':'Medium','template_proof':template_proof,'duration_s':rec.get('wall_s'),'input_tokens':rec.get('input_tokens'),
               'output_tokens':rec.get('output_tokens'),'provider_decode_tok_s':rec.get('decode_tok_s'),
               'scope':'Native Hermes read_file tool smoke; synthetic fixture outside scored suite and throughput boundaries.'}
        proof['pass']=proof['status']=='complete' and proof['tool_calls'].get('read_file',0)>0 and proof['marker_matched']
        runner.write(control,proof)
        print('MUSE_NATIVE_PROBE '+json.dumps(proof,separators=(',',':')),flush=True)
        if not proof['pass']:
            runner.terminate(server)
            raise RuntimeError('Muse native tool-call qualification failed; repair route before scored cases')
    original_case(model,host,case_id,model_dir,endpoint,log_path,meta,launcher,source,revision,server)

runner.llama_route=muse_route
runner.run_case=run_case_after_native_probe
if __name__=='__main__':
    runner.main()
