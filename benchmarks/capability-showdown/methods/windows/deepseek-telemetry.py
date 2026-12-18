"""Export numeric expert-cache and SSD waits from Abyss's per-request engine telemetry."""
import argparse
import json
from pathlib import Path
import re

p = argparse.ArgumentParser()
p.add_argument('run')
p.add_argument('case')
a = p.parse_args()
root = Path(__file__).resolve().parent / a.run / 'deepseek-1214'
engine = (root / 'engine.private.log').read_text(encoding='utf-8', errors='replace')
server = (root / 'server.private.log').read_text(encoding='utf-8', errors='replace')
boundary = json.loads((root/'provider-boundaries.json').read_text(encoding='utf-8'))[a.case]
num = r'([\d.]+)'
pattern = re.compile(r'glm stat: decode '+num+r' ms/tok \('+num+r' tok/s\) \| vram hit '+num+r'% \| ram fetches '+num+r'/tok \| disk '+num+r' reads/tok in '+num+r' waits/tok, '+num+r' ms/tok \| promotions '+num+r'/tok \| cpu lane '+num+r'/tok in '+num+r' ms/tok \| tail skip '+num+r'/tok \| prompt '+num+r' ms/tok \| vram (\d+)/(\d+) ram (\d+)/(\d+)')
keys = ('decode_ms_tok','decode_tok_s','vram_hit_pct','ram_fetches_tok','ssd_reads_tok','ssd_waits_tok','ssd_wait_ms_tok','promotions_tok','cpu_lane_experts_tok','cpu_lane_ms_tok','tail_skip_tok','prompt_ms_tok','vram_expert_slots_used','vram_expert_slots_capacity','ram_expert_slots_used','ram_expert_slots_capacity')
rows = [dict(zip(keys, [float(v) for v in match[:12]] + [int(v) for v in match[12:]])) for match in pattern.findall(engine)]
provider_count = len(re.findall(r'\[abyss\] done: \d+ tokens in \d+ s \([\d.]+ tok/s\) \(\w+, cancel=(?:True|False)\)',server))
# A live subsequent request may have emitted an engine line first. Export exact prior case rows only
# when their individual decode rates agree with the grouped provider receipts.
provs = boundary['provider_requests']
selected = rows[boundary['start']:boundary['end']]
exact = len(selected) == len(provs) and all(abs(x['decode_tok_s'] - p['provider_decode_tok_s']) <= .15 for x,p in zip(selected,provs))
combined=[]
if exact:
    for v,p in zip(selected,provs):
        combined.append({'generated_tokens':p['generated_tokens'],'cancelled':p['cancelled'],**v})
complete=[r for r in combined if not r['cancelled']]
weighted_keys=('decode_ms_tok','vram_hit_pct','ram_fetches_tok','ssd_reads_tok','ssd_waits_tok','ssd_wait_ms_tok','promotions_tok','cpu_lane_experts_tok','cpu_lane_ms_tok','tail_skip_tok','prompt_ms_tok')
tokens=sum(r['generated_tokens'] for r in complete)
weighted={k:round(sum(r['generated_tokens']*r[k] for r in complete)/tokens,3) for k in weighted_keys} if tokens else {}
print(json.dumps({'category':a.case,'scope':'Abyss CUDA engine glm stat, matched to each provider completion by ordinal and independently rounded decode-rate agreement; completed requests only in weighted metrics. Rate denominator is generated tokens; milliseconds per generated token, expert accesses or reads/waits per generated token, hit percentage, occupancy counts. Timing components can overlap.','verified_provider_order_and_rate':exact,'engine_rows_available':len(rows),'provider_rows_available':provider_count,'completed_output_tokens':tokens,'weighted_metrics':weighted,'request_metrics':combined},separators=(',',':')))
