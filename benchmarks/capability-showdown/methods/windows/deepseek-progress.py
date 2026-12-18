"""Record numeric Abyss stream-progress labels and closure-marker evidence per request."""
import argparse
import json
from pathlib import Path
import re

p=argparse.ArgumentParser();p.add_argument('run');p.add_argument('case');p.add_argument('--live',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parent/a.run/'deepseek-1214'
log=(root/'server.private.log').read_text(encoding='utf-8',errors='replace').splitlines()
state_path=root/'provider-boundaries.json'
states=json.loads(state_path.read_text(encoding='utf-8')) if state_path.is_file() else {}
start=max((v['end'] for v in states.values()),default=0) if a.live else states[a.case]['start']
end=None if a.live else states[a.case]['end']
progress=re.compile(r'\[abyss\] (?:thinking|answering|generating): (\d+) of max (\d+) tokens, ([\d.]+) tok/s, (\d+) s')
done=re.compile(r'\[abyss\] done: (\d+) tokens in (\d+) s \(([\d.]+) tok/s\) \((\w+), cancel=(True|False)\)')
closure=re.compile(r'thinking reached its budget \((\d+) tokens\)')
rows=[];current={};closure_hits=[]
for line in log:
    m=progress.search(line)
    if m:
        n,maximum,rate,elapsed=m.groups()
        label=next(x for x in ('thinking','answering','generating') if f'[abyss] {x}:' in line)
        current[label]={'count':int(n),'max':int(maximum),'rate_tok_s':float(rate),'elapsed_s':int(elapsed)}
    m=closure.search(line)
    if m: closure_hits.append(int(m[1]))
    m=done.search(line)
    if m:
        n,elapsed,rate,finish,cancel=m.groups()
        rows.append({'provider_request_ordinal':len(rows),'provider_done_tokens':int(n),'provider_done_wall_s':int(elapsed),'provider_done_rate_tok_s':float(rate),'finish':finish,'cancelled':cancel=='True','last_progress_by_label':current,'budget_closure_markers':closure_hits})
        current={};closure_hits=[]
output={'category':a.case,'capture_live':a.live,'scope':'Abyss runtime progress labels/counts, not independently attributable hidden reasoning-token counts; provider completion ordinal is aligned with case boundary. The configured 256 token closure marker is counted separately. Trailing live progress is a snapshot on the case active at capture.','start':start,'end':end,'completed_or_cancelled_requests':rows[start:end], 'budget_closure_markers_in_completed_or_cancelled_requests':sum(len(r['budget_closure_markers']) for r in rows[start:end])}
if a.live:
    output['trailing_live_request']={'provider_request_ordinal':len(rows),'last_progress_by_label':current,'budget_closure_markers':closure_hits}
print(json.dumps(output,separators=(',',':')))
