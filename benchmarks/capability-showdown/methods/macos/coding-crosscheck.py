#!/usr/bin/env python3
"""Uniform supplemental guarded-CLI coding check, separate from original scores."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def is_main_guard(node):
    if not isinstance(node, ast.If) or node.orelse:
        return False
    test = node.test
    return (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name)
            and test.left.id == "__name__" and len(test.ops) == 1
            and isinstance(test.ops[0], ast.Eq) and len(test.comparators) == 1
            and isinstance(test.comparators[0], ast.Constant)
            and test.comparators[0].value == "__main__")


def referenced_names(nodes):
    return {item.id for node in nodes for item in ast.walk(node) if isinstance(item, ast.Name)}


def imported_names(node):
    if isinstance(node, ast.Import):
        return {alias.asname or alias.name.partition(".")[0] for alias in node.names}
    if isinstance(node, ast.ImportFrom) and node.module != "__future__":
        return {alias.asname or alias.name for alias in node.names}
    return set()


def prune_unreachable_demo(text):
    """Remove only inert top-level guards and imports exclusively used there."""
    try:
        parsed = ast.parse(text)
    except SyntaxError:
        return text, []
    guards = [node for node in parsed.body if is_main_guard(node)]
    if not guards:
        return text, []
    retained = [node for node in parsed.body if node not in guards]
    retained_names = referenced_names(retained)
    guard_names = referenced_names(guards)
    imports = [node for node in retained if imported_names(node)
               and imported_names(node) <= guard_names
               and not (imported_names(node) & retained_names)]
    removal = [(node, "unreachable main guard") for node in guards]
    removal += [(node, "import used solely in removed guard") for node in imports]
    lines = text.splitlines(keepends=True)
    notes = []
    for node, reason in removal:
        notes.append({"start_line": node.lineno, "end_line": node.end_lineno, "reason": reason})
        # Preserve line numbering and every other source byte. Any retained
        # AST difference (e.g. two statements on one line) refuses the prune.
        for index in range(node.lineno - 1, node.end_lineno):
            lines[index] = "\n" if lines[index].endswith("\n") else ""
    modified = "".join(lines)
    expected = [ast.dump(node) for node in parsed.body if node not in [n for n, _ in removal]]
    try:
        actual = [ast.dump(node) for node in ast.parse(modified).body]
    except SyntaxError:
        return text, []
    if actual != expected:
        return text, []
    return modified, sorted(notes, key=lambda note: note["start_line"])


def evidence_hash(grade, filename):
    return next((item.get("sha256") for item in grade.get("artifacts", []) if item.get("file") == filename), None)


def checked_bytes(path, grade, name):
    if not path.is_file():
        return None
    payload = path.read_bytes()
    if evidence_hash(grade, name) != sha256(payload):
        raise ValueError(f"Original grade artifact digest mismatch for {name}")
    return payload


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--runs", type=Path, help="Optional native Mac checkout; otherwise use audited published source artifacts")
    ap.add_argument("--published-results", required=True, type=Path)
    ap.add_argument("--grader", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    data = json.loads(args.data.read_text())
    grader = args.grader.resolve()
    if shutil.which("sandbox-exec") is None:
        raise RuntimeError("Run this measured diagnostic with the established macOS OS sandbox available")
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for model in data["models"]:
        mid = model["id"]
        runs = [x for x in data["runs"] if x["model_id"] == mid and x["category"] == "coding"
                and x.get("phase", "first_pass") == "first_pass"]
        for run in runs:
            if mid.startswith("mac-") and args.runs is not None and (args.runs / mid / "coding/grade.json").is_file():
                directory = args.runs / mid / "coding"
                source, tests = directory / "case/reconcile.py", directory / "case/test_reconcile.py"
                original = json.loads((directory / "grade.json").read_text())
            else:
                directory = args.published_results / mid / "coding"
                source, tests = directory / "reconcile.py.txt", directory / "test_reconcile.py.txt"
                original = json.loads((directory / "receipt.json").read_text())["grade"]
            receipt = {"model_id": mid, "model": model["name"], "run_id": run["run_id"],
                       "primary_status": run["status"], "primary_score": run.get("score"),
                       "primary_evidence": run.get("evidence"), "scope": "Supplemental; excluded from all rankings",
                       "grader_sha256": sha256(grader.read_bytes())}
            if not source.is_file():
                receipt.update(status="missing_original_source", supplemental_score=None)
            else:
                raw = checked_bytes(source, original, "reconcile.py")
                transformed, removed = prune_unreachable_demo(raw.decode("utf-8"))
                authored_tests = checked_bytes(tests, original, "test_reconcile.py")
                with tempfile.TemporaryDirectory(prefix="coding-crosscheck-") as work:
                    case = Path(work)
                    for fixture in (grader.parent / "cases/coding").iterdir():
                        if fixture.is_file():
                            shutil.copy2(fixture, case / fixture.name)
                    (case / "reconcile.py").write_bytes(transformed.encode("utf-8"))
                    if authored_tests is not None:
                        (case / "test_reconcile.py").write_bytes(authored_tests)
                    command = [sys.executable, str(grader), "--case", "coding", "--run-dir", str(case)]
                    check = subprocess.run(command, capture_output=True, text=True, timeout=30)
                    if check.returncode:
                        raise RuntimeError(f"Failed to run frozen evaluator for {mid}")
                    grade = json.loads(check.stdout)
                # Outer OS restrictions must be observed, even for grades that fail early.
                if grade["metrics"].get("coding_isolation") not in (None, "read/write/network-limited OS sandbox plus restricted AST"):
                    raise RuntimeError("Expected measured OS and restricted AST isolation")
                test_rows = grade.get("metrics", {}).get("hidden_tests", [])
                receipt.update(status="graded", source_sha256=sha256(raw),
                               transformed_source_sha256=sha256(transformed.encode("utf-8")),
                               removed_source_spans=removed, supplemental_score=grade["score"],
                               hidden_cases_correct=sum(bool(x.get("correct")) for x in test_rows),
                               input_immutability_correct=sum(bool(x.get("immutable")) for x in test_rows),
                               hidden_cases_total=12, supplemental_grade=grade)
            (args.output / f"{mid}.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
            results.append(receipt)
    (args.output / "summary.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    lines = ["# Supplemental coding contract audit", "", "Every available actual first-pass coding artifact is processed under the same additional check. The original published grades, workflow statuses, hidden tests, rankings and artifact files stay intact. The separately labeled check removes only a literal inert top-level `if __name__ == '__main__'` demonstration without an else branch, plus a top-level import whose bound names are used solely in that removed block. Retained AST nodes are checked for exact structural equality, and source bytes outside the removed line spans are preserved. Other candidate code remains untouched. The exact original authored unit tests are copied and the same fixed 12 hidden tests and grader run under restricted AST and OS process isolation. Source digests are verified from the original primary grade. This secondary coding score is excluded from all primary and recovery aggregates.", "", "| Model and platform | Original coding (/100) | Workflow | Supplemental (/100) | Hidden cases | Immutability | Removed spans | Receipt |", "|---|---:|---|---:|---:|---:|---:|---|"]
    for receipt in results:
        mid = receipt["model_id"]
        platform = next(x.get("platform", "Cloud" if x.get("kind") == "Cloud" else "Windows RTX 3090") for x in data["models"] if x["id"] == mid)
        def display(value):
            return "—" if value is None else str(value)
        count = receipt.get("hidden_cases_total")
        hidden = f'{receipt["hidden_cases_correct"]}/{count}' if count else "—"
        immutability = f'{receipt["input_immutability_correct"]}/{count}' if count else "—"
        lines.append(f'| {receipt["model"]} · {platform} | {display(receipt["primary_score"])} | {receipt["primary_status"]} | {display(receipt["supplemental_score"])} | {hidden} | {immutability} | {len(receipt.get("removed_source_spans", []))} | [Diagnostic]({mid}.json) · [Primary]({receipt["primary_evidence"]}) |')
    lines.extend(["", "Models with no first-pass coding receipt are awaiting measurement. A missing or malformed function is scored by the unchanged evaluator. Supplemental scores may clarify a guarded demonstration's strict artifact acceptance failure, but carry the same functional contract and exclude any model rerun or prompt change.", "", "[Reproduction script](../../../benchmarks/capability-showdown/methods/macos/coding-crosscheck.py)"])
    (args.output / "README.md").write_text("\n".join(lines) + "\n")
    for receipt in results:
        print(receipt["model_id"], receipt["primary_score"], receipt["supplemental_score"], len(receipt.get("removed_source_spans", [])))


if __name__ == "__main__":
    main()
