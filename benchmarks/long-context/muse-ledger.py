#!/usr/bin/env python3
"""Run matched cold/warm Muse ledger recall with its mandatory reasoning template."""
import argparse,importlib.util,json,secrets
from pathlib import Path

def load(path):
 spec=importlib.util.spec_from_file_location('splash_context',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
 p=argparse.ArgumentParser();p.add_argument('--endpoint',required=True);p.add_argument('--model',required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--windows',type=int,nargs='+',default=[16384,65536]);p.add_argument('--output',type=Path,required=True);a=p.parse_args();api=load(a.repo/'benchmarks/long-context/splash-context-bench.py');api.MODEL=a.model;old=api.prompt
 def prompt(records,n,label,followup=False):
  b,e=old(records,n,label,followup);b.pop('chat_template_kwargs',None);b['reasoning_effort']='medium';b['max_tokens']=1024;return b,e
 api.prompt=prompt;records=[api.record(i) for i in range(44000)];b,_=prompt(records,400,'calibration');ratio=api.count(a.endpoint,b)/400;report={'reasoning_requested':'medium','reasoning_effective':'medium (strength 32)','max_output':1024,'windows':{}}
 def save():a.output.write_text(json.dumps(report,indent=2)+'\n')
 for level in a.windows:
  salt='muse-'+str(level)+'-'+secrets.token_hex(8);n,cold,expected,actual=api.fit_prompt(a.endpoint,records,round(level*.95),ratio,salt);entry=report['windows'][str(level)]={'counted_input_tokens':actual};save()
  follow,expect=prompt(records,n,salt,followup=True)
  for label,body,expectation in [('cold',cold,expected),('warm',follow,expect)]:
   try:
    m=api.stream(a.endpoint,body,expectation,f'{level:,} {label} Muse ledger');m['first_visible_s']=m.pop('first_token_s');m['decode_tok_s']=m.get('timings',{}).get('predicted_per_second');entry[label]=m
   except (OSError,RuntimeError,ValueError) as e:entry[label]={'status':'blocked_or_incomplete','reason':type(e).__name__}
   save()
if __name__=='__main__':main()
