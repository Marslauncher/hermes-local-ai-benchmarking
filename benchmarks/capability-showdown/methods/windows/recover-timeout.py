"""Recover an attempted synthetic case receipt after agent timeout/SQLite teardown error."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("run")
parser.add_argument("model")
parser.add_argument("case")
args=parser.parse_args()
for identifier in (args.run,args.model,args.case):
    if not identifier.isascii() or not all(c.isalnum() or c in "-_" for c in identifier):raise ValueError("Unexpected identifier")
model=root/args.run/args.model
folder=model/args.case
events_file=folder/"events.private.jsonl"
if not events_file.is_file():
    print(json.dumps({"attempted":False,"case":args.case}),flush=True)
    raise SystemExit(0)
original=json.loads((folder/"receipt.json").read_text(encoding="utf-8"))
r=json.loads((model/"route.json").read_text(encoding="utf-8"))
events=[]
for line in events_file.read_text(encoding="utf-8",errors="replace").splitlines():
    try:
        x=json.loads(line)
        if isinstance(x,dict):events.append(x)
    except ValueError:pass
actual=next((e for e in reversed(events) if e.get("type")=="result"),None)
usage={}
database=folder/"hermes/state.db"
if database.is_file():
    for repeat in range(5):
        try:
            with sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True,timeout=3) as db:
                cols={c[1] for c in db.execute("pragma table_info(sessions)")}
                keys=[k for k in ("input_tokens","output_tokens","reasoning_tokens","api_call_count") if k in cols]
                if keys:
                    usage=dict(zip(keys,db.execute("SELECT "+", ".join("sum("+k+")" for k in keys)+" FROM sessions").fetchone()))
            break
        except (sqlite3.Error,OSError) as err:
            usage={"database_error": str(err)}
            time.sleep(repeat+1)
created=events_file.stat().st_birthtime
end=events_file.stat().st_mtime
elapsed=max(0,end-created)
# File timestamps measure the event stream window; startup/teardown outside are unavailable.
p={**original,"status":"timeout" if not actual and elapsed>=295 else "incomplete" if not actual or actual.get("exit_code")!=0 else "complete","score":None,
   "wall_s":round(elapsed,3),"started_utc":datetime.fromtimestamp(created,timezone.utc).isoformat(),
   "wall_time_source":"Remote event file creation and last write timestamps (approximate)",
   "collection_recovery":"Read original state database after process ended; original telemetry failure retained separately",
   "final_answer_present":bool(actual and str(actual.get("text","")).strip()),"final_event_exit_code":actual.get("exit_code") if actual else None,
   "tool_calls":dict(Counter(e.get("name","unknown") for e in events if e.get("type")=="tool_use")),**usage}
for key in ("runtime","runtime_revision","model_revision","reasoning_effective","quant","placement","kv","context_tokens"):
    if key in r:p[key]=r[key]
p["hermes_revision"]="519585b780c9f94c7b128702f645b0b8ea858447"
p["e2e_tok_s"]=round(p["output_tokens"]/elapsed,3) if elapsed and (p.get("output_tokens") or 0)>0 else None
log=(model/"server.private.log").read_text(encoding="utf-8",errors="replace")
if args.model=="qwen4-35b":
    rows=re.findall(r"\[gen\]\s+(?:stream|sync|anthropic[^ ]*|responses[^ ]*)\s+prompt=(\d+)\s+comp=(\d+)\s+prefill=([\d.]+) tok/s\s+decode=([\d.]+) tok/s",log)
    rates=[(int(b),float(d)) for a,b,c,d in rows if float(d)>0]
elif args.model=="deepseek-1214":
    rates=[]
else:
    log="\n".join(line for line in log.splitlines() if "prompt eval time" not in line)
    rows=re.findall(r"eval time\s*=\s*[\d.]+\s*ms\s*/\s*(\d+)\s*tokens\s*\([^\n]+?([\d.]+)\s*tokens per second\)",log)
    rates=[(int(n),float(rate)) for n,rate in rows if float(rate)>0]
prior=[]
manifest=json.loads((root/"suite/manifest.json").read_text())
for entry in manifest["cases"]:
    if entry["id"]==args.case:break
    before=model/entry["id"]/"receipt.json"
    if before.is_file():
        row=json.loads(before.read_text())
        if row.get("provider_decode_requests") is not None:prior.append(row["provider_decode_requests"])
if rates:
    rates=rates[sum(prior):]
    if rates:
        p["provider_decode_requests"]=len(rates)
        p["provider_completed_output_tokens"]=sum(n for n,_ in rates)
        p["decode_tok_s"]=round(sum(n for n,_ in rates)/sum(n/t for n,t in rates),3)
        p["provider_scope"]="Engine log completed requests subsequent to all prior measured case requests"
(folder/"recovered-timeout.json").write_text(json.dumps(p,indent=2)+"\n",encoding="utf-8")
print(json.dumps(p,separators=(",",":")),flush=True)
