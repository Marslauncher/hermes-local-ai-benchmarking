#!/usr/bin/env python3
"""Build a deterministic public-dataset pilot panel from checksum-pinned files."""
import argparse, hashlib, json, random, re
from pathlib import Path
import pyarrow.parquet as pq

SPECS = {
 'mmlu-pro': ('TIGER-Lab/MMLU-Pro', 'logical', 'MMLU-Pro'),
 'arc-challenge': ('allenai/ai2_arc', 'science', 'ARC Challenge'),
 'aime-2024': ('HuggingFaceH4/aime_2024', 'math', 'AIME 2024'),
 'math-500-integer': ('HuggingFaceH4/MATH-500', 'math', 'MATH-500 integer-answer subset'),
 'gsm8k': ('openai/gsm8k', 'math', 'GSM8K'),
 'ifeval-strict-subset': ('google/IFEval', 'instruction', 'IFEval single-instruction strict subset'),
 'humaneval-plus': ('evalplus/humanevalplus', 'software', 'HumanEval+'),
 'gpqa-diamond': ('Idavidrein/gpqa', 'science', 'GPQA Diamond'),
}

def choose(rows, n, seed):
    return sorted(random.Random(seed).sample(range(len(rows)), min(n, len(rows))))

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('directory',type=Path); parser.add_argument('--tier',choices=('pilot','expanded'),default='pilot'); args=parser.parse_args(); d=args.directory; expanded=args.tier=='expanded'
    manifest=json.loads((d/'dataset-files.json').read_text()); tests=[]; all_cases=[]
    def rows(dataset):
        meta=manifest[dataset]; p=d/meta['local_file']; assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256']
        return pq.read_table(p).to_pylist() if p.suffix=='.parquet' else [json.loads(x) for x in p.open()]
    for test_id,(dataset,category,title) in SPECS.items():
        m=manifest[dataset]; case_list=[]
        def add(identifier,prompt,answer,grader,extra=None):
            case_list.append({'test_id':test_id,'case_id':str(identifier),'prompt':prompt,'expected':answer,'grader':grader,**(extra or {})})
        spec={'id':test_id,'title':title,'category':category,'dataset':dataset,'dataset_revision':m['revision'],'source':m['url'],'data_sha256':m.get('sha256'),'status':'planned','case_ids':[]}
        if 'error' in m:
            spec.update(status='blocked',blocker=m['error']); tests.append(spec); continue
        data=rows(dataset); spec['dataset_rows']=len(data)
        if test_id=='mmlu-pro':
            for category_name in sorted({r['category'] for r in data}):
                subset=[r for r in data if r['category']==category_name]
                for i in (range(len(subset)) if expanded else choose(subset,1,20261220)):
                    row=subset[i]; choices='\n'.join(f'{chr(65+j)}. {v}' for j,v in enumerate(row['options'])); add(row['question_id'],f"{row['question']}\n{choices}\nGive your final answer as the letter only.",row['answer'],'letter')
        elif test_id=='arc-challenge':
            for i in (range(len(data)) if expanded else choose(data,8,20261220)):
                r=data[i]; opts='\n'.join(f"{label}. {text}" for label,text in zip(r['choices']['label'],r['choices']['text'])); add(r['id'],f"{r['question']}\n{opts}\nGive your final answer as the option label only.",r['answerKey'],'label')
        elif test_id in ('aime-2024','math-500-integer','gsm8k'):
            indexed=list(enumerate(data));
            if test_id=='math-500-integer': indexed=[(i,r) for i,r in indexed if re.fullmatch(r'-?\d+',str(r['answer']))]
            for j in (range(len(indexed)) if expanded else choose(indexed,8 if test_id=='gsm8k' else 6,20261220)):
                i,r=indexed[j]; expected=str(r['answer']).split('####')[-1].strip().replace(',',''); prompt=r.get('problem',r.get('question')); add(r.get('id',r.get('unique_id',i)),prompt+'\nEnd with a final answer on its own line, consisting only of the numeric answer.','' + expected,'number')
        elif test_id=='ifeval-strict-subset':
            allowed=('punctuation:no_comma','detectable_format:json_format','keywords:existence','keywords:forbidden_words')
            for instruction in allowed:
                subset=[r for r in data if r['instruction_id_list']==[instruction]]
                for i in (range(len(subset)) if expanded else choose(subset,2,20261220)):
                    row=subset[i]; add(row['key'],row['prompt'],row['kwargs'][0],instruction)
            spec['grader_source']='https://github.com/google-research/google-research/blob/49a903f099d140bc4793760b115ded6cc2845e2b/instruction_following_eval/instructions.py'
        elif test_id=='humaneval-plus':
            for i in (range(len(data)) if expanded else choose(data,4,20261220)):
                r=data[i]; add(r['task_id'],'Complete the following Python function. Return valid Python code for the function with its original signature, and no prose.\n\n'+r['prompt'],None,'python',{'entry_point':r['entry_point'],'signature_prompt':r['prompt'],'test':r['test']})
        spec['case_ids']=[r['case_id'] for r in case_list]; tests.append(spec); all_cases.extend(case_list)
    selected={'schema_version':1,'cohort':f'public-intelligence-{args.tier}-20261220-v1','seed':20261220,'tests':tests,'cases':all_cases}
    prefix='panel' if not expanded else 'expanded-panel'; private=d/(prefix+'.private.json'); private.write_text(json.dumps(selected,indent=2)); public={k:v for k,v in selected.items() if k!='cases'}; public['panel_sha256']=hashlib.sha256(private.read_bytes()).hexdigest(); public['panel_content_sha256']=hashlib.sha256(json.dumps(selected,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest(); (d/(prefix+'-manifest.json')).write_text(json.dumps(public,indent=2)+'\n'); print(len(all_cases),'selected cases',[(s['id'],len(s['case_ids']),s['status']) for s in tests])
if __name__=='__main__':main()
