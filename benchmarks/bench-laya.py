#!/usr/bin/env python3
"""Measure warm Laya routing against a fixed set of labeled local tasks."""

import argparse
from importlib.metadata import version
import json
import math
from pathlib import Path
import statistics
from time import perf_counter_ns


MODEL_DIR = Path(__file__).resolve().parents[1] / ".bench-assets/models/laya-multilingual-mlx"
MODEL_REVISION = "f2b4faf51023039425946074e2cf1361d2db11d5"

QUESTIONS = {
    "route": {
        "type": "choice",
        "instructions": "Which work queue should handle this request?",
        "criteria": {
            "code_change": "Modify or implement source code, a program, or automated tests.",
            "document_review": "Read static documents and summarize, compare, or extract information from them.",
            "service_status": "Inspect the current state or measured performance of a running local service or job.",
        },
    }
}

FIXTURE = (
    ("code_change", "Fix the Python CSV parser so empty fields no longer raise an exception."),
    ("document_review", "Read the meeting notes and list the decisions and their owners."),
    ("service_status", "Check whether the local Hermes service is currently responding."),
    ("code_change", "Add a regression test for the null value accepted by the invoice API."),
    ("document_review", "Compare the two saved versions of the onboarding guide and summarize the differences."),
    ("service_status", "Find out whether this morning's local benchmark job finished or is still running."),
    ("code_change", "Implement a date filter in the search function and update its unit tests."),
    ("document_review", "Extract the deadlines from the attached project brief."),
    ("service_status", "Check which model is loaded in the running localhost inference server."),
    ("code_change", "Change the JavaScript formatter so it preserves blank lines."),
    ("document_review", "Summarize the installation steps described in the README."),
    ("service_status", "Measure the current request latency of the local model server."),
    ("code_change", "Update the validation function so it rejects negative quantities."),
    ("document_review", "Read the archived workshop agenda and identify the session titles."),
    ("service_status", "Determine if the current local indexing job is healthy or stalled."),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    args = parser.parse_args()
    if not (args.model_dir / "mlx_config.json").is_file():
        parser.error(f"Expected a local Laya MLX checkpoint at {args.model_dir}")

    import laya_mlx

    agent = laya_mlx.load(str(args.model_dir.resolve()), device="gpu", local_files_only=True)
    for _, request in FIXTURE:
        agent.predict(request, QUESTIONS)

    elapsed_ms = []
    outcomes = []
    for repeat in range(3):
        for expected, request in FIXTURE:
            start_ns = perf_counter_ns()
            prediction = agent.predict(request, QUESTIONS)["answers"]["route"]["choice"]
            elapsed_ms.append((perf_counter_ns() - start_ns) / 1_000_000)
            if repeat == 0:
                outcomes.append({"request": request, "expected": expected, "predicted": prediction})

    correct = sum(item["expected"] == item["predicted"] for item in outcomes)
    p95_index = math.ceil(0.95 * len(elapsed_ms)) - 1
    result = {
        "model_dir": str(args.model_dir.resolve()),
        "expected_checkpoint_revision": MODEL_REVISION,
        "laya_mlx_version": version("laya-mlx"),
        "device": "gpu",
        "warmup_predictions": len(FIXTURE),
        "timed_predictions": len(elapsed_ms),
        "warm_latency_ms": {
            "p50": round(statistics.median(elapsed_ms), 3),
            "p95_nearest_rank": round(sorted(elapsed_ms)[p95_index], 3),
        },
        "fixture_accuracy": {"correct": correct, "total": len(outcomes), "fraction": correct / len(outcomes)},
        "outcomes": outcomes,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
