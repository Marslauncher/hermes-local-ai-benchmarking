#!/usr/bin/env python3
"""Grade actual completed native-Hermes artifacts in independent processes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--model');p.add_argument('--category');p.add_argument('--force',action='store_true');a=p.parse_args()
    for receipt in sorted((ROOT/'runs').glob('*/*/receipt.json')):
        raw=json.loads(receipt.read_text()); model=raw.get('model_id'); case=raw.get('category'); directory=receipt.parent
        if (a.model and model!=a.model) or (a.category and case!=a.category):continue
        if not case or not (directory/'case').is_dir(): continue
        if (directory/'grade.json').is_file() and not a.force:continue
        if raw.get('status') in ('blocked','unavailable','unsupported') and not raw.get('output_present') and not (raw.get('output_tokens') or raw.get('tool_calls')):continue
        command=[sys.executable,str(ROOT/'suite'/'grade.py'),'--case',case,'--run-dir',str(directory/'case'),'--native-meta',str(receipt)]
        result=subprocess.run(command,capture_output=True,text=True,timeout=90)
        if result.returncode:
            print(model,case,'grader blocked',result.returncode, result.stderr[-300:]);continue
        grade=json.loads(result.stdout); tmp=directory/'grade.tmp';tmp.write_text(json.dumps(grade,indent=2)+'\n');tmp.replace(directory/'grade.json')
        print(model,case,grade['score'],grade['assessed_score'],grade.get('status'))

if __name__=='__main__':main()
