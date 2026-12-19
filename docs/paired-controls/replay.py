"""Offline, Python 3.11+. Only the repository's restricted AST grader handles code."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
fleet = HERE.parents[1] / "benchmarks" / "fleet"
for file, digest in [
    ("cases.py", "1ffd08fcd8fce9e224fdd95c93abbf6e3adc284c2cf49d6e6fd4eb67a30f65ae"),
    (
        "fixture_tools.py",
        "d8199775799d924a2e5ea2ff9c97527bafbcf71b6820abbe467f2729805aea2c",
    ),
]:
    if hashlib.sha256((fleet / file).read_bytes()).hexdigest() != digest:
        raise ValueError("Use the pinned fleet fixture: " + file)
sys.path.insert(0, str(fleet))
from cases import CASES
from fixture_tools import Fixture

if not __debug__:
    raise RuntimeError("Do not disable assertions")
rows = json.loads((HERE / "results.json").read_text())
counts = Counter()
for row in rows:
    kind = row["kind"]
    status = row["status"]
    counts[kind, status] += 1
    if kind == "Native" and status in {"pass", "fail"}:
        fixture = Fixture(CASES[row["case"]])
        assert row["calls"] == len(row["tools"])
        for name, args in row["tools"]:
            fixture.call(name, args)
        score = fixture.score(json.dumps({"checkpoints": row["checkpoints"]}))
        assert (
            score["accuracy_checks"] == row["checks"]
            and score["function_checks"] == row["functions"]
        )
        assert score["passed"] == (status == "pass")
    elif kind == "GSM8K":
        assert (row["answer"].strip() == row["expected"]) == (status == "pass")
    elif kind == "Manual":
        assert (row["finish"] == "length") == (status == "truncated")
    else:
        assert "checks" not in row and "decode" not in row
    if "timings" in row:
        ts = row["timings"]
        assert len(ts) == row.get("requests", 1)
        n = sum(t["predicted_n"] for t in ts)
        assert n == row["tokens"]
        assert round(1000 * n / sum(t["predicted_ms"] for t in ts), 3) == row["decode"]
        assert round(sum(t["prompt_ms"] for t in ts), 3) == row["prefill_ms"]

for left, right, case in [
    ("stock-fixed-highonly", "pi-fixed-highonly", "retry_classifier"),
    ("stock-fixed", "hermes-fixed", "retry_classifier"),
] + [
    ("atomic-fixed" + suffix, "atomic-lora-fixed" + suffix, c)
    for suffix in ("", "-r2")
    for c in ("retry_classifier", "inference_diagnostics")
]:
    a, b = (
        [r for r in rows if r["model"] == arm and r["case"] == case]
        for arm in [left, right]
    )
    assert len(a) == len(b) == 1
    x, y = a[0], b[0]
    assert x["initial"] and x["initial"] == y["initial"] and x["effort"] == y["effort"]
    assert x["status"] == y["status"] == "pass"
    print(
        right,
        case,
        "tokens %",
        round(100 * (y["tokens"] / x["tokens"] - 1), 2),
        "wall %",
        round(100 * (y["wall_s"] / x["wall_s"] - 1), 2),
    )
print(len(rows), counts)
