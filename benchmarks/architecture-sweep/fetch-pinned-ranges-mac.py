#!/usr/bin/env python3
"""Resumable, checksum-verified parallel HF range fetch without a second full copy."""
import argparse, concurrent.futures, hashlib, json, os, re, shutil, subprocess, tempfile, threading, time
from pathlib import Path
from urllib.parse import urlsplit
CHUNK=32*1024*1024

def safe_save(path,data):
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data));tmp.replace(path)

def main():
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--workers',type=int,default=12);p.add_argument('--reserve-gib',type=float,default=0);o=p.parse_args();spec=json.loads(o.manifest.read_text());states=[];lock=threading.Lock();start=time.monotonic();done_bytes=0
 for x in spec:
  url=x['url']; assert urlsplit(url).netloc=='huggingface.co' and re.search(r'/resolve/[a-f0-9]{40}/',url)
  dest=Path(x['path']);dest.parent.mkdir(parents=True,exist_ok=True);size=int(x['bytes']);state=dest.with_suffix(dest.suffix+'.ranges.json');chunks=[(offset,min(CHUNK,size-offset)) for offset in range(0,size,CHUNK)]
  if state.exists():
   prior=json.loads(state.read_text());assert prior['bytes']==size and prior['sha256']==x['sha256']; completed=set(prior['complete'])
  else:
   prefix=dest.stat().st_size if dest.exists() else 0; assert prefix<=size
   completed={offset for offset,n in chunks if offset+n<=prefix};safe_save(state,{'bytes':size,'sha256':x['sha256'],'complete':sorted(completed)})
  fd=os.open(dest,os.O_WRONLY|os.O_CREAT,0o600);os.ftruncate(fd,size)
  states.append((x,dest,state,chunks,completed,fd));done_bytes+=sum(n for start_offset,n in chunks if start_offset in completed)
 print('Resuming',round(done_bytes/2**30,3),'GiB',flush=True)
 def pull(s,offset,n):
  x,dest,state,chunks,completed,fd=s
  if shutil.disk_usage(dest.parent).free < o.reserve_gib*2**30 + 2*n:raise RuntimeError('Disk reserve insufficient for next range')
  with tempfile.TemporaryDirectory(dir=dest.parent,prefix='range-') as d:
   target=Path(d)/'chunk';header=Path(d)/'headers';cmd=['/usr/bin/curl','-fLsS','--retry','2','--retry-delay','1','--connect-timeout','25','--max-time','180','--range',f'{offset}-{offset+n-1}','--max-filesize',str(n),'-D',str(header),'-o',str(target),'--write-out','%{http_code}',x['url']]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=560)
   ranges=re.findall(r'(?im)^content-range:\s*bytes\s+(\d+)-(\d+)/(\d+)\s*$',header.read_text(errors='replace')) if header.exists() else []
   if r.returncode or r.stdout.strip()!='206' or not ranges or tuple(map(int,ranges[-1]))!=(offset,offset+n-1,int(x['bytes'])) or target.stat().st_size!=n:raise RuntimeError(f'{dest.name} offset {offset}: curl {r.returncode} HTTP {r.stdout.strip()} invalid range')
   with target.open('rb') as f:
    position=offset
    while b:=f.read(4*1024*1024):
     view=memoryview(b)
     while view:
      written=os.pwrite(fd,view,position);assert written>0;position+=written;view=view[written:]
   with lock:
    completed.add(offset);safe_save(state,{'bytes':x['bytes'],'sha256':x['sha256'],'complete':sorted(completed)})
  return n
 try:
  jobs=[]
  for i in range(max(len(s[3]) for s in states)):
   for s in states:
    if i<len(s[3]):
     offset,n=s[3][i]
     if offset not in s[4]:jobs.append((s,offset,n))
  downloaded=0
  with concurrent.futures.ThreadPoolExecutor(max_workers=o.workers) as pool:
   futures=[pool.submit(pull,*job) for job in jobs]
   for i,f in enumerate(concurrent.futures.as_completed(futures),1):
    downloaded+=f.result()
    if i%16==0 or i==len(jobs): print(f'{i}/{len(jobs)} ranges; {(done_bytes+downloaded)/2**30:.2f}GiB; {downloaded/max(time.monotonic()-start,1)/2**20:.1f}MiB/s',flush=True)
  for x,dest,state,chunks,completed,fd in states:
   os.fsync(fd);assert len(completed)==len(chunks);assert dest.stat().st_size==int(x['bytes']);actual=hashlib.file_digest(dest.open('rb'),'sha256').hexdigest();assert actual==x['sha256'],dest.name;state.unlink();print(dest.name,'verified',actual,flush=True)
 finally:
  for s in states:os.close(s[-1])
if __name__=='__main__':main()
