"""Summarize actual resident-buffer evidence after an isolated runtime exits."""
import argparse
import json
import re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("run")
p.add_argument("model")
a=p.parse_args()
if not all(x.isascii() and all(c.isalnum() or c in "-_" for c in x) for x in (a.run,a.model)):
    raise ValueError("Unexpected route identifier")
root=Path(__file__).resolve().parent/a.run/a.model
d=json.loads((root/"route.json").read_text(encoding="utf-8"))
evidence=[]
safe_lines=re.compile(r"Experts resident:|Loaded PLE |embed_tokens .*zero-copy|Loaded DFlash2 drafter|Ready! max_seq=|HybridPrefixCache initialized|Wave 9 Hybrid Offload ON|WDDM-WARN|offloaded [0-9]+/[0-9]+ layers|(?:model|KV|RS|recurrent) buffer size|n_ctx(?:_per_seq)?\s*=\s*\d+|READY 65536|glm fast: CUDA0 (?:VRAM before the expert pool|layers .*expert pool|RAM tier|tiers warm|zero-copy token boundary)|glm prefill: CUDA0 chunks|deepseek41: (?:Engram row cache|CUDA0 attention caches)|pack: the shards' mappings released|thinking budget: 256 tokens", re.I)
for path in (root/"server.private.log",root/"engine.private.log"):
    if not path.is_file():continue
    with path.open("r",encoding="utf-8",errors="replace") as f:
        for line in f:
            if safe_lines.search(line) and "slot decode token" not in line and "n_tokens =" not in line and not re.search(r"[A-Za-z]:\\|/Users/|authorization|api_key|bearer",line,re.I):
                line=line.strip()
                if line not in evidence:evidence.append(line)
                if len(evidence)>=60:break
d["placement_evidence"]=evidence
d["placement_evidence_available"]=bool(evidence)
(root/"route.sanitized.json").write_text(json.dumps(d,indent=2)+"\n",encoding="utf-8")
print(json.dumps(d,separators=(",",":")),flush=True)
