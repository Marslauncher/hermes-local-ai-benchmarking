#!/usr/bin/env python3
"""Build the intelligence scorecard from checked-in measurement receipts only."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean, median
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[2]
GITHUB = "https://github.com/Marslauncher/hermes-local-ai-benchmarking"
OUTPUT = ROOT / "docs/assets/intelligence-scorecard.json"
METHOD = "docs/intelligence-benchmark-methodology.md"
CATEGORIES = (
    ("logical", "Logical reasoning", 15),
    ("software", "Software engineering", 15),
    ("math", "Mathematics", 12),
    ("science", "Scientific reasoning", 10),
    ("agentic", "Agentic capabilities", 12),
    ("instruction", "Instruction following", 8),
    ("engineering", "Engineering & electronics", 10),
    ("network", "Networking & troubleshooting", 8),
    ("context", "Long-context comprehension", 5),
    ("factual", "Factual reliability", 5),
)
WEIGHTS = {key: weight for key, _, weight in CATEGORIES}


def url(path):
    relative = Path(path)
    if relative.is_absolute() or not (ROOT / relative).resolve().is_relative_to(ROOT.resolve()):
        raise ValueError(f"Invalid evidence path: {path}")
    if not (ROOT / relative).exists():
        raise ValueError(f"Evidence path does not exist: {path}")
    kind = "tree" if (ROOT / relative).is_dir() else "blob"
    return f"{GITHUB}/{kind}/main/{quote(relative.as_posix(), safe='/')}"


def text(value, **extra):
    return {"text": str(value) if value is not None else "Not recorded", **extra}


def numeric(value, *, detail=None, href=None):
    if value is None:
        return text("—", sort=None, **({"detail": detail} if detail else {}))
    cell = text(f"{value:.2f}", sort=value)
    if detail:
        cell["detail"] = detail
    if href:
        cell["href"] = href
    return cell


def valid_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def score(test):
    if test["status"] != "measured":
        return None
    passed, total = test.get("passed"), test.get("total")
    if passed is not None or total is not None:
        if not (isinstance(passed, int) and isinstance(total, int) and 0 <= passed <= total and total > 0):
            raise ValueError(f"Invalid measured counts for {test['id']}")
        return 100 * passed / total
    value = test.get("score")
    if not (valid_number(value) and 0 <= value <= 100):
        raise ValueError(f"Measured test lacks a real score: {test['id']}")
    return value


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def historical_accuracy():
    path = "results/inference-watch/2026-12-17-windows-3090-qwen4-fast-replay.json"
    raw = read_json(ROOT / path)
    for host, records in raw["accuracy"].items():
        tests = []
        for record in records:
            suite = record["suite"]
            category, title = {"humaneval": ("software", "HumanEval"), "gsm8k": ("math", "GSM8K")}[suite]
            tests.append({
                "id": suite, "title": title, "category": category,
                "dataset_revision": "Upstream qwen4_fast grader at 09e4962c8b2b",
                "sample_id": f"{suite}-{record['total']}-dec17-replay", "status": "measured",
                "passed": record["passed"], "total": record["total"],
                "decode_tok_s": record["average_decode_tok_s"], "evidence": path,
            })
        yield {"schema_version": 1, "host": host, "model": "Qwen4-35B-A3B IQ3_XXS",
               "model_revision": raw["pins"]["iq3_checkpoint"].rsplit("/", 1)[-1],
               "runtime": "qwen4_fast v0.4.1 · CUDA replay", "runtime_revision": "v0.4.1",
               "reasoning_requested": None, "reasoning_effective": None, "context_tokens": None,
               "mode": "Direct benchmark", "cohort": "Dec 17 public accuracy replay", "tests": tests}


def measured_runs():
    yield from historical_accuracy()
    for path in sorted((ROOT / "results/intelligence").glob("*.json")):
        receipt = read_json(path)
        if receipt.get("schema_version") != 1:
            raise ValueError(f"Unsupported intelligence receipt schema: {path.name}")
        for key in ("host", "model", "model_revision", "runtime", "runtime_revision", "mode", "cohort", "tests"):
            if not receipt.get(key):
                raise ValueError(f"Missing {key}: {path.name}")
        if not isinstance(receipt["tests"], list):
            raise ValueError(f"Tests must be an array: {path.name}")
        for test in receipt["tests"]:
            for key in ("id", "title", "category", "dataset_revision", "sample_id", "status"):
                if not test.get(key):
                    raise ValueError(f"Missing test {key}: {path.name}")
            if test["category"] not in WEIGHTS or test["status"] not in {"measured", "blocked", "incomplete", "unsupported"}:
                raise ValueError(f"Unsupported test category/status: {path.name}")
            test.setdefault("evidence", path.relative_to(ROOT).as_posix())
            url(test["evidence"])
            score(test)
        yield receipt


def display_runtime(run):
    label = run["runtime"]
    if run.get("host", "").startswith("Windows") and run.get("mode") == "direct API":
        env = run.get("cuda_graph_environment") or ""
        rid = run.get("reasoning_route_id") or ""
        pin = run.get("model_revision", "")
        if env == "runtime defaults" or rid.endswith("-graphs"):
            label += " · CUDA graphs default"
        elif "GGML_CUDA_DISABLE_GRAPHS=1" in env or (run.get("cohort") == "public-intelligence-pilot-20261220-v1" and run.get("reasoning_requested") == "off" and pin.startswith(("ab0db1d2","3491e7cd","b9bf6175"))):
            label += " · CUDA graphs disabled"
        if pin.startswith("3491e7cd"):
            label += " · mixed CPU/GPU"
        elif pin.startswith("ab0db1d2"):
            label += " · full CUDA target/KV" if rid.endswith("-graphs") else " · full CUDA placement same-pin replay"
        elif pin.startswith(("b9bf6175","8ef2a4b6")) and env == "runtime defaults":
            label += " · mixed CUDA/host weights"
    return label


def route_key(run):
    return tuple(run.get(key) for key in (
        "host", "model", "model_revision", "runtime", "runtime_revision", "reasoning_requested",
        "reasoning_effective", "context_tokens", "mode", "cohort", "panel_content_sha256", "panel_sha256", "temperature", "output_limit", "timeout_s", "grading", "reasoning_route_id", "cuda_graph_environment", "eligible_for_effort_ranking",
    ))


def effort(run):
    requested = run.get("reasoning_requested")
    effective = run.get("reasoning_effective")
    if requested is None:
        return "Not recorded"
    if effective is None:
        return f"{requested} requested · effective unknown"
    return f"{requested} → {effective}" if requested != effective else str(requested)


def table(id, title, headers, rows, notes, source=METHOD, *, groups=None):
    result = {"id": id, "title": title, "columns": headers, "rows": rows,
              "source": url(source), "notes": notes, "rowHeaders": True}
    if groups:
        result["groups"] = groups
    return result


def highlight_best(rows, columns):
    for index in columns:
        measured = [row[index] for row in rows if valid_number(row[index].get("sort"))]
        if len(measured) < 2:
            continue
        best = max(round(cell["sort"], 2) for cell in measured)
        tied = [cell for cell in measured if round(cell["sort"], 2) == best]
        for cell in tied:
            cell["rateMarker"] = "Best matched (tie)" if len(tied) > 1 else "Best matched"


def intelligence_tables():
    grouped = defaultdict(list)
    for run in measured_runs():
        if run.get("mode") == "Hermes native":
            continue
        grouped[route_key(run)].append(run)
    summaries, cases = [], []
    for runs in grouped.values():
        run = runs[0]
        samples = defaultdict(list)
        for receipt in runs:
            for test in receipt["tests"]:
                sample_key = (test["id"], test["category"], test["dataset_revision"], test["sample_id"])
                samples[sample_key].append(test)
                value = score(test)
                measured = test["status"] == "measured"
                count = f"{test['passed']}/{test['total']}" if measured and test.get("total") is not None else None
                if not measured and test.get("completed", 0) > 0 and isinstance(test.get("passed"), int):
                    count = f"{test['passed']}/{test['completed']} observed · {test['total']} planned"
                strict_complete = measured and test.get("strict_completed") == test.get("total") and valid_number(test.get("strict_passed")) and test.get("total", 0) > 0
                strict_score = 100 * test["strict_passed"] / test["total"] if strict_complete else None
                strict_count = f"{test['strict_passed']}/{test['total']}" if strict_complete else None
                if not measured and test.get("strict_completed", 0) > 0 and isinstance(test.get("strict_passed"), int):
                    strict_count = f"{test['strict_passed']}/{test['strict_completed']} observed · {test['total']} planned"
                cases.append([
                    text(run["model"], detail=run["model_revision"][:12]), text(run["host"]),
                    text(display_runtime(run), detail=run["runtime_revision"][:12]), text(effort(run)),
                    text(run["mode"]), text(run["context_tokens"], sort=run["context_tokens"]) if run.get("context_tokens") else text("Not recorded", sort=None),
                    text(run["cohort"]), text(test["title"], detail=test["dataset_revision"]),
                    text(dict((key, title) for key, title, _ in CATEGORIES)[test["category"]]),
                    numeric(value, detail=count, href=url(test["evidence"])),
                    numeric(strict_score, detail=strict_count),
                    text(test["status"].capitalize(), **({"detail": test["blocker"]} if test.get("blocker") else {})),
                    numeric(test.get("decode_tok_s") if measured else None),
                    text("Receipt", href=url(test["evidence"])),
                ])
        # Keep audit-only trials in the evidence table and the reasoning matrix.
        # The summary ranks independent efforts, so exclude explicitly flagged repeats.
        if any(receipt.get("eligible_for_effort_ranking") is False for receipt in runs):
            continue
        category_scores = defaultdict(list)
        category_notes = defaultdict(list)
        coverage_keys = []
        for key, tests in sorted(samples.items()):
            verified = [score(test) for test in tests if test["status"] == "measured"]
            if verified:
                category_scores[key[1]].append(mean(verified))
                coverage_keys.append(key)
                count = (f"{tests[0]['passed']}/{tests[0]['total']}" if len(verified) == 1 and tests[0].get("total") is not None and tests[0].get("status") == "measured" else f"{len(verified)} run(s)")
                category_notes[key[1]].append(f"{tests[0]['title']} · {count}")
            else:
                category_notes[key[1]].append(f"{tests[0]['title']} · {tests[-1]['status']}")
        coverage = len(category_scores)
        complete = coverage == len(CATEGORIES) and len(coverage_keys) == len(samples)
        weighted = sum(mean(category_scores[key]) * weight / 100 for key, _, weight in CATEGORIES) if complete else None
        coverage_pin = {"samples": coverage_keys, "panel_content_sha256": run.get("panel_content_sha256") or run.get("panel_sha256"), "grading":run.get("grading"), "temperature":run.get("temperature"), "output_limit":run.get("output_limit"), "requested_reasoning":run.get("reasoning_requested"), "effective_reasoning":run.get("reasoning_effective"), "mode":run.get("mode"), "context": run.get("context_tokens")}
        if run.get("timeout_s") is not None:
            coverage_pin["timeout_s"] = run["timeout_s"]
        coverage_hash = sha256(json.dumps(coverage_pin, separators=(",", ":"), sort_keys=True).encode()).hexdigest()[:12]
        cohort = f"{run['cohort']} · {coverage_hash}"
        if run.get("timeout_s") is not None and run.get("output_limit") is not None:
            cohort += f" · {run['output_limit']:,} generated tokens · {run['timeout_s']:,} s/case"
        pilot = [receipt.get("score_summary", {}) for receipt in runs if receipt.get("panel_sha256") and receipt.get("score_summary", {}).get("selected") == receipt.get("score_summary", {}).get("graded") and receipt.get("score_summary", {}).get("selected", 0) > 0]
        pilot_total = sum(item["selected"] for item in pilot)
        pilot_passed = sum(item["passed"] for item in pilot)
        pilot_score = 100 * pilot_passed / pilot_total if pilot_total else None
        observed_cases = [case for receipt in runs for case in receipt.get("cases", [])]
        case_rates = [case["decode_tok_s"] for case in observed_cases if valid_number(case.get("decode_tok_s"))]
        case_walls = [case["wall_s"] for case in observed_cases if valid_number(case.get("wall_s"))]
        decode_methods = sorted({case.get("decode_source", "unrecorded") for case in observed_cases
                                 if valid_number(case.get("decode_tok_s"))})
        row = [text(run["model"], detail=run["model_revision"][:12]), text(run["host"]),
               text(display_runtime(run), detail=run["runtime_revision"][:12]), text(effort(run)),
               text(run["mode"]), text(run["context_tokens"], sort=run["context_tokens"]) if run.get("context_tokens") else text("Not recorded", sort=None),
               text(cohort), numeric(weighted, detail="Full coverage" if complete else "Incomplete coverage"),
               text(f"{coverage}/{len(CATEGORIES)}", sort=coverage), numeric(pilot_score, detail=f"{pilot_passed}/{pilot_total} selected pilot cases" if pilot_total else "Not a complete pilot"), *(numeric(
                   mean(category_scores[key]) if key in category_scores else None,
                   detail="; ".join(category_notes[key]) if category_notes[key] else "Unmeasured",
               ) for key, _, _ in CATEGORIES),
               numeric(median(case_rates) if case_rates else None,
                       detail=f"{len(case_rates)} responses · {', '.join(decode_methods)}" if case_rates else None),
               numeric(sum(case_walls) if case_walls else None,
                       detail=f"{len(case_walls)} observed cases" if case_walls else None)]
        summaries.append((cohort, row))
    rows = [row for _, row in summaries]
    groups = [{"label": cohort, "rows": [row for name, row in summaries if name == cohort]}
              for cohort in sorted({name for name, _ in summaries})]
    for group in groups:
        highlight_best(group["rows"], [7, *range(9, 20)])
    overview = table("weighted-intelligence-summary", "Intelligence scorecard by matched coverage",
        ["Model", "Host", "Runtime", "Reasoning", "Mode", "Context (tokens)", "Cohort / coverage ID", "Weighted score (/100)", "Categories measured", "Pilot aggregate (unweighted %)",
         *(f"{title}\n(/100 · {weight}% weight)" for _, title, weight in CATEGORIES),
         "Median generated decode (tok/s)", "Sum of measured case wall (s)"], rows,
        "Category numbers are measured accuracy on a 0–100 scale. The weighted total is calculated only when all ten categories and all declared samples are measured. Identical cohort and coverage IDs identify comparable scores. Audit-only repeat runs remain in the reasoning matrix and measurement details. Dashes are unmeasured or blocked, not zero. The unweighted pilot reports passed/graded selected cases only, not a weighted intelligence total. Coverage identity also includes reasoning, mode, context, temperature, response cap and grading, so differing protocols are not highlighted together. Direct decode median and summed per-case wall times display the actual measured response counts and timing source independently of quality. Historical aggregate-only records have no inferred per-case median.", groups=groups)
    details = table("intelligence-case-results", "Intelligence benchmark measurements and receipts",
        ["Model", "Host", "Runtime", "Reasoning", "Mode", "Context (tokens)", "Cohort", "Benchmark", "Category", "Normalized score (/100)", "Strict score (/100)", "Status", "Decode (tok/s)", "Raw evidence"], cases,
        "The original HumanEval and GSM8K samples are the measured direct qwen4_fast accuracy replay (148/164 and 196/200 on each host); the raw receipt does not provide the exact reasoning effort or slot for these accuracy samples. They are not HumanEval+ or complete GSM8K. New evaluation receipts retain immutable dataset/sample and exact model/runtime pins. The public pilot uses deterministic explicit answer extraction; strict-format scores are separately displayed when fully available. HumanEval+ uses the independent code grader and has no separate strict-format score.")
    return overview, details


def native_hermes_table():
    dataset = read_json(ROOT / "docs/capability-showdown/data.json")
    categories = dataset["categories"]
    grouped = defaultdict(list)
    for run in dataset["runs"]:
        if run.get("phase") == "first_pass":
            grouped[run["model_id"]].append(run)
    rows = []
    for model in dataset["models"]:
        primary = grouped[model["id"]]
        if not primary:
            continue
        by_case = {run["category"]: run for run in primary}
        if len(by_case) != len(primary):
            raise ValueError(f"Duplicate primary case: {model['id']}")
        completed = []
        decode = []
        e2e = []
        scores = []
        for category in categories:
            run = by_case.get(category["id"])
            if not run:
                scores.append(text("Unmeasured", sort=None))
                continue
            if run["status"] == "complete" and run.get("exact_route_verified") and valid_number(run.get("score")):
                completed.append(run["score"])
                if valid_number(run.get("decode_tok_s")):
                    decode.append(run["decode_tok_s"])
                if valid_number(run.get("e2e_tok_s")):
                    e2e.append(run["e2e_tok_s"])
                scores.append(numeric(run["score"], href=run["evidence"]))
            else:
                detail = "Recorded rubric score " + str(run["score"]) if valid_number(run.get("score")) and run["status"] != "blocked" else None
                scores.append(text(run["status"].capitalize(), sort=None, href=run["evidence"], **({"detail": detail} if detail else {})))
        hosts = sorted({r.get("host") or model["host"] for r in primary})
        rows.append([text(model["name"]), text(", ".join(hosts)), text(model["route"]), text(model["reasoning"]),
                     numeric(mean(completed) if len(completed) == len(categories) else None),
                     text(f"{len(completed)}/{len(categories)}", sort=len(completed)),
                     numeric(mean(completed) if len(completed) == len(categories) else None),
                     text(f"{len(completed)}/{len(categories)}", sort=len(completed)), *scores,
                     numeric(median(decode) if decode else None, detail=f"{len(decode)} completed case(s)" if decode else None),
                     numeric(median(e2e) if e2e else None, detail=f"{len(e2e)} completed case(s)" if e2e else None)])
    current = defaultdict(list)
    for path in sorted((ROOT / "results/intelligence").glob("*.json")):
        run = read_json(path)
        if run.get("mode") != "Hermes native" or not run.get("native_receipt"):
            continue
        key = (*tuple(run.get(field) for field in ("host", "model", "model_revision", "runtime", "runtime_revision",
                                                  "context_tokens", "reasoning_requested")),
               run.get("native_suite_reasoning_label") or run.get("reasoning_effective"))
        current[key].append((path.relative_to(ROOT).as_posix(), run))
    for records in current.values():
        route = records[0][1]
        by_case = {record["native_receipt"]["category"]: (relative, record) for relative, record in records}
        if len(by_case) != len(records):
            raise ValueError(f"Duplicate current native case for {route['host']} {route['model']}")
        complete = []
        attempted = []
        decode = []
        e2e = []
        scores = []
        for category in categories:
            pair = by_case.get(category["id"])
            if not pair:
                scores.append(text("Pending", sort=None))
                continue
            relative, record = pair
            test = record["tests"][0]
            value = score(test)
            receipt = record["native_receipt"]
            if value is not None:
                complete.append(value)
                attempted.append(value)
                if valid_number(receipt.get("decode_tok_s")):
                    decode.append(receipt["decode_tok_s"])
                if valid_number(receipt.get("e2e_tok_s")):
                    e2e.append(receipt["e2e_tok_s"])
                strengths = record.get("rendered_reasoning_strength_counts")
                detail = ", ".join(f"strength{strength}: {count}" for strength, count in strengths.items() if count) if strengths else None
                scores.append(numeric(value, href=url(relative), detail=detail))
            else:
                detail = test.get("blocker")
                recorded = receipt.get("score")
                if valid_number(recorded) and test["status"] != "blocked":
                    grade_status = record.get("grade", {}).get("status", test["status"])
                    detail = f"{grade_status.capitalize()} rubric score {recorded:g}/100"
                status = test["status"].capitalize()
                if record.get("native_timeout_is_model_quality_failure"):
                    status = "Timeout"
                    if valid_number(recorded):
                        attempted.append(recorded)
                        detail = f"Objective rubric score {recorded:g}/100"
                scores.append(text(status, sort=None, href=url(relative),
                                   **({"detail": detail} if detail else {})))
        rows.append([text(route["model"], detail=route["model_revision"][:12]), text(route["host"]),
                     text(route["runtime"], detail=f"{route.get('context_tokens', 'Unknown')} tokens"), text(route.get("native_suite_reasoning_label") or effort(route)),
                     numeric(mean(complete) if len(complete) == len(categories) else None),
                     text(f"{len(complete)}/{len(categories)}", sort=len(complete)),
                     numeric(mean(attempted) if len(attempted) == len(categories) else None,
                             detail="Includes verified objective timeout grades" if len(attempted) == len(categories) and len(complete) != len(categories) else None),
                     text(f"{len(attempted)}/{len(categories)}", sort=len(attempted)), *scores,
                     numeric(median(decode) if decode else None, detail=f"{len(decode)} completed case(s)" if decode else None),
                     numeric(median(e2e) if e2e else None, detail=f"{len(e2e)} completed case(s)" if e2e else None)])
    highlight_best(rows, [4, 6, *range(8, 8 + len(categories))])
    return table("native-hermes-intelligence", "Native Hermes capability grades · matched seven-workload suite",
        ["Model", "Host", "Runtime", "Reasoning", "Complete mean (/100)", "Completed cases", "Full attempted mean (/100)", "Graded attempts",
         *(f"{c['label']} (/100)" for c in categories), "Median decode (tok/s)", "Median E2E (tok/s)"], rows,
        "First-pass native Hermes grades on a consistent seven-case applied capability suite. The complete mean requires all seven cases to finish on the verified route. The full attempted mean also includes an independently assessed objective timeout grade when a verified model execution ended without accepted output. Infrastructure blockers and ungraded cases never count toward either full mean. These applied grades are separate from academic intelligence category scores. Extended retries remain on the full comparison page. Decode and end-to-end medians use only complete verified cases with measured telemetry; sample counts are shown.", source="benchmarks/capability-showdown/OVERVIEW.md")



def coverage_table():
    relative = "results/architecture-sweep/dec20-model-update-coverage.json"
    dataset = read_json(ROOT / relative)
    headers = ["Updated repository", *dataset["hosts"]]
    labels = {"shared_code": "Direct code", "intelligence_pilot": "Intelligence pilot", "full_standardized": "Full benchmark", "native_acceptance": "Native acceptance", "native_full_suite": "Native suite", "filled_context": "Context", "reasoning_levels": "Reasoning", "windows_placement": "Placement"}
    rows = []
    for record in dataset["rows"]:
        cells = [text(record["repository"], detail=record["revision"][:12], href=record["source_url"])]
        for host in dataset["hosts"]:
            state = record["hosts"][host]
            tests = "; ".join(f"{labels[key]}: {value.replace('_',' ')}" for key,value in state["tests"].items() if value not in {"pending", "not_applicable"})
            cell = text(state["status"].replace("_", " ").capitalize(), detail=tests or state["reason"], tooltip=state["reason"])
            if state["evidence"]:
                cell["href"] = url(state["evidence"][0])
            cells.append(cell)
        rows.append(cells)
    return table("fleet-model-update-coverage", "48-hour model update · standalone fleet coverage", headers, rows,
        "Current incremental sweep across all 23 tracked model repositories. Cells show only recorded state and measured test completion; a pending or blocked test is not a model score. Host-specific admission reasons and every test-family mask are available in the linked coverage ledger. The entire fleet remains independent; no RDMA inference.", source=relative)


def coverage_summary_table():
    relative = "benchmarks/architecture-sweep/dec20-model-update-queue.json"
    summary = read_json(ROOT / relative)["summary"]
    columns = ("full_matrix_complete", "partial_observed", "blocked_or_unsupported", "pending_or_staging")
    rows = []
    for name, counts in (*summary["hosts"].items(), ("Fleet total", summary["total"])):
        rows.append([text(name), text(sum(counts.values()), sort=sum(counts.values())),
                     *(text(counts[column], sort=counts[column]) for column in columns)])
    changes = summary["source_classes"]
    source_description = (
        f"23 repository revisions reviewed: {changes['confirmed_distinct_tensor_changes_or_additions']} confirmed distinct tensor changes/additions, "
        f"{changes['new_packaging_or_release_no_prior_comparator']} new packaging/release without earlier comparator, "
        f"{changes['equivalent_tensor_payload_packaging']} equivalent tensor package and "
        f"{changes['metadata_only_or_byte_identical_to_earlier_pin']} metadata-only or byte-identical to an earlier pin."
    )
    return table("fleet-model-update-progress", "48-hour benchmark coverage summary",
                 ["System", "Repository records", "Full matrix complete", "Partial evidence", "Blocked or unsupported", "Pending or staging"], rows,
                 source_description + " These counts are repository-host records rather than independent model runs; equivalent packages and checkpoints used with different adapters retain their provenance. A completed pilot or native subset leaves the larger matrix outstanding.", source=relative)


def reasoning_tables():
    relative = "benchmarks/intelligence/reasoning-matrix.json"
    data = read_json(ROOT / relative)
    method = "docs/intelligence-reasoning-matrix.md"
    headers = ["Model", "Host", "Runtime & configuration", "Context (tokens)",
               *(label for level in data["protocol"]["levels"] for label in
                 (f"{level.capitalize()} accuracy (%)", f"{level.capitalize()} decode (tok/s)"))]
    current, history = [], []
    for route in data["routes"]:
        detail = route["model_revision"][:12]
        if route.get("retention_status") == "retired_on_macs":
            detail += " · historical; checkpoint retired"
        row = [text(route["model"], detail=detail), text(route["host"]),
               text(route["runtime"], detail=route["configuration"], **({"tooltip": route["admission"]} if route.get("admission") else {})),
               text(f'{route["context_tokens"]:,}', sort=route["context_tokens"])]
        for level in data["protocol"]["levels"]:
            cell = route["levels"][level]
            state = cell["status"]
            if state in {"measured", "effective_unverified", "partial", "aliased"}:
                detail = f'{cell["passed"]}/{cell["graded"]} graded · {cell["length_terminated_cases"]} length finishes'
                proof = cell["reason"]
                if state != "measured":
                    detail = (f"Alias → {cell['effective'].title()}" if state == "aliased" else state.replace("_", " ").capitalize()) + " · " + detail
                quality = 100 * cell["passed"] / cell["graded"] if cell["graded"] else None
                # Historical and partial scores remain visibly qualified and cannot rank as verified.
                if state == "measured":
                    first = numeric(quality,detail=detail,href=url(cell["receipt"]))
                    second = numeric(cell["median_generated_decode_tok_s"],detail=f'{cell["decode_case_count"]} cases · {", ".join(cell["decode_sources"])}',href=url(cell["receipt"]))
                else:
                    first = text(f"{quality:.2f}" if quality is not None else "—",detail=detail,href=url(cell["receipt"]),sort=None)
                    speed = cell["median_generated_decode_tok_s"]
                    second = text(f"{speed:.2f}" if speed is not None else "—",detail=state.replace("_"," ").capitalize(),href=url(cell["receipt"]),sort=None)
                first["tooltip"] = proof
                second["tooltip"] = proof
                row.extend([first,second])
            else:
                row.extend([text(state.replace("_"," ").capitalize(),detail=cell["reason"],sort=None,**({"href":url(cell["evidence"])} if cell.get("evidence") else {"href":cell["source_url"]} if cell.get("source_url") else {})),
                            text("—",sort=None,tooltip=cell["reason"])])
        if route["state"] == "historical_requested_only":
            history.append(row)
        else:
            current.append(row)
    current.sort(key=lambda row:(row[0]["text"].casefold(),row[1]["text"],row[2]["text"]))
    summary = data["summary"]
    counts = summary["current_statuses"]
    rationale = (f'{counts.get("measured",0)} of {summary["current_cells"]} current route-effort cells measured with matched 54-case coverage; '
                 f'{counts.get("pending",0)} pending, {counts.get("unsupported",0)} unsupported, '
                 f'{counts.get("blocked",0)} blocked, {counts.get("aliased",0)} aliased and {counts.get("effective_unverified",0)} effective-unverified. '
                 "Accuracy is normalized pilot pass rate. Each effort uses the same prompts, grader, greedy settings and 1,024 total generated-token cap. "
                 "Generation speed includes thinking tokens, and length finishes can indicate exhaustion before a visible answer. "
                 "Context capacity, runtime, quant and placement stay explicit. Unsupported learned strengths are not substituted or ranked. "
                 "Best visible values highlight the highest observed accuracy or generated decode within each requested-level column. Model-specific effort semantics and timing sources remain explicit. Click a measured cell for its receipt; full native workflows and expanded academic datasets are separate.")
    primary = table("matched-reasoning-pilot","Matched reasoning pilot · Off / Low / Medium / High",headers,current,rationale,source=method)
    primary["coverage"] = summary
    primary["bestColumns"] = list(range(4, len(headers)))
    archive = table("historical-reasoning-configurations","Historical and inactive exact configurations",headers,history,
                    "The three historical CUDA graph-disabled Off-requested pilots showed no visible reasoning, but effective rendering was not independently verified. Archived Mac C configurations are preserved outside future scheduled sweeps. They remain distinct from the current graph-default arms. A mixed CPU/host-RAM route on Windows 3090 A and full CUDA routes on B used different tensor placement. Earlier shared-code controls showed 28–30 tok/s with CUDA graphs disabled versus 97–100 tok/s with defaults under the same full-CUDA route. Shared-code throughput is a separate workload. The current same-panel PI Off comparison independently measured 98.87 tok/s graph defaults versus 26.66 tok/s graphs disabled on Windows 3090 B.",source="results/architecture-sweep/dec20-windows-b-xylolabs-bare-graph-default-shared.json")
    states=[]
    for host,items in summary["hosts"].items():
        states.append([text(host),text(items["routes"],sort=items["routes"]),*(text(items.get(k,0),sort=items.get(k,0)) for k in ("measured","pending","unsupported","blocked","aliased","effective_unverified","partial"))])
    progress = table("reasoning-pilot-coverage","Matched reasoning coverage by standalone system",
                     ["Host","Exact routes","Measured effort cells","Pending","Unsupported","Blocked","Aliased","Effective unverified","Partial"],states,
                     "Each exact route has four requested-level cells. The full historical catalog admission queue below includes additional local targets and compatible-route selection pending; those do not inflate this measured total.",source=relative)
    candidate_rows=[]
    for model in data["historical_catalog_admission"]:
        row=[text(model["name"],detail=f'{model["format"]} · {model["quantization"]}')]
        for host in data["hosts"]:
            cell=model["hosts"][host]
            state=cell["status"].replace("_"," ").capitalize()
            detail=f'{len(cell["route_ids"])} exact routes · {len(cell["historical_configurations"])} prior configs'
            row.append(text(state,detail=detail,tooltip=cell["reason"],href=url(relative)))
        candidate_rows.append(row)
    candidates=table("historical-reasoning-admission","All catalog targets · standalone reasoning admission",
                     ["Target / format",*data["hosts"]],candidate_rows,
                     f'{summary["catalog_models"]} local inference, routing and runtime-smoke targets × {len(data["hosts"])} hosts = {summary["catalog_host_candidates"]} historical/current admission records; future scheduled model-host admissions: {summary["future_catalog_host_candidates"]} across the four runtime-qualified fleet candidates, subject to Mac checkpoint retention. Mac C remains historical and one-time only. Each has four effort masks in the linked durable JSON. Native-only or alternate-format constraints require validation before testing; speculative drafts and cloud judges are handled through their acting route.',source=relative)
    return primary, progress, archive, candidates


def delegation_tables(native):
    platforms = {
        "macOS": {"label": "macOS · Apple Silicon", "hosts": ["Mac A", "Mac B"]},
        "windows-cuda": {"label": "Windows · RTX 3090", "hosts": ["Windows 3090 A", "Windows 3090 B"]},
    }
    local_hosts = [host for platform in platforms.values() for host in platform["hosts"]]
    tasks = []
    retention = read_json(ROOT / "benchmarks/intelligence/mac-checkpoint-retention.json")

    def receipt(cell):
        href = cell.get("href")
        if not href or "/blob/main/" not in href:
            return None
        path = ROOT / unquote(href.split("/blob/main/", 1)[1])
        if not path.resolve().is_relative_to(ROOT.resolve()) or not path.is_file():
            return None
        return read_json(path)

    def reference(column, host):
        found = next((row[column] for row in native["rows"] if row[1]["text"] == host), None)
        return {key: value for key, value in found.items() if key != "rateMarker"} if found else text("Pending matched evidence", sort=None)

    def ranked(candidates):
        return min(candidates, key=lambda candidate: (
            candidate["status"] == "direct_fixture_only_native_pending",
            -(candidate["score"] if valid_number(candidate["score"]) else 0),
            candidate["wall_s"] if valid_number(candidate["wall_s"]) else math.inf,
            candidate["model"], candidate["host"],
        )) if candidates else None

    def task_entry(name, scope, candidates, astra, fable, fixture):
        by_host = {host: ranked([c for c in candidates if c["host"] == host]) for host in local_hosts}
        by_platform = {
            key: {"label": platform["label"], "candidate": ranked([by_host[h] for h in platform["hosts"] if by_host[h]])}
            for key, platform in platforms.items()
        }
        tasks.append({"task": name, "scope": scope, "fixture": fixture,
                      "platform_candidates": by_platform, "host_candidates": by_host,
                      "references": {"astra": astra, "fable": fable}})

    categories = ("Coding", "Agentic", "WebSearch", "Troubleshooting", "Image generation", "Dashboards", "Object design")
    for i, name in enumerate(categories):
        column = 8 + i
        candidates = []
        for row in native["rows"]:
            cell = row[column]
            if row[1]["text"] not in local_hosts or not valid_number(cell.get("sort")):
                continue
            data = receipt(cell)
            raw = data.get("native_receipt", data) if data else None
            if not raw or raw.get("status") != "complete":
                continue
            if row[1]["text"] in platforms["macOS"]["hosts"] and raw.get("model_id") not in retention["allowed_native_ids"]:
                continue
            points = cell["sort"]
            checks = [{key: check.get(key) for key in ("name", "points", "max_points", "verified")}
                      for check in data.get("grade", {}).get("checks", [])]
            candidates.append({
                "host": row[1]["text"], "model": row[0]["text"], "runtime": row[2]["text"],
                "reasoning": row[3]["text"], "grade": f"{points:g}/100", "score": points,
                "status": "recorded_native_fixture_acceptance" if points == 100 else "recorded_native_fixture_grade_with_omissions",
                "wall_s": raw.get("wall_s"), "decode_tok_s": raw.get("decode_tok_s"),
                "context_tokens": raw.get("context_tokens"), "href": cell.get("href"), "criteria": checks,
            })
        scope = "Matched seven-task native rubric"
        if name == "Image generation":
            name = "Image generation (SVG/vector)"
            scope = "Safe standalone SVG vector artifact; raster generation is separate"
        elif name == "Object design":
            name = "Object design (printable mesh)"
            scope = "Single printable mesh and specified geometry"
        task_entry(name, scope, candidates, reference(column, "OpenAI"),
                   reference(column, "Anthropic"), "seven-workload-native-suite-v1")

    fleet = read_json(ROOT / "docs/assets/benchmark-data.json")
    suite = next(s for s in fleet["suites"] if s["id"] == "fleet")
    trials = next(t for t in suite["tables"] if t["id"] == "measured-fleet-trials")
    fields = {name: i for i, name in enumerate(trials["columns"])}

    def f(row, key):
        return row[fields[key]]

    for task, case in (("System diagnostics", "inference_diagnostics"), ("System log incident investigation", "runner_incident"),
                       ("Hermes fleet management", "fleet_placement"), ("Storage management", "storage_recovery"),
                       ("Hermes updating & troubleshooting", "hermes_release"), ("Hermes feature development & recovery", "agent_recovery_feature"),
                       ("Hermes CUA / Tailscale", "cua_tailscale")):
        candidates = []
        for row in trials["rows"]:
            host = f(row, "System")["text"]
            mode = f(row, "Mode")["text"]
            if (host not in local_hosts or f(row, "Case")["text"] != case or
                f(row, "Fixture digest")["text"] != "6b2f2d9ad9f2" or
                mode not in {"native hermes", "fixture http"} or f(row, "Status")["text"] != "passed"):
                continue
            if f(row, "Accuracy (/1)").get("sort") != 1 or f(row, "Functionality (/1)").get("sort") != 1:
                continue
            if host in platforms["macOS"]["hosts"] and f(row, "Checkpoint")["text"] not in retention["allowed_fleet_labels"]:
                continue
            direct = mode == "fixture http"
            candidates.append({
                "host": host, "model": f(row, "Checkpoint")["text"], "runtime": f(row, "Runtime")["text"],
                "reasoning": f(row, "Resolved reasoning")["text"], "grade": "Direct pass · native pending" if direct else "Pass",
                "score": None, "status": "direct_fixture_only_native_pending" if direct else "recorded_native_fixture_acceptance",
                "wall_s": f(row, "Wall time (s)").get("sort"), "decode_tok_s": f(row, "Decode (tok/s)").get("sort"),
                "context_tokens": f(row, "Context (tokens)").get("sort"), "href": f(row, "System").get("href"),
                "criteria": [{"name": "Exact fixture accuracy", "points": 1, "max_points": 1, "verified": True},
                             {"name": "Exact fixture functionality", "points": 1, "max_points": 1, "verified": True}],
            })
        task_entry(task, f"Fleet fixture {case}; binary accuracy/functionality acceptance", candidates,
                   text("No matched cloud trial", sort=None), text("No matched cloud trial", sort=None), "6b2f2d9ad9f2")

    rows, host_rows = [], []

    def grade_cell(candidate):
        if not candidate:
            return text("Pending native acceptance", sort=None)
        return text(candidate["grade"], sort=candidate["score"], href=candidate["href"],
                    detail="Completed native fixture" if candidate["status"] == "recorded_native_fixture_acceptance"
                    else "Verified grade · inspect omissions" if candidate["status"] == "recorded_native_fixture_grade_with_omissions"
                    else "Accuracy 1/1 · functionality 1/1; native pending")

    def route_cell(candidate):
        if not candidate:
            return text("No verified native candidate on recorded fixture", sort=None)
        details = [candidate["host"], candidate["runtime"], candidate["reasoning"]]
        if valid_number(candidate["wall_s"]):
            details.append(f'{candidate["wall_s"]:.2f}s wall')
        if valid_number(candidate["decode_tok_s"]):
            details.append(f'{candidate["decode_tok_s"]:.2f} tok/s')
        if valid_number(candidate["context_tokens"]):
            details.append(f'{candidate["context_tokens"]:,.0f} tokens configured')
        return text(candidate["model"], detail=" · ".join(details), href=candidate["href"])

    for task in tasks:
        candidate_mac = task["platform_candidates"]["macOS"]["candidate"]
        candidate_win = task["platform_candidates"]["windows-cuda"]["candidate"]
        rows.append([text(task["task"]), route_cell(candidate_mac), grade_cell(candidate_mac),
                     route_cell(candidate_win), grade_cell(candidate_win),
                     task["references"]["astra"], task["references"]["fable"], text(task["scope"])])
        for host, candidate in task["host_candidates"].items():
            host_rows.append([text(task["task"]), text(host), route_cell(candidate), grade_cell(candidate),
                              numeric(candidate["wall_s"] if candidate else None),
                              numeric(candidate["decode_tok_s"] if candidate else None),
                              numeric(candidate["context_tokens"] if candidate else None),
                              text(candidate["status"].replace("_"," ") if candidate else "Pending native acceptance")])

    main = table("local-delegation-by-task", "Local delegation by task · best recorded candidate per platform",
                 ["Task", "macOS best recorded route", "macOS grade", "Windows RTX 3090 best recorded route", "Windows grade",
                  "GPT-6.3 Astra", "Claude Fable 5.2", "Scope"], rows,
                 "Each architecture selects independently from its two actual host receipts. Mac delegation candidates are limited to retained Qwen4 and Muse Glimmer checkpoints. The highest verified completed native rubric grade wins; equal grades use the lower recorded task wall time. Fleet binary native passes outrank direct-only fixture passes, which are explicitly native-pending. Cloud references are common matched historical native fixtures. Context is configured capacity rather than a proof of filled-context accuracy. These historical task candidates are not new production-default qualification.",
                 source="docs/benchmark-score-interpretation.md")
    main["task_candidates"] = tasks
    main["platforms"] = platforms
    details = table("local-delegation-hosts", "Local delegation evidence · all four standalone hosts",
                    ["Task", "Host", "Best recorded route", "Grade", "Wall (s)", "Decode (tok/s)", "Configured context (tokens)", "Qualification status"],
                    host_rows, "Same task ranking independently for each host. Pending reflects absence of a verified completed native result or accepted direct fixture on that host; click a recorded route or grade for exact receipt and actual response where available.",
                    source="docs/benchmark-score-interpretation.md")
    return main, details


def cuda_pilot_telemetry_table():
    rows = []
    for name, model in (("dec20-reasoning-win-a-stock-graphs-off-route.json","Xylolabs stock"),
                        ("dec20-reasoning-win-b-pi-graphs-final-route.json","Xylolabs + PI")):
        relative = "results/architecture-sweep/" + name
        data = read_json(ROOT / relative)
        for level, record in data["levels"].items():
            telemetry = record.get("gpu_telemetry")
            if not telemetry:
                continue
            values = telemetry["ranges"]
            def metric(key):
                return numeric(values[key]["median"]) if key in values else numeric(None)
            link = f'Gen{values["pcie.link.gen.current"]["median"]:g} ×{values["pcie.link.width.current"]["median"]:g}'
            width = f'×{values["pcie.link.width.max"]["median"]:g}'
            rows.append([text(data["host"],href=url(relative)),text(model),text(level.capitalize()),
                         text(telemetry["samples"],sort=telemetry["samples"]),text(link,detail=f"Max supported {width}"),
                         metric("utilization.gpu"),metric("utilization.memory"),metric("memory.free"),metric("clocks.sm"),
                         metric("clocks.mem"),metric("power.draw"),metric("temperature.gpu")])
    return table("cuda-reasoning-telemetry","Measured RTX 3090 load telemetry · matched pilots",
                 ["Host","Configuration","Effort","Telemetry samples","PCIe current link","GPU utilization (%)","Memory controller utilization (%)","Free VRAM (MiB)","Core clock (MHz)","Memory clock (MHz)","Power (W)","Temperature (°C)"],rows,
                 "Actual sampled inference telemetry from pinned graph-default full-CUDA routes. Both hosts negotiated PCIe Gen4 ×8 of a reported ×16 maximum during these loaded runs. Gen4 ×8 has a theoretical approximately 15.75 GB/s per direction before protocol overhead; PCIe bandwidth itself was not measured by these counters. Median GPU utilization and graph-control throughput measurements reflect the respective active workload. Click a host for exact placement, renderer and sampled ranges.",source="results/architecture-sweep/dec20-reasoning-win-b-pi-graphs-final-route.json")


def daily_runtime_progress_table():
    relative="results/architecture-sweep/dec20-daily-runtime-qualification-status.json"
    data=read_json(ROOT/relative)
    rows=[]
    for route in data["rows"]:
        tiers=route.get("tiers",{})
        measured=[numeric(tiers.get(tier,{}).get("median_decode_tok_s"),
            detail=f'{tiers.get(tier,{}).get("count",0)} observed samples' if tier in tiers else None) for tier in ("short","medium","long")]
        panel=route.get("panel_cases_observed")
        rows.append([text(route["host"]),text(route["runtime"],detail=(route.get("runtime_revision") or "")[:12]),
                     text(route.get("fit_target_mib"),sort=route.get("fit_target_mib")),text(route.get("requested_cpu_moe_layers"),sort=route.get("requested_cpu_moe_layers")),
                     text(route["status"].replace("_"," ").capitalize(),detail=route["reason"]),*measured,
                     text(f'{route.get("panel_requested","").capitalize()} · {panel}/{route["panel_cases_attempted"]} responses' if panel is not None else "—"),
                     numeric(route.get("panel_median_generated_decode_tok_s")),text("Yes" if route.get("production_restored") is True else "Unrecorded"),
                     text("Pending")])
    return table("daily-runtime-qualification-progress","Daily runtime qualification · measured and blocked attempts",
                 ["Host","Runtime","Fit target (MiB)","CPU MoE layers","Actual state","Short decode (tok/s)","Medium decode (tok/s)","Long decode (tok/s)","Pilot responses","Pilot generated decode (tok/s)","Production restored","Top-two eligibility"],rows,
                 "Representative stock route qualification uses both systems of each architecture, verified distinct Low and native acceptance. Latest runtime releases are not promoted automatically. The memory guard and CUDA illegal-access attempts recorded here retain actual partial throughput but did not deliver a complete qualification. New same-settings guarded retries, compatible-format baselines and practical whole-stack ranking are tracked under the daily policy.",source=relative)


def runtime_refresh_table():
    relative = "results/architecture-sweep/dec20-reasoning-runtime-refresh.json"
    data = read_json(ROOT / relative)
    extra = read_json(ROOT / "results/architecture-sweep/dec20-reasoning-runtime-refresh-extra.json")
    checked = [(item,data["checked_utc"]) for item in data["runtime_repositories"]] + [(item,extra["checked_utc"]) for item in extra["repositories"]]
    rows = []
    for item, checked_utc in checked:
        changed = item["release_changed"] or item["head_changed"]
        status = text("Updated" if changed else "Current", detail=("Release and branch" if item["release_changed"] and item["head_changed"] else "Release" if item["release_changed"] else "Branch" if item["head_changed"] else "No change"))
        if changed:
            status["rateMarker"] = "Updated"
        rows.append([text(item["repo"],href=item["url"]),text(data["previous_source_checked_utc"]),
                     text(item["previous_release"],detail=(item.get("previous_head") or "")[:12]),
                     text(checked_utc),text(item["current_release"],detail=("Prerelease" if item.get("current_release_prerelease") else "Stable"),href=item.get("current_release_url") or item["url"]),
                     text((item.get("current_head") or "Not recorded")[:12],detail=item.get("head_committed")),status])
    release_count = sum(item["release_changed"] for item,_ in checked)
    head_count = sum(item["head_changed"] for item,_ in checked)
    return table("runtime-refresh","Latest runtime and infrastructure source check",
                 ["Repository","Previous check UTC","Previous release / head","Current check UTC","Latest release","Current branch commit","Update"],rows,
                 f'Authenticated check of {len(rows)} referenced GitHub repositories (runtime and supporting projects) found {release_count} changed releases and {head_count} branch updates. The linked audit includes six current speculative draft references. Release discovery is separate from actual installed and benchmark-qualified versions; active matched pilots finish on their existing immutable runtime, then newer releases receive distinct cohorts.',source=relative)


def cascade_completion_table():
    source = "results/architecture-sweep/dec22-cascade3-32768.json"
    rows = []
    for host in read_json(ROOT / source)["hosts"]:
        for effort, evidence in host["levels"].items():
            for receipt_key in ("control_receipt", "receipt"):
                path = evidence[receipt_key]
                panel = read_json(ROOT / path)
                cases = panel["cases"]
                limit = panel["output_limit"]
                if (len(cases) != 54 or len({(c["test_id"], c["case_id"]) for c in cases}) != 54
                        or not all(c["status"] == "measured" and isinstance(c["passed"], bool) for c in cases)):
                    raise ValueError(f"Incomplete Cascade-3 pilot in {path}")
                score = sum(c["passed"] for c in cases)
                blanks = sum(not c["visible_answer"] for c in cases)
                hits = sum(c["finish_reason"] == "length" for c in cases)
                checks = evidence["comparison"]["extended" if receipt_key == "receipt" else "old_matched"]
                if (score, blanks, hits) != (checks["correct"], checks["blank"], checks["finish_length"]):
                    raise ValueError(f"Case totals differ from the recorded comparison in {path}")
                rows.append([text(panel["host"], href=url(path)), text(effort.capitalize()),
                             text(f"{limit:,}", sort=limit),
                             numeric(100 * score / len(cases), detail=f"{score}/{len(cases)} correct"),
                             text(blanks, sort=blanks), text(hits, sort=hits),
                             numeric(median(c["decode_tok_s"] for c in cases)),
                             numeric(median(c["wall_s"] for c in cases)),
                             numeric(sum(c["wall_s"] for c in cases) / 60)])
    return table("cascade-completion", "Cascade-3 · Does a longer answer budget help?",
                 ["System", "Reasoning", "Output cap (tokens)", "Accuracy (%)", "Blank answers (count)",
                  "Length stops (count)", "Median decode (tok/s)", "Median request (s)", "Total request time (min)"],
                 rows, "With reasoning on, each RTX 3090 recovered 13 previously missed answers and lost two correct answers. "
                 "Sixteen questions still ended without a visible answer. With reasoning off, every question produced text, but accuracy was lower. "
                 "These are the same 54 direct requests at temperature 0. Each correct answer counts once. "
                 "Length stops can include visible text. Decode includes reasoning. Total time sums requests and excludes setup. "
                 "Select a system for individual records. The first sampled seed recovered 7462. See the repeats table for the effect of a different seed and larger budgets.", source=source)



def extended_pilot_table():
    report = "results/architecture-sweep/dec22-extended-routes.json"
    rows = []
    for record in read_json(ROOT / report)["routes"]:
        path = record["receipt"]
        run = read_json(ROOT / path)
        cases = {(case["test_id"], case["case_id"]): case for case in run["cases"]}
        if (len(cases) != 54 or len(run["cases"]) != 54 or run["output_limit"] != 32768 or
            run["timeout_s"] != 3600 or run["host"] != record["host"] or
            any(type(c.get("passed")) is not bool or c["status"] != "measured" for c in cases.values())):
            raise ValueError(f"Unexpected extended pilot in {path}")
        hits = sum(c["passed"] for c in cases.values())
        blanks = [k for k, c in cases.items() if not c["visible_answer"]]
        stops = sum(c["hit_output_limit"] for c in cases.values())
        code = [c["passed"] for k, c in cases.items() if k[0] == "humaneval-plus"]
        wall = sum(c["wall_s"] for c in cases.values())
        if (hits, len(blanks), stops, len(code), sum(code)) != (
            record["passed"], record["blank"], record["cap"], 4, record["code_passed"]):
            raise ValueError(f"Totals differ from the extended report for {path}")
        replay = record.get("simulation")
        if replay:
            ctrl = read_json(ROOT / replay["fallback_receipt"])
            if ctrl["reasoning_requested"] != "off" or any(ctrl[k] != run[k] for k in (
                    "host", "model_revision", "runtime_revision", "output_limit", "timeout_s", "panel_sha256", "context_tokens")):
                raise ValueError(f"Mismatch for the blank retry in {path}")
            control = {(x["test_id"], x["case_id"]): x for x in ctrl["cases"]}
            if cases.keys() != control.keys() or sum((control[k] if k in blanks else c)["passed"]
                    for k, c in cases.items()) != replay["correct"]:
                raise ValueError(f"Unexpected retry outcome in {path}")
        rows.append([text(run["host"]), text(record["route"], href=url(path), detail=run["runtime"]),
                     numeric(100 * hits / 54, detail=f"{hits}/54 correct"),
                     text(f"{sum(code)}/4", sort=sum(code)), text(len(blanks), sort=len(blanks)), text(stops, sort=stops),
                     numeric(median(c["decode_tok_s"] for c in cases.values())),
                     numeric(median(c["wall_s"] for c in cases.values())), numeric(wall / 60),
                     text(f'{sum(c["output_tokens"] for c in cases.values()):,}', sort=sum(c["output_tokens"] for c in cases.values())),
                     numeric(median(c["first_visible_s"] for c in cases.values() if c["visible_answer"]) if len(blanks) < 54 else None),
                     text(f'{replay["correct"]}/54', sort=replay["correct"],
                          detail=f'+{replay["extra_s"]:.1f} s for {len(blanks)} retries') if replay else text("—", sort=None)])
    return table("extended-pilot", "54 questions · Accuracy, time and unanswered cases",
                 ["System", "Model and reasoning", "Accuracy (%)", "HumanEval+ (passed / 4)", "Blanks (count)",
                  "At limit (count)", "Median decode (tok/s)", "Median request (s)", "Full pilot (min)", "Total generated (tokens)", "Median first visible (s)", "Simulated Off retry (correct / 54)"],
                 rows, "One point per correct answer. Each request allowed 32,768 generated tokens and 3,600 seconds. "
                 "Generation includes reasoning. First visible timing excludes blanks. Total time sums request durations. Compare settings on the same system. "
                 "The final column estimates a retry with reasoning Off only when the first answer was blank. "
                 "It uses saved responses and excludes switching time. Select a model for the evidence and grading notes.", source=report)



def native_qwen4_checks():
    report = "results/architecture-sweep/dec22-qwen4-mac-native.json"
    rows = []
    for host in read_json(ROOT / report)["hosts"]:
        for trial in host["trials"]:
            if trial["case"] not in ("inventory", "dependency-stages"):
                continue
            calls = trial["calls"]
            if not host["production_restored"] or any(
                    call["available_output"] != 32768 or call["rendered_effort"] != "low" for call in calls):
                raise ValueError("Invalid native context or effort")
            rows.append([text(host["host"], href=url(report)), text("Inventory" if trial["case"] == "inventory" else "Dependency stages"),
                         text("Pass" if host["structured_tool_round_trip"] else "Fail"),
                         text("Pass" if trial["independent_acceptance"] else "Fail"),
                         text({True: "Verified", False: "Failed", None: "Not required"}[trial["delegation_verified"]]),
                         text(trial["counts"]["parent"]), text(trial["counts"]["child"]),
                         text(trial["output_tokens"]), text(trial["reasoning_tokens"]),
                         numeric(trial["median_decode_tok_s"]), numeric(trial["wall_s"])])
    return table("qwen4-native-32k", "Qwen4 · Coding and delegation with Hermes",
                 ["System", "Coding task", "Tool check", "Independent tests", "Delegation", "Parent calls (count)",
                  "Child calls (count)", "Generated (tokens)", "Reasoning (tokens)", "Median decode (tok/s)", "Task time (s)"],
                 rows, "Both Macs used Splash 1.9.1, DFlash 2 and Low reasoning. Each request had room for 32,768 generated tokens. "
                 "A separate tool round trip preceded both tasks on each host. Dependency stages required a verified child call. "
                 "Passing required a clean exit, unchanged test files, and passing visible and independent tests. "
                 "Median decode covers the task’s provider calls. Task time includes tool use. These two tasks differ from the seven-workflow suite.", source=report)


def december_runtime_tables():
    folder = "results/architecture-sweep/dec23-standalone/"
    splash = folder + "splash-1375.json"
    win = folder + "windows.json"
    glimmer = read_json(ROOT / splash)
    win_data = read_json(ROOT / win)
    cases = read_json(ROOT / folder / "windows-cases.json")["panels"]
    windows, apple, timing, reuse = [], [], [], []
    labels = {"hybrid-512": "qwen4_fast · 512 reserve", "unsloth-mix": "Unsloth b13559-mix",
              "llamAmpere-0.9.2.4": "llamAmpere 0.9.2.4",
              "seppia-0.8.3": "Seppia 0.8.3", "ninfer-0.27.0": "NInfer 0.27.0"}
    case_map = {p["receipt_sha256"]: p for p in cases}
    if len(case_map) != len(win_data["panels"]) or len(cases) != len(case_map):
        raise ValueError("Missing or duplicate 3090 panel")
    for p in win_data["panels"]:
        s = p["summary"]
        item = case_map[p["receipt_sha256"]]
        q = item["questions"]
        if (not all(p[k] == item[k] for k in ("configuration", "host", "effort"))
                or p["effort"] != p["verified_effort"] or s["n"] != 54 or len(q) != 54
                or sum(r["passed"] for r in q) != s["correct"] or s["code_scored"] != 4
                or s["provider_blocked"] or s["grader_unresolved"]):
            raise ValueError("Inconsistent 3090 trial")
        windows.append([text(p["host"], href=url(folder+"windows-cases.json")), text(labels[p["configuration"]]),
                        text(p["effort"].title()), text(f'{s["correct"]}/54', sort=s["correct"],
                        detail=f'Strict {s["strict_correct"]}/54 · Code {s["code_correct"]}/4'),
                        numeric(s["sustained_decode_tok_s"]), numeric(s["median_decode_tok_s"]),
                        numeric(s["median_first_visible_s"]), numeric(s["summed_requests_s"]/60),
                        text(s["blank"], sort=s["blank"]), text(s["limit"], sort=s["limit"])])
    build = {"stable":"1.9.1", "off":"PR disabled", "on":"PR enabled"}
    for h in glimmer["hosts"]:
        for p in h["pilot"]:
            rate = p["medians"]
            native = {r["case"]: r for r in h["native"] if r["arm"] == p["arm"]}
            if (len(native) != 4 or p["responses"] != 54 or p["correct"] > p["graded"]
                    or not all(r["verified"] and r["passed"] for r in native.values())):
                raise ValueError("Glimmer evidence changed")
            apple.append([text(h["host"], href=url(folder+"splash-1375-samples.json")), text(build[p["arm"]]),
                          text(f'{p["correct"]}/{p["graded"]}', sort=p["correct"]/p["graded"]),
                          text(f'{p["visible"]}/54', sort=p["visible"]), numeric(rate["decode_tok_s"]),
                          numeric(rate["first_visible_s"]), numeric(native["inventory"]["wall_s"]),
                          numeric(native["dependency-stages"]["wall_s"])])
        for tier in sorted({r["tier"] for r in h["speed"]}):
            for cycle in ("fresh", "repeat"):
                arms = {r["arm"]: r for r in h["speed"] if (r["tier"],r["cycle"]) == (tier,cycle)}
                if not arms:
                    continue
                if any(r["n"] != 3 or r["exact"] != 3 or r["hits"] != 18 for r in arms.values()):
                    raise ValueError("Recheck prompt matching and six-code retrieval")
                if len({r["median"]["input_tokens"] for r in arms.values()}) != 1:
                    raise ValueError("Different median inputs")
                def value(arm, key):
                    return arms[arm]["median"][key] if arm in arms else None
                off, on = (value(k,"first_visible_s") for k in ("off","on"))
                size = next(iter(arms.values()))["median"]["input_tokens"]
                timing.append([text(h["host"], href=url(folder+"splash-1375-samples.json")),
                               text(f"{size:,}",sort=size),text(cycle.title()),
                               numeric(value("stable","first_visible_s")),numeric(off),numeric(on),
                               numeric(100*(1-on/off) if off and on else None),
                               numeric(value("off","server_decode_tok_s")),numeric(value("on","server_decode_tok_s"))])
    for suffix in ("a","b"):
        path = folder + "tqllm-438-mac-" + suffix + ".json"
        d = read_json(ROOT / path)
        for key,arm in d["speed"]["matched_only"].items():
            if arm["requests"] != sum(r["n"] for r in arm["tiers"].values()):
                raise ValueError("Unmatched request totals")
            for stage,r in arm["tiers"].items():
                reuse.append([text(d["host"],href=url(path)), text("Parent" if key=="base" else "PR 438"),
                              text(stage.title()),text(f'{r["passed"]}/{r["n"]}',sort=r["passed"]/r["n"]),
                              numeric(r["median_ttft_s"]),numeric(r["median_wall_s"]),numeric(r["median_decode_tok_s"]),
                              text(f'{r["median_input_tokens"]:,}',sort=r["median_input_tokens"]),
                              text(f'{r["median_cached"]:,}',sort=r["median_cached"])])
    return [
        table("glimmer-wait","Glimmer · Time to first visible answer",
              ["System","Input (tokens)","Prompt","Stable (s)","PR disabled (s)","PR enabled (s)","Time saved vs disabled (%)",
               "Disabled decode (tok/s)","Enabled decode (tok/s)"],timing,
              "Low reasoning. Median of three loaded-server prompts per cell. Fresh starts without a cached prefix. Repeat immediately reuses the prompt. All three replies in each reported cell returned six ordered codes. A dash means no complete measurement. Compare PR enabled against disabled to isolate INT8 prefill. Negative savings mean a longer wait.",source=splash),
        table("glimmer-compact","Glimmer · Pilot scores and Hermes tasks",
              ["System","Splash build","Correct / graded","Visible / trials","Median decode (tok/s)","First visible (s)","Hermes coding (s)","Hermes delegation (s)"],apple,
              "Glimmer 1.5 30B with DFlash2 at Low, 65,536 tokens. Each accepted answer earns one point. The denominator counts graded cases only. Pilot times are medians. Each native task ran once and passed independent checks, so its duration is illustrative. The PR setting changes prefill, not reasoning.",source=splash),
        table("qwen4-cuda-update","Qwen4 · RTX 3090 runtime checks",
              ["System","Runtime","Reasoning","Correct (/54)","Sustained decode (tok/s)","Median decode (tok/s)",
               "First visible (s)","Total time (min)","Blanks (count)","Cutoffs (count)"], windows,
              "Each accepted direct answer earns one point, including four isolated code checks. Strict scores require the requested format. Sustained decode divides total output tokens by estimated decode time. Median first visible excludes empty answers. Reasoning counts toward speed. Checkpoint formats, cache and placements differ. Medium maps to High on llamAmpere, Seppia A and NInfer. Unsloth A rejected Medium. B stopped on Unsloth Off (CUDA failure) and Seppia Low (VRAM reserve). Partial runs have no score. See source for counters and interrupted runs.",source=win),
        table("qwen4-turn-reuse","Qwen4 · Reusing a conversation prefix",
              ["System","tqLLM","Prompt","Passed / trials","First token (s)","Wall time (s)","Decode (tok/s)","Input (tokens)","Cached (tokens)"],reuse,
              "Matched synthetic conversation turns with fixed history, reasoning Off and 512 generated tokens. Each response must parse and match all requested records. Times and token counts are medians. First token measures generation onset. An edited prompt changes an earlier message. The separate 54-question Low pilot uses a larger output allowance.",source=folder+"tqllm-438-mac-a.json")]


def seppia_dec25(path, method):
    """Three frozen Windows B pilots, one native Hermes suite and placement evidence."""
    from math import isclose

    def require(value):
        if not value:
            raise ValueError("Seppia 0.8.4 evidence mismatch")

    def count(n, **extra):
        return text(f"{n:,}", sort=n, **extra)

    def rate(rows):
        return sum(row["output_tokens"] for row in rows) / sum(
            row["output_tokens"] / row["decode_tok_s"] for row in rows)

    batch = read_json(ROOT / path)["windows"]
    direct = batch["direct"]
    route, = direct["routes"]
    native, = batch["native"]["routes"]
    host = route["host"]
    require(host == native["host"] == "Windows 3090 B")
    require(route["route_fingerprint"] == native["route_fingerprint"])
    require(route["renderer_alias"] == {"medium": "high"})
    require((direct["context_tokens"], direct["temperature"], direct["output_limit"], direct["timeout_s"]) ==
            (64000, 0, 32768, 3600))
    require(route["restored"] and route["listener_closed"] and native["preflight"])
    require(len(batch["cases"]["panels"]) == len(direct["panels"]) == 3)
    by_digest = {p["receipt_sha256"]: p for p in batch["cases"]["panels"]}
    require(len(by_digest) == 3)
    series, pilots, tasks, cases = {}, [], [], []
    for panel in direct["panels"]:
        level = panel["effort"]
        group = by_digest.pop(panel["receipt_sha256"])
        require(group["host"] == panel["host"] == host)
        require(group["effort"] == panel["verified_effort"] == level)
        values, stats = group["questions"], panel["summary"]
        require(len(values) == stats["n"] == 54)
        require([v["ordinal"] for v in values] == list(range(1, 55)))
        require(sum(v["passed"] for v in values) == stats["correct"])
        require(sum(v["passed"] if v["strict_passed"] is None else v["strict_passed"] for v in values)
                == stats["strict_correct"])
        code = [v for v in values if v["test_id"] == "humaneval-plus"]
        require(len(code) == 4 and sum(v["passed"] for v in code) == stats["code_correct"])
        require(sum(not v["visible_answer"] for v in values) == stats["blank"])
        require(sum(v["hit_output_limit"] for v in values) == stats["limit"])
        require(sum(bool(v["visible_repetition"]) for v in values) == stats["repetition_count"])
        for metric in ("output_tokens", "reported_reasoning_tokens"):
            require(sum(v[metric] for v in values) == stats[metric])
        require(isclose(sum(v["wall_s"] for v in values), stats["summed_requests_s"]))
        uncapped = [v for v in values if not v["hit_output_limit"]]
        require(len(uncapped) == stats["uncapped_subset_n"])
        require(isclose(rate(values), stats["sustained_decode_tok_s"]))
        require(isclose(rate(uncapped), stats["uncapped_subset_decode_tok_s"]))
        require(isclose(stats["output_tokens"] / stats["summed_requests_s"], stats["output_per_request_wall_tok_s"]))
        warn = "Includes a repeated, incorrect response" if stats["repetition_count"] else None
        pilots.append([
            text(host, href=url(path)), text(level.title(), detail="Dry renderer checked"),
            count(stats["correct"]), numeric(stats["summed_requests_s"] / 60),
            count(stats["code_correct"]), count(stats["strict_correct"]), count(stats["limit"]), count(stats["blank"]),
            numeric(stats["sustained_decode_tok_s"], detail=warn),
            numeric(stats["uncapped_subset_decode_tok_s"], detail=f'{len(uncapped)} responses'),
            numeric(stats["median_decode_tok_s"]), numeric(stats["output_per_request_wall_tok_s"]),
            numeric(stats["median_first_token_s"]), numeric(stats["median_first_visible_s"]),
            count(stats["reported_reasoning_tokens"]), count(stats["output_tokens"])])
        series[level] = values
    require(list(series) == ["off", "low", "high"])
    for trio in zip(*series.values()):
        require(len({(v["ordinal"], v["test_id"]) for v in trio}) == 1)
        row = [count(trio[0]["ordinal"]), text(trio[0]["test_id"])]
        for v in trio:
            outcome = "Correct" if v["passed"] else "Miss"
            if v["passed"] and v["strict_passed"] is False:
                outcome += " · extracted"
            if v["hit_output_limit"]:
                outcome += " · capped"
            if v["visible_repetition"]:
                outcome += " · repeated"
            row.append(text(outcome, detail=f'{v["decode_tok_s"]:.2f} tok/s · {v["wall_s"]:.2f} s'))
        cases.append(row)

    names = {"coding": "Coding", "agentic": "Delegation", "websearch": "Offline search",
             "troubleshooting": "Troubleshooting", "image_generation": "SVG illustration",
             "dashboards": "Interactive dashboard", "object_design": "Printable object"}
    summary = native["summary"]
    require(len(native["tasks"]) == 7 and set(names) == {t["category"] for t in native["tasks"]})
    require(sum(t["grade"] for t in native["tasks"]) == summary["points_observed"])
    require(isclose(sum(t["decode_tokens"] for t in native["tasks"]) /
                    sum(t["decode_s"] for t in native["tasks"]), summary["pooled_provider_decode_tok_s"]))
    for task in native["tasks"]:
        wire = task["wire"]
        require(task["status"] == "complete" and wire["http_ok"])
        require(wire["requests"] == wire["explicit_low_count"] and wire["rendered_low_count"] is None)
        require(sum(c["max_points"] for c in task["rubric"]) == 100)
        require(all(c["verified"] for c in task["rubric"]))
        require(sum(c["points"] for c in task["rubric"]) == task["grade"])
        require(isclose(task["decode_tokens"] / task["decode_s"], task["decode_tok_s"]))
        deductions = [c["name"] for c in task["rubric"] if c["points"] < c["max_points"]]
        checks = [f'{c["points"]:g}/{c["max_points"]:g} · {c["name"]}' for c in task["rubric"]]
        detail = "Reduced output room" if wire["reduced_reserve_requests"] else None
        tasks.append([
            text(names[task["category"]]), text(host), text("Low", detail="Requested"),
            numeric(task["grade"]), text(" · ".join(deductions) or "All checks passed", checks=checks),
            numeric(task["wall_s"]), numeric(task["decode_tok_s"], detail=detail),
            count(wire["requests"]), count(wire["reduced_reserve_requests"]), count(task["tool_errors"]),
            count(task["reasoning_tokens"]), count(wire["measured_output_tokens"])])
    place = route["placement"]
    require(place["mode"] == "GPU and RAM" and place["expert_slots_at_commit"] < place["expert_slots_total"])
    placements = []
    for arm, measured, note in [
        ("GPU only", False, "Embeddings, PLE and expert backing used host memory"),
        ("GPU + RAM", True, "Pinned host experts with a GPU cache"),
        ("GPU + RAM + SSD", False, "No physical SSD expert reads verified"),
        ("CPU only", False, "GPU kernels active throughout the measured run")]:
        cells = [count(place["vram_budget_gib"]), count(place["free_at_load_mib"]),
                 count(place["expert_slots_at_commit"]), numeric(place["pinned_expert_backing_gib"]),
                 numeric(place["pinned_ple_gib"])] if measured else [numeric(None) for _ in range(5)]
        placements.append([text(host), text(arm), text("Measured" if measured else "Unverified"), text(note), *cells])
    return [
        table("seppia-084-effort", "Qwen4 · Seppia 0.8.4 on RTX 3090 B",
              ["System", "Reasoning", "Correct (/54)", "Request time (min)", "Code (/4)", "Strict + code (/54)",
               "Capped (/54)", "Blank (/54)", "Sustained (tok/s)", "Excluding caps (tok/s)",
               "Median decode (tok/s)", "Output / elapsed (tok/s)", "First token (s)", "First visible (s)",
               "Reasoning (tokens)", "Generated (tokens)"], pilots,
              "One point per correct answer. Low and High solved the same 48 cases. Low used 52 fewer seconds. High’s 503.01 tok/s includes a wrong answer that repeated to the limit. Excluding capped requests gives 451.14 tok/s on High and 457.75 on Low. All grades retain all 54 cases. Medium rendered as High. First-token times are medians.", source=method),
        table("seppia-084-hermes", "Seppia 0.8.4 · native Hermes workflows",
              ["Task", "System", "Reasoning", "Points (/100)", "Grading checks", "Wall (s)", "Decode (tok/s)",
               "Calls", "Reduced reserve (calls)", "Tool errors", "Reasoning (tokens)", "Generated (tokens)"], tasks,
              "Open each task’s checks for the rubric. Low was requested in every call. Only the default template was verified. The final nine illustration calls had less than the full reply allowance. Their score stands, but their speed is unsuitable for a full-budget comparison. Tool errors include recovered attempts.", source=method),
        table("seppia-084-cases", "Seppia 0.8.4 · outcomes by question",
              ["Case", "Dataset", "Off", "Low", "High"], cases,
              "Extracted means the answer was correct after parsing but missed the strict format. Capped means the reply reached 32,768 tokens. Repeated marks visible text flagged after the run. Rates are provider decode and times cover the request.", source=method),
        table("seppia-084-placement", "Seppia 0.8.4 · memory placement",
              ["System", "Placement", "Status", "Evidence", "VRAM budget (GiB)", "Free at load (MiB)",
               "GPU cache slots (/10,240)", "Host experts (GiB)", "Host PLE (GiB)"], placements,
              "The cache held space for 9,922 routed experts. All 40 layers had expert backing in host RAM. Unverified placements have no speed measurement on this build.", source=method)]


def splash_pilot_tables(data, path, method, *, updated=False, fixed_control=False, mac_b_193=False):
    """Validate effort, timing and native evidence for each independently served Mac."""
    prefix = "splash-192-effort" if updated else "splash-effort"
    caption = "Splash 1.9.2 · " if updated else ""
    setup = ("oMLX 0.8.9 and Splash 1.9.2 with DFlash2. A fixed 13 GiB expert cache shared a 21 GiB budget." if updated
             else "oMLX 0.8.9, Splash 1.9.1 and DFlash2 with 21 GiB for experts.")
    native_note = ("All twelve tasks passed with 61 uncached model calls." if updated else
                   "The first attempt counts. Mac B passed both tasks in a separate, unscored High diagnostic.")
    if fixed_control:
        if not updated:
            raise ValueError("The fixed-cache control requires the same checks as 1.9.2")
        prefix = "splash-191-fixed"
        caption = "Splash 1.9.1 · 13 GiB · "
        setup = "oMLX 0.8.9 and Splash 1.9.1 with DFlash2. A fixed 13 GiB expert cache shared a 21 GiB budget."
        native_note = "The two tasks ran separately from the direct pilot. The first attempt counts."
    hosts = ("Mac A", "Mac B")
    if mac_b_193:
        if not updated or fixed_control:
            raise ValueError("Expected one fully checked Splash 1.9.3 host")
        hosts = ("Mac B",)
        prefix = "splash-193-effort"
        caption = "Mac B · Splash 1.9.3 · "
        setup = "oMLX 0.8.9 and DFlash2 used a 13 GiB expert cache within a 21 GiB budget."
        native_note = "Each effort has two separately graded Hermes tasks. The first attempt counts."
    runs = data["runs"]
    names = {"mmlu-pro": "MMLU-Pro", "arc-challenge": "ARC Challenge", "aime-2024": "AIME 2024",
             "gsm8k": "GSM8K", "math-500-integer": "MATH-500 · integer", "ifeval-strict-subset": "IFEval · subset",
             "humaneval-plus": "HumanEval+"}
    order = [(c["test_id"], c["case_id"]) for c in runs[0]["direct"]["cases"]]
    groups = list(dict.fromkeys(test for test, _ in order))
    modes = data["efforts"]
    if (modes not in (["off","low"], ["off","low","high"]) or len(set(order)) != 54 or set(groups) != set(names)
        or [(r["host"],r["reasoning"]) for r in runs] != [(h,m) for h in hosts for m in modes]):
        raise ValueError("Unexpected Qwen4 effort coverage")
    pilots, task_rows, details, sections = [], [], [], []
    def count(n):
        return text(n, sort=n)
    def seconds(n):
        return text(f"{n:.3f}", sort=n) if n is not None else numeric(None)
    def total(cases, key):
        values = [c.get(key) for c in cases]
        return count(sum(values)) if None not in values else numeric(None)
    keys = ("model_revision","draft_revision","splash_revision","runtime_revision","panel_sha256","guard","cohort",
            "expert_budget_gib","context_tokens","output_limit","temperature","timeout_s")
    reference = next(r for r in runs if r["reasoning"] == "off")["renderer_sha256"]
    for r in runs:
        host, level = r["host"], r["reasoning"].title()
        d, n = r["direct"], r["native"]
        cases = d["cases"]
        if (not r["restored"] or not d["engine_effort_verified"] or d["uncached_verified"] != 54
            or [(c["test_id"], c["case_id"]) for c in cases] != order
            or any(r[k] != runs[0][k] for k in keys) or d["correct"] != sum(c["passed"] is True for c in cases)
            or d["cap_hits"] != sum(bool(c.get("hit_output_limit")) for c in cases)
            or ((updated or level != "Low") and r["renderer_sha256"] != reference)
            or (updated and (r["fixed_expert_cache_gib"] != 13 or not n["fully_verified"] or
                             n["uncached"] != n["engine_calls"] or n["completed"] != 2))
            or any(v["medium"] != v["high"] or len(set(v.values())) != 4 for v in reference.values())):
            raise ValueError("Unverified effort or inconsistent pilot")
        source = "Dec 28" if mac_b_193 else "Dec 26" if fixed_control else "Dec 24 control" if not updated and level == "Low" else "Dec 25"
        pilots.append([text(host, href=url(path), detail=source), text(level, detail="Engine none" if level=="Off" else "Engine "+level),
                       count(d["correct"]), numeric(d["sum_request_s"]/60), count(d["code_passes"]),
                       count(d["strict_non_code"]), count(d["empty"]), count(d["cap_hits"]),
                       numeric(d["median_decode_tok_s"]), seconds(d["median_first_generated_s"]), seconds(d["median_first_visible_s"]),
                       total(cases, "output_tokens"), total(cases, "reported_reasoning_tokens")])
        for name, label in (("delegation","Delegation"),("code_repair","Code repair")):
            if not updated and host == "Mac B" and level == "High":
                cut = data["native_cut"]
                recovery = data["native_diagnostic"]
                if not (cut["stock_guard_triggered"] and n["completed"] == 1 and
                        n["status"] == "blocked" and not n["passed"] and not cut["child_attempted"] and
                        not cut["code_repair_attempted"] and not recovery["count_in_scores"]):
                    raise ValueError("Inconsistent High interruption evidence")
                if name == "code_repair":
                    if name in n["cases"]:
                        raise ValueError("Unexpected code attempt")
                    task_rows.append([text(host, href=url(path)), text(level), text(label),
                                      text("Not run", detail="Delegation stopped the original run.")] +
                                     [numeric(None) for _ in range(7)])
                else:
                    interrupted = n["cases"][name]
                    task_rows.append([text(host, href=url(path)), text(level), text(label),
                                      text("Failed", detail="Hermes stopped repetitive reasoning before the child call."),
                                      numeric(interrupted["wall_s"]), numeric(None), numeric(None),
                                      count(interrupted["parent_calls"]), count(interrupted["child_calls"]),
                                      numeric(None), numeric(None)])
                continue
            t = n["cases"][name]
            verified = n["fully_verified"] and t["provider_verified"]
            outcome = ("Pass" if t["passed"] else "Fail") if verified else "Effort unverified"
            task_rows.append([text(host, href=url(path)), text(level), text(label), text(outcome),
                              numeric(t["wall_s"]),numeric(t.get("decode_tok_s")),numeric(t.get("e2e_tok_s")),
                              count(t["parent_calls"]),count(t["child_calls"]),count(t["output_tokens"]),numeric(t.get("reasoning_tokens"))])
        sections.append([text(host),text(level)] + [
            count(sum(c["passed"] is True for c in cases if c["test_id"] == group)) for group in groups])
    for i,(test,name) in enumerate(order):
        row = [text(names[test]),text(name)]
        for run in runs:
            c = run["direct"]["cases"][i]
            mark = ("Pass" if c["passed"] else "Cap" if c["hit_output_limit"] else "Blank" if not c["visible_answer"] else "Miss")
            grade = "Isolated tests" if test == "humaneval-plus" else ("Strict pass" if c["strict_passed"] else "Strict miss")
            speed = f" · {c['decode_tok_s']:.2f} tok/s" if c.get("decode_tok_s") is not None else ""
            row.append(text(mark, sort=int(c["passed"] is True), detail=grade+f" · {c['wall_s']:.2f} s"+speed))
        details.append(row)
    coverage = "High and Medium produced the same model input with and without tools. " + (
        "Only High is counted." if "high" in modes else "The High comparison is pending.")
    return [
        table(prefix,caption + "Qwen4 reasoning on M5 Pro" if updated else "Qwen4 on M5 Pro · what did reasoning change?",
              ["System","Effort","Correct (/54)","Request time (min)","Code (/4)","Strict non-code (/50)","Blank (/54)","At limit (/54)",
               "Median decode (tok/s)","First generated (s)","First visible (s)","Generated (tokens)","Reasoning (tokens)"], pilots,
              setup + " One point per correct answer. Blank responses count as misses. Time includes unsuccessful calls. First-token columns show medians over recorded observations. "+coverage,source=method),
        table(prefix + "-tasks",caption + "Hermes · delegated reads and code repair by effort",
              ["System","Effort","Task","Result","Wall (s)","Decode (tok/s)","End to end (tok/s)","Parent calls (count)","Child calls (count)","Output (tokens)","Reasoning (tokens)"],task_rows,
              native_note + " Delegation requires a child call and the correct final reply. Code repair requires an edit, unchanged fixtures and both visible and independent tests passing. End to end includes tool time.",source=method),
        table(prefix + "-subsets",caption + "Correct answers by question set",
              ["System","Effort"]+[f"{names[k]} (/{sum(test==k for test,_ in order)})" for k in groups],sections,
              "One point per item. These are the selected pilot problems, so each denominator is the number tested here. The counts cannot be interpreted as full benchmark results or human ratings.",source=method),
        table(prefix + "-cases",caption + "Qwen4 · compare all 54 case grades",
              ["Question set","Case ID"]+[r["host"]+" · "+r["reasoning"].title() for r in runs],details,
              "Pass uses the accepted numeric or option answer, instruction checks, or isolated code tests. Strict checks include formatting. Cap indicates the output limit. Each cell includes elapsed time and decode when available.",source=method)]

def splash_effort_tables():
    path = "results/architecture-sweep/dec25-splash-effort.json"
    method = "docs/dec25-splash-effort.md"
    data = read_json(ROOT / path)
    def count(n):
        return text(n, sort=n)
    def seconds(n):
        return text(f"{n:.3f}", sort=n) if n is not None else numeric(None)
    import statistics
    win = data["seppia_probe"]
    if (win["host"] != "Windows 3090 B" or win["output_tokens"] != 128 or win["repeats"] != 3
        or win["reasoning"] != "Off" or win["placement"]["mode"] != "GPU and RAM"):
        raise ValueError("Wrong Seppia probe setup")
    speed = []
    for tier in ("short","medium","long"):
        run = win["workloads"][tier]
        samples, m = run["samples"], run["medians"]
        if (len(samples) != 3 or any(t["cached_prompt_tokens"] or t["completion_tokens"] != 128 for t in samples)
            or any(statistics.median(t[k] for t in samples) != v for k,v in m.items())):
            raise ValueError("Seppia sample or median mismatch")
        speed.append([text(win["host"], href=url(path)),text("Off",detail="Renderer checked"),count(m["prompt_tokens"]),
                      count(len(samples)),numeric(m["prefill_tokens_per_second"]),numeric(m["decode_tokens_per_second"]),
                      seconds(m["first_token_seconds"]),seconds(m["request_seconds"])])
    comparison = []
    updated = data["seppia_085_probe"]
    for route, version in [(win, "0.8.4"), (updated, "0.8.5")]:
        if (route["host"] != win["host"] or route["output_tokens"] != 128 or
            route["placement"]["vram_budget_gib"] != 20 or not route["recall"]["passed"] or
            any(route[k] != win[k] for k in ["model_revision","draft_revision","seed","quant",
                                               "draft_tokens","reasoning","context_tokens","fixture_sha256"])):
            raise ValueError("Inconsistent probe configuration")
        for tier in ("short","medium","long"):
            run = route["workloads"][tier]
            samples, m = run["samples"], run["medians"]
            if (len(samples) != 3 or any(t["cached_prompt_tokens"] or t["completion_tokens"] != 128 for t in samples)
                or any(statistics.median(t[k] for t in samples) != v for k,v in m.items())):
                raise ValueError("Probe sample mismatch")
            comparison.append([text(route["host"], href=url(path)), text(version), text("Off"),
                               count(m["prompt_tokens"]), count(route["placement"]["expert_slots_at_commit"]),
                               numeric(m["decode_tokens_per_second"]),seconds(m["first_token_seconds"]),
                               seconds(m["request_seconds"])])
    return [
        *seppia_dec25(path, method),
        table("seppia-builds", "Qwen4 · Seppia short code probes by release",
              ["System","Seppia","Reasoning","Input (tokens)","Expert slots (/10,240)","Decode (tok/s)",
               "First token (s)","Request (s)"], comparison,
              "Median of three fresh 128-token replies per tier. The same 20 GiB GPU budget held fewer experts in 0.8.5. Both runs also used host RAM. Treat these as short configuration checks, separate from the 54 scored answers.", source=method),
        table("seppia-084-probes","RTX 3090 · Seppia 0.8.4 short code continuations",
              ["System","Effort","Median input (tokens)","Repeats (count)","Prompt (tok/s)","Decode (tok/s)","First token (s)","Request (s)"],speed,
              "Median of three direct 128-token probes per tier. Qwen4 UD-IQ4_XS and DFlash2 used a 20 GiB GPU budget plus host memory. Zero cached prompt tokens. Speed alone cannot establish coding quality or sustained Hermes throughput.",source=method),
        *splash_pilot_tables(data, path, method)]


def evening_rollup(data, path, method):
    """Compare same-host Low pilots. The other runtime and memory controls stay visible."""
    prior_path = "results/architecture-sweep/dec25-splash-effort.json"
    old = read_json(ROOT / prior_path)
    versions, probes = [], []

    def integer(v):
        return text(v, sort=v)

    def add(host, runtime, src, note, cases):
        if len(cases) != 54 or not all(c["decode_tok_s"] is not None for c in cases):
            raise ValueError("Incomplete Low run")
        elapsed = sum(c["wall_s"] for c in cases)
        blanks = [c for c in cases if not c["visible_answer"]]
        shown = [c["first_visible_s"] for c in cases if c["visible_answer"]]
        versions.append([
            text(host), text(runtime, href=url(src), detail=note),
            integer(sum(c["passed"] is True for c in cases)),
            integer(sum(c["passed"] is True and c["test_id"] == "humaneval-plus" for c in cases)),
            numeric(elapsed / 60), numeric(median(c["decode_tok_s"] for c in cases)),
            numeric(median(shown)), integer(len(blanks)),
            numeric(100 * sum(c["wall_s"] for c in blanks) / elapsed),
            integer(sum(c["hit_output_limit"] for c in cases))
        ])

    for host in ("Mac A", "Mac B"):
        for d, label, src, note in ((old, "Splash 1.9.1", prior_path, "Automatic allocation"),
                                    (data, "Splash 1.9.2", path, "13 GiB expert cache")):
            run, = [r for r in d["runs"] if r["host"] == host and r["reasoning"] == "low"]
            add(host, label, src, note, run["direct"]["cases"])
    for d, label, src, note in ((old, "Seppia 0.8.4", prior_path, "9,922 GPU expert slots"),
                                (data, "Seppia 0.8.5", path, "9,842 GPU expert slots")):
        run, = [r for r in d["windows"]["cases"]["panels"] if r["effort"] == "low"]
        add(run["host"], label, src, note, run["questions"])

    for group, run in zip(data["edit_probes"]["groups"], data["runs"], strict=True):
        samples = group["probes"]
        if (len(samples) != 3 or group["verified_uncached"] != 3 or
            any(group[k] != run[k] for k in ("host", "reasoning")) or
            group["exact"] != sum(s["exact"] for s in samples) or
            any({k: v for k, v in sample.items() if k != "variant"} != original
                for sample, original in zip(samples, run["edits"], strict=True))):
            raise ValueError("Inconsistent edit evidence")
        probes.append([text(group["host"], href=url(path)), text(group["reasoning"].title()),
                       integer(group["exact"]), *[numeric(median(s[k] for s in samples)) for k in
                       ("input_tokens", "output_tokens", "first_token_s", "first_visible_s", "decode_tok_s", "wall_s")]])
    return [
        table("qwen4-low-versions", "Qwen4 · Low reasoning before and after each update",
              ["System","Configuration","Correct (/54)","Code (/4)","Total (min)","Median decode (tok/s)",
               "Median first visible (s)","Blank (/54)","Time on blanks (%)","At limit (/54)"], versions,
              "One point per correct answer. Total time covers all 54 requests. Only visible answers contribute to first visible time. A capped reply can still contain text. Compare within one system because the engines, formats and clocks differ. The memory layout also changed with each update.", source=method),
        table("splash-192-edits", "Splash 1.9.2 · short code edits",
              ["System","Effort","Exact (/3)","Input (tokens)","Output (tokens)","First token (s)","First visible (s)","Decode (tok/s)","Wall (s)"], probes,
              "Each of three variants renames a prefix in 18 definitions. Exact output after trimming outer whitespace earns one point. Medians cover three direct requests with a warm engine and zero cached tokens. These edits do not include Hermes tools.", source=method)
    ]


def seppia_085_dec25(path, method):
    """Frozen 0.8.5 evidence and comparable 0.8.4 controls for Windows B."""
    from math import isclose

    def require(condition):
        if not condition:
            raise ValueError("Seppia 0.8.5 evidence mismatch")

    def count(number, **extra):
        return text(f"{number:,}", sort=number, **extra)

    def pooled(rows):
        return sum(x["output_tokens"] for x in rows) / sum(x["output_tokens"] / x["decode_tok_s"] for x in rows)

    batch = read_json(ROOT / path)["windows"]
    control_path = "results/architecture-sweep/dec25-splash-effort.json"
    before = read_json(ROOT / control_path)["windows"]
    prev = {p["effort"]: p for p in before["direct"]["panels"]}
    direct, diagnostic = batch["direct"], batch["coding_diagnostic"]
    route, = direct["routes"]
    reference, = before["direct"]["routes"]
    native, = batch["native"]["routes"]
    old_native, = before["native"]["routes"]
    host = route["host"]
    require(host == native["host"] == reference["host"] == "Windows 3090 B")
    require(route["route_fingerprint"] == native["route_fingerprint"])
    require(route["renderer_alias"] == {"medium": "high"})
    require(native["hermes_revision"] == old_native["hermes_revision"])
    for key in ("model_sha256", "draft_sha256", "draft_tokens", "kv", "context_tokens"):
        require(route[key] == reference[key])
    for key in ("output_limit", "timeout_s", "temperature", "panel_sha256", "code_grader_sha256"):
        require(direct[key] == before["direct"][key])
    require(route["restored"] and route["listener_closed"] and native["preflight"])
    groups = {entry["receipt_sha256"]: entry for entry in batch["cases"]["panels"]}
    require(len(groups) == len(direct["panels"]) == 3)
    series, pilots, tasks, cases = {}, [], [], []
    for panel in direct["panels"]:
        level, s = panel["effort"], panel["summary"]
        old = prev[level]["summary"]
        group = groups.pop(panel["receipt_sha256"])
        require(group["host"] == panel["host"] == host)
        require(group["effort"] == panel["verified_effort"] == level)
        require(all(prev[level][key] == value for key, value in panel["baseline"].items()))
        values = group["questions"]
        require(len(values) == s["n"] == 54)
        require([v["ordinal"] for v in values] == list(range(1, 55)))
        require(sum(v["passed"] for v in values) == s["correct"])
        require(sum(v["passed"] if v["strict_passed"] is None else v["strict_passed"] for v in values)
                == s["strict_correct"])
        control, = [g["questions"] for g in before["cases"]["panels"] if g["effort"] == level]
        require(len(control) == 54)
        for old_q, v in zip(control, values):
            require(old_q["ordinal"] == v["ordinal"] and old_q["test_id"] == v["test_id"])
            require(old_q["passed"] == v["previous_passed"] and old_q["strict_passed"] == v["previous_strict_passed"])
        require(sum(v["previous_passed"] == v["passed"] for v in values) == s["unchanged_scores"] == 54)
        code = [v for v in values if v["test_id"] == "humaneval-plus"]
        require(len(code) == 4 and sum(v["passed"] for v in code) == s["code_correct"])
        require(sum(not v["visible_answer"] for v in values) == s["blank"])
        require(sum(v["hit_output_limit"] for v in values) == s["limit"])
        require(sum(bool(v["visible_repetition"]) for v in values) == s["repetition_count"] == 0)
        for key in ("output_tokens", "reported_reasoning_tokens"):
            require(sum(v[key] for v in values) == s[key])
        require(isclose(sum(v["wall_s"] for v in values), s["summed_requests_s"]))
        uncapped = [v for v in values if not v["hit_output_limit"]]
        require(len(uncapped) == s["uncapped_subset_n"])
        require(isclose(pooled(values), s["sustained_decode_tok_s"]))
        require(isclose(pooled(uncapped), s["uncapped_subset_decode_tok_s"]))
        require(isclose(s["output_tokens"] / s["summed_requests_s"], s["output_per_request_wall_tok_s"]))
        pilots.append([
            text(host, href=url(path)), text(level.title(), detail="Renderer checked before requests"),
            count(s["correct"]), numeric(s["summed_requests_s"] / 60), count(s["code_correct"]),
            count(s["strict_correct"]), count(s["limit"]), count(s["blank"]),
            numeric(s["sustained_decode_tok_s"]),
            numeric(s["uncapped_subset_decode_tok_s"], detail=f'{len(uncapped)} replies'),
            numeric(s["median_decode_tok_s"]), numeric(s["output_per_request_wall_tok_s"]),
            numeric(s["median_first_token_s"]), numeric(s["median_first_visible_s"]),
            count(s["reported_reasoning_tokens"]), count(s["output_tokens"]),
            count(old["correct"], href=url(control_path)), numeric(old["summed_requests_s"] / 60),
            numeric(old["sustained_decode_tok_s"],
                    detail="Includes repeated text" if old["repetition_count"] else None),
            numeric(old["uncapped_subset_decode_tok_s"]), count(s["answers_unchanged"])])
        series[level] = values
    require(list(series) == ["off", "low", "high"])
    for trio in zip(*series.values()):
        require(len({(v["ordinal"], v["test_id"]) for v in trio}) == 1)
        row = [count(trio[0]["ordinal"]), text(trio[0]["test_id"])]
        for v in trio:
            label = "Correct" if v["passed"] else "Miss"
            if v["passed"] and v["strict_passed"] is False:
                label += " · extracted"
            if v["hit_output_limit"]:
                label += " · capped"
            row.append(text(label, detail=f'{v["decode_tok_s"]:.2f} tok/s · {v["wall_s"]:.2f} s'))
        cases.append(row)

    names = {"coding": "Coding", "agentic": "Delegation", "websearch": "Offline search",
             "troubleshooting": "Troubleshooting", "image_generation": "SVG illustration",
             "dashboards": "Interactive dashboard", "object_design": "Printable object"}
    summary = native["summary"]
    require(len(native["tasks"]) == 7 and set(names) == {t["category"] for t in native["tasks"]})
    require(sum(t["raw_rubric_points"] for t in native["tasks"]) == summary["raw_rubric_points"])
    require(sum(t["grade"] for t in native["tasks"] if t["grade"] is not None) == summary["full_task_points"] == 566)
    require(sum(t["baseline"]["grade"] for t in native["tasks"] if t["grade"] is not None)
            == summary["same_tasks_prior_points"] == 587)
    require(isclose(sum(t["decode_tokens"] for t in native["tasks"]) /
                    sum(t["decode_s"] for t in native["tasks"]), summary["pooled_provider_decode_tok_s"]))
    require(not diagnostic["scored"] and not diagnostic["generation_retried"] and diagnostic["isolated"])
    require(diagnostic["checks"] == diagnostic["correct"] == diagnostic["unchanged_inputs"] == 12)
    require(summary["requests"] == 92 and summary["harness_requests"] == 86)
    require(summary["output_tokens"] - summary["harness_output_tokens"] == summary["unmarked_output_tokens"] == 18513)
    for task in native["tasks"]:
        wire, prior = task["wire"], task["baseline"]
        original, = [t for t in old_native["tasks"] if t["category"] == task["category"]]
        require(all(original[k] == value for k, value in prior.items()))
        require(task["status"] == "complete" and wire["http_ok"])
        require(wire["requests"] == wire["explicit_low_count"] + len(wire["unmarked_request_ordinals"]))
        require(wire["measured_output_tokens"] == wire["harness_output_tokens"] + wire["unmarked_output_tokens"])
        require(sum(c["max_points"] for c in task["rubric"]) == 100)
        require(sum(c["raw_points"] for c in task["rubric"]) == task["raw_rubric_points"])
        require(isclose(task["decode_tokens"] / task["decode_s"], task["decode_tok_s"]))
        checks = [f'{c["points"]:g}/{c["max_points"]:g} · {c["name"]}' if c["verified"]
                  else f'Blocked · {c["name"]} ({c["max_points"]} points)' for c in task["rubric"]]
        if task["category"] == "coding":
            require(task["grade"] is None and task["grade_sha256"] == diagnostic["original_grade_sha256"])
            require(task["raw_rubric_points"] == 15)
            grade = text("Blocked", sort=None, detail="15 static points")
            checks.append("Separate function-only diagnostic passed 12/12. Original grade unchanged.")
            result = "Standalone demo imports rejected"
        else:
            require(all(c["verified"] for c in task["rubric"]))
            require(task["grade"] == task["raw_rubric_points"])
            deductions = [c["name"] for c in task["rubric"] if c["points"] < c["max_points"]]
            result = " · ".join(deductions) or "All checks passed"
            grade = numeric(task["grade"])
        reduced = wire["reduced_reserve_requests"]
        tasks.append([
            text(names[task["category"]]), text(host), text("Low requested", detail=f'{wire["explicit_low_count"]}/{wire["requests"]} explicit'),
            grade, numeric(prior["grade"]), text(result, checks=checks),
            numeric(task["wall_s"]), numeric(prior["wall_s"]),
            numeric(task["decode_tok_s"], detail="Reduced output room" if reduced else None),
            numeric(prior["decode_tok_s"]), count(wire["requests"]), count(wire["harness_requests"]),
            count(reduced), count(task["tool_errors"]), count(task["reasoning_tokens"]),
            count(wire["measured_output_tokens"]), count(wire["harness_output_tokens"])])
    place = route["placement"]
    require(place["mode"] == "GPU and RAM" and place["expert_slots_at_commit"] == 9842)
    require(reference["placement"]["expert_slots_at_commit"] == 9922)
    placements = []
    for arm, measured, note in [
        ("GPU only", False, "Host memory backed experts, PLE and embeddings"),
        ("GPU + RAM", True, "38 of 40 layers in VRAM with pinned expert backing"),
        ("GPU + RAM + SSD", False, "Physical SSD expert reads unverified"),
        ("CPU only", False, "GPU kernels active during this run")]:
        cells = [count(place["vram_budget_gib"]), count(place["free_at_load_mib"]),
                 count(place["expert_slots_at_commit"]), count(reference["placement"]["expert_slots_at_commit"]),
                 numeric(place["pinned_expert_backing_gib"]), numeric(place["pinned_ple_gib"])] if measured else [numeric(None) for _ in range(6)]
        placements.append([text(host), text(arm), text("Measured" if measured else "Unverified"), text(note), *cells])
    return [
        table("seppia-085-effort", "Qwen4 · Seppia 0.8.5 versus 0.8.4 on RTX 3090 B",
              ["System", "Reasoning", "Correct (/54)", "Request time (min)", "Code (/4)", "Strict + code (/54)",
               "Capped (/54)", "Blank (/54)", "Sustained (tok/s)", "Excluding caps (tok/s)",
               "Median decode (tok/s)", "Output / elapsed (tok/s)", "First token (s)", "First visible (s)",
               "Reasoning (tokens)", "Generated (tokens)", "0.8.4 correct (/54)", "0.8.4 time (min)",
               "0.8.4 sustained (tok/s)", "0.8.4 excluding caps (tok/s)", "Identical replies (/54)"], pilots,
              "One point per correct answer. Every pass and miss matched 0.8.4. Low scored 48 in strict format, High 41. Both hit the limit on case 24. The older High rate includes repeated text, so compare the separate rates excluding caps. Medium rendered as High. First-token times are medians.", source=method),
        table("seppia-085-hermes", "Seppia 0.8.5 · native Hermes workflows",
              ["Task", "System", "Reasoning", "Points (/100)", "0.8.4 (/100)", "Grading checks", "Wall (s)", "0.8.4 wall (s)",
               "Decode (tok/s)", "0.8.4 decode (tok/s)", "Provider calls", "Hermes calls", "Reduced reserve (calls)",
               "Tool errors", "Hermes reasoning (tokens)", "Provider output (tokens)", "Hermes output (tokens)"], tasks,
              "The original coding submission earned 15 static points. Its demo imports blocked 85 points of functional checks. A separate function-only diagnostic passed all 12 tests without changing the result. Six fully scored tasks earned 566/600 versus 587/600. Open the checks for details. Six calls lacked an explicit effort setting. SVG and dashboard time includes requests with reduced reply space.", source=method),
        table("seppia-085-cases", "Seppia 0.8.5 · outcomes by question",
              ["Case", "Dataset", "Off", "Low", "High"], cases,
              "Extracted means the parsed answer passed but the format failed. Capped replies reached 32,768 tokens. Speeds use provider timing. Each time covers the full request. All 162 responses had visible text.", source=method),
        table("seppia-085-placement", "Seppia 0.8.5 · memory placement",
              ["System", "Placement", "Status", "Evidence", "VRAM budget (GiB)", "Free at load (MiB)",
               "GPU slots (/10,240)", "0.8.4 slots (/10,240)", "Host experts (GiB)", "Host PLE (GiB)"], placements,
              "Both builds used a 20 GiB budget. Fewer experts fit in the cache on 0.8.5, so the comparison cannot isolate a runtime effect. Unverified placements have no rate on this build.", source=method)]


def splash_native_repeats(data, path, method):
    """A matched High confirmation. Never pool the originals with these trials."""
    measured = data["native_repeats"]
    if len(measured) != 12:
        raise ValueError("Incomplete High repeat block")
    overview, details = [], []
    def count(n):
        return text(n, sort=n)
    for host in ("Mac A", "Mac B"):
        for version in ("1.9.1", "1.9.2"):
            cohort = [r for r in measured if r["host"] == host and r["splash"] == version]
            if [r["repeat"] for r in cohort] != [1, 2, 3]:
                raise ValueError("Missing or repeated arm")
            baseline = next(r for r in data["runs"] if r["host"] == host and r["reasoning"] == "high")
            for r in cohort:
                n = r["native"]
                if (r["splash_revision"] != data["release_revisions"][version] or
                    not (r["restored"] and n["fully_verified"] and n["observer_closed"]) or
                    n["observer_calls"] != n["uncached"] or n["engine_calls"] != n["matching_engine_calls"] or
                    n["engine_calls"] != n["uncached"] or n["completed"] != 2 or
                    (r["expert_cache_gib"], r["total_budget_gib"]) != (13, 21) or
                    any(r[k] != baseline[k] for k in ("model_revision", "runtime_revision", "draft_revision",
                        "reasoning", "temperature", "renderer_sha256", "output_limit", "timeout_s", "context_tokens")) or
                    any(n[k] != baseline["native"][k] for k in ("stream_guard", "run_budget_s", "turn_limit", "native_harness_revision"))):
                    raise ValueError("Unmatched native High comparison")
            for key, label in (("delegation", "Delegation"), ("code_repair", "Code repair")):
                cases = [r["native"]["cases"][key] for r in cohort]
                times = [c["wall_s"] for c in cases]
                identity = [text(host, href=url(path)), text(version), text(label)]
                overview.append(identity + [count(sum(c["passed"] for c in cases)), numeric(median(times)),
                    numeric(min(times)), numeric(max(times)), numeric(median(c["decode_tok_s"] for c in cases)),
                    numeric(median(c["e2e_tok_s"] for c in cases)), count(median(c["output_tokens"] for c in cases))])
                for r, c in zip(cohort, cases):
                    if not c["provider_verified"]:
                        raise ValueError("Missing effective effort evidence")
                    if c["passed"] and not (c["visible_final_answer"] and
                        (c["delegation_verified"] and c["child_calls"] == 1 if key == "delegation"
                        else all(c[k] for k in ("fixture_preserved", "visible_tests", "independent_acceptance", "implementation_changed")))):
                        raise ValueError("Unverified native pass")
                    details.append(identity + [count(r["repeat"]), text("Pass" if c["passed"] else "Fail"),
                        numeric(c["wall_s"]), numeric(c["first_chunk_s"]), numeric(c["decode_tok_s"]), numeric(c["e2e_tok_s"]),
                        count(c["parent_calls"]), count(c["child_calls"]), count(c["input_tokens"]), count(c["output_tokens"]),
                        count(c["reasoning_tokens"]), numeric(r["health"]["min_host_available_gib"]),
                        numeric(r["health"]["peak_swap_growth_mib"])])
    return [
        table("splash-high-repeat", "Hermes High · three trials per Splash release",
              ["System", "Splash", "Task", "Passed (/3)", "Median time (s)", "Min time (s)", "Max time (s)",
               "Median decode (tok/s)", "Median end to end (tok/s)", "Median output (tokens)"], overview,
              "Compare the same task on the same Mac. Each release ran three times in alternating order. "
              "The medians exclude the original observation. Agent time includes tools. A longer answer can raise total time "
              "even when generation is fast. See the individual trials for calls, tokens and timing.", source=method),
        table("splash-high-trials", "Hermes High · individual delegation and repair checks",
              ["System", "Splash", "Task", "Repeat (n)", "Result", "Wall (s)", "First chunk (s)", "Decode (tok/s)",
               "End to end (tok/s)", "Parent calls (n)", "Child calls (n)", "Input (tokens)", "Output (tokens)",
               "Reasoning (tokens)", "Min available (GiB)", "Peak swap growth (MiB)"], details,
              "Each delegation needed one verified child call and the correct final reply. A repair needed a code change, "
              "unchanged fixtures and visible and independent tests passing. First chunk can include reasoning. "
              "Memory and swap describe the whole two-task run on that host.", source=method)]


def muse_dec30():
    """Join two builds without pooling pilot questions, synthetic checks or Hermes tasks."""
    method = "docs/dec30-muse-pilot.md"
    prefix = "results/architecture-sweep/"
    current_path = prefix + "dec30-muse-pilot.json"
    prior_path = prefix + "dec29-muse-pilot.json"
    acceptance_path = prefix + "dec29-muse.json"
    report = read_json(ROOT / current_path)
    current, checks = report["pilot"], report["acceptance"]
    prior = read_json(ROOT / prior_path)
    lead = read_json(ROOT / acceptance_path)
    baseline = lead["arms"]["b13801"]
    agent = checks["native"]
    if (prior["runtime_revision"] != "2342220a621866a309498e003a894d5083ec8909"
            or current["runtime_revision"] != "2a9fb59e7bac6e5c4d24c21bd2919214801cc7c5"
            or baseline["revision"] != prior["runtime_revision"]
            or current["host"] != "Mac B" or lead["host"] != "Mac B"
            or any(prior[k] != current[k] for k in (
                "host", "checkpoint", "model_revision", "model_file_sha256", "draft_file_sha256", "panel_sha256",
                "cohort", "context_tokens", "output_limit", "timeout_s", "seed", "temperature", "cache_prompt",
                "stream_guard", "reasoning_requested", "reasoning_effective"))
            or current["reasoning_requested"] != "low" or current["reasoning_effective"] != "Low (strength 8, renderer verified)"
            or any(checks[k] != current[k] for k in ("host", "model_revision", "checkpoint", "runtime_revision",
                                                       "model_file_sha256", "draft_file_sha256", "context_tokens", "temperature"))
            or any(lead[k] != checks[k] for k in ("kv", "draft_max", "direct_seed", "max_output_tokens",
                                                   "direct_timeout_s", "requested_effort", "context_tokens", "temperature"))
            or checks["direct_strength"] != baseline["strength"] or baseline["strength"] != 8
            or not checks["restored"] or not baseline["restored"]
            or not all(checks["placement"][key]["metal_log_evidence"] for key in ("q4", "pilot"))
            or lead["hermes_control_revision"] != agent["harness_revision"] or agent["reasoning_requested"] != "low"
            or agent["timeout_s"] != lead["native_timeout_s"] or agent["turn_limit"] != lead["native_max_turns"]
            or not agent["observer_closed"] or not agent["delegation_verified"] or not agent["independent_acceptance"]
            or not baseline["native"]["wire_preflight"]["delegation_verified"]
            or not baseline["native"]["inventory"]["independent_acceptance"]):
        raise ValueError("Incomplete or mismatched Muse release evidence")

    def n(value):
        return text(value, sort=value)

    def elapsed(value):
        return text(f"{value:.3f}", sort=value)

    def verdict(value):
        return text("Pass" if value else "Miss")

    summary, tasks, direct, detail = [], [], [], []
    for label, result, link, native, workflows in (
        ("b13801", prior, prior_path, acceptance_path, baseline["native"]),
        ("b13833", current, current_path, current_path, agent["cases"]),
    ):
        rows = result["cases"]
        code = [r for r in rows if r["test_id"] == "humaneval-plus"]
        if (not result["restored"] or result["blocked"] or result["measured"] != 54 or len(rows) != 54
                or len({(r["test_id"], r["case_id"]) for r in rows}) != 54 or len(code) != 4
                or any(r["status"] != "measured" or not r["complete_stream"] or r["cached_tokens"]
                       or r["decode_source"] != "provider_timing" or not r["visible_answer"] for r in rows)
                or sum(r["passed"] for r in rows) != result["passed"]
                or sum(r["hit_output_limit"] for r in rows) != result["capped"]
                or sum(r["visible_answer"] for r in rows) != result["visible"]
                or sum(r["strict_passed"] for r in rows if r["test_id"] != "humaneval-plus") != result["strict_passed"]
                or any(median(r[k] for r in rows) != result["median_" + k] for k in (
                    "decode_tok_s", "first_token_s", "first_visible_s", "wall_s"))):
            raise ValueError("Invalid Muse pilot measurements")
        summary.append([text(label, href=url(link)), text("Low · strength 8"), n(result["passed"]), n(result["strict_passed"]),
                        n(sum(r["passed"] for r in code)), n(result["visible"]), n(result["capped"]),
                        numeric(result["median_decode_tok_s"]), elapsed(result["median_first_token_s"]),
                        elapsed(result["median_first_visible_s"]), elapsed(result["median_wall_s"]),
                        numeric(sum(r["wall_s"] for r in rows)),
                        text("Pilot only" if label == "b13801" else "Probes, Hermes and pilot"),
                        numeric(result["health"]["min_available_gib"]),
                        numeric(result["health"]["max_swap_growth_mib"])])
        for key, name in (("wire_preflight", "Delegation"), ("inventory", "Code repair")):
            step = workflows[key]
            if not (step["provider_verified"] and step["passed"] and step["reasoning_observed"]):
                raise ValueError("Unverified Hermes task")
            counts = step.get("counts", {})
            tasks.append([text(label, href=url(native)), text(name), verdict(step["passed"]),
                          n(counts.get("parent", step.get("parent_calls"))), n(counts.get("child", step.get("child_calls"))),
                          n(step["input_tokens"]), n(step["output_tokens"]), elapsed(step["first_chunk_s"]),
                          elapsed(step["wall_s"]), numeric(step["e2e_tok_s"])])
    labels = {"canary": "Literal response", "code_exec": "Python intervals", "decimal_math": "Decimal arithmetic",
              "tool_json": "Structured tool request", "mini_niah": "Two-record recall", "blind": "Integer arithmetic",
              **{f"edit-{i}": f"Exact edit {i + 1}" for i in range(3)},
              **{f"schema-{i}": f"JSON record {i + 1}" for i in range(3)}}
    if (set(labels) != set(checks["samples"]) or set(labels) != set(baseline["samples"])
            or sum(r["passed"] for r in checks["samples"].values()) != checks["probe_passed"]):
        raise ValueError("Missing synthetic checks")
    for key, name in labels.items():
        a, b = baseline["samples"][key], checks["samples"][key]
        if any(a[k] != b[k] for k in ("request_sha256", "prompt_tokens", "completion_tokens", "cached_tokens")):
            raise ValueError("Unmatched synthetic request or token counts")
        direct.append([text(name), verdict(a["passed"]), verdict(b["passed"]), n(b["prompt_tokens"]),
                       n(b["completion_tokens"]), numeric(a["decode_tok_s"]), numeric(b["decode_tok_s"]),
                       elapsed(a["wall_s"]), elapsed(b["wall_s"])])
    subsets = read_json(ROOT / (prefix + "dec29-llama-matched.json"))["subsets"]
    for i, (a, b) in enumerate(zip(prior["cases"], current["cases"]), 1):
        if any(a.get(k) != b.get(k) for k in ("test_id", "case_id", "input_tokens", "output_tokens", "hit_output_limit",
                                              "strict_passed", "passed", "draft_n", "draft_n_accepted")):
            raise ValueError("Pilot evidence conflicts with published comparison")
        detail.append([n(i), text(subsets[b["test_id"]]), text(b["case_id"]), verdict(a["passed"]), verdict(b["passed"]),
                       verdict(b["strict_passed"]) if b["test_id"] != "humaneval-plus" else text("Code test"),
                       n(b["input_tokens"]), n(b["output_tokens"]), numeric(a["decode_tok_s"]), numeric(b["decode_tok_s"]),
                       elapsed(a["first_visible_s"]), elapsed(b["first_visible_s"]), elapsed(a["wall_s"]), elapsed(b["wall_s"])])
    return [
        table("muse30-pilot", "Mac B · Muse Glimmer 1.5 on two llama.cpp builds",
              ["Build", "Reasoning", "Correct (/54)", "Strict (/50)", "Code (/4)", "Visible (/54)", "At cap (n)",
               "Decode (tok/s)", "First generated (s)", "First visible (s)", "Median request (s)", "Full pilot (s)",
               "Memory coverage", "Min available (GiB)", "Peak swap growth (MiB)"], summary,
              "Both builds passed the same 49 questions. Each correct answer earns one point. Strict applies original "
              "format rules to the 50 non-code cases. Decode and first-token times are medians. The total sums all "
              "54 requests. A background application closed during request 6 on b13801. The timing differences are "
              "too small to establish a speed advantage from these two runs. Memory and swap cover only the pilot on "
              "b13801 and both stages on b13833. The readings cannot isolate a runtime effect. Build links open the measurements.", source=method),
        table("muse30-probes", "Mac B · Muse synthetic checks at Low",
              ["Check", "b13801", "b13833", "Input (tokens)", "Output (tokens)", "b13801 decode (tok/s)",
               "b13833 decode (tok/s)", "b13801 wall (s)", "b13833 wall (s)"], direct,
              "Request hashes and token counts match across builds for each check. Each edit must preserve everything "
              "except the requested renames. JSON records must contain the required fields and correct values. These "
              "are 12 distinct checks, each run once per build, separate from the 54 questions.", source=method),
        table("muse30-native", "Mac B · Muse in Hermes at Low",
              ["Build", "Workflow", "Result", "Parent calls (n)", "Child calls (n)", "Input (tokens)",
               "Output (tokens)", "First chunk (s)", "Wall (s)", "End to end (tok/s)"], tasks,
              "Delegation required a real child assignment and a correct result. Code repair required a change and "
              "independent acceptance. The first chunk may be a tool call. End-to-end rates include agent work and tool "
              "time. Separate native decode rates and reasoning token counts were unavailable.", source=method),
        table("muse30-cases", "Mac B · Muse grades and timing by case at Low",
              ["Order", "Dataset", "Case ID", "b13801", "b13833", "Strict", "Input (tokens)", "Output (tokens)",
               "b13801 decode (tok/s)", "b13833 decode (tok/s)", "b13801 visible (s)", "b13833 visible (s)",
               "b13801 wall (s)", "b13833 wall (s)"], detail,
              "Order follows the fixed pilot. Strict grades and token counts agree for each pair. Output includes "
              "reasoning. Visible is the time until the first answer text. The four code cases use independent tests. "
              "Questions, replies and hidden tests stay private.", source=method),
    ]


def muse_dec29():
    """Match selected items, keeping the two model-specific Low implementations distinct."""
    method = "docs/dec29-muse-pilot.md"
    base = "results/architecture-sweep/"
    path = base + "dec29-muse-pilot.json"
    ref_path = base + "dec29-llama-matched.json"
    muse = read_json(ROOT / path)
    qwen = read_json(ROOT / ref_path)
    prior = read_json(ROOT / (base + "dec29-muse.json"))
    arm = prior["arms"]["b13801"]
    ref, = (r for r in qwen["runs"] if r["host"] == "Mac B" and r["effort"] == "low" and r["engine"] == "upstream")
    a = muse["cases"]
    b = ref["direct"]["cases"]
    if (muse["host"] != prior["host"] or muse["host"] != "Mac B"
            or muse["runtime_revision"] != arm["revision"] or arm["revision"] != qwen["engines"]["upstream"]["revision"]
            or muse["model_revision"] != prior["model_revision"]
            or [muse[k] for k in ("model_file_sha256", "draft_file_sha256")] != [w["sha256"] for w in prior["weights"]]
            or muse["reasoning_requested"] != "low" or muse["reasoning_effective"] != "Low (strength 8, renderer verified)"
            or arm["strength"] != 8 or muse["stream_guard"] != qwen["guard"]
            or not muse["restored"] or not ref["restored"] or not arm["restored"]
            or any(muse[k] != qwen[k] for k in ("context_tokens", "panel_sha256", "cohort", "temperature"))
            or muse["context_tokens"] != 65536 or muse["output_limit"] != qwen["max_output_tokens"]
            or muse["output_limit"] != 32768 or muse["timeout_s"] != 3600 or muse["cache_prompt"]
            or muse["temperature"] != 0 or muse["seed"] != 42 or muse["blocked"] != 0
            or len(a) != len(b) or len(a) != 54 or muse["measured"] != len(a)
            or len({(r["test_id"], r["case_id"]) for r in a}) != 54
            or any(c[k] != r[k] for c, r in zip(a, b) for k in ("test_id", "case_id"))
            or any(r["status"] != "measured" or r["decode_source"] != "provider_timing" for r in a + b)
            or any(r["cached_tokens"] or not r["complete_stream"] for r in a)):
        raise ValueError("Unexpected Muse pilot, assets or reference cases")

    strict = [r for r in a if r["test_id"] != "humaneval-plus"]
    if (len(strict) != muse["strict_total"] or len(strict) != 50
            or sum(r["strict_passed"] for r in strict) != muse["strict_passed"]
            or any(sum(r[k] for r in a) != muse[total] for k, total in (
                ("passed", "passed"), ("visible_answer", "visible"), ("hit_output_limit", "capped"),
                ("draft_n", "drafts_proposed"), ("draft_n_accepted", "drafts_accepted")))
            or any(median(r[k] for r in a) != muse["median_" + k] for k in (
                "decode_tok_s", "first_token_s", "first_visible_s", "wall_s", "input_tokens", "output_tokens"))):
        raise ValueError("Inconsistent Muse totals or timings")

    def n(value):
        return text(value, sort=value)

    def stamp(seconds):
        return text(f"{seconds:.3f}", sort=seconds)

    def grade(row):
        return text("Pass" if row["passed"] else "Empty at cap" if row["hit_output_limit"] and
                    not row["visible_answer"] else "Miss")

    summary, datasets, details = [], [], []
    for name, file, setting, rows in (
        ("Muse Glimmer 1.5 Q4_K", path, "Low · strength 8 · DFlash2", a),
        ("Qwen4 XL", ref_path, "Low · distinct template · no draft", b),
    ):
        summary.append([text(name, href=url(file)), text(setting), n(sum(r["passed"] for r in rows)),
                        n(sum(r["strict_passed"] for r in rows if r["test_id"] != "humaneval-plus")),
                        n(sum(r["passed"] for r in rows if r["test_id"] == "humaneval-plus")),
                        n(sum(r["visible_answer"] for r in rows)), n(sum(r["hit_output_limit"] for r in rows)),
                        numeric(median(r["decode_tok_s"] for r in rows)), stamp(median(r["first_token_s"] for r in rows)),
                        stamp(median(r["first_visible_s"] for r in rows if r["visible_answer"])),
                        stamp(median(r["wall_s"] for r in rows)), numeric(sum(r["wall_s"] for r in rows))])
    for test, label in qwen["subsets"].items():
        pairs = [(r, s) for r, s in zip(a, b) if r["test_id"] == test]
        rows = [r for r, _ in pairs]
        datasets.append([text(label), n(len(pairs)), n(sum(r["passed"] for r in rows)),
                         n(sum(s["passed"] for _, s in pairs)), n(sum(r["passed"] != s["passed"] for r, s in pairs)),
                         n(sum(not r["passed"] and not s["passed"] for r, s in pairs)),
                         numeric(median(r["decode_tok_s"] for r in rows)), numeric(sum(r["wall_s"] for r in rows))])
    for i, (r, s) in enumerate(zip(a, b), 1):
        details.append([n(i), text(qwen["subsets"][r["test_id"]]), text(r["case_id"]), grade(r), grade(s),
                        text("Code test" if r["test_id"] == "humaneval-plus" else "Pass" if r["strict_passed"] else "Miss"),
                        n(r["input_tokens"]), n(r["output_tokens"]), numeric(r["decode_tok_s"]), stamp(r["first_token_s"]),
                        stamp(r["first_visible_s"]), numeric(r["wall_s"]), n(r["draft_n_accepted"]), n(r["draft_n"])])
    return [
        table("muse29-pilot", "Mac B · Muse Glimmer and Qwen4 on the same 54 questions",
              ["Model", "Reasoning and draft", "Correct (/54)", "Strict (/50)", "Code (/4)", "Visible (/54)",
               "At cap (n)", "Decode (tok/s)", "First generated (s)", "First visible (s)", "Median request (s)",
               "Full pilot (s)"], summary,
              "Both ran on llama.cpp b13801. Each accepted answer earns one point. Strict applies the original format "
              "to 50 non-code cases. Muse answered three more correctly. Qwen4 had a shorter median request but three "
              "empty replies at the token limit. First-token times and decode are medians. First visible excludes empty "
              "replies. Both totals include every request. Low differs by model. A background app closed during Muse "
              "request 6, so use these times as observations only. Model links open the measurements.", source=method),
        table("muse29-datasets", "Mac B · Low reasoning by dataset",
              ["Dataset", "Selected (n)", "Muse correct (n)", "Qwen4 correct (n)", "Different grades (n)",
               "Both missed (n)", "Muse decode (tok/s)", "Muse total (s)"], datasets,
              "Both models passed the same 46 cases and missed the same five. Muse also passed one MMLU-Pro, one "
              "AIME and one IFEval case. The rate is the median for each subset. These selected items do not measure "
              "performance across the complete datasets.", source=method),
        table("muse29-cases", "Mac B · Low reasoning outcomes and Muse timings",
              ["Order", "Dataset", "Case ID", "Muse", "Qwen4", "Muse strict", "Input (tokens)", "Output (tokens)",
               "Decode (tok/s)", "First generated (s)", "First visible (s)", "Wall (s)", "Draft accepted (tokens)",
               "Draft proposed (tokens)"], details,
              "Order refers to Muse generation order. Both models used the same case IDs. An empty answer at 32,768 "
              "tokens counts as a miss. HumanEval+ uses independent tests. Counts and timings describe Muse only. "
              "Output tokens include reasoning. Dataset questions, answers and tests remain private.", source=method),
    ]


def llama_jan01():
    return qwen4_xl_comparison("llama01", "docs/jan01-llama-matched.md", [
        ("b13815", "results/architecture-sweep/dec30-llama-matched.json",
         "68ce80193ffd7c679953756ccc2c1d6486b7ad9d"),
        ("b13857", "results/architecture-sweep/jan01-llama-matched.json",
         "456ae7db98a80fa9de48d9c7a4d7c3c9082be7e9"),
    ], title_suffix=" · b13815 vs b13857")


def llama_dec30():
    return qwen4_xl_comparison("llama30", "docs/dec30-llama-matched.md", [
        ("b13801", "results/architecture-sweep/dec29-llama-matched.json",
         "2342220a621866a309498e003a894d5083ec8909"),
        ("b13815", "results/architecture-sweep/dec30-llama-matched.json",
         "68ce80193ffd7c679953756ccc2c1d6486b7ad9d"),
    ], title_suffix=" · b13801 vs b13815")


def llama_dec29():
    return qwen4_xl_comparison("llama29", "docs/dec29-llama-matched.md", [
        ("b13731", "results/architecture-sweep/dec27-llama-matched.json",
         "3c13a6e30951f860e91391cc898ed1407daa3c73"),
        ("b13801", "results/architecture-sweep/dec29-llama-matched.json",
         "2342220a621866a309498e003a894d5083ec8909"),
    ])


def qwen4_xl_comparison(prefix, method, releases, title_suffix=""):
    """Compare identical cases and verified efforts across two releases on Mac B."""
    older, newer = (name for name, _, _ in releases)
    arms, summary, native, details, probes = [], [], [], [], []
    efforts = ("off", "low", "high")
    for name, path, revision in releases:
        data = read_json(ROOT / path)
        rows = [r for r in data["runs"] if r["host"] == "Mac B" and r["engine"] == "upstream"]
        if (data["engines"]["upstream"]["revision"] != revision
                or data["engines"]["upstream"]["version"] != "llama.cpp " + name
                or len(rows) != 3 or set(r["effort"] for r in rows) != set(efforts)):
            raise ValueError("Missing matched llama.cpp release")
        if arms and any(data[k] != control[k] for k in (
                "model", "model_revision", "chat_template_sha256", "native_harness_revision", "guard",
                "panel_sha256", "cohort", "context_tokens", "max_output_tokens", "temperature", "draft", "kv", "subsets")):
            raise ValueError("Unmatched Qwen4 XL configuration")
        if not arms:
            control = data
        arms.append({r["effort"]: r for r in rows})

    def n(value):
        return text(value, sort=value)

    def seconds(value):
        return numeric(None) if value is None else text(f"{value:.3f}", sort=value)

    def grade(passed):
        return text("Pass" if passed else "Fail")

    for effort in efforts:
        ref = arms[0][effort]
        control_cases = ref["direct"]["cases"]
        pair = []
        for (name, path, _), arm in zip(releases, arms):
            r = arm[effort]
            cases = r["direct"]["cases"]
            tasks = r["native"]["cases"]
            if (not all(r[k] for k in ("restored", "ticket", "native_gate", "timing_released"))
                    or not r["native"]["observer_closed"] or not r["native"]["passed"]
                    or [c["task"] for c in tasks] != ["delegation", "code repair"]
                    or not all(t["provider_verified"] and t["passed"] for t in tasks)
                    or r["template_sha256"] != ref["template_sha256"]
                    or len(cases) != 54 or len({(c["test_id"], c["case_id"]) for c in cases}) != 54
                    or any(c[k] != b[k] for c, b in zip(cases, control_cases) for k in ("test_id", "case_id", "input_tokens"))
                    or any(c["status"] != "measured" or (c["reasoning_characters"] > 0) != (effort != "off")
                           or c["visible_answer"] != (c.get("first_visible_s") is not None)
                           or c["passed"] and not c["visible_answer"] for c in cases)):
                raise ValueError("Incomplete release evidence or mismatched pilot")
            code = [c for c in cases if c["test_id"] == "humaneval-plus"]
            if len(code) != 4:
                raise ValueError("Unexpected coding subset")
            visible = [c["first_visible_s"] for c in cases if c["visible_answer"]]
            label = [text(name, href=url(path)), text(effort.title(), detail="Verified")]
            pair.append(label + [n(sum(c["passed"] for c in cases)),
                n(sum(c["strict_passed"] for c in cases if c["test_id"] != "humaneval-plus")),
                n(sum(c["passed"] for c in code)), n(54 - len(visible)), n(sum(c["hit_output_limit"] for c in cases)),
                numeric(median(c["decode_tok_s"] for c in cases)), seconds(median(c["first_token_s"] for c in cases)),
                seconds(median(visible) if visible else None), numeric(sum(c["wall_s"] for c in cases)),
                numeric(sum(c["wall_s"] for c in tasks))])
            for task in tasks:
                native.append(label + [grade(r["ticket"]), text(task["task"].capitalize()), grade(task["passed"]),
                    n(task["input_tokens"]), n(task["output_tokens"]), seconds(task["first_chunk_s"]),
                    numeric(task["wall_s"]), numeric(task["decode_tok_s"]), numeric(task["e2e_tok_s"]),
                    numeric(r["min_available_gib"]), numeric(r["peak_swap_growth_mib"])])
            if effort == "off":
                samples = r["probes"]
                if (len(samples) != 8 or [(c["case"], c["repeat"], c["request_sha256"]) for c in samples] !=
                        [(c["case"], c["repeat"], c["request_sha256"]) for c in ref["probes"]]):
                    raise ValueError("Unmatched short probes")
                for task, title in (("python", "Python"), ("chat", "Explanation")):
                    group = [c for c in samples if c["case"] == task]
                    if len(group) != 4:
                        raise ValueError("Missing short probe")
                    probes.append(label + [text(title), n(len(group)), *[
                        numeric(median(c[k] for c in group)) for k in ("input_tokens", "output_tokens", "decode_tok_s",
                                                                       "first_generated_s", "first_visible_s", "wall_s")]])
        highlight_best(pair, [2])
        summary.extend(pair)
        for before, after in zip(control_cases, arms[1][effort]["direct"]["cases"]):
            details.append([text(control["subsets"][after["test_id"]]), text(after["case_id"]), text(effort.title()),
                grade(before["passed"]), grade(after["passed"]),
                grade(after["strict_passed"]) if "strict_passed" in after else text("Code test"),
                text("At cap" if after["hit_output_limit"] else "Visible" if after["visible_answer"] else "Empty"),
                n(after["input_tokens"]), n(after["output_tokens"]), numeric(after["decode_tok_s"]),
                seconds(after["first_token_s"]), seconds(after.get("first_visible_s")), numeric(after["wall_s"])])
    common = ["llama.cpp build", "Reasoning"]
    return [
        table(f"{prefix}-pilot", "Mac B · Qwen4 XL accuracy and time by release" + title_suffix, common +
              ["Correct (/54)", "Strict (/50)", "Code (/4)", "Empty (n)", "At cap (n)", "Decode (tok/s)",
               "First generated (s)", "First visible (s)", "Full pilot (s)", "Both Hermes tasks (s)"], summary,
              "Each accepted answer earns one point, including four independent code tests. Strict counts non-code "
              "answers that also meet the original format. The renderer rejected Medium. Rates and first-token times "
              "are medians. Empty answers count as incorrect and contribute to total time but have no first visible token. "
              "The same 54 cases ran once per setting. The first column opens the measurements.", source=method),
        table(f"{prefix}-native", "Mac B · Qwen4 XL in Hermes by release" + title_suffix, common +
              ["Ticket", "Workflow", "Result", "Input (tokens)", "Output (tokens)", "First chunk (s)", "Wall (s)",
               "Decode (tok/s)", "End to end (tok/s)", "Min available (GiB)", "Peak swap growth (MiB)"], native,
              "A structured tool request must use its returned status. Delegation requires a real child and a correct "
              "result. Repair requires an implementation edit and passing independent checks. Each task ran once. "
              "Memory and ticket results cover the entire launch. The first chunk can contain a tool request.", source=method),
        table(f"{prefix}-cases", f"Mac B · Qwen4 XL case outcomes and {newer} timing",
              ["Dataset", "Case ID", "Reasoning", older, newer, "Strict", "Completion", "Input (tokens)",
               "Output (tokens)", "Decode (tok/s)", "First generated (s)", "First visible (s)", "Wall (s)"], details,
              f"The two release columns compare the same case. All later fields describe {newer}. Strict uses the original "
              "non-code grading rule. Generated tokens include reasoning. A dash means no visible reply.", source=method),
        table(f"{prefix}-probes", "Mac B · Qwen4 XL short generation by release" + title_suffix, common +
              ["Task", "Runs (n)", "Input (tokens)", "Output (tokens)", "Decode (tok/s)", "First generated (s)",
               "First visible (s)", "Wall (s)"], probes,
              "Medians of four identical requests per task and build with a 128-token cap. These short probes are "
              "separate from the scored pilot and from Hermes task times.", source=method),
    ]


def llama_dec27():
    """Standalone release checks, limited to independently closed trials."""
    path = "results/architecture-sweep/dec27-llama-matched.json"
    method = "docs/dec27-llama-matched.md"
    data = read_json(ROOT / path)
    runs = data["runs"]
    keys = {(r["host"], r["engine"], r["effort"]) for r in runs}
    if not runs or len(keys) != len(runs) or len(keys) > 12:
        raise ValueError("Unexpected number of unique release checks")
    evidence = url(path)
    native, speeds, scores, subsets = [], [], [], []

    def result(value):
        return text("Pass" if value is True else "Fail" if value is False else "—")

    def count(n):
        return text(n, sort=n) if n is not None else numeric(None)

    def middle(cases, key):
        values = [c.get(key) for c in cases if valid_number(c.get(key))]
        return numeric(median(values) if values else None,
                       detail=f"{len(values)} recorded" if values and len(values) < len(cases) else None)

    for r in runs:
        if not r["restored"] or r["host"] not in ("Mac A", "Mac B") or r["effort"] not in ("off", "low", "high"):
            raise ValueError("Unexpected route or unverified closure")
        row = [text(r["host"], href=evidence), text(data["engines"][r["engine"]]["version"]),
               text(r["effort"].title(), detail=r["effective"]), text("Matched" if r["matched_runtime_pair"] else "Pending")]
        n = r["native"]
        cases = n["cases"]
        if len(cases) != 2 or not n["observer_closed"]:
            raise ValueError("Missing native controls")
        for i, c in enumerate(cases):
            native.append(row + [result(r["ticket"]), text(("Delegation", "Code repair")[i]),
                result(c["passed"]), result(c["provider_verified"]), numeric(c.get("wall_s")),
                numeric(c.get("decode_tok_s")), numeric(c.get("first_chunk_s")), numeric(c.get("e2e_tok_s")),
                count(c.get("input_tokens")), count(c.get("output_tokens")),
                numeric(r.get("min_available_gib")), numeric(r.get("peak_swap_growth_mib"))])
        if r["timing_released"] and not (r["native_gate"] and r["native"]["passed"] and all(c["provider_verified"] for c in cases)):
            raise ValueError("Unverified controls")
        if r["matched_runtime_pair"]:
            peers = [x for x in runs if x["host"] == r["host"] and x["effort"] == r["effort"]]
            if len(peers) != 2 or not all(x["native_gate"] and x["timing_released"] for x in peers):
                raise ValueError("Pending counterpart")
        if r.get("probes"):
            for task, label in [("python", "Python"), ("chat", "Explanation")]:
                samples = [v for v in r["probes"] if v["case"] == task]
                if len(samples) != 4 or r["effort"] != "off" or not r["timing_released"]:
                    raise ValueError("Incomplete fixed-output probes")
                speeds.append(row + [text(label), count(len(samples)), middle(samples, "input_tokens"),
                    middle(samples, "output_tokens"), middle(samples, "decode_tok_s"),
                    middle(samples, "first_generated_s"), middle(samples, "first_visible_s"),
                    middle(samples, "wall_s"), middle(samples, "end_to_end_tok_s")])
        if not r.get("direct"):
            continue
        direct = r["direct"]
        pc = direct["cases"]
        if len(pc) != 54 or len({(x["test_id"], x["case_id"]) for x in pc}) != 54:
            raise ValueError("Unexpected intelligence case list")
        graded = [x for x in pc if x["status"] == "measured"]
        code = [x for x in graded if x["test_id"] == "humaneval-plus"]
        fmt = [x for x in graded if x["test_id"] != "humaneval-plus"]
        scores.append(row + [count(len(graded)), count(sum(c["passed"] for c in graded)),
            count(sum(c.get("strict_passed") is True for c in fmt)), count(sum(c["passed"] for c in code)),
            count(sum(not c["visible_answer"] for c in graded)),
            count(sum(c.get("hit_output_limit") is True for c in graded) if graded and all("hit_output_limit" in c for c in graded) else None),
            middle(graded, "decode_tok_s"), middle(graded, "first_token_s"),
            middle(graded, "first_visible_s"), middle(graded, "wall_s")])
        for key, label in data["subsets"].items():
            selected = [c for c in pc if c["test_id"] == key]
            marked = [c for c in selected if c["status"] == "measured"]
            subsets.append(row + [text(label), count(len(selected)), count(len(marked)),
                count(sum(c["passed"] for c in marked)), middle(marked, "decode_tok_s"),
                middle(marked, "first_visible_s"), middle(marked, "wall_s")])
    shared = ["System", "Runtime", "Reasoning requested", "Runtime comparison"]
    note = ("Pending shows a single run without a verified same-host comparison. "
            "A dash means timing was unavailable or the runtime failed a check. Compare only the same task, Mac and effort.")
    tables = [table("llama27-native", "Qwen4 XL · Hermes delegation and code repair", shared +
              ["Ticket", "Task", "Task result", "Route verified", "Wall (s)", "Decode (tok/s)", "First chunk (s)",
               "End to end (tok/s)", "Input (tokens)",
               "Output (tokens)", "Min available (GiB)", "Peak swap growth (MiB)"], native,
              "The ticket requires a structured tool call and its returned status. Delegation requires a file read, "
              "one child and the correct answer. Code repair requires visible and independent tests to pass with intact fixtures. "
              "Ticket and memory apply to the whole run and repeat across its two rows. " + note, source=method)]
    if speeds:
        tables.append(table("llama27-speed", "Qwen4 XL · short generation with reasoning off", shared +
            ["Task", "Repeats (n)", "Input (tokens)", "Output (tokens)", "Decode (tok/s)", "First generated (s)",
             "First visible (s)", "Wall (s)", "End to end (tok/s)"], speeds,
            "Medians of four direct requests per task with a 128-token output limit. Decode uses the runtime’s "
            "generation timer. End to end divides generated tokens by request wall time. " + note, source=method))
    if scores:
        tables.append(table("llama27-pilot", "Qwen4 XL · 54 selected intelligence cases", shared +
            ["Graded (/54)", "Correct (/54)", "Strict format (/50)", "Code passed (/4)",
             "Empty (n)", "At cap (n)", "Decode (tok/s)", "First generated (s)", "First visible (s)", "Wall (s)"],
            scores, "One point per accepted case. The strict score counts non-code answers meeting the original "
            "format. Four independent code checks contribute to the total. Only compare full coverage. "
            "These tests sample seven datasets. They have no human IQ calibration. Times and rates are per-case medians. " + note, source=method))
        tables.append(table("llama27-subsets", "Qwen4 XL · accuracy by dataset", shared +
            ["Dataset", "Selected (n)", "Graded (n)", "Correct (n)", "Decode (tok/s)", "First visible (s)", "Wall (s)"],
            subsets, "Correct counts accepted answers among the graded cases. Each pilot uses identical selected case IDs. "
            "Rates and times are per-case medians. The system link opens individual case measurements. " + note, source=method))
    return tables


def splash_dec28():
    """Limit this release comparison to the machine with all three measured versions."""
    path = "results/architecture-sweep/dec28-splash-193.json"
    method = "docs/dec28-splash-193.md"
    data = read_json(ROOT / path)
    versions = [
        ("1.9.1", "results/architecture-sweep/dec26-splash-matched.json", "4250b8664936b2cfb21d556bea517c9dfe1961a8"),
        ("1.9.2", "results/architecture-sweep/dec25-evening.json", "9b9c018a3c98277a1c245917b24a96858ec18f5a"),
        ("1.9.3", path, "0f6074d4fb75d46f692ba410fe993916ae7b6cec"),
    ]
    if (data["efforts"] != ["off", "low", "high"] or data["medium_rendered_as"] != "high"
            or data["qualified_for_promotion"]):
        raise ValueError("Unexpected Splash 1.9.3 coverage")
    by_version = {}
    for version, source, revision in versions:
        rows = [r for r in read_json(ROOT / source)["runs"] if r["host"] == "Mac B"]
        if (len(rows) != 3 or {r["reasoning"] for r in rows} != set(data["efforts"])
                or any(r["splash_revision"] != revision for r in rows)):
            raise ValueError("Missing or unexpected Splash release")
        by_version[version] = {r["reasoning"]: r for r in rows}
    timings, checks = [], []
    def count(n):
        return text(n, sort=n)
    def seconds(n):
        return text(f"{n:.3f}", sort=n)
    for effort in data["efforts"]:
        ref = by_version["1.9.2"][effort]
        ref_cases = ref["direct"]["cases"]
        matched = []
        for version, source, _ in versions:
            r = by_version[version][effort]
            d, n, edits, health = r["direct"], r["native"], r["edits"], r["health"]
            cases = d["cases"]
            native = n["cases"]
            if (any(r[k] != ref[k] for k in ("model", "model_revision", "draft_revision", "runtime_revision",
                    "guard", "cohort", "panel_sha256", "expert_budget_gib", "fixed_expert_cache_gib",
                    "timeout_s", "temperature", "output_limit", "context_tokens", "renderer_sha256"))
                    or any(n[k] != ref["native"][k] for k in (
                        "native_harness_revision", "stream_guard", "run_budget_s", "turn_limit"))
                    or r["fixed_expert_cache_gib"] != 13 or r["expert_budget_gib"] != 21
                    or r["context_tokens"] != 65536 or r["reported_capacity_tokens"] < 65536
                    or not r["restored"] or not n["observer_closed"] or not n["fully_verified"]
                    or n["completed"] != 2 or not (n["uncached"] == n["matching_engine_calls"] == n["engine_calls"])
                    or set(native) != {"delegation", "code_repair"} or not all(t["provider_verified"] for t in native.values())
                    or not d["engine_effort_verified"] or d["measured"] != 54 or d["uncached_verified"] != 54
                    or len(edits) != 3 or len(cases) != len(ref_cases) or len(cases) != 54
                    or len({(c["test_id"], c["case_id"]) for c in cases}) != 54
                    or any(c[k] != b[k] for c, b in zip(cases, ref_cases) for k in ("test_id","case_id","input_tokens"))
                    or any(c["status"] != "measured" or c["passed"] and not c["visible_answer"] for c in cases)
                    or d["correct"] != sum(c["passed"] for c in cases)
                    or d["empty"] != sum(not c["visible_answer"] for c in cases)
                    or d["cap_hits"] != sum(c["hit_output_limit"] for c in cases)
                    or d["code_passes"] != sum(c["passed"] for c in cases if c["test_id"] == "humaneval-plus")
                    or d["strict_non_code"] != sum(c["strict_passed"] is True for c in cases if c["test_id"] != "humaneval-plus")
                    or d["sum_request_s"] != round(sum(c["wall_s"] for c in cases), 4)):
                raise ValueError("Unmatched Splash comparison or incomplete grading")
            for field, key in (("median_decode_tok_s", "decode_tok_s"), ("median_first_visible_s", "first_visible_s"),
                               ("median_first_generated_s", "first_token_s")):
                if d[field] != round(median(c[key] for c in cases if c[key] is not None), 6):
                    raise ValueError("Invalid Splash median")
            identity = [text(effort.title()), text(version, href=url(source))]
            matched.append(identity + [count(d["correct"]), count(d["empty"]), numeric(d["sum_request_s"] / 60),
                           numeric(d["median_decode_tok_s"]), seconds(d["median_first_generated_s"]),
                           seconds(d["median_first_visible_s"]), count(54 - d["empty"]),
                           count(sum(c["output_tokens"] for c in cases))])
            checks.append(identity + [count(sum(e["exact"] for e in edits)), numeric(median(e["decode_tok_s"] for e in edits)),
                          count(sum(bool(c["passed"]) for c in native.values())), numeric(sum(c["wall_s"] for c in native.values())),
                          numeric(health["min_host_available_gib"]), numeric(health["peak_swap_growth_mib"])])
        highlight_best(matched, [2])
        timings.extend(matched)
    return [
        table("splash-193-compare", "Mac B · Qwen4 across three Splash releases",
              ["Effort", "Splash", "Correct (/54)", "Blank (/54)", "Request time (min)", "Median decode (tok/s)",
               "First generated (s)", "First visible (s)", "Visible replies (/54)", "Output (tokens)"], timings,
              "Compare releases at the same effort. Highlights mark the most correct answers in each group. "
              "Each passing case earns one point. The first-token columns show medians. First visible excludes empty replies. "
              "Total time includes misses. Output length varies. Each configuration ran once.", source=method),
        table("splash-193-checks", "Mac B · exact edits, Hermes and memory by release",
              ["Effort", "Splash", "Exact edits (/3)", "Median edit (tok/s)", "Hermes (/2)",
               "Hermes total (s)", "Min available (GiB)", "Peak swap growth (MiB)"], checks,
              "Edit probes require exact output. The two separate Hermes tasks test delegation and code repair. "
              "Wall time includes tools and varies with call count. Available memory and swap cover the whole Mac.", source=method),
        *splash_pilot_tables(data, path, method, updated=True, mac_b_193=True),
    ]


def matched_splash_dec26():
    """Only compare the same machines, prompts, settings and physical cache budget."""
    path = "results/architecture-sweep/dec26-splash-matched.json"
    method = "docs/dec26-splash-matched.md"
    data = read_json(ROOT / path)
    reference = read_json(ROOT / "results/architecture-sweep/dec25-evening.json")
    controls = {(r["host"], r["reasoning"]): r for r in data["runs"]}
    timings, checks = [], []
    for new in reference["runs"]:
        pair = new["host"], new["reasoning"]
        if pair not in controls:
            continue
        old = controls[pair]
        if (old["splash_revision"] != "4250b8664936b2cfb21d556bea517c9dfe1961a8" or
                new["splash_revision"] != "9b9c018a3c98277a1c245917b24a96858ec18f5a" or
                old["fixed_expert_cache_gib"] != 13 or old["expert_budget_gib"] != 21 or
                any(old[k] != new[k] for k in ("model", "model_revision", "runtime_revision", "draft_revision",
                    "panel_sha256", "guard", "cohort", "renderer_sha256", "temperature", "context_tokens",
                    "output_limit", "timeout_s", "expert_budget_gib", "fixed_expert_cache_gib")) or
                any(old["native"][k] != new["native"][k] for k in (
                    "native_harness_revision", "stream_guard", "run_budget_s", "turn_limit"))):
            raise ValueError("Mismatched Splash runtime comparison")
        a, b = old["direct"], new["direct"]
        inputs = [[(c["test_id"], c["case_id"], c["input_tokens"]) for c in d["cases"]] for d in (a, b)]
        if inputs[0] != inputs[1] or len(inputs[0]) != 54:
            raise ValueError("Different pilot or input token counts")
        for version, r, source in (("1.9.1", old, path), ("1.9.2", new, "results/architecture-sweep/dec25-evening.json")):
            d, n, edits, health = r["direct"], r["native"], r["edits"], r["health"]
            if len(edits) != 3 or not n["observer_closed"] or not r["restored"]:
                raise ValueError("Incomplete Splash runtime control")
            identity = [text(pair[0], href=url(source)), text(pair[1].title()), text(version)]
            def count(value):
                return text(value, sort=value)
            timings.append(identity + [count(d["correct"]), count(d["empty"]), numeric(d["sum_request_s"]/60),
                           numeric(d["median_decode_tok_s"]), numeric(d["median_first_visible_s"]),
                           count(sum(c["output_tokens"] for c in d["cases"]))])
            checks.append(identity + [count(sum(e["exact"] for e in edits)), numeric(median(e["decode_tok_s"] for e in edits)),
                          count(sum(bool(c["passed"]) for c in n["cases"].values())), numeric(sum(c["wall_s"] for c in n["cases"].values())),
                          numeric(health["min_host_available_gib"]), numeric(health["peak_swap_growth_mib"])])
    if len(timings) != 2 * len(data["runs"]):
        raise ValueError("Missing release reference")
    return [
        table("splash-fixed-cache", "Qwen4 · Splash at the same 13 GiB expert cache",
              ["System", "Effort", "Splash", "Correct (/54)", "Blank (/54)", "Pilot (min)",
               "Median decode (tok/s)", "First visible (s)", "Output (tokens)"], timings,
              "Compare versions within each Mac and effort. One point per correct answer. Time includes misses and empty replies. "
              "First visible is the median for replies returning text. Changing the number of generated tokens changes completion time. "
              "The 54 cases sample seven datasets. The score does not estimate IQ.", source=method),
        table("splash-fixed-tasks", "Splash · fixed-cache edits, Hermes checks and memory",
              ["System", "Effort", "Splash", "Exact edits (/3)", "Median edit (tok/s)", "Hermes (/2)",
               "Hermes total (s)", "Min available (GiB)", "Peak swap growth (MiB)"], checks,
              "Three separate edit probes checked exact output. Hermes earns one pass for verified child delegation and one for "
              "an independently tested code repair. These are separate from the 54 cases. Memory readings cover the whole system.", source=method),
        *splash_pilot_tables(data, path, method, updated=True, fixed_control=True),
        *splash_native_repeats(data, path, method)]


def evening_dec25():
    path = "results/architecture-sweep/dec25-evening.json"
    method = "docs/dec25-evening.md"
    data = read_json(ROOT / path)
    return [*evening_rollup(data, path, method),
            *splash_pilot_tables(data, path, method, updated=True),
            *seppia_085_dec25(path, method)]




def ninfer_dec24():
    path = "results/architecture-sweep/dec24-runtime-checks.json"
    method = "docs/dec24-runtime-checks.md"
    batch = read_json(ROOT / path)["windows"]
    direct, native = batch["direct"], batch["native"]
    prior = read_json(ROOT / "results/architecture-sweep/dec23-standalone/windows.json")
    if any(direct[k] != prior[k] for k in ("context_tokens", "output_limit", "timeout_s", "temperature", "panel_sha256", "code_grader_sha256")):
        raise ValueError("Mismatched Windows pilot settings")
    bases = {(p["host"],p["effort"]):p for p in prior["panels"] if p["configuration"] == "ninfer-0.27.0"}
    questions = {p["receipt_sha256"]:p["questions"] for p in batch["cases"]["panels"]}
    routes = {r["host"]:r for r in direct["routes"]}
    if len(questions) != 6 or set(routes) != {"Windows 3090 A","Windows 3090 B"}:
        raise ValueError("Missing pilots or Windows hardware")
    pilots, placement, probes, tasks = [], [], [], []
    series = []
    def count(n):
        return text(n, sort=n)
    for p in direct["panels"]:
        host, effort = p["host"], p["effort"]
        ref = bases.pop((host,effort))
        now = p["summary"]
        old = ref["summary"]
        q = questions.pop(p["receipt_sha256"])
        if (p["verified_effort"] != effort or effort not in ("off","low","high")
                or any(ref[k] != v for k,v in p["baseline"].items()) or len(q) != 54
                or now["correct"] != sum(v["passed"] for v in q) or now["cached_tokens"] != 0
                or now["strict_correct"] != sum(v["strict_passed"] if v["strict_passed"] is not None else v["passed"] for v in q)
                or now["code_correct"] != sum(v["passed"] for v in q if v["test_id"] == "humaneval-plus")
                or now["limit"] != sum(v["hit_output_limit"] for v in q)
                or now["blank"] != sum(not v["visible_answer"] for v in q)):
            raise ValueError("Direct timing or grading mismatch")
        budget = routes[host]["requested_vram_headroom_mib"]
        pilots.append([text(host, detail=f"{budget:,} MiB reserve", href=url(path)), text(effort.title()),
                       count(now["correct"]), numeric(now["summed_requests_s"]/60), count(now["code_correct"]),
                       count(now["strict_correct"]), count(now["blank"]), count(now["limit"]),
                       numeric(now["sustained_decode_tok_s"]), numeric(now["median_decode_tok_s"]),
                       numeric(now["median_first_token_s"]), numeric(now["median_first_visible_s"]),
                       count(now["reported_reasoning_tokens"]), count(now["output_tokens"]),
                       count(old["correct"]), numeric(old["sustained_decode_tok_s"]),
                       count(now["answers_unchanged"])])
        series.append((host,effort,q))
    if bases or questions:
        raise ValueError("Unpaired pilot")
    labels = {"coding":"Coding", "agentic":"Delegation", "websearch":"Offline search",
              "troubleshooting":"Troubleshooting","image_generation":"SVG illustration",
              "dashboards":"Interactive dashboard","object_design":"Printable object"}
    for route in native["routes"]:
        host = route["host"]
        r = routes[host]
        if (r["route_fingerprint"] != route["route_fingerprint"] or not route["restored"]
                or not route["listener_closed"] or len(route["tasks"]) != 7
                or {x["category"] for x in route["tasks"]} != set(labels)
                or sum(x["grade"] for x in route["tasks"]) != route["summary"]["points_observed"]):
            raise ValueError("Native suite evidence missing")
        for t in route["tasks"]:
            w = t["wire"]
            if (t["status"] != "complete" or t["reasoning_effective"] != "Low"
                    or not (w["requests"] == w["explicit_low_count"] == w["rendered_low_count"])
                    or sum(c["max_points"] for c in t["rubric"]) != 100
                    or sum(c["points"] for c in t["rubric"]) != t["grade"]):
                raise ValueError("Check task rubric or reasoning trace")
            misses = [c["name"] for c in t["rubric"] if c["points"] < c["max_points"]]
            checks = [f'{c["points"]:g}/{c["max_points"]:g} · {c["name"]}' for c in t["rubric"]]
            tasks.append([text(labels[t["category"]]), text(host), text("Low"),
                         numeric(t["grade"]), text(" · ".join(misses) or "All checks passed", checks=checks),
                         numeric(t["wall_s"]), numeric(t["decode_tok_s"],detail=None if t["matched_timing_eligible"] else "Reduced output room"),
                         count(w["requests"]), count(w["reduced_reserve_requests"]), count(w["measured_output_tokens"]),
                         count(t["reasoning_tokens"]) if t["reasoning_tokens"] is not None else numeric(None),
                         numeric(t["median_request_first_generated_s"]), numeric(t["first_visible_s"])])
        engine = r["engine"]
        sample = r["shared_code"]
        if not engine["cuda_graph"] or r["vram_only_experts"] + r["ram_experts"] != 10240:
            raise ValueError("Unexpected expert placement or graph configuration")
        for tier in ("short","medium","long"):
            v = sample["medians"][tier]
            probes.append([text(host),count(v["prompt_tokens"]),count(sample["reliable_samples_by_tier"][tier]),
                           numeric(v["prefill_tokens_per_second"]), numeric(v["decode_tokens_per_second"]),
                           numeric(v["first_token_seconds"]),numeric(v["request_seconds"])])
        for mode, label in [
            ("GPU only","Experts in host RAM"),
            ("GPU + RAM","Measured with a file-backed n-gram sidecar"),
            ("GPU + RAM + SSD","No verified expert reads from physical storage"),
            ("CPU only","GPU kernels active")]:
            measured = mode == "GPU + RAM"
            placement.append([text(host),text(mode),text("Measured" if measured else "Unverified",detail=label),
                              *([count(r[k]) for k in ("requested_vram_headroom_mib","vram_only_experts","ram_experts","loaded_free_vram_mib")]
                                  if measured else [numeric(None) for _ in range(4)])])
    series.sort(key=lambda s:(s[0],("off","low","high").index(s[1])))
    cases = []
    for items in zip(*(s[2] for s in series)):
        item = items[0]
        if len({(i["test_id"],i["ordinal"]) for i in items}) != 1:
            raise ValueError("Mismatched Windows case order")
        row = [count(item["ordinal"]), text(item["test_id"])]
        for i in items:
            result = "Capped" if i["hit_output_limit"] else ("Correct" if i["passed"] else "Miss")
            if i["loop_detected"]:
                result += " · loop"
            if i["passed"] and i["strict_passed"] is False:
                result += " · extracted"
            row.append(text(result, detail=f'{i["decode_tok_s"]:.2f} tok/s · {i["wall_s"]:.2f} s'))
        cases.append(row)
    return [
        table("ninfer-effort","Qwen4 · NInfer 0.28.0 on RTX 3090",
          ["System","Reasoning","Correct (/54)","Request time (min)","Code (/4)","Strict + code (/54)","Blank (/54)","Capped (/54)",
           "Sustained (tok/s)","Median (tok/s)","First token (s)","First visible (s)","Reasoning (tokens)","Generated (tokens)",
           "0.27 correct (/54)","0.27 sustained (tok/s)","Same final text (/54)"], pilots,
          "Each accepted answer earns one point. Strict requires the exact format on 50 cases plus four tested programs. Blanks count as misses. Medium maps to High. A used the previous memory budget. B needed a larger reserve, so its older results are context only. Times to first token and visible text are medians. One trial per setting.", source=method),
        table("ninfer-hermes","Qwen4 · native Hermes task grades",
          ["Task","System","Reasoning","Points (/100)","Grading checks","Wall (s)","Decode (tok/s)","Calls","Reduced reserve (calls)","Generated (tokens)","Reasoning (tokens)","First token per call (s)","First visible (s)"], tasks,
          "Open the scoring criteria in each row for credits and deductions. One run per task with Low verified in the server trace. Wall time includes tools. Illustration gets a grade, but some calls had less than 32,768 tokens of output space. First token per call is a median. A dash indicates unavailable telemetry.", source=method),
        table("ninfer-cases","NInfer · outcomes on the same 54 questions",
          ["Case","Dataset",*[host[-1]+" · "+effort.title() for host,effort,_ in series]],cases,
          "A and B are the two Windows 3090 systems. Extracted means the normalized answer passed and the strict format failed. Loop flags identify runtime interventions. Capped responses had no visible answer. Speeds are decode rates and times cover the request. Dataset questions and answer keys stay private.", source=method),
        table("ninfer-placement","NInfer · where the experts ran",
          ["System","Placement","Evidence","GPU reserve (MiB)","GPU experts","Host experts","Free after load (MiB)"],placement,
          "Both systems used CUDA graphs, an INT8 KV cache and a 64,000-token window. The initial B run stopped at 510 MiB free before the first question. Its separate completed run used a larger reserve and disabled INT8 mixing. Other placement modes have no qualifying measurement for this build.", source=method),
        table("ninfer-code-probes","NInfer · short code generation probes",
          ["System","Input (tokens)","Runs","Prompt (tok/s)","Decode (tok/s)","First token (s)","Request (s)"],probes,
          "Median of three 128-token speed probes per input tier. Both machines also passed the separate 9,721-token recall check. These short probes do not assess program correctness or establish sustained agent speed.", source=method)
    ]


def apple_runtime_checks():
    path = "results/architecture-sweep/dec24-runtime-checks.json"
    method = "docs/dec24-runtime-checks.md"
    data = read_json(ROOT / path)["apple"]
    tasks, controls, replay, nano = [], [], [], []
    for host in ("Mac A", "Mac B"):
        for key, label in (("qwen4", "AtomicChat Qwen4 Uncensored"), ("gemma", "Gemma 4 Heretic")):
            run = data["native"]["hosts"][host][key]
            cases, short = run["native"]["cases"], run["controls"]
            if ([c["case"] for c in cases] != ["wire_preflight", "inventory"] or
                    not all(c["provider_verified"] and c["passed"] for c in cases)
                    or len(short) != 2 or not run["ticket"]["passed"]):
                raise ValueError("Native Hermes receipt mismatch")
            model = text(label, href=url(path), detail=data["native"]["models"][key]["quant"])
            for name, case in zip(("Delegation", "Code repair"), cases):
                tasks.append([text(host), model, text(name), text("Low requested"), text("Passed"),
                              numeric(case["wall_s"]), text(case["output_tokens"]),
                              numeric(case["decode_tok_s"]), numeric(case["e2e_tok_s"])])
            counts = [sum(c[field] for c in short) for field in ("exact_visible", "reasoning_observed", "passed")]
            controls.append([text(host), model, text("Off"), *[text(n) for n in counts],
                             text("Distinct" if run["template_matches"] == ["low"] else "Shared"),
                             text("Passed"), numeric(run["ticket"]["wall_s"])])
        target = data["inferrax"]["hosts"][host]
        if not target["matched"] or len(target["trials"]) != 4:
            raise ValueError("Incomplete paired replay")
        for case, name in (("python", "Python"), ("chat", "Chat")):
            for index, order in (("3", "Plain first"), ("4", "Draft first")):
                left, right = [target["trials"][m + index][case] for m in ("p", "d")]
                for arm in (left, right):
                    if ([s["repeat"] for s in arm["samples"]] != [0, 1, 2, 3] or
                            not all(s["output_tokens"] == 128 for s in arm["samples"])):
                        raise ValueError("Missing matched 128-token samples")
                plain, draft = left["median_decode_tok_s"], right["median_decode_tok_s"]
                replay.append([text(host), text(name, href=url(path)), text(order), text("Off"),
                               numeric(plain), numeric(draft), numeric(100 * (draft / plain - 1)),
                               numeric(left["median_e2e_tok_s"]), numeric(right["median_e2e_tok_s"])])
        run = data["nanoattention"]["hosts"][host]
        for key, name in (("gpu", "GPU only"), ("default", "GPU + Neural Engine")):
            m = run["metrics"][key]
            subset = [s for s in run["trial_data"] if s["mode"] == key]
            if len(subset) != 3 or m["exact_rows"] != sum(s["exact_rows"] for s in subset):
                raise ValueError("Nanoattention receipt mismatch")
            nano.append([text(host), text(name, href=url(path)), numeric(m["prefill_tok_s"]),
                         numeric(m["prefill_ms"] / 1000), numeric(m["decode_tok_s"]),
                         numeric(next((s["ane"]["init_ms"] / 1000 for s in subset if s["ane"].get("cold")), None)),
                         text(m["exact_rows"]), text(m["ordered_runs"]), text(m["exact_runs"])])
    return [
        table("apple-hermes-tasks", "Hermes · AtomicChat Qwen4 and Gemma 4",
              ["System", "Model", "Task", "Reasoning", "Result", "Wall (s)", "Output (tokens)", "Decode (tok/s)", "End to end (tok/s)"], tasks,
              "One native task per row. Delegation required a child call and a correct reply. Repair required an edit and independent tests. Decode uses generation time across all calls. End to end includes tools and prompts. Reasoning was observed, but its exact level was unverified. These checks do not establish general accuracy.", source=method),
        table("apple-reasoning-controls", "Did the model honor reasoning Off?",
              ["System", "Model", "Requested", "Correct text (/2)", "Reasoning seen (/2)", "Strict passes (/2)", "Low template", "Tool call", "Tool time (s)"], controls,
              "Two short checks required exact text without a reasoning stream. AtomicChat answered correctly but still reasoned. Gemma spent both 32-token allowances on reasoning. Neither qualified for the Off speed test. The separate two-turn tool check required a valid call and use of its result.", source=method),
        table("apple-dflash-replay", "Inferrax · does DFlash2 help when the run order changes?",
              ["System", "Workload", "Order", "Reasoning", "Plain (tok/s)", "DFlash2 (tok/s)", "Decode change (%)", "Plain end to end (tok/s)", "DFlash2 end to end (tok/s)"], replay,
              "Qwen4 with a derived 4-bit target. Each rate is the median of three timed 128-token streams after one warm-up. Change is relative to plain decode for that pair. Matched output hashes confirm agreement on these prompts only. Python improved in all pairs. Chat varied by run. These direct measurements exclude Hermes.", source=method),
        table("apple-nanoattention-glimmer", "Nanoattention · Glimmer 1.5 prompt processing and recall",
              ["System", "Mode", "Prefill (tok/s)", "Prefill (s)", "Decode (tok/s)", "Cold Neural Engine setup (s)", "Records (/18)", "In order (/3)", "Exact output (/3)"], nano,
              "Three trials per mode, each with the same 1,368-token input and six requested records. Rates and prefill times are medians. Cold setup was measured once and is separate from prefill. Every reply contained all six records in order but added text, so none met the six-line format.", source=method),
    ]


def apple_dec24_followup():
    path = "results/architecture-sweep/dec24-standalone.json"
    method = "docs/dec24-standalone.md"
    old = "results/architecture-sweep/dec24-apple.json"
    data, xl = read_json(ROOT/path), read_json(ROOT/old)["qwen4"]
    km = data["qwen4_km"]
    rates, tasks, experts, differences = [], [], [], []
    for host in ("Mac A", "Mac B"):
        n = data["nemochonk"]["hosts"][host]
        i = data["inkling"]["hosts"][host]
        checks, arms = [], []
        for name, model, link in [("UD-Q4_K_XL", xl, old), ("UD-Q4_K_M", km, path)]:
            b = model["hosts"][host]
            p = b["pilot_low"]
            timing = data["qwen4_xl_timing"][host] if model is xl else p
            obs, = [x for x in b["observations"] if x["expert_budget_gib"] == 21]
            cases = obs["cases"]
            if (len(cases) != 54 or sum(v["passed"] for v in cases) != p["passed"]
                    or p["panel_sha256"] != n["panel_sha256"] or p["engine_budget_gib"] != 21
                    or [(v["test_id"], v["case_id"]) for v in cases] != [(v["test_id"], v["case_id"]) for v in n["cases"]]):
                raise ValueError("Pilot mismatch")
            arms.append(cases)
            rates.append([text(host), text(name, href=url(link)), text("Low"), text(p["passed"]), text(p["strict_passed"]),
                          text(p["visible_answers"]), text(p["output_limit"]), numeric(p["median_decode_tok_s"]),
                          numeric(timing["median_first_generated_s"]), numeric(timing["median_first_visible_s"]),
                          numeric(timing["summed_wall_s"]/60)])
            checks.append(("Qwen4 " + name, "Splash", [b["native_hermes_low"]["cases"][k] for k in ("delegation","code_repair")], link))
        for left, right, large in zip(*arms, n["cases"]):
            if all(x["passed"] for x in (left, right, large)):
                continue
            row = [text(host), text(left["test_id"]), text(left["case_id"])]
            for x in (left, right, large):
                result = "Passed" if x["passed"] else ("Capped" if x["hit_output_limit"] else "Missed")
                row += [text(result), numeric(x["wall_s"])]
            differences.append(row)
        checks.extend([("NemoChonk 95B", "Inferrax", n["native"]["cases"], path),
                       ("Inkling 2 Mini", "llama.cpp", i["native"]["cases"], path)])
        for name, engine, records, link in checks:
            if len(records) != 2 or not all(c["provider_verified"] and c["passed"] for c in records):
                raise ValueError("Missing native acceptance")
            a, b = records
            tasks.append([text(host), text(name, href=url(link)), text(engine), text("Low requested"), text("2/2"),
                          numeric(a["wall_s"]), numeric(b["wall_s"]), numeric(a["e2e_tok_s"]), numeric(b["e2e_tok_s"])])
        for stop in n["stopped_attempts"]:
            experts.append([text(host), text(stop["expert_cache_gib"]), text("Swap stop"), text("Low requested"),
                            *[numeric(None) for _ in range(6)], numeric(stop["resources"]["peak_swap_growth_mib"])])
        if len(n["cases"]) != 54 or any(c["status"] != "measured" for c in n["cases"]):
            raise ValueError("Missing 95B grades")
        experts.append([text(host), text(n["expert_cache_gib"]), text("Complete", href=url(path)), text("Low requested"),
                        text(n["passed"], detail=f'Strict {n["strict_passed"]}/50 non-code'), text(n["visible"]),
                        numeric(n["median_decode_tok_s"]), numeric(n["median_first_generated_s"]), numeric(n["median_first_visible_s"]),
                        numeric(n["wall_s"]/60), numeric(n["resources"]["peak_swap_growth_mib"])])
    return [
        table("apple-qwen4-quants", "Qwen4 · Does the smaller quant save time?",
            ["System","Quant","Reasoning","Correct (/54)","Strict (/50)","Visible (/54)","Capped (/54)","Median decode (tok/s)","First token (s)","First visible (s)","Total requests (min)"], rates,
            "The smaller quant decoded faster on both Macs. On Mac A an extra capped answer added minutes. Each accepted answer earns one point. Strict checks the format of 50 non-code answers. Times to first token and first visible text are medians. Missing answers count as misses and have no visible time. Both runs used 65,536 tokens, 21 GiB of experts and DFlash2.", source=method),
        table("apple-nemochonk", "NemoChonk Nano 95B · independent 48 GiB runs",
            ["System","Expert cache (GiB)","Status","Reasoning","Correct (/54)","Visible (/54)","Median decode (tok/s)","First token (s)","First visible (s)","Total requests (min)","Peak swap growth (MiB)"], experts,
            "The 19 GiB cache on Mac B exceeded the swap limit before the pilot. A fresh 12 GiB run finished. Both completed runs missed the same six cases. Each correct answer earns one point. First-token and first-visible medians use observed events. Different memory budgets prevent a hardware ranking. The engine advertised 131,072 tokens. These are short questions.", source=method),
        table("apple-pilot-misses", "Which answers changed?",
            ["System","Task set","Case ID","Qwen4 XL","XL time (s)","Qwen4 K_M","K_M time (s)","95B","95B time (s)"], differences,
            "Only cases missed by at least one configuration appear. A capped generation used its 32,768 tokens without a final answer. Other misses returned an answer that failed the scoring rule or an independent coding test. Compare outcomes per question. Context, hardware budget and model differ on the 95B run.", source=method),
        table("apple-native-followup", "Hermes · delegation and code repair",
            ["System","Model","Runtime","Reasoning","Accepted (/2)","Delegate (s)","Repair (s)","Delegate end to end (tok/s)","Repair end to end (tok/s)"], tasks,
            "Each native task ran once. Delegation needed a verified child call and a correct reply. Code repair needed an actual edit and passing independent tests. End-to-end throughput includes prompts and tool time. Faster completion matters more than a high token rate on longer answers. Low was requested throughout. The engines may implement it differently.", source=method),
    ]


def bienenelfe_low_table():
    datafile = "results/architecture-sweep/dec24-bienenelfe.json"
    d = read_json(ROOT/datafile)
    xl = read_json(ROOT/"results/architecture-sweep/dec24-apple.json")["qwen4"]
    rows = []
    for key in ("Mac A","Mac B"):
        q, b = xl["hosts"][key], d["hosts"][key]
        a, c = q["pilot_low"], b["pilot_low"]
        if a["panel_sha256"] != d["panel_sha256"] or a["engine_budget_gib"] != 21 or b["original_speed_qualified"]:
            raise ValueError("Unexpected comparison arms")
        base, = [x["cases"] for x in q["observations"] if x["expert_budget_gib"] == 21]
        if [(r["test_id"],r["case_id"]) for r in base] != [(r["test_id"],r["case_id"]) for r in c["cases"]]:
            raise ValueError("Question mismatch")
        for name, m, records, tasks, link in [
                ("Qwen4 XL · oMLX + Splash",a,base,[q["native_hermes_low"]["cases"][k] for k in ("delegation","code_repair")],"results/architecture-sweep/dec24-apple.json"),
                ("Bienenelfe Mini · llama.cpp",c,c["cases"],b["native_hermes_low"],datafile)]:
            if len(records)!=54 or sum(v["passed"] for v in records)!=m["passed"] or not all(v["passed"] and v["provider_verified"] for v in tasks):
                raise ValueError("Incomplete comparison")
            rows.append([text(key),text(name,href=url(link)),text("Low"),
                         text(f'{m["passed"]}/54',sort=m["passed"],detail=f'Strict {m["strict_passed"]}/50 non-code'),
                         text(m["visible_answers"]),text(m["output_limit"]),numeric(m["median_decode_tok_s"]),
                         numeric(sum(r["wall_s"] for r in records)/60),
                         numeric(tasks[0]["wall_s"],detail="Pass"),numeric(tasks[1]["wall_s"],detail="Pass")])
    return table("apple-bienenelfe-low","Low reasoning · Qwen4 and Bienenelfe Mini",
        ["System","Model and stack","Reasoning","Correct (/54)","Visible (/54)","Capped (/54)","Median decode (tok/s)","Total requests (min)","Hermes delegation (s)","Hermes repair (s)"],rows,
        "One point per accepted answer across 54 selected questions. Code must pass isolated tests. Strict requires the requested format. Decode includes reasoning. The last two timings are separate native Hermes tasks. Bienenelfe failed arithmetic with reasoning off. This Low diagnostic used the same questions on both Macs. Select a model for individual results.",
        source="docs/dec24-bienenelfe.md")


def apple_dec24():
    path = "results/architecture-sweep/dec24-apple.json"
    figures = read_json(ROOT/path)
    source = "docs/dec24-apple.md"
    pilots, workflows, cores, off, rates = [], [], [], [], []
    for host, r in figures["qwen4"]["hosts"].items():
        for p in [r["pilot_low"], *r.get("other_pilots", [])]:
            if p["planned"] != 54 or sum(c["passed"] for c in p["tests"].values()) != p["passed"]:
                raise ValueError("Invalid pilot totals")
            pilots.append([text(host, href=url(path)), text("Low",detail="Requested"),text(p["engine_budget_gib"]),
                text(f'{p["passed"]}/54',sort=p["passed"],detail=f'Strict {p["strict_passed"]}/50 non-code · Code {p["tests"]["humaneval-plus"]["passed"]}/4'),
                numeric(p["median_decode_tok_s"]), text(p["visible_answers"]), text(p["output_limit"]),
                numeric(p["measured_wall_s"]/60),numeric(p["capped_wall_s"]/60),text(f'{p["pressure_warnings"]}/{p["total_health_samples"]}'),numeric(p["min_host_available_gib"]),numeric(p["peak_swap_growth_mib"])])
        h = r["native_hermes_low"]
        for key, label in [("delegation","Delegation"),("code_repair","Code repair")]:
            c = h["cases"][key]
            workflows.append([text(host, href=url(path)), text(label), text("Low"),text("Pass" if c["passed"] else "Fail"),
                numeric(c["wall_s"]),numeric(c["decode_tok_s"]), numeric(c["e2e_tok_s"]),text(c["output_tokens"]),text(c["reasoning_tokens"]),text(c["parent_calls"]+c["child_calls"])])
        off.append([text(host), text("oMLX + Splash · DFlash2"),numeric(r["python_off"]["last_3_median_stream_decode_tok_s"]),numeric(r["chat_off"]["last_3_median_stream_decode_tok_s"])])
        for test in figures["inferrax"]["runs"][host]:
            off.append([text(host), text("Inferrax · "+test["mode"],detail="Re-quantized diagnostic copy"),numeric(test["python_tok_s"]),numeric(test["chat_tok_s"])])
        for n in (1,128,512):
            v = {d["label"]:d for d in figures["expert"][host] if d["positions"]==n}
            cores.append([text(host),text(n,sort=n),text(v["cpu+ane"]["placement"]),*[numeric(v[k]["median_us"]) for k in ["cpu","cpu+ane","cpu+gpu","all","mlx-gpu"]]])
        for x in figures["kv"][host]:
            rates.append([text(host),text(x["fixture"]),text(x["rows"],sort=x["rows"]),numeric(x["mse_drop_pct"]),numeric(x["affine"]["median_us"]),numeric(x["symmetric"]["median_us"])])
    return [
        table("apple-splash-pilot","Qwen4 · oMLX 0.8.9 with Splash 1.9.1 and DFlash2",
              ["System","Reasoning","Expert budget (GiB)","Correct (/54)","Median decode (tok/s)","Visible (/54)","Capped (/54)","Total (min)","Time on capped calls (min)","Warnings (samples/checks)","Min. available (GiB)","Swap growth (MiB)"],pilots,
              "UD-Q4_K_XL at 65,536 tokens. One point per correct answer on the same 54 selected problems. Code must pass isolated tests. Strict scoring adds formatting checks on the other 50. Reasoning tokens count toward speed. Compare equal expert budgets. Warning samples can cover a single continuous event. Select a system for the measured data.",source=source),
        table("apple-splash-hermes","Hermes · two live workflows on each Mac",
              ["System","Task","Reasoning","Outcome","Wall time (s)","Decode (tok/s)","End to end (tok/s)","Generated (tokens)","Reasoning (tokens)","Model calls (count)"],workflows,
              "Both used 21 GiB expert budgets. Delegation requires a verified child call and correct final answer. Repair requires a real edit, unchanged fixtures and both visible and independent tests. Wall time includes tool work. Decode includes reasoning.",source=source),
        table("apple-off-stream","Qwen4 · short streams with reasoning off",
              ["System","Serving stack","Python (tok/s)","Explanation (tok/s)"],off,
              "Median of the final three 128-token streams per prompt. Both prompts stop at a fixed length. Inferrax used an experimental second quantization. Only its two rows on the same Mac isolate the draft effect. Background transfers were active.",source=source),
        table("apple-expert-plan","Qwen4 · one expert on Core ML and MLX",
              ["System","Input positions (count)","CPU + ANE plan","CPU (µs)","CPU + ANE (µs)","CPU + GPU (µs)","All (µs)","MLX GPU (µs)"],cores,
              "Lower median latency is better. Core ML permits CPU fallback. The plan identifies the preferred device. Independent energy readings did not establish Neural Engine activity. A single expert excludes routing, attention and generation.",source=source),
        table("apple-sushi","Sushi · 8-bit KV cache write kernels",
              ["System","Input","Rows (count)","MSE reduction (%)","Affine (µs)","Symmetric (µs)"],rates,
              "Positive reductions indicate lower mean squared reconstruction error. Lower median append latency is faster. Scale metadata raises storage from 8.5 to 9 bits per component. Fixtures include a projection proxy. No answer accuracy was measured here.",source=source)
    ]


def december_evening_tables():
    folder = "results/architecture-sweep/dec23-standalone/"
    mac, win = folder+"omlx.json", folder+"windows-native.json"
    om = read_json(ROOT/mac)
    cases = read_json(ROOT/folder/"omlx-cases.json")["panels"]
    details = {x["receipt"]:x["questions"] for x in cases}
    apple, recall, jobs, windows, placement = [], [], [], [], []
    if len(details) != len(cases) or len(details) != len(om["panels"]):
        raise ValueError("Duplicate or missing oMLX grades")
    for p in om["panels"]:
        s, q = p["summary"], details[p["source_sha256"]]
        eff, verified = p["reasoning_requested"], p["renderer"]["effort"]
        if (s["n"] != 54 or [t["ordinal"] for t in q] != list(range(1,55))
                or sum(t["passed"] for t in q) != s["correct"]
                or sum(not t["visible_answer"] for t in q) != s["blanks"]
                or sum(t["hit_output_limit"] for t in q) != s["cutoffs"]
                or p["renderer"]["prompt_counts_verified"] != 54
                or verified != ("high" if eff == "medium" else eff)):
            raise ValueError("Invalid oMLX panel")
        apple.append([text(p["host"], href=url(folder+"omlx-cases.json")), text("oMLX 0.8.9"),
                      text(eff.title(), detail="Rendered High" if eff == "medium" else "Verified"),
                      text(str(s["correct"])+"/54", sort=s["correct"],detail=f'Strict {s["strict_correct"]}/54 · Code {p["subsets"]["humaneval-plus"]["correct"]}/4'),
                      numeric(s["median_decode_tok_s"]), numeric(s["median_first_visible_s"]),
                      numeric(s["summed_wall_s"]/60), text(s["blanks"],sort=s["blanks"]),
                      text(s["cutoffs"],sort=s["cutoffs"]), numeric(s["median_first_token_s"]),
                      text(f'{s["reasoning_tokens"]:,}',sort=s["reasoning_tokens"]),
                      numeric(p["blank_wall_s"]), numeric(p["edit_median_tok_s"])])
    tq = read_json(ROOT/folder/"tqllm-438-cases.json")["panels"]
    tq_cases = {(p["host"], p["arm"]): p["questions"] for p in tq}
    if len(tq_cases) != 4 or len(tq) != 4:
        raise ValueError("Wrong tqLLM arm count")
    for suffix in ("a", "b"):
        d = read_json(ROOT/folder/f"tqllm-438-mac-{suffix}.json")
        for key, name in (("base","tqLLM parent"),("candidate","tqLLM #438")):
            s = d["low_pilot"]["arms"][key]
            q = tq_cases[(d["host"], key)]
            if (s["attempted"] != 54 or s["provider_blocks"] or d["low_pilot"]["fixture_sha256"] != om["panels"][0]["panel_sha256"]
                    or [t["ordinal"] for t in q] != list(range(1,55))
                    or sum(t["passed"] for t in q) != s["correct"]
                    or sum(t["visible_answer"] for t in q) != s["visible_answers"]
                    or sum(t["hit_output_limit"] for t in q) != s["output_limit_hits"]):
                raise ValueError("Incomplete tqLLM measurements or different pilot")
            apple.append([text(d["host"], href=url(folder+"tqllm-438-cases.json")),text(name),text("Low",detail="Requested · thinking observed"),
                          text(f'{s["correct"]}/54',sort=s["correct"],detail=f'Strict {sum(t["strict_passed"] is True for t in q)}/50 non-code · Code {s["subsets"]["humaneval-plus"]["correct"]}/4'),
                          numeric(s["median_decode_tok_s"]),numeric(s["median_first_visible_s"]),numeric(s["total_wall_s"]/60),
                          text(54-s["visible_answers"],sort=54-s["visible_answers"]),
                          text(s["output_limit_hits"],sort=s["output_limit_hits"]),numeric(s["median_first_token_s"]),
                          text("—"),numeric(None),numeric(None)])
    ctx = om["context"]
    for t in ctx["summary"]:
        m = t["median"]
        runs = [r for r in ctx["samples"] if r["cycle"] == t["cycle"] and r["tier"] == t["tier"]]
        if len(runs)!=3 or sum(r["matched"] for r in runs)!=t["matched_codes"]:
            raise ValueError("Mismatch in recall evidence")
        recall.append([text(ctx["host"],href=url(mac)), text(str(t["tier"]//1024)+"K",sort=t["tier"]),
            text(t["cycle"].title()),text(f'{m["input_tokens"]:,}',sort=m["input_tokens"]),
            text(str(t["matched_codes"])+"/18",sort=t["matched_codes"]),numeric(m["first_token_s"]),
            numeric(m["first_visible_s"]),numeric(m["decode_tok_s"]),numeric(m["wall_s"])])
    def score(grade):
        return "—" if grade is None else f"{grade:g}/100"
    def deductions(task):
        criteria = task.get("rubric", [])
        losses = [f'{c["name"]} ({c["points"]:g}/{c["max_points"]:g})'
                  for c in criteria if c["points"] < c["max_points"]]
        return " · ".join(losses) or ("Full points" if criteria else "—")
    names = {"wire_preflight":"Read and delegate", "structured_tool":"Structured API call", "inventory":"Inventory repair",
        "dependency-stages":"Dependency repair", "websearch":"Controlled search", "image_generation":"SVG illustration",
        "object_design":"Object design", "dashboards":"Dashboard"}
    for j in om["workflows"]:
        k = j["case"]
        grade, file_grade = j.get("score"), j.get("file_score")
        out = score(grade) if file_grade is None else "File only · "+score(file_grade)
        if "passed" in j:
            out = "Pass" if j["passed"] else "Fail"
        if j.get("exclusion") and (grade is not None or j.get("decode_tok_s") is not None):
            raise ValueError("Excluded session cannot receive a session grade")
        jobs.append([text(names.get(k,k.title()),href=url(mac)),text(j["mode"],detail="Diagnostic" if j["diagnostic"] else "Primary"),
            text(j["effort"].title()),text(f'{j["window"]:,}',sort=j["window"]),
            text(out,sort=grade,detail=j.get("exclusion") or "Completed"),
            numeric(j["wall_s"]),numeric(j.get("decode_tok_s")),numeric(j.get("e2e_tok_s")),
            text(j.get("actions","—"),sort=j.get("actions")),text(j.get("unique_actions","—"),sort=j.get("unique_actions")),
            text(deductions(j))])
    native = read_json(ROOT/win)
    tags={"amp24":"llamAmpere 0.9.2.4","uns23":"Unsloth b13559-mix","sep83":"Seppia 0.8.3","nin23":"NInfer 0.27.0"}
    for r in native["routes"]:
        label = tags[r["tag"]]
        s = r["summary"]
        if (len({t["category"] for t in r["tasks"]}) != 7 or len(r["tasks"]) != 7
                or sum(t["matched_timing_eligible"] for t in r["tasks"]) != s["matched_decode_eligible_tasks"]
                or round(sum(t["points_observed"] for t in r["tasks"]), 2) != s["points_observed"]):
            raise ValueError("Inconsistent native task evidence")
        for t in r["tasks"]:
            k = t["category"]
            grade = t["grade"]
            assessed = t.get("assessed_score")
            partial = f'{t["points_observed"]}/{assessed} assessed' if grade is None and assessed else ""
            windows.append([text(r["host"],href=url(win)), text(label),text(names.get(k,k.title())),
                text(t["reasoning_requested"].title(),detail=t.get("reasoning_effective")),
                text(score(grade),sort=grade,detail=partial or t["status"]), numeric(t.get("wall_s")),
                numeric(t.get("decode_tok_s"),detail=None if t["matched_timing_eligible"] else "Descriptive only"),
                text(t.get("tool_errors"),sort=t.get("tool_errors")),text(t.get("child_requests"),sort=t.get("child_requests")),
                text(deductions(t))])
        placement.append([text(r["host"],href=url(win)),text(label),text(r["placement"]),
                          text("Pass" if r["preflight"] else "Unverified"),
                          text(f'{s["completed"]}/7',sort=s["completed"]),
                          text(f'{s["graded"]}/7',sort=s["graded"]),
                          text(f'{s["points_observed"]}/{s["assessed_score"]}'),
                          numeric(s.get("median_decode_tok_s")),numeric(s["summed_wall_s"]/60),
                          text(f'{s["matched_decode_eligible_tasks"]}/7',sort=s["matched_decode_eligible_tasks"]),
                          numeric(r["native_gpu_free_min_mib"])])
    return [
        table("apple-qwen4-pilot","Qwen4 · Mac reasoning and accuracy",
            ["System","Runtime","Requested reasoning","Correct (/54)","Median decode (tok/s)","First visible (s)","Total time (min)",
             "Blanks (count)","Cutoffs (count)","First token (s)","Reasoning (tokens)","Time on blanks (s)","Exact edit decode (tok/s)"],apple,
            "Same MXFP4 checkpoint and 54 questions. Each correct answer earns one point. Strict requires the requested format and code must pass isolated tests. All oMLX results use an adapted reader and draft. Medium repeats High. The three exact edit probes are separate from the scored pilot. oMLX measures streaming decode. tqLLM uses provider timings and confirms reasoning activity only. Unmatched prompts, timing methods and guards prevent a speed ranking. Dashes mark unavailable measures. Select a system for individual results.",source=mac),
        table("omlx-workflows","Qwen4 · oMLX task outcomes on Mac B",
            ["Task","Harness","Reasoning","Window (tokens)","Result (/100 or pass)","Wall time (s)","Decode (tok/s)",
             "End to end (tok/s)","Tool calls (count)","Distinct calls (count)","Criteria losing points (earned/possible)"],jobs,
            "Each workflow earns up to 100 rubric points. The four controls use pass or fail. A file grade covers only the saved output. A stopped or budget-limited session cannot qualify for speed. Diagnostics used a fresh profile and keep their own scores. Select a task to inspect the criteria.",source=mac),
        table("omlx-recall","Qwen4 · oMLX retrieval on Mac B",
            ["System","Tier (tokens)","Prompt","Actual input (tokens)","Codes (/18)","First token (s)","First visible (s)","Decode (tok/s)","Wall time (s)"],recall,
            "Low reasoning. Each row covers three prompts with six codes apiece, scored in order. Immediate repeats ran with prefix caching disabled. All timing values are medians. The 128K workflow diagnostics tested reply headroom separately.",source=mac),
        table("windows-dec23-native","RTX 3090 · Hermes completion and placement",
            ["System","Runtime","Measured placement","Preflight","Completed (/7)","Fully graded (/7)","Earned / assessed (points)","Median decode (tok/s)","Total time (min)","Eligible timings (/7)","Minimum free VRAM (MiB)"],placement,
            "Seven tasks worth 100 points each. Medians describe all tasks. Only tasks with verified Low and complete timing budgets can enter matched speed comparisons. Seppia verified the default only before the session. Four-way placement testing remains incomplete. The qwen4_fast reserve experiment measured direct inference only.",source=win),
        table("windows-dec23-tasks","RTX 3090 · Individual Hermes tasks",
            ["System","Runtime","Task","Requested reasoning","Grade (/100)","Wall time (s)","Decode (tok/s)","Tool errors (count)","Child requests (count)","Criteria losing points (earned/possible)"],windows,
            "Scores reflect verified task requirements. A dash preserves missing or incomplete grades. Search uses an offline fixture, illustration uses SVG and object design uses geometric checks. Select a system for criteria and deductions. Direct model speed is reported separately.",source=win)]


def fast_reasoning_table():
    path = "results/architecture-sweep/dec23-qwen4-fast-reasoning.json"
    data = read_json(ROOT / path)
    panels = {(p["host"], p["effort"], p["configuration"]): p for p in data["panels"]}
    if len(panels) != 12 or len(data["panels"]) != 12 or (data["context_tokens"], data["output_limit"],
            data["temperature"], data["timeout_s"]) != (64000, 32768, 0, 3600):
        raise ValueError("Incomplete two-host Qwen4 reasoning comparison")
    rows = []
    paired = {(p["host"], p["effort"]): p for p in data["comparisons"]}
    if len(paired) != 6 or len(data["comparisons"]) != 6:
        raise ValueError("Incomplete pairs")
    def score_cell(s):
        return text(f'{s["correct"]}/54', sort=s["correct"], detail=f'{s["accuracy_pct"]:.2f}% · Code {s["code_correct"]}/4')
    def speed_cell(s):
        return numeric(s["sustained_decode_tok_s"], detail=f'Median {s["median_decode_tok_s"]:.2f} tok/s')
    for h in ("Windows 3090 A", "Windows 3090 B"):
        for e in ("off", "low", "high"):
            pair = paired[h, e]
            if pair["paired_n"] != 54:
                raise ValueError("Incomplete paired evidence")
            measured = []
            for config in ("control", "hybrid"):
                p = panels[h, e, config]
                v, q = p["summary"], p["questions"]
                if (len(q) != 54 or v["n"] != 54 or sum(r["passed"] for r in q) != v["correct"]
                        or abs(100 * v["correct"] / 54 - v["accuracy_pct"]) > .006
                        or not valid_number(v["sustained_decode_tok_s"]) or v["sustained_decode_tok_s"] <= 0):
                    raise ValueError("Invalid Qwen4 reasoning evidence")
                measured.append(v)
            control, hybrid = measured
            if hybrid["correct"] - control["correct"] != pair["gained"] - pair["lost"]:
                raise ValueError("Score and paired outcomes disagree")
            row = [text(h, href=url(path)), text(e.title(), sort={"off": 0, "low": 1, "high": 2}[e]),
                   score_cell(control), score_cell(hybrid),
                   numeric(100 * hybrid["correct"] / control["correct"],
                           detail=f'{pair["gained"]} gained · {pair["lost"]} lost'),
                   speed_cell(control), speed_cell(hybrid),
                   numeric(control["summed_requests_s"] / 60), numeric(hybrid["summed_requests_s"] / 60),
                   numeric(control["median_first_visible_s"]), numeric(hybrid["median_first_visible_s"]),
                   text(f'{control["blank"]} / {hybrid["blank"]}'), text(f'{control["limit"]} / {hybrid["limit"]}')]
            for left, right in ((2, 3), (5, 6)):
                a, b = row[left]["sort"], row[right]["sort"]
                if a != b:
                    row[left if a > b else right]["rateMarker"] = "Higher in pair"
            rows.append(row)
    return table("qwen4-fast-reasoning", "Qwen4 on RTX 3090 · Accuracy and speed by reasoning effort",
                 ["System", "Reasoning", "Control (/54)", "Hybrid (/54)", "Score retained (%)",
                  "Control decode (tok/s)", "Hybrid decode (tok/s)", "Control time (min)", "Hybrid time (min)",
                  "Control first visible (s)", "Hybrid first visible (s)", "Blanks (control / hybrid)",
                  "Output limits (control / hybrid)"],
                 rows, "Each correct answer earns one point on the same 54 questions. Score retained divides the hybrid score by the control score. "
                 "Gains and losses count questions where only one route was right. Medium rendered as High. "
                 "Control uses llamAmpere with Xylolabs. Hybrid uses qwen4_fast with DFlash2. Quantization, cache and runtime differ. "
                 "Decode uses all output tokens divided by estimated decode seconds, including reasoning and unsuccessful attempts. "
                 "Time sums the requests. First visible is the median delay for replies with visible text. These direct tests complement the separate Low Hermes trials.",
                 source=path)



def glimmer_native_pair():
    path = "results/architecture-sweep/dec23-daily-qualification.json"
    entries = read_json(ROOT / path)["native_glimmer"]["hosts"]
    data = {(p["host"], p["reasoning_requested"]): p for p in entries}
    pins = ("model_revision", "draft_revision", "runtime_revision", "runtime_engine_sha256", "native_harness_revision")
    if len(data) != len(entries) or len({tuple(p[k] for k in pins) for p in entries}) != 1:
        raise ValueError("Check Glimmer pins and unique conditions")
    rows = []
    for host in ("Mac A", "Mac B"):
        group = []
        for i, mode in enumerate(("off", "off_zero", "low", "medium", "high")):
            receipt = data.get((host, mode))
            row = [text(host, href=url(path)), text("Off · zero budget" if mode == "off_zero" else mode.title(), sort=i)]
            group.append(row)
            if not receipt:
                row.extend([text("Pending"), text("Untested")] + [numeric(None) for _ in range(6)])
                continue
            if (not receipt["production_restored"] or receipt["context_tokens"] != 65536 or receipt["memory_cap"] != "20G"
                    or receipt["turn_limit"] != 64 or receipt["run_budget_s"] != 7200 or receipt["max_tokens_requested"] != 32768):
                raise ValueError("Glimmer settings or restoration inconsistent")
            tasks = {t["case"]: t for t in receipt["trials"]}
            pre = tasks["wire_preflight"]
            if receipt["status"] == "blocked":
                if len(tasks) != 1 or pre["wire_verified"] or receipt["reasoning_effective"] is not None:
                    raise ValueError("Check blocked Glimmer preflight")
                if mode == "off_zero":
                    if (not pre["zero_reasoning_reported"] or not pre["parent_zero_budget_verified"]
                            or pre["visible_text_calls"] or pre["tool_output_calls"] or pre["child_request_observed"]):
                        raise ValueError("Review Glimmer zero-budget diagnostics")
                    row.extend([text("Parent only", detail="0 reasoning tokens"),
                                text("Unscored", detail="No text or tool call")])
                else:
                    row.extend([text("Unverified", detail=f'Preflight reported {pre["reasoning_tokens"]} reasoning tokens'),
                                text("Unscored", detail="Preflight only")])
                row.extend(numeric(None) for _ in range(6))
                continue
            zero = mode == "off_zero"
            if zero and (receipt.get("thinking_token_budget") != 0 or any(t["reasoning_tokens"] != 0 for t in tasks.values())):
                raise ValueError("Strict Off requires a zero budget and zero reported usage")
            if (receipt["reasoning_effective"] != ("off" if zero else mode)
                    or receipt["rendered_effort"] != ("none" if zero else mode)
                    or not pre["wire_verified"] or not receipt["structured_tool_round_trip"]
                    or not tasks["structured_tool"]["passed"]):
                raise ValueError("Unexpected Glimmer effort or tool result")
            inventory, stages = tasks["inventory"], tasks["dependency-stages"]
            passed = sum(t["passed"] for t in (inventory, stages))
            if not stages["counts"]["child"] or not all(t["wire_verified"] for t in (inventory, stages)):
                raise ValueError("Check child and request evidence")
            row.extend([text("Off", detail="0 thinking tokens") if zero else text(mode.title(), detail=f'Strength {receipt["reasoning_strength"]}'),
                        text(f"{passed}/2", sort=passed, detail="Tool passed"),
                        numeric(inventory["wall_s"]), numeric(inventory["median_decode_tok_s"]),
                        numeric(stages["wall_s"]), numeric(stages["median_decode_tok_s"]),
                        numeric(inventory["wall_s"] + stages["wall_s"]),
                        text(inventory["reasoning_tokens"] + stages["reasoning_tokens"],
                             sort=inventory["reasoning_tokens"] + stages["reasoning_tokens"])])
        times = [row[8]["sort"] for row in group if row[3].get("sort") == 2]
        for row in group:
            if len(times) > 1 and row[8].get("sort") == min(times) and row[3].get("sort") == 2:
                row[8]["rateMarker"] = "Fastest passing"
        rows.extend(group)
    return table("glimmer-hermes-effort", "Muse Glimmer 1.5 · Reasoning in native Hermes on both Macs",
                 ["System", "Requested", "Verified", "Accepted (/2)", "Inventory (s)", "Inventory (tok/s)",
                  "Delegated coding (s)", "Delegated coding (tok/s)", "Total time (s)", "Reasoning (tokens)"],
                 rows, "Splash 1.9.1 with DFlash2, 20 GiB engine cap and Hermes 1.0.8. Each task earns one point for a clean exit, "
                 "unchanged fixtures and passing visible and independent tests. Dependency stages also needs a verified child agent. "
                 "Time includes tools. Speed is median decode across provider calls per task. Totals include both scored tasks, "
                 "excluding the warmup and tool check. Ordinary Off can hide reasoning when tools are available. The zero-budget control requires zero provider-reported reasoning. One run per setting.",
                 source=path)



def fast_low_tables():
    direct_path = "results/architecture-sweep/dec23-qwen4-fast-low.json"
    task_path = "results/architecture-sweep/dec23-qwen4-fast-low-native.json"
    prior_path = "results/architecture-sweep/dec23-qwen4-pinned-native.json"
    pilot = read_json(ROOT / direct_path)
    native = read_json(ROOT / task_path)
    prior = read_json(ROOT / prior_path)
    if prior["hermes_revision"] != native["hermes_revision"]:
        raise ValueError("Hermes versions differ")
    hosts = ("Windows 3090 A", "Windows 3090 B")
    names = {"control": "llamAmpere · Xylolabs", "hybrid": "Hybrid DFlash2", "dflash2": "DFlash2 only",
             "budget4096": "Hybrid · 4,096 thinking tokens", "sampled": "Hybrid · sampled (seed 42)"}
    labels = {"coding": "Coding", "agentic": "Delegation and rollback", "websearch": "Offline search",
              "troubleshooting": "Troubleshooting", "image_generation": "SVG illustration",
              "dashboards": "Dashboard", "object_design": "Object design"}
    tasks = []
    rows = []
    speed = []
    if {(p["host"], p["configuration"]) for p in pilot["panels"]} != {(h,k) for h in hosts for k in names}:
        raise ValueError("Missing fast comparison")
    for h in hosts:
        group = []
        for p in pilot["panels"]:
            if p["host"] != h:
                continue
            v = p["summary"]
            rates = v["decode_by_source"]["provider_timing"]
            if rates["n"] != 54 or len(p["questions"]) != 54 or sum(q["passed"] for q in p["questions"]) != v["correct"]:
                raise ValueError("Partial pilot")
            group.append([text(names[p["configuration"]], href=url(direct_path)), text(h),
                          text(f'{v["correct"]}/54', sort=v["correct"], detail=f'{v["accuracy_pct"]:.2f}%'),
                          text(v["blank"], sort=v["blank"]), text(f'{v["code_correct"]}/4', sort=v["code_correct"]),
                          numeric(rates["weighted_decode_estimate_tok_s"]), numeric(v["correct_only_decode_tok_s"]), numeric(v["median_decode_tok_s"]),
                          numeric(v["summed_requests_s"] / 60), numeric(v["correct_per_minute"]),
                          numeric(v["time_on_blank_s"]), numeric(v["median_first_visible_s"])])
        highlight_best(group, [2,5,6,9])
        rows.extend(group)
        for sample in pilot["replays"]:
            if sample["host"] != h:
                continue
            arm = sample["arm"]
            setting = {"original-off":"Off · original limits","off":"Off · 32,768","low":"Low · 32,768"}[arm]
            for key, title in (("sample","16 prompts"), ("refactor","Long refactor")):
                a = sample[key]
                if a["n"] != (16 if key=="sample" else 1):
                    raise ValueError("Incomplete historical prompt replay")
                speed.append([text(title, href=url(direct_path)), text(h), text(setting),
                              text(f'{a["natural_visible"]}/{a["n"]}', sort=a["natural_visible"]/a["n"]),
                              text(a["hit_limit"], sort=a["hit_limit"]), numeric(a["decode_tok_s"]),
                              numeric(a["wall_tok_s"]), numeric(a["wall_s"]),
                              text(f'{a["completion_tokens"]:,}',sort=a["completion_tokens"])])
    def lookup(data):
        return {(r["host"], t["category"]):t for r in data["routes"] for t in r["tasks"]}
    control, fast = lookup(prior), lookup(native)
    for category, name in labels.items():
        for h in hosts:
            a, b = control[h,category], fast[h,category]
            def grade(task):
                g = task["grade"]
                return text(f'{g["score"]:g}/{g["assessed_score"]:g}',sort=g["score"])
            missed = [c["name"] for c in b["grade"]["checks"] if c.get("verified") and c["points"] < c["max_points"]]
            note = missed[0] if missed else "All checks passed" if b["grade"]["score"] == 100 else "See assessment coverage"
            tasks.append([text(name, href=url(task_path)), text(h), grade(a), grade(b),
                          numeric(a["decode_tok_s"]), numeric(b["decode_tok_s"]),
                          numeric(a["wall_s"]), numeric(b["wall_s"]), text(note),
                          text(b["status"].capitalize()), text("Verified" if b["wire"]["low_verified"] else "Unconfirmed")])
    if [len(rows),len(tasks),len(speed)] != [10,14,12]:
        raise ValueError("Expected two complete independent PCs")
    return [
        table("qwen4-fast-low", "Qwen4 Low · Can the 3090s keep their accuracy at 400 tok/s?",
              ["Configuration", "System", "Correct (/54)", "Blanks (count)", "Code (/4)", "Sustained decode (tok/s)",
               "Correct only (tok/s)", "Median decode (tok/s)", "Request time (min)", "Correct/min", "Time on blanks (s)", "Median first visible (s)"],
              rows, "Each correct answer earns one point. Errors and blanks earn zero. Compare each PC against its own llamAmpere control. "
              "The fast options change the weights, cache precision and runtime. Hybrid adds prompt matching to DFlash2. "
              "All calls have 32,768 output tokens. The 4,096 option limits thinking separately. The sampled option uses temperature 1.0. All other rows use greedy decoding. Sustained decode divides "
              "all generated tokens, including reasoning and unsuccessful attempts, by total decode time. Correct only excludes failed attempts. First visible time covers replies with text.",
              source=direct_path),
        table("qwen4-fast-low-tasks", "Hermes at Low · Qwen4 task quality and time",
              ["Task", "System", "Control (points)", "Hybrid (points)", "Control (tok/s)", "Hybrid (tok/s)",
               "Control (s)", "Hybrid (s)", "First hybrid deduction", "Hybrid status", "Hybrid Low"],
              tasks, "Hybrid scored 680/700 on A and 677.5/700 on B against 680/700 on each control. All calls used Low. The remaining context reduced the maximum reply length on some calls, but none stopped for length. Same Hermes revision and fixtures, one attempt per workflow. Each rubric awards up to 100 points for actions "
              "and deliverables. The control uses llamAmpere. Hybrid uses qwen4_fast and DFlash2. Time includes the gateway, "
              "tools and all model calls. Decode measures generation alone. Select a task for its individual checks.", source=task_path),
        table("qwen4-fast-low-speed", "Qwen4 · Replaying the original 400–500 tok/s workloads",
              ["Workload", "System", "Reasoning · limit (tokens)", "Natural answers (count)", "Hit limit (count)",
               "Client decode (tok/s)", "End to end (tok/s)", "Request time (s)", "Generated (tokens)"],
              speed, "The 16 prompts use temperature 1, top-p 0.95, top-k 20 and seed 42. The refactor uses greedy decoding. Original limits were 512 or 640 tokens per prompt and 12,288 for the refactor. Natural answers returned visible text and stopped "
              "before the limit. Completion alone does not establish correctness. Client decode excludes the first token and the wait for it. "
              "End to end includes that wait. Compare the same workload and limits. See the separate accuracy and Hermes tables for grades.",
              source=direct_path),
    ]


def pinned_qwen4_tables():
    direct_file = "results/architecture-sweep/dec23-qwen4-direct.json"
    native_file = "results/architecture-sweep/dec23-qwen4-pinned-native.json"
    pilot = read_json(ROOT / direct_file)
    native = read_json(ROOT / native_file)
    labels = dict(coding="Coding", agentic="Delegation and rollback", websearch="Offline search",
                  troubleshooting="Troubleshooting", image_generation="SVG illustration",
                  dashboards="Dashboard", object_design="Object design")
    hosts = {"Windows 3090 A", "Windows 3090 B"}
    levels = {"off", "low", "high"}
    if {(p["host"], p["effort"].lower()) for p in pilot["panels"]} != {(h, e) for h in hosts for e in levels}:
        raise ValueError("Missing RTX 3090 pilot")
    if {r["host"] for r in native["routes"]} != hosts:
        raise ValueError("Missing Hermes tasks")
    rows, tasks, probes = [], [], []
    for p in pilot["panels"]:
        old, new, n = p["before"], p["after"], p["paired_n"]
        if not (0 < n <= 54 and old["n"] == n == new["n"]):
            raise ValueError("Unpaired responses")
        full = p["after_full"]
        rows.append([text(p["host"], href=url(direct_file)), text(p["effort"].capitalize()),
                     text(f'{old["correct"]}/{n}', sort=old["accuracy_pct"]),
                     text(f'{new["correct"]}/{n}', sort=new["accuracy_pct"]),
                     text(f'{full["correct"]}/{full["n"]}', sort=full["accuracy_pct"],
                          detail=f'{54-full["n"]} ungraded' if full["n"] < 54 else 'All 54 graded'),
                     numeric(old["median_decode_tok_s"]), numeric(new["median_decode_tok_s"]),
                     numeric(p["median_decode_tok_s_change_pct"]),
                     numeric(old["summed_requests_s"] / 60), numeric(new["summed_requests_s"] / 60)])
    for route in native["routes"]:
        if (not route["listener_closed"] or not route["service_restored"] or route["hermes_revision"] != native["hermes_revision"]
                or {t["category"] for t in route["tasks"]} != set(labels)):
            raise ValueError("Incomplete Hermes evidence")
        for task in route["tasks"]:
            grade, wire = task["grade"], task["wire"]
            missed = [c["name"] for c in grade["checks"] if c.get("verified") and c["points"] < c["max_points"]]
            note = (missed or ["Passed assessed checks" if grade["score"] == grade["assessed_score"] else "See checks"])[0]
            tasks.append([text(labels[task["category"]], href=url(native_file)), text(route["host"]),
                          text("Low" if wire["low_verified"] else "Low requested"),
                          text(f'{grade["score"]:g} / {grade["assessed_score"]:g}', sort=grade["score"],
                               detail=f'{100-grade["assessed_score"]:g} unassessed' if grade["assessed_score"] < 100 else None),
                          text(note), text(task["status"].capitalize()),
                          numeric(task["decode_tok_s"]), numeric(task["wall_s"]),
                          text(task["tool_errors"], sort=task["tool_errors"]),
                          text(wire["child_received_ok"], sort=wire["child_received_ok"])])
    tasks.sort(key=lambda r: (list(labels.values()).index(r[0]["text"]),r[1]["text"]))
    chosen = {}
    for group, kind in (("probes", "Initial"), ("supplemental_probes", "Fresh cache")):
        for p in pilot.get(group, []):
            if p["paired_n"] == 3:
                key = (p["host"], p["tier"].lower())
                if key in chosen:
                    raise ValueError("Duplicate matched speed probe")
                chosen[key] = (p, kind)
    for host in sorted(hosts):
        for tier in ("short", "medium", "long"):
            p, kind = chosen[host, tier]
            old, new = p["before"], p["after"]
            probes.append([text(host, href=url(direct_file)), text(f'{new["prompt_tokens"]:,}', sort=new["prompt_tokens"]),
                           text(kind), numeric(old["decode_tokens_per_second"]), numeric(new["decode_tokens_per_second"]),
                           numeric(p["decode_tokens_per_second_change_pct"]), numeric(old["first_token_seconds"]),
                           numeric(new["first_token_seconds"]), numeric(old["request_seconds"]), numeric(new["request_seconds"])])
    if [len(t) for t in (rows,tasks,probes)] != [6,14,6]:
        raise ValueError("Missing matched Qwen4 results")
    return [
        table("qwen4-pinned", "Qwen4 · Did freeing memory improve RTX 3090 performance?",
              ["System", "Reasoning", "Prior matched (correct)", "Rerun matched (correct)", "Rerun overall (correct)",
               "Prior decode (tok/s)", "Rerun decode (tok/s)", "Decode change (%)", "Prior time (min)", "Rerun time (min)"],
              rows, "Only questions graded in both runs contribute to the matched columns. Scores count correct answers. "
              "Decode is the median generation rate. Time sums full request durations and can reflect prefix reuse. "
              "Medium rendered as High. The prior run already freed the GPU before loading. These changes cannot be attributed to an individual service.",
              source=direct_file),
        table("qwen4-pinned-tasks", "Qwen4 · Same Hermes version on both RTX 3090s",
              ["Task", "System", "Reasoning", "Earned / assessed (points)", "First deduction or outcome", "Hermes exit",
               "Decode (tok/s)", "Wall time (s)", "Tool errors (count)", "Child replies (count)"],
              tasks, "Each task offers 100 points for independently checked actions and deliverables. "
              "An exit alone earns zero points. The search fixture is offline. Image work measures SVG output. "
              "Select a task for the full rubric breakdown. Each PC ran seven workflows once.",
              source=native_file),
        table("qwen4-pinned-speed", "Qwen4 · Coding speed with uncached prompts",
              ["System", "Input (tokens)", "Rerun sample", "Prior decode (tok/s)", "Rerun decode (tok/s)", "Change (%)",
               "Prior first token (s)", "Rerun first token (s)", "Prior total (s)", "Rerun total (s)"],
              probes, "Medians of three matched prompts per size, each generating 128 tokens with reasoning Off. "
              "Windows 3090 B reused earlier prompts on its first pass. Only the separate fresh-cache trials enter its comparison.",
              source=direct_file),
    ]


def glimmer_native_checks():
    report = "results/architecture-sweep/dec22-glimmer-mac-native-20g.json"
    rows = []
    for host in read_json(ROOT / report)["hosts"]:
        effort = host["reasoning_requested"]
        checks = {trial["case"]: trial for trial in host["trials"]}
        if (host["memory_cap"] != "20G" or host["context_tokens"] != 65536 or not host["production_restored"]
                or host["reasoning_effective"] != effort or host["reasoning_strength"] != {"low": 8, "medium": 32}[effort]
                or not checks["wire_preflight"]["passed"] or not checks["structured_tool"]["passed"]
                or not host["structured_tool_round_trip"]):
            raise ValueError("Glimmer route or tool check failed")
        for check in checks.values():
            if not check["calls"] or any(c["rendered_effort"] != effort or c["wire_cap"] != 32768
                                         or c["available_output"] != 32768 or c["status"] != 200 for c in check["calls"]):
                raise ValueError("Unexpected native Glimmer call settings")
        for task, label in (("inventory", "Inventory"), ("dependency-stages", "Dependency stages")):
            trial = checks[task]
            delegated = task == "dependency-stages"
            passed = (trial["passed"] and trial["fixture_preserved"] and trial["visible_tests"]
                      and trial["independent_acceptance"] and trial["hermes_exit_code"] == 0 and not trial["timed_out"]
                      and (not delegated or (trial["delegation_verified"] and trial["counts"]["child"] > 0)))
            rows.append([text(host["host"], href=url(report)), text(label), text(effort.title()),
                         text("Pass" if passed else "Fail"), numeric(trial["wall_s"]), numeric(trial["median_decode_tok_s"]),
                         text(trial["output_tokens"]), text(trial["reasoning_tokens"]),
                         text(trial["counts"]["parent"]), text(trial["counts"]["child"]),
                         text("Verified" if trial["delegation_verified"] else "Failed" if delegated else "Not required")])
    return table("glimmer-native-20g", "Muse Glimmer 1.5 · Low and Medium reasoning in Hermes",
                 ["System", "Coding task", "Reasoning", "Acceptance", "Task time (s)", "Median decode (tok/s)",
                  "Generated (tokens)", "Reasoning (tokens)", "Parent calls (count)", "Child calls (count)", "Delegation"],
                 rows, "Mac B ran each task once per setting on Splash 1.9.1 with DFlash 2 and a 20 GiB engine cap. "
                 "Both settings passed the structured tool check. Each task required a clean exit, unchanged test files and "
                 "passing visible and independent tests. Dependency stages also required a verified child agent. "
                 "Time includes tools. Decode is the median of all provider calls for the task. "
                 "Each request had a 65,536-token context and room for 32,768 generated tokens. "
                 "The 24 GiB direct pilot and seven-workflow suite are separate comparisons.", source=report)


def cascade_native_checks():
    report = "results/architecture-sweep/dec22-cascade3-native-audit.json"
    rows = []
    names = {"coding": "Coding", "agentic": "Agentic", "websearch": "Web search", "troubleshooting": "Troubleshooting",
             "image_generation": "Image generation (SVG)", "dashboards": "Dashboards", "object_design": "Object design"}
    for route in read_json(ROOT / report)["routes"]:
        for task in route["tasks"]:
            grade = task["grade"]
            wire = task["wire"]
            modes = wire["replayed_modes"]
            rows.append([text(route["host"]), text(names[task["category"]], href=url(report)), text(task["status"].title()),
                         numeric(grade["score"], detail="Missing artifact" if grade["status"] == "missing" else "Task rubric"),
                         text(f'{modes.get("on", 0)} / {modes.get("off", 0)}'), numeric(task["decode_tok_s"]),
                         numeric(task["wall_s"]), text(wire["full_output_stops"]), text(wire["context_stops"]),
                         text("Yes" if task["repetition_stop"] else "No")])
    return table("cascade-native-32k", "Cascade-3 · Did Hermes finish the work?",
                 ["System", "Workflow", "Hermes exit", "Artifact (points / 100)", "Thinking on / off (calls)",
                  "Decode (tok/s)", "Task time (s)", "Output stops (count)", "Context stops (count)", "Repetition stop"],
                 rows, "Hermes finished 3 of 14 workflows. A saved file can pass tests even if the agent later stops. "
                 "The task-specific checks award up to 100 points for the artifact. Missing files earn zero. Select a workflow for individual checks. "
                 "Low was requested. Actual templates used binary thinking. These runs used different Hermes revisions and did not pin a sampler. "
                 "The separate sampled 54-question pilot cannot predict tool success.", source=report.replace(".json", ".md"))


def wording_diagnostics():
    report = "results/architecture-sweep/dec22-mac-wording.json"
    rows = []
    for block in read_json(ROOT / report)["blocks"]:
        for case in block["cases"]:
            outcome = "Blank" if not case["visible_answer"] else ("Matched key" if case["passed"] else "Different answer")
            rows.append([text(block["host"]), text(case["case_id"].replace("-", " · "), href=url(report)),
                         text(block["output_limit"]), text(outcome), text(case["output_tokens"]),
                         text(case["reported_reasoning_tokens"]), numeric(case["first_visible_s"]),
                         numeric(case["decode_tok_s"]), numeric(case["wall_s"])])
    return table("qwen4-wording", "Qwen4 · Does more reasoning resolve the two disputed items?",
                 ["System", "Question and wording", "Limit (tokens)", "Outcome", "Generated (tokens)", "Reasoning (tokens)",
                  "First visible text (s)", "Decode (tok/s)", "Request time (s)"],
                 rows, "Unscored diagnostics, one request per setting. Low reasoning on Splash 1.9.1. Raw uses the published wording. "
                 "Spacing separates a fraction. Neutral removes the direction of heat transfer. Cooled reverses it. "
                 "A match only means agreement with the original key. The 50% larger output limit recovered no answers. "
                 "Blank responses spent their entire allowance on reasoning. A dash means no visible text.", source=report)


def qwen4_speed_probes():
    report = "results/architecture-sweep/dec22-qwen4-3090-32768.json"
    rows = []
    for host in read_json(ROOT / report)["hosts"]:
        for tier, samples in host["speed_probe"]["workloads"].items():
            rows.append([text(host["host"], href=url(report)), text(tier.title()),
                         text(f'{min(x["prompt_tokens"] for x in samples):,}–{max(x["prompt_tokens"] for x in samples):,}'),
                         text(", ".join(str(x["cached_prompt_tokens"]) for x in samples)), text(len(samples)),
                         numeric(median(x["first_token_seconds"] for x in samples)),
                         numeric(median(x["decode_tokens_per_second"] for x in samples)),
                         numeric(median(x["request_seconds"] for x in samples))])
    return table("qwen4-3090-speed", "RTX 3090 · Qwen4 fixed-length coding speed",
                 ["System", "Prompt", "Input (tokens)", "Cached per repeat (tokens)", "Repeats (count)",
                  "Median first token (s)", "Median decode (tok/s)", "Median request (s)"],
                 rows, "Each probe generated 128 tokens after a common warmup. Both PCs used the Xylolabs quant, llamAmpere v0.9.2, Q4 KV and reasoning Off. "
                 "Both passed a separate recall check at 9,721 input tokens. CPU-mapped buffers were present despite 41 of 41 layers reporting GPU offload. "
                 "These are short speed probes. The 54-question evaluation uses a different workload and output limit.", source=report)



def windows_qwen4_workflows():
    report = "results/architecture-sweep/dec22-qwen4-extended-native.json"
    data = read_json(ROOT / report)
    rows = []
    labels = {"coding": "Coding", "agentic": "Agentic work", "websearch": "Search fixtures",
              "troubleshooting": "Troubleshooting", "image_generation": "SVG illustration",
              "dashboards": "Dashboards", "object_design": "Object design"}
    for route in data["routes"]:
        tasks, summary = route["tasks"], route["summary"]
        if (not route["service_restored"] or not route["listener_closed"]
                or len(tasks) != 7 or set(labels) != {task["category"] for task in tasks}
                or sum(t["grade"]["score"] for t in tasks) != summary["rubric_points"]):
            raise ValueError("Incomplete Windows Qwen4 workflow evidence")
        for task in tasks:
            grade, wire = task["grade"], task["wire"]
            if grade["assessed_score"] != 100 or wire["low_markers"] != wire["requests"]:
                raise ValueError("Unverified workflow grade or reasoning")
            rows.append([text(route["host"]), text(labels[task["category"]], href=url(report)),
                         numeric(grade["score"]), text(task["status"].capitalize()), numeric(task["decode_tok_s"]),
                         numeric(task["wall_s"]), text(wire["child_requests"]), text(task["tool_errors"]),
                         text(wire["full_output_stops"]), text(wire["context_stops"])])
    return table("qwen4-windows-workflows", "Qwen4 Low · Seven Hermes tasks on both RTX 3090s",
                 ["System", "Task", "Rubric (points / 100)", "Hermes exit", "Decode (tok/s)", "Wall time (s)",
                  "Child requests (count)", "Tool errors (count)", "Output stops (count)", "Context stops (count)"],
                 rows, "Both systems finished all seven tasks. Windows A earned 669.5/700 points and B earned 676/700. "
                 "Each artifact was scored against task-specific requirements. Click a task for the checks and points. "
                 "Both agents delegated work. The search used fixture tools and the image test scored SVG output. "
                 "These are single runs. The 54-question pilot is scored separately.", source=report.replace(".json", ".md"))


def cascade_retry_table():
    report = "results/architecture-sweep/dec22-cascade3-repeats.json"
    rows = []
    for run in read_json(ROOT / report)["runs"]:
        panel = run["cases"]
        pilot = run["scope"] == "pilot"
        if len(panel) != (54 if pilot else 5) or any(type(r["passed"]) is not bool for r in panel):
            raise ValueError("Incomplete Cascade-3 trials")
        for item in panel:
            item_id = item["case_id"]
            if item_id.split("-")[0] not in ("7462", "11910"):
                continue
            status = "Blank" if not item["visible_answer"] else "Matched key" if item["passed"] else "Missed key"
            rows.append([text(run["host"], href=url(report)), text("Pilot" if pilot else "Diagnostic"),
                         text(run["sampling"]["seed"]), text(item_id.split("-")[0]),
                         text({"raw": "Original", "cooled": "Cooling", "spacing": "Spacing",
                               "neutral": "Neutral"}.get(item_id.split("-")[-1], "Original")),
                         text(run["output_limit"]), text(item["output_tokens"]), text(status),
                         numeric(item["decode_tok_s"]), numeric(item["wall_s"])])
    return table("cascade-repeats", "Cascade-3 · How often did the two flagged questions get answers?",
                 ["System", "Run", "Seed", "Case ID", "Wording", "Limit (tokens)", "Generated (tokens)",
                  "Result", "Decode (tok/s)", "Wall time (s)"], rows,
                 "Thinking enabled, temperature 1.0, top-p 0.95. Case 7462 was correct, blank and incorrect across the three pilot seeds. "
                 "Correcting its spacing changed the answer. Case 11910 was blank on all three pilot seeds and all twelve separate budget checks. "
                 "Variant responses are compared to the original key only as diagnostics and never change the pilot. "
                 "Only completed panels appear here. Repeating one seed on two hosts does not provide two independent samples.", source=report)



def windows_final_comparison():
    """Keep direct panels, agent exits and partial artifact grades distinct."""
    report = "results/architecture-sweep/dec22-cascade3-final.json"
    doc = "docs/dec22-cascade3-final.md"
    data = read_json(ROOT / report)
    panels, workflows, results = [], [], []
    labels = {"coding": "Coding", "agentic": "Agentic work", "websearch": "Search fixtures",
              "troubleshooting": "Troubleshooting", "image_generation": "SVG illustration",
              "dashboards": "Dashboards", "object_design": "Object design"}
    for panel in data["direct"]:
        counts, runs = panel["pooled"], panel["runs"]
        n = 54 * len(runs)
        if (not runs or counts["cases"] != n or any(r["cases"] != 54 for r in runs)
                or any(sum(r[key] for r in runs) != counts[key] for key in ("correct", "blank", "output_tokens"))
                or panel["accuracy_pct"] != round(100 * counts["correct"] / n, 2)):
            raise ValueError("Inconsistent direct panel")
        panels.append([text(panel["host"]), text(panel["model"], href=url(report)),
                       text(panel["reasoning"]), text(len(runs), sort=len(runs)),
                       numeric(panel["accuracy_pct"], detail=f'{counts["correct"]}/{n} correct'),
                       text(counts["blank"], sort=counts["blank"]), numeric(counts["median_decode_tok_s"]),
                       numeric(counts["median_first_token_s"]), numeric(counts["median_first_visible_s"]),
                       numeric(panel["mean_summed_request_s"] / 60)])
    qwen = data["qwen4_native_receipt"]
    arms = [(r, report, "Cascade-3", "Low → binary template", r["arm"]) for r in data["cascade_native"]["routes"]]
    arms.extend((r, qwen, "Qwen4", "Low → Low", "Control") for r in read_json(ROOT / qwen)["routes"])
    for route, receipt, model, effort, arm in sorted(arms, key=lambda a: (a[0]["host"], a[2], a[4])):
        host, summary, tasks = route["host"], route["summary"], route["tasks"]
        if (not route["listener_closed"] or not route["service_restored"] or len(tasks) != 7
                or {t["category"] for t in tasks} != set(labels)
                or sum(t["status"] == "complete" for t in tasks) != summary["complete"]
                or sum(t["grade"]["score"] for t in tasks) != summary["rubric_points"]
                or sum(t["grade"]["assessed_score"] for t in tasks) != summary["assessed_points"]):
            raise ValueError("Invalid final native task summary")
        lead = [text(host), text(model, href=url(receipt)), text(effort), text(arm)]
        caveat = "Preflight mismatch" if route.get("preflight_answer_matches") is False else None
        workflows.append(lead + [text(f'{summary["complete"]}/7', sort=summary["complete"]),
            text(f'{summary["rubric_points"]:g} / {summary["assessed_points"]}', sort=summary["rubric_points"],
                 detail=caveat or "Seven tasks"), text(700 - summary["assessed_points"]),
            numeric(median(t["decode_tok_s"] for t in tasks if t["decode_tok_s"] is not None)),
            numeric(summary["total_task_wall_s"] / 60), text(summary["tool_errors"]), text(summary["child_requests"])])
        for t in tasks:
            g = t["grade"]
            checks = g["checks"]
            deductions = [c["name"] for c in checks if c.get("verified") and c["points"] < c["max_points"]]
            note = (deductions or ["All assessed checks passed" if g["score"] == g["assessed_score"] else "See rubric"])[0]
            results.append(lead + [text(labels[t["category"]], href=url(receipt)),
                text(f'{g["score"]:g} / {g["assessed_score"]}', sort=g["score"],
                     detail="55 points unassessed" if g["assessed_score"] != 100 else g["status"].capitalize()),
                text(note), text(t["status"].capitalize()), numeric(t["decode_tok_s"]), numeric(t["wall_s"]),
                text(t["tool_errors"]), text(t["wire"]["child_requests"])])
    if len(panels) != 4 or len(workflows) != 6 or len(results) != 42:
        raise ValueError("Missing host, workflow or pilot")
    common = ["System", "Model", "Reasoning", "Compaction"]
    return [
        table("windows-final-pilot", "Qwen4 and Cascade-3 · Accuracy and time to answer",
              ["System", "Model", "Reasoning", "Runs (count)", "Accuracy (%)", "Blanks (count)",
               "Decode (tok/s)", "First generated (s)", "First visible (s)", "Mean time per 54 cases (min)"], panels,
              "Each run uses the same 54 questions. A correct answer earns one point. Blanks count as misses. "
              "Rates and latencies are medians across requests. First-visible timing excludes blanks. "
              "Cascade-3 used three seeds. Qwen4 used one control. Different runtimes and sampling affect these results.", source=doc),
        table("windows-final-workflows", "Native Hermes · Completed work on RTX 3090",
              common + ["Clean exits (/7)", "Earned / assessed (points)", "Unassessed (points)",
                        "Median decode (tok/s)", "Seven tasks (min)", "Tool errors (count)", "Child requests (count)"],
              workflows, "Each task offers 100 points for independently checked actions and deliverables. "
              "Qwen4 finished all 14 workflows cleanly. Cascade-3 finished 3 of 14 with each compaction setting. "
              "Earlier requested compression at 24,576 tokens. Actual compression varied. "
              "One dashboard left 55 interaction points unassessed. A clean exit alone earns no credit.", source=doc),
        table("windows-final-tasks", "Native Hermes · Evidence by task and compaction setting",
              common + ["Task", "Earned / assessed (points)", "First recorded deduction", "Hermes exit",
                        "Decode (tok/s)", "Wall time (s)", "Tool errors (count)", "Child requests (count)"],
              results, "Select a task for all rubric checks and point values. Search uses synthetic fixtures and image generation uses SVG. "
              "The standard Cascade-3 run on B missed its preflight check and returned a malformed dashboard. "
              "Only its 45 static points could be assessed. Rates include generated reasoning where reported.", source=doc)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    overview, detail = intelligence_tables()
    matched, reasoning_progress, archived, catalog_admission = reasoning_tables()
    native = native_hermes_table()
    delegation, delegation_hosts = delegation_tables(native)
    suite = {"id": "intelligence", "title": "Intelligence and quality benchmarks",
             "description": "Measured model accuracy and native Hermes task completion. Weighted intelligence uses a fixed ten-category rubric; matched coverage is required for numerical comparisons.",
             "methodology": url(METHOD),
             "scripts": [{"label": "Matched reasoning route plan and generator", "url": url("benchmarks/intelligence/reasoning-route-plan.json")}, {"label": "Scorecard generator and receipt schema", "url": url("benchmarks/intelligence")},
                         {"label": "48-hour benchmark queue generator", "url": url("benchmarks/architecture-sweep/build-dec20-update-queue.py")},
                         {"label": "Native Hermes capability suite", "url": url("benchmarks/capability-showdown")}],
             "results": [{"label": "Matched reasoning ledger", "url": url("benchmarks/intelligence/reasoning-matrix.json")}, {"label": "Current runtime source audit", "url": url("results/architecture-sweep/dec20-reasoning-runtime-refresh.json")}, {"label": "Remaining referenced GitHub projects", "url": url("results/architecture-sweep/dec20-reasoning-runtime-refresh-extra.json")}, {"label": "Intelligence measurements", "url": url("results/intelligence")},
                         {"label": "Resumable fleet update queue", "url": url("benchmarks/architecture-sweep/dec20-model-update-queue.json")},
                         {"label": "Immutable model artifact manifests", "url": url("benchmarks/architecture-sweep/dec20-model-revision-manifests.json")},
                         {"label": "Native Hermes capability comparison", "url": "https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/"}],
             "tables": [matched, *llama_jan01(), *muse_dec30(), *llama_dec30(), *muse_dec29(), *llama_dec29(), *splash_dec28(), *llama_dec27(), *matched_splash_dec26(), *evening_dec25(), *splash_effort_tables(), *ninfer_dec24(), *apple_runtime_checks(), *apple_dec24_followup(), bienenelfe_low_table(), *apple_dec24(), *december_runtime_tables(), *december_evening_tables(), fast_reasoning_table(), glimmer_native_pair(), *fast_low_tables(), *pinned_qwen4_tables(), extended_pilot_table(), *windows_final_comparison(), windows_qwen4_workflows(), cascade_retry_table(), native_qwen4_checks(), glimmer_native_checks(), cascade_native_checks(), wording_diagnostics(), qwen4_speed_probes(), cascade_completion_table(), delegation, delegation_hosts, reasoning_progress, overview, native, detail, archived, catalog_admission, cuda_pilot_telemetry_table(), daily_runtime_progress_table(), runtime_refresh_table(), coverage_summary_table(), coverage_table()]}
    content = json.dumps(suite, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
    if opts.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != content:
            parser.exit(1, "Intelligence scorecard is stale. Run python3 benchmarks/intelligence/build-scorecard.py.\n")
    else:
        OUTPUT.write_text(content)
    print(f"{len(overview['rows'])} intelligence routes, {len(native['rows'])} native Hermes routes, {len(detail['rows'])} measured or blocked standardized cases")


if __name__ == "__main__":
    main()
