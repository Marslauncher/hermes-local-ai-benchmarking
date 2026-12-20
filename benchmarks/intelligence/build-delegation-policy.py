#!/usr/bin/env python3
"""Build a machine-readable quality-first delegation guide from observed task receipts."""

import argparse
import json
from pathlib import Path
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT/"benchmarks/intelligence/delegation-policy.json"


def path_from(cell):
    href=cell.get("href","")
    return unquote(href.split("/blob/main/",1)[1]) if "/blob/main/" in href else None


def build():
    scorecard=json.loads((ROOT/"docs/assets/intelligence-scorecard.json").read_text())
    table=next(table for table in scorecard["tables"] if table["id"]=="local-delegation-by-task")
    tasks=[]
    for row in table["rows"]:
        task,route,grade,wall,decode,context,astra,fable,scope=row
        source=path_from(grade) or path_from(route)
        local=None;criteria=[]
        if source:
            receipt=json.loads((ROOT/source).read_text())
            if "grade" in receipt:
                criteria=[{key:check.get(key) for key in ("name","points","max_points","verified")} for check in receipt["grade"].get("checks",[])]
            if not criteria and "Fleet fixture" in scope["text"]:
                criteria=[{"name":"Exact fixture accuracy","points":1,"max_points":1,"verified":True},{"name":"Exact fixture functionality","points":1,"max_points":1,"verified":True}]
            status="direct_fixture_only_native_pending" if grade["text"].startswith("Direct pass") else "recorded_native_fixture_acceptance"
            local={"route":route["text"],"details":route.get("detail"),"grade":grade["text"],"grade_detail":grade.get("detail"),
                   "wall_s":wall.get("sort"),"decode_tok_s":decode.get("sort"),"configured_context_tokens":context.get("sort"),
                   "context_floor_for_matched_reproduction_tokens":context.get("sort"),
                   "minimum_actual_task_context":None,"evidence":source,"status":status}
        refs=[]
        for name,cell in (("GPT-6.3 Astra",astra),("Claude Fable 5.2",fable)):
            refs.append({"model":name,"observed_grade":cell["text"],"grade_detail":cell.get("detail"),"evidence":path_from(cell)})
        tasks.append({"task":task["text"],"scope":scope["text"],"candidate":local,
                      "status":local["status"] if local else "pending_native_acceptance",
                      "required_fixture_criteria":criteria,
                      "matched_cloud_references":refs,
                      "fallback_triggers":["required tool or modality unsupported","independent task validation fails","input context exceeds the verified route or scope","no currently qualified local route"]})
    return {"schema_version":1,"purpose":"Quality-first guidance for bounded local Hermes task delegation; recorded past fixture evidence does not automatically change production defaults.",
            "selection_order":["current daily runtime/model qualification","native functional acceptance","independently verified rubric score","matched context coverage","wall time and speed","cost"],
            "context_interpretation":"Configured context is the conservative reproduction floor of the recorded fixture route, not the minimum needed for every task or proof of full-window comprehension. No untested context is inferred.",
            "future_scheduler_hosts":["Mac A","Mac B","Windows 3090 A","Windows 3090 B"],"historical_only_hosts":["Mac C"],
            "qualification_policy":"benchmarks/intelligence/daily-runtime-policy.json","grading_methodology":"docs/benchmark-score-interpretation.md","tasks":tasks}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    data=build();content=json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text()!=content:parser.exit(1,"Delegation policy is stale. Rebuild from the latest scorecard.\n")
    else:OUTPUT.write_text(content)
    print(f'{len(data["tasks"])} task policies, no automatic production changes')


if __name__=="__main__":main()
