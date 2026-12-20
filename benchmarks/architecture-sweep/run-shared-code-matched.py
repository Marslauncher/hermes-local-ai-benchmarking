"""Use the immutable historical shared-code fixture with fixed matched nonces."""
from pathlib import Path
import argparse,hashlib,json,runpy
from types import SimpleNamespace

FIXTURE_SHA='995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83'
COHORT='windows-runtime-shared-matched-dec20-v1'

def main():
    p=argparse.ArgumentParser();p.add_argument('--endpoint',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--fixture',type=Path,default=Path(__file__).resolve().parents[2]/'scripts/mac-ai-bench.py');a=p.parse_args()
    source=a.fixture.resolve()
    assert hashlib.sha256(source.read_bytes()).hexdigest()==FIXTURE_SHA
    fixture=runpy.run_path(str(source));fn=fixture['benchmark']
    nonces=iter([hashlib.sha256(f'{COHORT}:{i}'.encode()).hexdigest() for i in range(10)])
    used=[]
    def token_hex(size):
        assert size==(12 if len(used)<9 else 6)
        value=next(nonces)[:size*2];used.append(value);return value
    fn.__globals__['secrets']=SimpleNamespace(token_hex=token_hex)
    fn(a.endpoint,'mac-ai-qwen4',a.output,3)
    result=json.loads(a.output.read_text());assert len(used)==10
    result['matched_protocol']={'cohort':COHORT,'fixture_sha256':FIXTURE_SHA,'fixed_nonce_sha256':[hashlib.sha256(v.encode()).hexdigest() for v in used],'cache_treatment':'fresh unique nonce per workload/repeat, same exact nonce sequence across all arms and independent hosts; one common warmup','reasoning_wire':{'reasoning_effort':'off','chat_template_kwargs':{'enable_thinking':False}},'temperature':0,'seed':321,'max_output_tokens':128,'repeats':3}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
