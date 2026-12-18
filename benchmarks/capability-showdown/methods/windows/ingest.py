"""Collect a bounded synthetic Windows trial bundle and grade against the same local suite."""
import argparse
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
from io import BytesIO

ROOT = Path(__file__).resolve().parent.parent
SUITE = ROOT / "suite"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base64", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--secondary", action="store_true")
    parser.add_argument("--recovery")
    args = parser.parse_args()
    catalog = {d["id"]: d for d in json.loads((SUITE/"manifest.json").read_text())["cases"]}
    case_id = args.case
    if case_id not in catalog:
        raise ValueError("Unexpected case")
    subdir = ROOT / "runs-recovery" / args.recovery if args.recovery else ROOT / ("runs-secondary" if args.secondary else "runs")
    dest = subdir / args.model / case_id
    dest.mkdir(parents=True, exist_ok=True)
    if (dest/"receipt.json").exists():
        print("Existing receipt preserved")
        return
    fixture = dest / "case"
    if not fixture.exists():
        fixture.mkdir()
    artifact = catalog[case_id]
    permitted = {"receipt.json", "final-answer.txt", "case/"+artifact["output"]}
    permitted.update("case/"+f.name for f in (SUITE/"cases"/case_id).glob("*") if f.is_file())
    if case_id == "coding":
        permitted.add("case/test_reconcile.py")
    if case_id == "image_generation":
        permitted.add("case/image-backend.json")
    if artifact.get("optional"):
        permitted.add("case/"+artifact["optional"])
    if case_id == "agentic":
        permitted.update({"case/actions.jsonl", "case/state.json"})
    if case_id == "websearch":
        permitted.add("case/search-events.jsonl")
    with zipfile.ZipFile(BytesIO(base64.b64decode(args.base64.read_bytes(), validate=False))) as bundle:
        for item in bundle.infolist():
            if item.filename not in permitted or item.file_size > 1048576:
                raise ValueError("Unexpected file or size in benchmark bundle")
        receipt = json.loads(bundle.read("receipt.json"))
        if receipt["model_id"] != args.model or receipt["category"] != case_id:
            raise ValueError("Benchmark identity mismatch")
        for name in bundle.namelist():
            if name != "receipt.json":
                (dest/name).write_bytes(bundle.read(name))
    receipt.update(harness="native Hermes Agent CLI", provider="custom local", model=args.model,
                   output=artifact["output"], output_present=(fixture/artifact["output"]).exists(),
                   final_answer_present=receipt.get("visible_final_answer", False), tokens_source="Hermes session aggregate usage")
    private = dest / "receipt.before-grade.json"
    private.write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    if receipt.get("status") != "blocked":
        check = subprocess.run([sys.executable, str(SUITE/"grade.py"), "--case", case_id, "--run-dir", str(fixture),
                                "--native-meta", str(private)], capture_output=True, text=True, timeout=180)
        if check.returncode == 0:
            grade = json.loads(check.stdout)
            (dest/"grade.json").write_text(json.dumps(grade, indent=2)+"\n", encoding="utf-8")
            receipt.update(grade=grade, score=grade.get("score"), checks=grade.get("checks"))
        else:
            receipt.update(grade_error="Independent grader returned nonzero")
            (dest/"grade.private.log").write_text(check.stderr, encoding="utf-8")
    (dest/"receipt.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k:receipt.get(k) for k in ("model_id","category","host","status","score","wall_s","output_tokens","decode_tok_s","e2e_tok_s","reasoning_effective")}, separators=(",",":")))


if __name__ == "__main__":
    main()
