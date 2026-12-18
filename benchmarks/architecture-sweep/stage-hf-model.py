#!/usr/bin/env python3
"""Stage selected public Hugging Face files from a pinned revision and verify every digest."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import quote
from urllib.request import urlopen


def valid(path,artifact):
    if not path.is_file() or path.stat().st_size!=artifact['size']:return False
    if artifact.get('sha256'):algorithm=hashlib.sha256();expected=artifact['sha256']
    else:algorithm=hashlib.sha1(f"blob {artifact['size']}\0".encode(),usedforsecurity=False);expected=artifact['git_blob_sha1']
    with path.open('rb') as f:return hashlib.file_digest(f,lambda:algorithm).hexdigest()==expected


def stage(repo,rev,dest,artifact):
    name=artifact['path'];out=dest/name;out.parent.mkdir(parents=True,exist_ok=True)
    if valid(out,artifact):print('Verified existing',name,flush=True);return
    with tempfile.NamedTemporaryFile(prefix='.'+out.name+'.',suffix='.part',dir=out.parent,delete=False) as f:partial=Path(f.name)
    try:
        url=f'https://huggingface.co/{repo}/resolve/{rev}/{quote(name)}'
        subprocess.run(['curl','-fLsS','--retry','2','--connect-timeout','15','--max-time','1800','-o',str(partial),url],check=True,timeout=1850)
        if not valid(partial,artifact):raise RuntimeError(f'Digest mismatch {name}')
        partial.replace(out);print('Verified downloaded',name,flush=True)
    finally:partial.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True);p.add_argument('--revision',required=True);p.add_argument('--out',required=True,type=Path);p.add_argument('--format',choices=('gguf','mlx'),required=True);p.add_argument('--file',action='append',default=[]);p.add_argument('--plan-only',action='store_true');a=p.parse_args()
    url=f'https://huggingface.co/api/models/{a.repo}/revision/{a.revision}?blobs=true'
    with urlopen(url,timeout=20) as response:meta=json.load(response)
    if meta.get('sha')!=a.revision:raise RuntimeError('Source revision mismatch')
    selected=[]
    for row in meta.get('siblings',[]):
        name=row['rfilename'];leaf=Path(name).name
        if a.format=='gguf':keep=name in a.file
        else:keep=name in a.file or name.endswith(('.safetensors','.json','.jinja','.model','.txt','.py')) and leaf not in {'README.md','LICENSE','training_args.json'} and not name.startswith(('.','optimizer','training'))
        if not keep:continue
        if Path(name).is_absolute() or '..' in Path(name).parts:raise RuntimeError('Unsafe repository filename')
        entry={'path':name,'size':row['size']}
        if row.get('lfs'):entry['sha256']=row['lfs']['sha256']
        else:entry['git_blob_sha1']=row['blobId']
        selected.append(entry)
    if not selected or (a.format=='gguf' and {x['path'] for x in selected}!=set(a.file)):raise RuntimeError('Selected artifacts unavailable')
    manifest={'repo':a.repo,'revision':a.revision,'files':selected,'total_bytes':sum(x['size'] for x in selected)};print(json.dumps(manifest,indent=2))
    if a.plan_only:return
    a.out.mkdir(parents=True,exist_ok=True);(a.out.parent/(a.out.name+'.manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n')
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(lambda f:stage(a.repo,a.revision,a.out,f),selected))

if __name__=='__main__':main()
