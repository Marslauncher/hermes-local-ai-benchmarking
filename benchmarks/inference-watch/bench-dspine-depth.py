#!/usr/bin/env python3
"""Run the cold shared-code fixture against an isolated 16K Qwegn arm."""

import argparse
import importlib.util
import json
from pathlib import Path
from secrets import token_hex
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, help="Loopback base URL without /v1")
    parser.add_argument("--proposals", choices=(5, 7), type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    endpoint = args.endpoint.rstrip("/")
    url = urlsplit(endpoint)
    if not (url.scheme == "http" and url.hostname in ("127.0.0.1", "::1") and url.port
            and url.username is None and not (url.path or url.query or url.fragment)):
        parser.error("Use an explicit loopback HTTP port for the benchmark process.")

    path = Path(__file__).resolve().parents[2] / "scripts" / "mac-ai-bench.py"
    spec = importlib.util.spec_from_file_location("shared_code", path)
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    request = fixture.request

    def salted_request(url, body=None, timeout=15):
        if body and body.get("stream"):
            body = {**body, "cache_salt": token_hex(12)}
        return request(url, body, timeout)

    def check_qwegn(url, model):
        with request(f"{url}/v1/engine/info", timeout=8) as response:
            engine = json.load(response)["parameters"]
        expected = {"contextBudget": 16384, "kvMode": "q4", "mtpBackend": "dspine",
                    "mtpDrafts": args.proposals, "isLoaded": True}
        if any(engine.get(key) != value for key, value in expected.items()):
            raise RuntimeError("The loaded engine does not match the 16K DSpine arm.")
        with request(f"{url}/v1/models", timeout=5) as response:
            cards = json.load(response)["data"]
        if model not in {card.get("id") for card in cards}:
            raise RuntimeError(f"The benchmark server did not advertise {model}.")

    fixture.request = salted_request
    fixture.check_model = check_qwegn
    fixture.benchmark(endpoint, fixture.MODELS["qwen4"], args.out, repeats=3)


if __name__ == "__main__":
    main()
