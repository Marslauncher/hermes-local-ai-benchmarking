#!/usr/bin/env python3
"""Create the resumable fleet benchmark plan from immutable source and coverage records."""
import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "benchmarks/architecture-sweep/dec20-model-revision-manifests.json"
COVERAGE = ROOT / "results/architecture-sweep/dec20-model-update-coverage.json"
OUTPUT = ROOT / "benchmarks/architecture-sweep/dec20-model-update-queue.json"
BLACKLIST = ROOT / "benchmarks/source-watch/model-blacklist.json"
CONTEXT = (16_384, 65_536, 131_072, 262_144, 524_288, 1_048_576)
REASONING = ("off", "low", "medium", "high", "xhigh")
WINDOWS_PLACEMENT = ("full_gpu", "gpu_host_ram", "gpu_host_ram_ssd", "ram_only")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def pending(status):
    # A completed sub-test does not complete the whole suite. Explicitly blocked
    # or unsupported cells retain their admission reason for a future recheck.
    return not (status.startswith("completed") or status == "not_applicable")


def coverage_class(label):
    tests = label["tests"]
    if all(not pending(status) for status in tests.values()):
        return "full_matrix_complete"
    inferential = (status for key, status in tests.items() if key != "windows_placement")
    if any(status.startswith(("completed", "measured", "verified", "partial_", "typed_tool")) for status in inferential):
        return "partial_observed"
    if "blocked" in label["status"] or "unsupported" in label["status"]:
        return "blocked_or_unsupported"
    return "pending_or_staging"


def build():
    manifest, coverage, blacklist = load(MANIFEST), load(COVERAGE), load(BLACKLIST)
    excluded = {value.casefold() for item in blacklist["entries"] if item.get("excluded")
                for value in [item["repository_id"], *item.get("aliases", [])]}
    source = {row["repository"]: row for row in manifest["repositories"]}
    assert len(source) == len(manifest["repositories"])
    assert source.keys() == {row["repository"] for row in coverage["rows"]}
    assert not any(repo.casefold() in excluded for repo in source)
    items = []
    host_counts = {host: Counter() for host in coverage["hosts"]}
    for row in coverage["rows"]:
        candidate = source[row["repository"]]
        assert candidate["revision"] == row["revision"]
        # All file signatures belong to the exact pinned repository revision.
        # The host may choose a supported quant only after verifying its memory,
        # context and placement needs. A file inventory is not execution permission.
        evidence_pin_diffs = candidate["previous_manifest_comparisons"]
        changes = sorted({name for old in evidence_pin_diffs
                          for key in ("added", "changed") for name in old["diff"][key]})
        known = sorted({old["revision"] for old in evidence_pin_diffs if old["known_evidence_pin"]})
        files = [file for file in candidate["files"] if file["sha256"]]
        hosts = []
        for host in coverage["hosts"]:
            label = row["hosts"][host]
            assert set(label["tests"]) == set(coverage["test_families"])
            state = coverage_class(label)
            host_counts[host][state] += 1
            hosts.append({"host": host, "admission_status": label["status"], "admission_reason": label["reason"],
                          "summary_class": state,
                          "test_status": label["tests"],
                          "remaining_families": [key for key,value in label["tests"].items() if pending(value)],
                          "execute_via_repository": label.get("equivalent_representative_repository", row["repository"]),
                          "published_evidence": label["evidence"]})
        items.append({"repository": row["repository"], "model_revision": row["revision"],
                      "source_change_class": candidate["change_class"],
                      "model_source": candidate["source_url"], "verified_artifact_files": len(files),
                      "manifest_ref": MANIFEST.relative_to(ROOT).as_posix(), "known_evidence_pins": known,
                      "added_or_changed_files_across_verified_pins": changes, "hosts": hosts})
    classes = ("full_matrix_complete", "partial_observed", "blocked_or_unsupported", "pending_or_staging")
    summary = {"source_classes": dict(sorted(Counter(item["source_change_class"] for item in items).items())),
               "hosts": {host: {key: count[key] for key in classes} for host, count in host_counts.items()},
               "total": {key: sum(count[key] for count in host_counts.values()) for key in classes}}
    return {"schema_version": 1, "scope": "Standalone rolling 48-hour model update sweep. Resume eligible unfinished cases after source refresh; no paired/RDMA inference.",
            "source_review": "docs/model-48h-dec20.md", "coverage_ledger": COVERAGE.relative_to(ROOT).as_posix(),
            "exclusion_list": BLACKLIST.relative_to(ROOT).as_posix(), "coverage_snapshot_utc": coverage["updated_utc"],
            "summary": summary,
            "test_protocol": {"shared_code": {"sample_count_per_tier": 3, "workloads": ["short", "medium", "long"], "matched_output_budget_tokens": 128},
                              "intelligence_pilot": "54 fixed cases; uniform grade; preserve gated GPQA and strict format separately",
                              "full_standardized": {"expanded_panel": "benchmarks/intelligence/expanded-panel-manifest.json", "planned_cases": 15079, "status": "planned", "rule": "Run the pinned expanded selection in bounded resumable batches; still requires independently scored workflow, engineering, context and factual coverage. Pilot completion never means full benchmark completion."},
                              "native_acceptance": ["typed tool round trip", "independent coding", "native delegation"],
                              "native_full_suite": ["coding", "agentic", "websearch", "troubleshooting", "image generation", "dashboards", "object design"],
                              "filled_context_tokens": CONTEXT, "reasoning": REASONING,
                              "windows_placement": WINDOWS_PLACEMENT,
                              "context_rule": "Fill actual context, measure cold and warm recall, decode, first-token time and system memory; extend only after matched quality and safe admission, through supported tiers.",
                              "reasoning_rule": "Verify rendered effort independently; aliases share one effective level, unsupported efforts remain explicit. Native and direct routes remain separate.",
                              "placement_rule": "Prove weight, draft and KV placement; an all-layer flag alone is not proof. Distinguish physical SSD reads, OS cache and mmap. Record structurally unsupported modes and reasons.",
                              "retention": "Original immutable-pinned measurements remain. Record blocked admissions and completed inaccurate answers distinctly."},
            "items": items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = build()
    content = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != content:
            parser.exit(1, "Update queue stale. Run build-dec20-update-queue.py.\n")
    else:
        OUTPUT.write_text(content, encoding="utf-8")
    print(len(report["items"]), "candidate repositories;", sum(len(item["hosts"]) for item in report["items"]), "host admission records")


if __name__ == "__main__":
    main()
