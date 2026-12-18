"""Extract only numerical per-request llama.cpp DFlash2 timings from the Muse capability lane."""
import argparse
import json
from pathlib import Path
import re

p=argparse.ArgumentParser(); p.add_argument('run');p.add_argument('case');args=p.parse_args()
root=Path(__file__).resolve().parent/args.run/'muse-glimmer-15'
path=root/'server.private.log'
rows=[];by_task={};strength_count=0
for line in path.open(encoding='utf-8',errors='replace'):
    if re.search(r'Reasoning strength:\s*32\.',line) and 'launching slot' in line:
        strength_count+=1
    m=re.search(r'print_timing: id\s+\d+ \| task\s+(\d+) \|\s+eval time\s*=\s*([\d.]+) ms\s*/\s*(\d+) tokens \(\s*([\d.]+) ms per token,\s*([\d.]+) tokens per second\)',line)
    if m:
        task,elapsed,n,ms,rate=m.groups()
        row={'output_tokens':int(n),'decode_ms':float(elapsed),'decode_ms_tok':float(ms),'decode_tok_s':float(rate)}
        rows.append(row);by_task[task]=row
        continue
    m=re.search(r'print_timing: id\s+\d+ \| task\s+(\d+) \| draft acceptance\s*=\s*([\d.]+) \(\s*(\d+) accepted /\s*(\d+) generated\), mean len\s*=\s*([\d.]+)',line)
    if m and m[1] in by_task:
        task,rate,accepted,total,mean=m.groups()
        by_task[task].update(draft_accepted=int(accepted),draft_generated=int(total),draft_acceptance=float(rate),mean_acceptance_length=float(mean))
order=['native_route_smoke','coding','agentic','websearch','troubleshooting','image_generation','dashboards','object_design']
prior=0
for case in order:
    if case==args.case:break
    receipt=root/case/'receipt.json'
    if receipt.is_file():prior+=json.loads(receipt.read_text(encoding='utf-8')).get('provider_decode_requests') or 0
r=json.loads((root/args.case/'receipt.json').read_text(encoding='utf-8'))
count=r.get('provider_decode_requests') or 0
selected=rows[prior:prior+count]
observed=sum(x['output_tokens'] for x in selected)
verified=len(selected)==count and observed==r.get('provider_completed_output_tokens')
drafts=[x for x in selected if 'draft_generated' in x] if verified else []
accepted=sum(x['draft_accepted'] for x in drafts);generated=sum(x['draft_generated'] for x in drafts)
result={'category':args.case,'scope':'Per-slot provider engine completed timing rows located by earlier case provider request counts. Current boundary independently checked against receipt engine output token sum. Draft acceptance counts are conditional on actual enabled speculative route; Hermes committed tokens can differ for canceled partial requests. The actual rendered Medium strength marker count is route-wide at capture, not a reasoning-token count.',
 'boundary_verified':verified,'provider_requests':len(selected),'provider_output_tokens':observed,'hermes_committed_output_tokens':r.get('output_tokens'),
 'committed_match':observed==r.get('output_tokens'),'actual_medium_render_marker_count_route_so_far':strength_count,
 'draft_requests_measured':len(drafts),'draft_tokens_generated':generated,'draft_tokens_accepted':accepted,'draft_acceptance_pct':round(100*accepted/generated,3) if generated else None,
 'provider_weighted_decode_tok_s':round(observed*1000/sum(x['decode_ms'] for x in selected),3) if selected and verified and sum(x['decode_ms'] for x in selected)>0 else None,
 'request_metrics':selected if verified else []}
print(json.dumps(result,separators=(',',':')))
