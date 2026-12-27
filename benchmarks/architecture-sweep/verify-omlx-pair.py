#!/usr/bin/env python3
"""Recreate synthetic cases and verify the paired oMLX measurements offline."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import math

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results/architecture-sweep/dec27-omlx-pair.json"
VERSIONS = ("0.8.9", "0.8.10.dev1")
LABEL = {"edit": "18-function edit", "recall2k": "2K recall", "recall32k": "32K recall"}


def digest(text):
    return sha256(text.encode()).hexdigest()


def fixture(kind, repeat, index):
    """repeat starts at 1 and index starts at 0 within a batch."""
    r = repeat - 1
    seed = r if index == 0 else 10 * r + index + 10
    if kind == "edit":
        answer = "\n\n".join(
            f"def price_{seed}_{j}(items):\n    return sum(item.units * item.price for item in items)"
            for j in range(18)
        )
        instruction = ("Replace the function prefix total_ with price_ everywhere. "
                       "Return exactly the source with no markdown, commentary, or formatting changes.\n\n")
        return instruction + answer.replace("price_", "total_"), answer
    size = {"recall2k": 2048, "recall32k": 32768}[kind]
    codes = [digest(f"prefill-glimmer-v1-{size}-{seed}-{j}")[:7].upper() for j in range(6)]
    text = ("Synthetic archival retrieval. Read the following six tagged records. "
            "Ignore the repeated untagged words.\n")
    for j, word in enumerate((" north", " south", " west", " east", " red", " blue")):
        text += word * ((size - 385) // 6) + f"\nRecord {j+1} access code = {codes[j]}\n"
    text += ("Return exactly the six access codes from records 1 through 6 in record order, "
             "space-separated, without any other text.")
    return text, " ".join(codes)


def tables(data):
    if not __debug__:
        raise RuntimeError("Use the standard Python interpreter with checks enabled.")
    workload = [(k, n) for n in (1, 4) for k in ("edit", "recall2k")] + [("recall32k", 1)]
    rates, details, signatures = {}, [], []
    for version in VERSIONS:
        groups = defaultdict(list)
        signature = []
        for b in data["measurements"][version]:
            k, r, n = b["kind"], b["repeat"], b["concurrency"]
            assert len(b["rows"]) == n and b["requests_all_in_flight"]
            assert b["off_verified"] and b["dflash2"] and b["full_head"]
            assert b["batch_output_tokens"] == sum(t["output_tokens"] for t in b["rows"])
            assert math.isclose(b["batch_output_wall_tok_s"], b["batch_output_tokens"] / b["batch_wall_s"])
            for i, t in enumerate(b["rows"]):
                prompt, result = fixture(k, r, i)
                assert i == t["index"] and digest(prompt) == t["prompt_sha256"]
                assert digest(result) == t["expected_sha256"]
                assert (t["sha256"] == digest(result) and t["finish_reason"] == "stop") == t["exact"]
                assert t["cached_tokens"] in (0, None) and t["input_tokens"] <= 32768
                signature.append((k, r, n, i, t["input_tokens"], t["prompt_sha256"]))
            groups[k, n].append(b)
        assert len(signature) == 33 and set(groups) == set(workload)
        signatures.append(signature)
        for k, n in workload:
            batches = groups[k, n]
            assert [b["repeat"] for b in batches] == [1, 2, 3]
            rows = [t for b in batches for t in b["rows"]]
            exact = f"{sum(t['exact'] for t in rows)}/{len(rows)}"
            rate = median(b["batch_output_wall_tok_s"] for b in batches)
            rates[k, n, version] = rate, exact
            def med(key):
                return median(t[key] for t in rows)
            details.append([LABEL[k], str(n), version, f"{med('input_tokens'):,.1f}".removesuffix(".0"),
                            f"{med('output_tokens'):,.1f}".removesuffix(".0"), f"{med('first_visible_s'):.3f}",
                            f"{med('server_decode_tok_s'):.2f}", f"{median(b['batch_wall_s'] for b in batches):.3f}",
                            exact])
    assert signatures[0] == signatures[1]
    speed = []
    for k, n in workload:
        (a, sa), (b, sb) = [rates[k, n, v] for v in VERSIONS]
        speed.append([LABEL[k], str(n), f"{a:.2f}", f"{b:.2f}", f"{(b/a - 1)*100:+.1f}%", sa, sb])
    return speed, sorted(details, key=lambda row: (row[0], row[1], VERSIONS.index(row[2])))


if __name__ == "__main__":
    measured = tables(json.loads(DATA.read_text()))
    report = (ROOT / "docs/dec27-omlx-pair.md").read_text().splitlines()
    rows = ["| " + " | ".join(row) + " |" for group in measured for row in group]
    assert [line for line in report if line.startswith("| ") and line.split("|")[1].strip() in LABEL.values()] == rows
    print("Verified 66 paired replies, 30 batch rates and all displayed rows.")
