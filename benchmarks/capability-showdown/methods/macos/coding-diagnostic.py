#!/usr/bin/env python3
"""Supplemental MiniCPM coding diagnostic. Never changes the recorded primary grade."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def sha256(value):
    return hashlib.sha256(value).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--grader", type=Path, required=True)
    args = parser.parse_args()
    root = args.run_dir.resolve()
    grader = args.grader.resolve()
    spec = importlib.util.spec_from_file_location("frozen_grader", grader)
    suite = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(suite)
    source = root / "case" / "reconcile.py"
    text = source.read_text()
    tree = ast.parse(text)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    if [node.name for node in functions] != ["_is_int", "_is_valid_event", "reconcile"]:
        raise ValueError("Diagnostic applies only to the three expected MiniCPM functions")
    extracted = "\n\n".join(ast.get_source_segment(text, node) for node in functions)
    tests = [dict(name=name, initial=initial, events=events,
                  expected=suite.reference(initial, events))
             for name, initial, events in suite.case_inputs()]
    sandbox = shutil.which("sandbox-exec")
    if sandbox is None:
        raise RuntimeError("The measured supplemental diagnostic required OS sandbox-exec")
    quoted = lambda path: json.dumps(str(path))
    profile = ("(version 1)(allow default)(deny network*)(deny file-write*)"
               "(deny file-read-data (require-all (subpath " + quoted(Path.home()) + ")"
               " (require-not (literal " + quoted(grader) + "))"
               " (require-not (literal " + quoted(grader.parent / "manifest.json") + "))))")
    command = [sandbox, "-p", profile, sys.executable, "-I", "-S", str(grader), "--coding-worker"]
    completed = subprocess.run(command, input=json.dumps({"code": extracted, "tests": tests}),
                               capture_output=True, text=True, timeout=12,
                               env={"PATH": os.defpath, "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1"})
    completed.check_returncode()
    outcomes = json.loads(completed.stdout)
    report = {
        "schema_version": 1,
        "scope": "Supplemental diagnostic excluded from original objective score and rankings",
        "method": "AST extraction preserves all three original top-level function source segments unchanged. Removed only module docstring, unused json import and __main__ demonstration (which opens example.json). The frozen coding worker ran original 12 hidden tests with its existing restricted AST/builtins and OS read/write/network restrictions.",
        "source_sha256": sha256(source.read_bytes()),
        "extracted_functions_sha256": sha256(extracted.encode()),
        "grader_sha256": sha256(grader.read_bytes()),
        "original_score": json.loads((root / "grade.json").read_text())["score"],
        "tests": outcomes,
        "hidden_tests_passed": sum(bool(item["correct"]) for item in outcomes),
        "immutability_tests_passed": sum(bool(item["immutable"]) for item in outcomes),
        "total_tests": len(outcomes),
        "explanation": "Original full-file artifact remains rejected by the fixed coding grader due to disallowed import and file I/O in the standalone demonstration. This diagnostic isolates pure reconciliation behavior and does not replace any first-pass grade."
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
