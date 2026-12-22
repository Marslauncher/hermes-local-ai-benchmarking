#!/usr/bin/env python3
"""Generate the matched four-effort pilot ledger from pinned plans and actual receipts."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "benchmarks/intelligence/reasoning-route-plan.json"
OUTPUT = ROOT / "benchmarks/intelligence/reasoning-matrix.json"


def read(path):
    return json.loads(path.read_text())


def same_protocol(route, receipt, level, protocol):
    expected = {
        "host": route["host"], "model_revision": route["model_revision"],
        "runtime_revision": route["runtime_revision"], "context_tokens": route["context_tokens"],
        "mode": protocol["mode"], "panel_content_sha256": protocol["panel_semantic_sha256"],
        "output_limit": protocol["output_limit"], "temperature": protocol["temperature"],
        "reasoning_requested": level,
    }
    for key, value in expected.items():
        if receipt.get(key) != value:
            raise ValueError(f"{route['id']} {level}: mismatched {key}")
    if receipt.get("panel_sha256") not in protocol["panel_raw_sha256"]:
        raise ValueError(f"{route['id']} {level}: unknown raw panel digest")


def measured(route, receipt, path, level, protocol, verification, effective=None):
    same_protocol(route, receipt, level, protocol)
    summary = receipt["score_summary"]
    cases = receipt["cases"]
    if summary["selected"] != protocol["selected"] or len(cases) > protocol["selected"]:
        raise ValueError(f"{path}: different pilot selection")
    if len({(c["test_id"], c["case_id"]) for c in cases}) != len(cases):
        raise ValueError(f"{path}: duplicate case IDs")
    graded = [case for case in cases if case.get("status") == "measured" and isinstance(case.get("passed"), bool)]
    if (len(graded), sum(case["passed"] for case in graded)) != (summary["graded"], summary["passed"]):
        raise ValueError(f"{path}: receipt grade summary disagrees with cases")
    rates = [case["decode_tok_s"] for case in graded
             if isinstance(case.get("decode_tok_s"), (int, float))]
    verified = route["state"] != "historical_requested_only" and bool(verification)
    aliased = verified and effective is not None and effective != level
    if len(graded) != protocol["selected"]:
        status = "partial"
    elif aliased:
        status = "aliased"
    elif not verified:
        status = "effective_unverified"
    else:
        status = "measured"
    return {
        "status": status, "reason": verification or "Effective reasoning effort is not verified.",
        "requested": level, "effective": (effective or level) if verified else None,
        "passed": summary["passed"], "graded": summary["graded"], "selected": protocol["selected"],
        "strict_passed": summary["strict_passed"], "strict_graded": summary["strict_graded"],
        "median_generated_decode_tok_s": median(rates) if rates else None,
        "decode_case_count": len(rates), "decode_sources": sorted({case.get("decode_source", "unrecorded") for case in graded}),
        "length_terminated_cases": sum(case.get("finish_reason") == "length" for case in graded),
        "at_output_cap_cases": sum(case.get("output_tokens", 0) == protocol["output_limit"] for case in graded),
        "receipt": path, "completed_utc": receipt.get("completed_utc"),
    }


def catalog_queue(routes, hosts, future_hosts):
    catalog = read(ROOT / "docs/assets/model-catalog.json")["models"]
    retention = read(ROOT / "benchmarks/intelligence/mac-checkpoint-retention.json")
    historical = read(ROOT / "docs/assets/master-comparison.json")["rows"]
    evidence = defaultdict(dict)
    for row in historical:
        if row.get("host") not in hosts:
            continue
        key = (row.get("modelId"), row["host"])
        evidence[key][row["run"]] = {"configuration": row["run"], "result": row["source"]["url"]}
    for route in routes:
        if route["host"] == "Mac C":
            for path in route.get("evidence", []):
                evidence[(route["model_id"], route["host"])][route["runtime"]] = {
                    "configuration": route["runtime"],
                    "result": "https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/" + path}
    result = []
    for model in catalog:
        if model["role"] not in {"Inference target", "Routing policy", "Runtime smoke test"} and model["id"] not in {"laya-mlx", "llama-3-2-1b-exl3"}:
            continue
        row = {k: model.get(k) for k in ("id", "name", "role", "format", "quantization", "diskBytes")}
        row["hosts"] = {}
        for host in hosts:
            exact = [r for r in routes if r["model_id"] == model["id"] and r["host"] == host and r["state"] != "historical_requested_only"]
            historical_configs = list(evidence[(model["id"], host)].values())
            if host not in future_hosts:
                status = "one_time_route" if exact else "historical_only"
                reason = "Historical evidence retained; this host is excluded from future scheduled sweeps. Exact previously requested one-time route is shown when applicable."
            elif host in {"Mac A", "Mac B"} and model["id"] not in retention["allowed_catalog_ids"]:
                status = "retired_mac_checkpoint"
                reason = "Historical comparisons remain visible. This checkpoint is excluded from automatic Mac dispatch by the current retention policy."
            elif exact:
                status = "exact_route"
                reason = "See linked exact current route(s), including unsupported efforts and outstanding cells."
            elif "MLX" in (model.get("format") or "") and host.startswith("Windows"):
                status = "alternate_route_required"
                reason = "The pinned MLX package requires Apple Silicon; a verified compatible alternative checkpoint/runtime is needed for Windows."
            elif model["id"] == "ornith-122b-mlx":
                status = "standalone_admission_pending"
                reason = "Historical paired route is excluded by the standalone benchmark scope; no safe standalone route is established."
            elif "ExecuTorch" in (model.get("format") or "") and host.startswith("Windows"):
                status = "alternate_route_required"
                reason = "The previously qualified PTE path uses Apple Metal; an independent Windows-compatible route requires verification."
            else:
                status = "route_selection_pending"
                reason = "Historical route evidence preserved; an exact safe standalone pin and effective-effort support must be confirmed."
            row["hosts"][host] = {"status": status, "reason": reason, "route_ids": [r["id"] for r in exact],
                                    "historical_configurations": historical_configs,
                                    "levels": {level: {"status": "retired_mac_checkpoint" if status == "retired_mac_checkpoint" else "see_route" if exact else "historical_only" if host not in future_hosts else "pending", "route_ids": [r["id"] for r in exact]} for level in ("off","low","medium","high")}}
        result.append(row)
    return result


def build():
    plan = read(PLAN)
    protocol, routes = plan["protocol"], deepcopy(plan["routes"])
    indexed = {route["id"]: route for route in routes}
    if len(indexed) != len(routes):
        raise ValueError("Duplicate route IDs")
    extra = defaultdict(dict)
    for path in sorted((ROOT / "results/intelligence").glob("*.json")):
        receipt = read(path)
        rid = receipt.get("reasoning_route_id")
        if not rid:
            continue
        # This historical four-effort table has a single fixed budget.
        # Extended runs are grouped by output and time limits on the scorecard.
        if receipt.get("output_limit") != protocol["output_limit"] and receipt.get("timeout_s") is not None:
            continue
        if rid not in indexed:
            raise ValueError(f"{path.name}: unknown route ID")
        level = receipt.get("reasoning_requested")
        if level not in protocol["levels"]:
            raise ValueError(f"{path.name}: out-of-scope reasoning level")
        if level in extra[rid]:
            raise ValueError(f"{path.name}: duplicate route/level receipt")
        extra[rid][level] = (path.relative_to(ROOT).as_posix(), receipt)
    retention = read(ROOT / "benchmarks/intelligence/mac-checkpoint-retention.json")
    for route in routes:
        if route["host"] in {"Mac A", "Mac B"} and route["model_id"] not in retention["allowed_catalog_ids"]:
            route["retention_status"] = "retired_on_macs"
        route["levels"] = deepcopy(route["support"])
        for level, item in route.pop("baseline_receipts").items():
            receipt = read(ROOT / item["path"])
            route["levels"][level] = measured(route,receipt,item["path"],level,protocol,item["verification"])
        for level, (path, receipt) in extra[route["id"]].items():
            effective = receipt.get("effective_reasoning_level")
            verification = receipt.get("reasoning_verification") if effective in protocol["levels"] else None
            if route["levels"][level]["status"] == "measured":
                raise ValueError(f"{path}: duplicate final evidence for {route['id']} {level}")
            if route["support"][level]["status"] == "unsupported" and verification:
                raise ValueError(f"{path}: contradicts declared unsupported effort; update plan first")
            route["levels"][level] = measured(route, receipt, path, level, protocol, verification, effective)
        del route["support"]
    current = [r for r in routes if r["state"] != "historical_requested_only"]
    statuses = Counter(c["status"] for r in current for c in r["levels"].values())
    history = Counter(c["status"] for r in routes if r["state"] == "historical_requested_only" for c in r["levels"].values())
    host_summary = {}
    for host in plan["hosts"]:
        subset = [r for r in current if r["host"] == host]
        host_summary[host] = {"routes": len(subset), **Counter(c["status"] for r in subset for c in r["levels"].values())}
    future_hosts=plan.get("future_scheduled_hosts",plan["hosts"])
    candidates = catalog_queue(routes, plan["hosts"],future_hosts)
    return {"schema_version":1,"protocol":protocol,"hosts":plan["hosts"],"future_scheduled_hosts":future_hosts, "routes":routes,
            "summary":{"current_routes":len(current),"current_cells":4*len(current),"current_statuses":dict(statuses),"historical_statuses":dict(history),"hosts":host_summary,
                       "catalog_models":len(candidates),"catalog_host_candidates":len(candidates)*len(plan["hosts"]),"future_catalog_host_candidates":sum(row["hosts"][host]["status"] != "retired_mac_checkpoint" for row in candidates for host in future_hosts),
                       "catalog_states":dict(Counter(s["status"] for row in candidates for s in row["hosts"].values()))},
            "historical_catalog_admission":candidates}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args=parser.parse_args()
    data=build()
    content=json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text()!=content:
            parser.exit(1,"Reasoning matrix stale. Rebuild it from actual receipts.\n")
    else:
        OUTPUT.write_text(content)
    print(json.dumps(data["summary"],ensure_ascii=False))

if __name__=="__main__":
    main()
