#!/usr/bin/env python3
"""Audit observed client-stream decode timing without replacing raw measurements."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    args = parser.parse_args()
    for source in sorted(args.runs.glob("*/*/receipt.json")):
        raw = json.loads(source.read_text())
        if "client streaming" not in str(raw.get("decode_measurement", "")):
            continue
        boundary = source.parent / "provider-boundary.json"
        if not boundary.is_file():
            continue
        observed = json.loads(boundary.read_text())
        requests = []
        for number, request in enumerate(observed.get("requests", []), start=1):
            duration = request.get("client_decode_window_s")
            tokens = request.get("client_decode_tokens")
            if not request.get("complete") or not duration or not tokens:
                continue
            requests.append({"request": number, "completed_output_tokens": request.get("output_tokens"),
                             "client_decode_tokens": tokens, "client_decode_window_s": duration,
                             "observed_client_tok_s": round(tokens / duration, 3),
                             "first_token_s": request.get("first_token_s"),
                             "first_visible_observed": request.get("first_visible_at") is not None,
                             "engine_decode_s": request.get("engine_decode_s"),
                             "engine_decode_tokens": request.get("engine_decode_tokens"),
                             "burst_delivery": (tokens >= 1000 and duration < 1.0) or (tokens >= 32 and duration < 0.1 and tokens / duration >= 5000)})
        engine = [request for request in requests if request["engine_decode_s"] and request["engine_decode_tokens"]]
        bursts = [request for request in requests if request["burst_delivery"]]
        completed = [row for row in observed.get("requests", []) if row.get("complete")]
        observed_tokens = sum(row.get("output_tokens") or 0 for row in completed)
        good_windows = [request for request in requests if not request["burst_delivery"]]
        subset_duration = sum(request["client_decode_window_s"] for request in good_windows)
        subset_tokens = sum(request["client_decode_tokens"] for request in good_windows)
        result = {"schema_version": 1, "model_id": raw.get("model_id"), "category": raw.get("category"),
                  "raw_receipt_sha256": digest(source), "boundary_sha256": digest(boundary),
                  "raw_decode_tok_s": raw.get("decode_tok_s"), "raw_measurement": raw.get("decode_measurement"),
                  "hermes_reported_output_tokens": raw.get("output_tokens"),
                  "completed_provider_output_tokens": observed_tokens,
                  "completed_provider_requests": len(completed),
                  "timed_client_requests": len(requests),
                  "untimed_completed_requests": len(completed)-len(requests),
                  "diagnostic_unflagged_client_requests": len(good_windows),
                  "diagnostic_unflagged_subset_tok_s": round(subset_tokens/subset_duration,3) if subset_duration else None,
                  "requests": requests,
                  "method": "For standalone Mac client streaming fallback, a completed request reporting >=1000 generated decode tokens in a subsecond client window, or >=32 tokens within 0.1 seconds at an arrival rate of at least 5000 tok/s, triggers buffered/batched delivery review. This is an observed client-arrival sanity check, not a benchmark of a universal hardware upper bound. Prefer genuine provider engine timings when available. The original receipt and provider boundary are preserved."}
        if engine:
            result.update(status="provider_engine_timing_available", comparable_decode_tok_s=round(sum(x["engine_decode_tokens"] for x in engine)/sum(x["engine_decode_s"] for x in engine),3),
                          comparable_measurement="provider response engine timing", note="Verified provider engine duration and generated token counts used.")
        elif bursts:
            result.update(status="invalid_buffered_client_window", comparable_decode_tok_s=None,
                          comparable_measurement="Unavailable: buffered client streaming window",
                          note="Completed provider request reported an extreme subsecond client token-delivery burst without engine timing. The aggregate client-window rate is unreliable and omitted from comparable decode metrics. Raw receipt/boundary and per-request token/duration evidence remain available; the unflagged timed-window subset is diagnostic only and may omit completed requests.")
        else:
            result.update(status="observed_client_window_no_subsecond_burst", comparable_decode_tok_s=raw.get("decode_tok_s"),
                          comparable_measurement=raw.get("decode_measurement"),
                          note="No completed request triggered the conservative subsecond burst check. Rate remains an observed client-stream estimate, with engine timing unavailable.")
        (source.parent / "decode-validation.json").write_text(json.dumps(result, indent=2) + "\n")
        print(result["model_id"], result["category"], result["status"], result["raw_decode_tok_s"], result["comparable_decode_tok_s"])


if __name__ == "__main__":
    main()
