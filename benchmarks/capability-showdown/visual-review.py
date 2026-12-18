#!/usr/bin/env python3
"""Stage anonymous rendered artifacts and validate independent visual-review receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import shutil

CRITERIA={
    'image_generation':('artwork-preview.png',['Composition and hierarchy','Readability and information','Color and contrast','Illustration craftsmanship','Originality and brief fulfillment']),
    'dashboards':('dashboard-preview.png',['Information hierarchy','Operational clarity','Visual consistency and craft','Readability and visual accessibility','Layout and density']),
    'object_design':('design-preview.png',['Functional form communication','Geometry economy','Integration and proportions','Apparent handling and access','Apparent print-conscious design'])
}

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def stage(args):
    base=args.stage.resolve();base.mkdir(parents=True,exist_ok=False)
    mapping={};index=[];items=[]
    for category,(filename,names) in CRITERIA.items():
        if args.category and category not in args.category:continue
        for model in args.model:
            folder=args.runs/model/category;preview=folder/'case'/filename;receipt=folder/'grade.json'
            if not preview.is_file() or not receipt.is_file():continue
            grade=json.loads(receipt.read_text());sha=digest(preview)
            if not any(x['file']==filename and x['sha256']==sha for x in grade.get('artifacts',[])):raise ValueError('Preview not verified by objective grader')
            items.append((category,model,preview,names,sha))
    secrets.SystemRandom().shuffle(items)
    for category,model,preview,names,sha in items:
        label=secrets.token_hex(4);target=base/(label+'.png');shutil.copyfile(preview,target)
        index.append({'anonymous_id':label,'category':category,'preview':target.name})
        mapping[label]={'category':category,'model_id':model,'preview_sha256':sha}
    (base/'index.json').write_text(json.dumps(index,indent=2)+'\n')
    (base/'mapping.private.json').write_text(json.dumps(mapping,indent=2)+'\n')
    print(json.dumps(index,indent=2))

def record(args):
    mapping=json.loads((args.stage/'mapping.private.json').read_text());reviews=json.loads(args.reviews.read_text())
    if set(mapping)!=set(reviews):raise ValueError('Review must cover exactly all staged artifacts')
    for label,entry in mapping.items():
        rubric=CRITERIA[entry['category']][1];review=reviews[label];scores=review['scores'];notes=review['observations']
        if len(scores)!=5 or len(notes)!=5 or any(type(x) is not int or not 0<=x<=20 for x in scores) or any(not isinstance(n,str) or not n.strip() for n in notes):raise ValueError('Invalid review scores or rationale')
        frozen=args.stage/(label+'.png')
        if digest(frozen)!=entry['preview_sha256']:raise ValueError('Staged review preview changed')
        source=args.runs/entry['model_id']/entry['category']/'case'/CRITERIA[entry['category']][0]
        if digest(source)!=entry['preview_sha256']:raise ValueError('Original artifact changed since review')
        result={'schema_version':1,'rubric_version':'1.0','model_id':entry['model_id'],'category':entry['category'],'review_scope':'single-reviewer subjectively assessed cohort-shuffled rendered preview; objective functional score separate','anonymous_id':label,'preview_sha256':entry['preview_sha256'],'subjective_score':sum(scores),'max_score':100,'dimensions':[{'name':name,'score':score,'max_score':20,'observation':note} for name,score,note in zip(rubric,scores,notes)],'summary':review['summary']}
        target=args.runs/entry['model_id']/entry['category']/'visual-review.json'
        target.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
        print(entry['model_id'],entry['category'],sum(scores))

p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
s=sub.add_parser('stage');s.add_argument('--runs',type=Path,required=True);s.add_argument('--stage',type=Path,required=True);s.add_argument('--model',action='append',required=True);s.add_argument('--category',action='append',choices=CRITERIA);s.set_defaults(fn=stage)
r=sub.add_parser('record');r.add_argument('--runs',type=Path,required=True);r.add_argument('--stage',type=Path,required=True);r.add_argument('--reviews',type=Path,required=True);r.set_defaults(fn=record)
a=p.parse_args();a.fn(a)
