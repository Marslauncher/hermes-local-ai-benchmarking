#!/usr/bin/env python3
"""Select daily top-two independently qualified runtimes within each architecture."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import geometric_mean, median

POLICY = Path(__file__).with_name("daily-runtime-policy.json")


def canonical_hash(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def positive(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0


def verify(candidate, architecture, policy, baseline=None):
    hosts=policy["architectures"][architecture]["hosts"]
    q=policy["qualification"]
    reasons=[]
    settings=candidate.get("settings",{})
    fingerprint=candidate.get("settings_digest")
    required=("context_tokens","kv_format","temperature","output_limit","placement_policy","speculation")
    if not all(key in settings for key in required) or fingerprint!=canonical_hash(settings):
        reasons.append("Missing or inconsistent canonical settings fingerprint")
    if settings.get("temperature")!=q["temperature"] or settings.get("output_limit")!=q["output_limit"]:
        reasons.append("Different sampling/output budget")
    for field in ("runtime","runtime_family","runtime_revision","runtime_artifact_sha256","target_revision","target_sha256","quantization"):
        if not candidate.get(field): reasons.append(f"Missing {field}")
    runs=candidate.get("host_runs",{})
    if set(runs)!=set(hosts): reasons.append("Matched host pair incomplete")
    quality=[];speeds=[];latencies=[];absolute_rates=[];passed_counts={}
    for host in hosts:
        run=runs.get(host,{})
        if run.get("status")!="complete" or run.get("observed_settings_digest")!=fingerprint:
            reasons.append(f"{host}: run incomplete or settings mismatch")
        if run.get("observed_runtime_revision")!=candidate.get("runtime_revision") or run.get("observed_target_revision")!=candidate.get("target_revision"):
            reasons.append(f"{host}: observed immutable pin mismatch")
        if run.get("effective_reasoning")!=q["reasoning_effective"] or not run.get("effective_reasoning_verified"):
            reasons.append(f"{host}: distinct Low reasoning not independently verified")
        if not run.get("placement_verified") or not run.get("evidence"):
            reasons.append(f"{host}: missing actual placement or evidence")
        lifecycle=run.get("lifecycle",{})
        if not all(lifecycle.get(k) is True for k in ("restored","guards_clear")):
            reasons.append(f"{host}: lifecycle unqualified")
        native=run.get("native",{})
        if not all(native.get(key) is True for key in q["native_required"]):
            reasons.append(f"{host}: native typed-tool/coding/delegation acceptance incomplete")
        pilot=run.get("pilot",{})
        for field in ("output_limit", "timeout_s"):
            if pilot.get(field) != q[field]:
                reasons.append(f"{host}: missing or mismatched pilot {field}")
        if native.get("run_budget_s") != q["native_task_timeout_s"] or native.get("max_turns") != q["native_max_turns"]:
            reasons.append(f"{host}: missing or mismatched Hermes task limits")
        passed=pilot.get("passed")
        if pilot.get("panel_semantic_sha256")!=q["panel_semantic_sha256"] or pilot.get("graded")!=q["pilot_cases"] or not isinstance(passed,int) or isinstance(passed,bool) or not 0<=passed<=q["pilot_cases"]:
            reasons.append(f"{host}: exact 54-case grade incomplete or mismatched")
            continue
        shared=run.get("shared_code",{})
        if not shared.get("fixture_sha256") or shared.get("recall_passed") is not True:
            reasons.append(f"{host}: shared fixture/recall unqualified")
        comparison=baseline["host_runs"][host] if baseline else run
        base_pilot=comparison.get("pilot",{})
        base_shared=comparison.get("shared_code",{})
        if passed<0 or not positive(base_pilot.get("passed")):
            reasons.append(f"{host}: no nonzero comparable baseline accuracy")
        else:
            retention=passed/base_pilot["passed"]
            passed_counts[host]=passed
            quality.append(retention)
            if retention<q["minimum_quality_retention"]:
                reasons.append(f"{host}: {retention:.1%} baseline correctness retention below minimum")
        if shared.get("fixture_sha256")!=base_shared.get("fixture_sha256"):
            reasons.append(f"{host}: mismatched shared workload")
        for tier in q["shared_tiers"]:
            current=shared.get("tiers",{}).get(tier,[])
            before=base_shared.get("tiers",{}).get(tier,[])
            if len(current)!=q["repeats_per_tier"] or len(before)!=q["repeats_per_tier"] or not all(positive(r.get("decode_tok_s")) and positive(r.get("first_token_s")) and r.get("completed") is True for r in current+before):
                reasons.append(f"{host}: incomplete three-repeat {tier} stream")
                continue
            rate=median(r["decode_tok_s"] for r in current)
            absolute_rates.append(rate)
            speeds.append(rate/median(r["decode_tok_s"] for r in before))
            latencies.append(median(r["first_token_s"] for r in current))
    if baseline:
        for key in ("target_revision","target_sha256","quantization"):
            if baseline.get(key)!=candidate.get(key): reasons.append(f"Target differs from matched baseline: {key}")
        for key in ("context_tokens","kv_format","temperature","output_limit"):
            if baseline.get("settings",{}).get(key)!=settings.get(key): reasons.append(f"Common setting differs from baseline: {key}")
    eligible=not reasons and len(quality)==len(hosts) and len(speeds)==len(hosts)*len(q["shared_tiers"])
    return {"eligible":eligible,"reasons":reasons,"minimum_quality_retention":min(quality) if quality else None,
            "preferred":eligible and min(quality)>=q["preferred_quality_retention"],
            "geometric_mean_decode_ratio":geometric_mean(speeds) if eligible else None,
            "median_first_token_s":median(latencies) if eligible else None,
            "absolute_median_decode_tok_s":median(absolute_rates) if eligible else None, "pilot_passed_by_host":passed_counts}


def pick(eligible, policy, speed_key):
    ordered=sorted(eligible,key=lambda grade:(not grade["preferred"],-grade[speed_key],grade["median_first_token_s"],grade.get("id") or ""))
    selected=[]
    families=set()
    for grade in ordered:
        if not grade.get("runtime_family") or grade["runtime_family"] in families:
            continue
        families.add(grade["runtime_family"])
        selected.append(grade)
        if len(selected)==policy["qualification"]["top_runtimes_per_architecture"]:
            break
    return selected


def evaluate_cohort(data, architecture, policy):
    baseline=data.get("baseline")
    candidates=list(data.get("candidates",[]))
    if baseline and not any(c.get("id")==baseline.get("id") for c in candidates):
        candidates.insert(0,baseline)
    baseline_test=verify(baseline,architecture,policy) if baseline else {"eligible":False,"reasons":["Matched format baseline not measured"]}
    evaluations=[]
    pairs=[]
    for candidate in candidates:
        grade=verify(candidate,architecture,policy,baseline if baseline_test["eligible"] else None)
        grade.update(id=candidate.get("id"),runtime=candidate.get("runtime"),runtime_family=candidate.get("runtime_family"),runtime_revision=candidate.get("runtime_revision"),settings_digest=candidate.get("settings_digest"),matched_format_baseline=baseline_test["eligible"])
        evaluations.append(grade)
        pairs.append((candidate,grade))
    selected=pick([grade for grade in evaluations if grade["eligible"]],policy,"geometric_mean_decode_ratio") if baseline_test["eligible"] else []
    return {"status":"qualified" if len(selected)==2 else "incomplete","baseline":baseline_test,"selected":selected,"candidates":evaluations},pairs


def practical_comparison(reference, pairs, architecture, policy):
    q=policy["qualification"]
    if not reference or not verify(reference,architecture,policy)["eligible"]:
        return {"status":"blocked","reason":"Common practical reference has no complete native and quality qualification","selected":[],"candidates":[]}
    evaluated=[]
    for candidate,own in pairs:
        grade=dict(own)
        reasons=list(own["reasons"])
        if not candidate.get("model_family") or candidate.get("model_family")!=reference.get("model_family"):
            reasons.append("Underlying representative model family differs or is not verified")
        for key in ("context_tokens","temperature","output_limit"):
            if candidate.get("settings",{}).get(key)!=reference.get("settings",{}).get(key):
                reasons.append(f"Practical workload differs: {key}")
        retention=[]
        for host in policy["architectures"][architecture]["hosts"]:
            run=candidate.get("host_runs",{}).get(host,{})
            base=reference["host_runs"][host]
            if run.get("shared_code",{}).get("fixture_sha256")!=base["shared_code"]["fixture_sha256"]:
                reasons.append(f"{host}: practical shared fixture differs")
            count=run.get("pilot",{}).get("passed")
            before=base["pilot"]["passed"]
            if positive(before) and isinstance(count,int) and not isinstance(count,bool):
                retention.append(count/before)
            else: reasons.append(f"{host}: practical quality incomplete")
        if retention and min(retention)<q["minimum_quality_retention"]:
            reasons.append("Practical reference minimum quality retention failed")
        eligible=not reasons and own["eligible"] and len(retention)==len(policy["architectures"][architecture]["hosts"])
        grade.update(eligible=eligible,reasons=reasons,minimum_quality_retention=min(retention) if retention else None,
                     preferred=eligible and min(retention)>=q["preferred_quality_retention"],comparison_scope="Practical whole stack; distinct format or runtime, absolute matched shared-code speed")
        evaluated.append(grade)
    selected=pick([grade for grade in evaluated if grade["eligible"]],policy,"absolute_median_decode_tok_s")
    return {"status":"qualified" if len(selected)==2 else "incomplete","selected":selected,"candidates":evaluated,
            "ranking":"Absolute median of six matched host/tier decode medians, after quality/native gates; no unlike-baseline ratio ranking"}


def select(document,policy):
    result={"schema_version":1,"cycle_id":document.get("cycle_id"),"policy_sha256":canonical_hash(policy),"architectures":{}}
    for architecture in policy["architectures"]:
        routes=document.get("architectures",{}).get(architecture,{})
        primary,pairs=evaluate_cohort(routes,architecture,policy)
        alternate=[]
        for cohort in routes.get("format_cohorts",[]):
            result_cohort, cohort_pairs=evaluate_cohort(cohort,architecture,policy)
            result_cohort["id"]=cohort.get("id")
            alternate.append(result_cohort)
            pairs.extend(cohort_pairs)
        if alternate:
            reference=routes.get("practical_reference") or routes.get("baseline")
            practical=practical_comparison(reference,pairs,architecture,policy)
        else:
            practical={"status":"not_requested","selected":[]}
        result["architectures"][architecture]={**primary,"format_cohorts":alternate,"practical_stack_comparison":practical}
        if not primary["baseline"]["eligible"] and not alternate:
            result["architectures"][architecture]["status"]="blocked"
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="Daily matched raw qualification manifest")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=select(json.loads(args.input.read_text()),json.loads(POLICY.read_text()))
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({arch:{"status":state["status"],"selected":[route["id"] for route in state["selected"]]} for arch,state in report["architectures"].items()}))


if __name__=="__main__":
    main()
