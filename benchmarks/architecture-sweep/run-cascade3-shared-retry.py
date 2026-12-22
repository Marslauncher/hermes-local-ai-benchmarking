"""Local only. Preserve the shared coding prompts and validate live llama.cpp properties.

The qualification supervisor must verify binary, weights and hardware before
calling this wrapper. Use a fresh output path under an isolated retry run.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,hashlib,json,os,runpy,re
ALIAS='cascade-3-30b-a3b'
EXPECTED='cascade-3-Q4_0-experts-Q8_0.gguf'
FIXTURE_SHA='995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83'
COHORT='windows-runtime-shared-matched-dec20-v1'
WIRE={'reasoning_effort':'off','chat_template_kwargs':{'enable_thinking':False}}
def preflight(url,model,request):
    if model!=ALIAS or not re.fullmatch(r'http://127\.0\.0\.1:\d{1,5}',url):raise ValueError('wrong model or private serving address')
    with request(url+'/v1/models',timeout=5) as f:cards=json.load(f)['data']
    matches=[c for c in cards if c.get('id')==ALIAS]
    if len(matches)!=1:raise ValueError('missing or ambiguous alias')
    with request(url+'/props',timeout=5) as f:props=json.load(f)
    advertised=matches[0].get('context_length')
    actual=props['default_generation_settings']['n_ctx']
    if advertised not in (None,0,64000) or actual!=64000:raise ValueError('expected 64000-token context')
    if Path(props['model_path']).name!=EXPECTED:raise ValueError('wrong weights file')
    with request(url+'/apply-template',{'messages':[{'role':'user','content':'Template-only validation of the requested reasoning level.'}],**WIRE},timeout=5) as f:prompt=json.load(f)['prompt']
    if not re.search(r'<think>\s*</think>',prompt) or re.search(r'<think>\s*$',prompt):raise ValueError('Off template unavailable')
    return dict(alias=ALIAS,weights_filename=EXPECTED,model_card_context=advertised,props_context=actual,template_sha256=hashlib.sha256(prompt.encode()).hexdigest())
def main():
    p=argparse.ArgumentParser();p.add_argument('--endpoint',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError(a.output)
    source=Path(os.environ['LOCALAPPDATA'])/'HermesBench/cuda-dec14/public-shared-code.py'
    if hashlib.sha256(source.read_bytes()).hexdigest()!=FIXTURE_SHA:raise ValueError('fixture hash mismatch')
    fixture=runpy.run_path(str(source));fn=fixture['benchmark']
    nonces=iter([hashlib.sha256(f'{COHORT}:{i}'.encode()).hexdigest() for i in range(10)])
    used=[];proof={}
    def token_hex(size):
        if size!=(12 if len(used)<9 else 6):raise ValueError('nonce width mismatch')
        value=next(nonces)[:size*2];used.append(value);return value
    request=fixture['request']
    def check(url,model):proof.update(preflight(url,model,request))
    def checked_request(url,body=None,timeout=15):
        if url.endswith('/v1/chat/completions'):
            if body.get('model')!=ALIAS:raise ValueError('unexpected model')
            body={**body,**WIRE}
        return request(url,body=body,timeout=timeout)
    fn.__globals__.update(secrets=SimpleNamespace(token_hex=token_hex),check_model=check,request=checked_request)
    fn(a.endpoint,ALIAS,a.output,3)
    result=json.loads(a.output.read_text())
    if len(used)!=10 or not proof:raise ValueError('incomplete repeat set')
    result['matched_protocol']={'cohort':COHORT,'fixture_sha256':FIXTURE_SHA,'fixed_nonce_sha256':[hashlib.sha256(v.encode()).hexdigest() for v in used],'cache_treatment':'Fresh unique nonce per workload and repeat, one common warmup.','reasoning_wire':WIRE,'temperature':0,'seed':321,'max_output_tokens':128,'repeats':3,'endpoint_proof':proof}
    fixture['put_json'](a.output,result)
if __name__=='__main__':main()
