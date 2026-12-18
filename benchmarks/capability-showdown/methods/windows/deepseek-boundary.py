"""Observe only numeric DeepSeek provider evidence at a completed case boundary."""
import argparse
import json
from pathlib import Path
import re
p=argparse.ArgumentParser();p.add_argument("run");p.add_argument("case");p.add_argument("--repair",action="store_true");a=p.parse_args()
root=Path(__file__).resolve().parent/a.run/"deepseek-1214"
server=(root/"server.private.log").read_text(encoding="utf-8",errors="replace")
engine=(root/"engine.private.log").read_text(encoding="utf-8",errors="replace")
rows=[]
for n,wall,rate,finish,cancel in re.findall(r"\[abyss\] done: (\d+) tokens in (\d+) s \(([\d.]+) tok/s\) \((\w+), cancel=(True|False)\)",server):
    rows.append({"generated_tokens":int(n),"provider_wall_s_rounded":int(wall),"provider_decode_tok_s":float(rate),"finish":finish,"cancelled":cancel=="True"})
states_path=root/"provider-boundaries.json"
states=json.loads(states_path.read_text()) if states_path.is_file() else {}
if a.case in states and not a.repair:
    print(json.dumps(states[a.case]),flush=True);raise SystemExit(0)
if a.repair:
    states.pop(a.case,None)
prior=max((row["end"] for row in states.values()),default=0)
rec=json.loads((root/a.case/"receipt.json").read_text())
remaining=rows[prior:]
current=[]
complete_tokens=0
complete_requests=0
expected_tokens=rec.get("output_tokens")
expected_calls=rec.get("api_call_count")
for row in remaining:
    # Exact persisted complete-token and request count identify the old case even if the following case already began.
    if expected_tokens is not None and expected_calls is not None and complete_tokens>=expected_tokens and complete_requests>=expected_calls:
        if row["cancelled"] and rec.get("status") in ("timeout","incomplete"):
            current.append(row)
        break
    current.append(row)
    if not row["cancelled"]:
        complete_tokens+=row["generated_tokens"]
        complete_requests+=1
engine_rates=[float(x) for x in re.findall(r"glm stat: decode [\d.]+ ms/tok \(([\d.]+) tok/s\)",engine)]
if len(engine_rates)==len(rows):
    for index,row in enumerate(current,start=prior):
        row["engine_decode_tok_s"]=engine_rates[index]
clean=[(x["generated_tokens"],x.get("engine_decode_tok_s",x["provider_decode_tok_s"])) for x in current if not x["cancelled"] and x["provider_decode_tok_s"]>0]
summary={"category":a.case,"start":prior,"end":prior+len(current),"provider_requests":current,"provider_completed_requests":len(clean),
         "provider_observed_output_tokens":sum(x["generated_tokens"] for x in current),
         "provider_completed_output_tokens":sum(n for n,_ in clean),
         "decode_tok_s":round(sum(n for n,_ in clean)/sum(n/r for n,r in clean),3) if clean and sum(n/r for n,r in clean)>0 else None,
         "decode_metric":"engine completed-request weighted decode" if len(engine_rates)==len(rows) else "provider completed-request weighted decode",
         "hermes_api_call_count":rec.get("api_call_count"),"configured_thinking_budget":256,
         "budget_closure_observed_any_request":"thinking reached its budget (256 tokens)" in server,
         "scope":"Captured from standalone server/engine logs, segmented by persisted Hermes completed-response token count and API call count; cancelled request retained separately.","persisted_complete_tokens_match": expected_tokens==complete_tokens,"persisted_complete_calls_match":expected_calls==complete_requests}
states[a.case]=summary
states_path.write_text(json.dumps(states,indent=2)+"\n",encoding="utf-8")
print(json.dumps(summary,separators=(",",":")),flush=True)
