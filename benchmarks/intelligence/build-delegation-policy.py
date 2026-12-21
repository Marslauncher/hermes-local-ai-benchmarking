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


def candidate_record(candidate):
    if not candidate:
        return {"status": "pending_native_acceptance", "candidate": None}
    source = path_from({"href": candidate.get("href", "")})
    return {"status": candidate["status"],
            "candidate": {"route": candidate["model"], "host": candidate["host"], "runtime": candidate["runtime"],
                          "reasoning": candidate["reasoning"], "grade": candidate["grade"],
                          "numeric_grade": candidate["score"], "wall_s": candidate["wall_s"],
                          "decode_tok_s": candidate["decode_tok_s"], "configured_context_tokens": candidate["context_tokens"],
                          "context_floor_for_matched_reproduction_tokens": candidate["context_tokens"],
                          "minimum_actual_task_context": None, "evidence": source,
                          "required_fixture_criteria": candidate["criteria"]}}


def build():
    scorecard = json.loads((ROOT / "docs/assets/intelligence-scorecard.json").read_text())
    table = next(table for table in scorecard["tables"] if table["id"] == "local-delegation-by-task")
    tasks = []
    for task in table["task_candidates"]:
        platforms = {key: {"label": value["label"], **candidate_record(value["candidate"])}
                     for key, value in task["platform_candidates"].items()}
        hosts = {host: candidate_record(candidate) for host, candidate in task["host_candidates"].items()}
        refs = [{"model": name, "observed_grade": cell["text"], "grade_detail": cell.get("detail"),
                 "evidence": path_from(cell)} for name, cell in (
                     ("GPT-6.3 Astra", task["references"]["astra"]), ("Claude Fable 5.2", task["references"]["fable"]))]
        tasks.append({"task": task["task"], "scope": task["scope"], "fixture": task["fixture"],
                      "platform_candidates": platforms, "host_candidates": hosts,
                      "matched_cloud_references": refs,
                      "fallback_triggers": ["required tool or modality unsupported", "independent task validation fails",
                                            "input context exceeds the verified route or scope",
                                            "no currently qualified reachable local route"]})
    return {"schema_version": 2,
            "purpose": "Quality-first guidance for bounded local Hermes task delegation. Best observed fixture candidates are selected independently by platform and host; recorded history does not automatically change production defaults.",
            "selection_order": ["current availability and independent runtime/model qualification", "native functional acceptance",
                                "independently verified rubric score", "matched context coverage", "wall time and speed", "cost"],
            "context_interpretation": "Configured context is the conservative reproduction floor of the recorded fixture route, not the minimum needed for every task or proof of full-window comprehension. No untested context is inferred.",
            "future_scheduler_hosts": ["Mac A", "Mac B", "Windows 3090 A", "Windows 3090 B"],
            "historical_only_hosts": ["Mac C"],
            "availability_policy": {"persistent_pool": ["Windows 3090 A", "Windows 3090 B"],
                                    "reachable_idle_pool": ["Mac A", "Mac B"], "historical_only": ["Mac C"],
                                    "qualification": "Start on reachable idle hosts; replicate exact settings on unavailable counterparts after admission. Complete both host receipts before declaring a paired architecture qualification. Windows qualification proceeds independently of Mac availability."},
            "qualification_policy": "benchmarks/intelligence/daily-runtime-policy.json",
            "mac_checkpoint_retention_policy": "benchmarks/intelligence/mac-checkpoint-retention.json",
            "grading_methodology": "docs/benchmark-score-interpretation.md", "tasks": tasks}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    data=build();content=json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text()!=content:parser.exit(1,"Delegation policy is stale. Rebuild from the latest scorecard.\n")
    else:OUTPUT.write_text(content)
    print(f'{len(data["tasks"])} task policies, no automatic production changes')


if __name__=="__main__":main()
