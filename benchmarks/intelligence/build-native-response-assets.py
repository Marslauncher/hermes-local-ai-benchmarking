#!/usr/bin/env python3
"""Publish safe recorded responses and rubrics for the native synthetic capability suite."""

import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
GITHUB = "https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/"
OUT = ROOT / "docs/assets/responses"
CATEGORIES = ("coding", "agentic", "websearch", "troubleshooting", "image_generation", "dashboards", "object_design")


def read(path):
    return json.loads(path.read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def public_text(text):
    # Benchmarks use synthetic fixtures. Redact any incidental machine-specific local references.
    patterns = [
        r"(?i)(?:/Users/[^/\s]+/|[A-Z]:\\Users\\[^\\\s]+\\|[A-Z]:\\HermesBench\\)[^\n\r\t\x60\"<>]+",
        r"(?i)\b(?:Bearer\s+|(?:api[_ -]?key|access[_ -]?token|password)\s*[:=]\s*)[A-Za-z0-9_./+=-]{12,}",
        r"\b(?:100\.70\.163\.39|100\.90\.126\.1|172\.31\.254\.[123])\b",
    ]
    changed = 0
    for pattern in patterns:
        text, n = re.subn(pattern, "[redacted local reference]", text)
        changed += n
    return text, changed


def references(case, own_path, prompt_hash):
    result = []
    for name, label in (("astra-63", "GPT-6.3 Astra · recorded Medium"), ("fable-52", "Claude Fable 5.2 · recorded Medium")):
        path = f"results/capability-showdown/{name}/{case}/receipt.json"
        file = ROOT / path
        if path != own_path and file.is_file() and read(file).get("prompt_sha256") == prompt_hash:
            result.append({"label": label, "receipt_path": path})
    return result


def private_dir(private, filename, windows_reasoning=None):
    prefix = filename.removeprefix("dec20-").removesuffix(".json")
    if windows_reasoning and prefix == "windows-b-unsloth-shared-matched-candidate-final-native-image_generation":
        return windows_reasoning / "windows-b-unsloth-shared-matched-candidate-final-image_generation"
    if windows_reasoning and re.fullmatch(r"windows-[ab]-(?:stock-b13535|(?:qwenfast|seppia)-runtime-qualified|(?:unsloth-cuda-deps|llamampere-qsa-fallback|llama-b13547)-runtime-recovery)-native-.+", prefix):
        return windows_reasoning / prefix
    if not private:
        return None
    if prefix.startswith("mac-b-muse-rc7-native-"):
        return private / "apple-remote/rc7/native" / prefix.split("-native-",1)[1]
    if prefix.startswith("mac-b-nano-magnitude-native-"):
        return private / "apple-remote/nano/native" / prefix.split("-native-",1)[1]
    graph_muse = re.fullmatch(r"windows-([ab])-atomic-muse-(standard|uncensored)-graph-default-native-(.+)", prefix)
    if graph_muse:
        host, variant, case = graph_muse.groups()
        return private / "windows" / f"windows-{host}-muse-{variant}-graph-default-{case}"
    if prefix.startswith("windows-a-atomic-muse-standard-native-"):
        return private / "windows" / prefix.replace("atomic-muse-standard-native-", "muse-standard-")
    if prefix.startswith(("windows-a-pi-harness-native-","windows-b-pi-harness-native-")):
        return private / "windows" / prefix.replace("-native-","-")
    if prefix == "windows-b-xylolabs-bare-native-coding":
        return private / "windows/windows-b-stock-control-coding"
    return None


def existing_artifacts(folder):
    if not folder.is_dir():
        return []
    return [{"label": item.name, "url": GITHUB + item.relative_to(ROOT).as_posix()}
            for item in sorted(folder.iterdir()) if item.is_file() and item.name not in {"receipt.json", "final-answer.txt", "grade.json"}]


def private_artifacts(folder, grade, asset_id):
    output = []
    if not folder or not (folder/"case").is_dir():
        return output
    directory = folder/"case"
    for item in grade.get("artifacts", []):
        relative = item.get("file")
        if not isinstance(relative,str) or not relative:
            continue
        candidate = directory/relative
        if not candidate.resolve().is_relative_to(directory.resolve()) or not candidate.is_file():
            continue
        raw = candidate.read_bytes()
        if not item.get("sha256") or sha(raw)!=item["sha256"]:
            continue
        suffix=candidate.suffix.lower()
        if suffix not in {".py",".txt",".json",".html",".svg",".stl",".png",".csv",".md",".jsonl"} or len(raw)>4_000_000:
            continue
        safe_name=re.sub(r"[^a-zA-Z0-9_.-]", "-",candidate.name)
        redactions=0
        if suffix not in {".png",".stl"}:
            try: text,redactions=public_text(raw.decode("utf-8"))
            except UnicodeDecodeError:continue
            raw=text.encode()
            safe_name+=".txt"
        target=OUT/"artifacts"/asset_id/safe_name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        output.append({"label":relative+(f" ({redactions} public-safe redactions)" if redactions else ""),
                       "url":GITHUB+target.relative_to(ROOT).as_posix(),
                       "original_sha256":item["sha256"],"public_sha256":sha(raw)})
    return output


def build_asset(path, private, windows_reasoning=None):
    public=read(path)
    is_modern=public.get("mode")=="Hermes native"
    receipt=public.get("native_receipt",public)
    grade=public.get("grade",{})
    case=grade.get("case") or receipt.get("category")
    if case not in CATEGORIES:
        return None
    prompt=ROOT/"benchmarks/capability-showdown/cases"/case/"prompt.txt"
    prompt_hash=grade.get("prompt_sha256") or receipt.get("prompt_sha256")
    if not prompt.is_file() or prompt_hash!=sha(prompt.read_bytes()):
        return None
    rel=path.relative_to(ROOT).as_posix()
    asset_id=("native-"+path.stem if is_modern else f"native-{path.parent.parent.name}-{case}")
    final=path.parent/"final-answer.txt" if not is_modern else None
    folder=None
    if is_modern:
        folder=private_dir(private,path.name,windows_reasoning)
        if folder and (folder/"receipt.json").is_file() and (folder/"grade.json").is_file():
            raw=read(folder/"receipt.json"); raw_grade=read(folder/"grade.json")
            # A similarly named retry must not stand in for the scored attempt.
            if all(raw.get(k)==receipt.get(k) for k in ("category","wall_s","runtime_revision","status")) and raw_grade.get("prompt_sha256")==prompt_hash and raw_grade.get("score")==grade.get("score"):
                final=folder/"final-answer.txt"
            else:
                folder=None
    response=None
    redactions=0
    original_digest=None
    if final and final.is_file():
        raw=final.read_bytes()
        original_digest=sha(raw)
        response,redactions=public_text(raw.decode("utf-8",errors="replace"))
        if not response.strip(): response=None
    score=grade.get("score", public.get("score"))
    checks=[]
    for item in grade.get("checks",[]):
        checks.append({key:item.get(key) for key in ("name","points","max_points","verified")})
    if score is None:
        explanation="No independently verified final score for this attempted fixture."
    elif receipt.get("status")=="timeout":
        explanation="The recorded attempt reached its allotted deadline; the receipt and objective artifact rubric determine the score."
    else:
        explanation="The score is the recorded native fixture rubric; each component below lists its independently assessed points."
    task={
        "case_id":case,"test_id":case,"category":"Native Hermes capability",
        "prompt":prompt.read_text(),"prompt_source_url":GITHUB+prompt.relative_to(ROOT).as_posix(),
        "response":response,"response_available":bool(response),
        "response_sha256":original_digest,"response_redactions":redactions,
        "grade":{"status":grade.get("status",receipt.get("status")),"score":score,"max_score":grade.get("max_score",100),"criteria":checks,"explanation":explanation},
        "measurements":{k:receipt.get(k) for k in ("wall_s","first_token_s","first_visible_s","decode_tok_s","e2e_tok_s","input_tokens","output_tokens") if receipt.get(k) is not None},
        "artifacts":private_artifacts(folder,grade,asset_id) if is_modern else existing_artifacts(path.parent),
    }
    asset={
        "schema_version":1,"title":f"{case.replace('_',' ').title()} · actual recorded output",
        "model":public.get("model") or receipt.get("reported_model") or receipt.get("model_id"),
        "host":public.get("host") or receipt.get("provider"),
        "runtime":public.get("runtime") or receipt.get("harness"),
        "reasoning":receipt.get("reasoning_effective") or receipt.get("reasoning_requested"),
        "cohort":"Native Hermes seven-workload capability suite · fixture v1.0",
        "score":f"{score}/100" if score is not None else "Ungraded",
        "score_detail":f"Recorded {receipt.get('status','attempt')} · objective task rubric and documented visual-review criteria where applicable",
        "methodology_url":GITHUB+"benchmarks/capability-showdown/OVERVIEW.md",
        "receipt_path":rel,"cases":[task],"references":references(case,rel,prompt_hash),
        "response_scope":"Actual visible model response and independently assessed synthetic task artifacts. A timeout or missing final is retained as recorded. No internal reasoning transcript or hidden answer key is included.",
    }
    return asset_id,asset


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",type=Path,help="Optional local synthetic benchmark workspace for newer native receipts; never included in outputs.")
    parser.add_argument("--windows-reasoning-root",type=Path,help="Optional local directory of exact Windows qualification receipts.")
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    public_paths=list((ROOT/"results/capability-showdown").glob("*/*/receipt.json"))
    public_paths.extend((ROOT/"results/intelligence").glob("*native*.json"))
    entries={}
    available=0
    for path in sorted(public_paths):
        pair=build_asset(path,args.private_root.resolve() if args.private_root else None,args.windows_reasoning_root.resolve() if args.windows_reasoning_root else None)
        if pair is None:
            continue
        asset_id,asset=pair
        filename=asset_id+".json"
        (OUT/filename).write_text(json.dumps(asset,ensure_ascii=False,indent=2)+"\n")
        entries[asset["receipt_path"]]="assets/responses/"+filename
        available+=bool(asset["cases"][0]["response_available"])
    (OUT/"native-index.json").write_text(json.dumps({"schema_version":1,"entries":entries},indent=2)+"\n")
    print(f"{len(entries)} native receipt assets; {available} with recorded visible responses.")


if __name__=="__main__":
    main()
