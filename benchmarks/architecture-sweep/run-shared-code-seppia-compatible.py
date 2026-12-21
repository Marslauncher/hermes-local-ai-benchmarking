"""Use the immutable historical shared-code fixture with fixed matched nonces."""
from pathlib import Path
import argparse,hashlib,json,os,runpy
from types import SimpleNamespace

FIXTURE_SHA='995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83'
COHORT='windows-runtime-shared-matched-dec20-v1'

def main():
    p=argparse.ArgumentParser();p.add_argument('--endpoint',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=Path(os.environ['LOCALAPPDATA'])/'HermesBench/cuda-dec14/public-shared-code.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==FIXTURE_SHA
    fixture=runpy.run_path(str(source));fn=fixture['benchmark']
    nonces=iter([hashlib.sha256(f'{COHORT}:{i}'.encode()).hexdigest() for i in range(10)])
    used=[]
    def token_hex(size):
        assert size==(12 if len(used)<9 else 6)
        value=next(nonces)[:size*2];used.append(value);return value
    fn.__globals__['secrets']=SimpleNamespace(token_hex=token_hex)
    original_request=fn.__globals__['request']
    def seppia_request(url,body=None,timeout=5):
        if url.endswith('/v1/chat/completions') and body is not None:
            body=dict(body);body['reasoning_effort']='none';body.pop('chat_template_kwargs',None)
        return original_request(url,body,timeout=timeout)
    fn.__globals__['request']=seppia_request
    context_evidence={}
    def seppia_check_model(url,model):
        with original_request(f'{url}/v1/models',timeout=5) as response:
            cards=json.load(response)['data']
        card=next((item for item in cards if item.get('id')==model),None)
        if card is None:
            raise RuntimeError('Expected Seppia model alias missing')
        advertised=card.get('context_length')
        if advertised is not None and advertised<64000:
            raise RuntimeError('Advertised Seppia context below matched configuration')
        context_evidence.update(model_alias_verified=True,configured_context_tokens=64000,advertised_context_tokens=advertised,context_source='Verified isolated runner --ctx 64000; /v1/models alias checked; absent API context is recorded as unavailable')
    fn.__globals__['check_model']=seppia_check_model
    fn(a.endpoint,'mac-ai-qwen4',a.output,3)
    result=json.loads(a.output.read_text());assert len(used)==10
    result['context_verification']=context_evidence
    result['matched_protocol']={'cohort':COHORT,'fixture_sha256':FIXTURE_SHA,'fixed_nonce_sha256':[hashlib.sha256(v.encode()).hexdigest() for v in used],'cache_treatment':'fresh unique nonce per workload/repeat, same exact nonce sequence across all arms and independent hosts; one common warmup','reasoning_wire':{'reasoning_effort':'none'},'temperature':0,'seed':321,'max_output_tokens':128,'repeats':3}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
