#!/usr/bin/env python3
"""Replay the Dec 21 evening coding workload on an isolated, already running Splash server."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler, Request

FIXTURE = Path(__file__).resolve().parents[2] / 'scripts/mac-ai-bench.py'
FIXTURE_SHA = '995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83'
MODEL = 'eve-qwen-splash'
HTTP = build_opener(ProxyHandler({}))


def request(base, path, body=None):
    payload = None if body is None else json.dumps(body).encode()
    req = Request(base + path, data=payload, headers={'Content-Type': 'application/json'})
    with HTTP.open(req, timeout=90) as answer:
        return json.load(answer)


def probe(base, level):
    # This exact prompt was used for all four renderer checks.
    body = {'model': MODEL, 'messages': [{'role': 'user', 'content':
            'Synthetic reasoning probe. Output only the digit seven.'}],
            'reasoning_effort': 'none' if level == 'off' else level}
    rendered = request(base, '/apply-template', body)['prompt']
    request(base, '/v1/chat/completions', dict(body, temperature=0, max_tokens=32))
    aliases = request(base, '/status').get('reasoning_effort_aliases', {})
    requested = body['reasoning_effort']
    return {'requested': level, 'runtime_mapping': aliases.get(requested, requested),
            'template_sha256': sha256(rendered.encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--endpoint', required=True, help='Local HTTP base with explicit port')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    endpoint = args.endpoint.rstrip('/')
    if not re.fullmatch(r'http://127\.0\.0\.1:[0-9]{1,5}', endpoint) or not urlsplit(endpoint).port:
        parser.error('Use the isolated IPv4 loopback server.')
    if args.output.exists():
        parser.error('Choose a new receipt path.')
    if sha256(FIXTURE.read_bytes()).hexdigest() != FIXTURE_SHA:
        parser.error('Fixture digest mismatch.')
    cards = request(endpoint, '/v1/models')['data']
    if not any(m['id'] == MODEL and m.get('context_length') == 65536 for m in cards):
        parser.error('Serve eve-qwen-splash with a 65,536-token limit.')
    probes = {level: probe(endpoint, level) for level in ('off','low','medium','high')}
    observations = {'probes': probes, 'medium_matches_high':
                    probes['medium']['template_sha256'] == probes['high']['template_sha256']}
    # Preserve server logs as independent evidence before assigning a final effort.
    print(json.dumps(observations))
    run = runpy.run_path(str(FIXTURE))['benchmark']
    labels = iter(sha256(f'evening-v1-{i}'.encode()).hexdigest() for i in range(10))
    run.__globals__['secrets'] = SimpleNamespace(token_hex=lambda n: next(labels)[:2*n])
    run(endpoint, MODEL, args.output, 3)


if __name__ == '__main__':
    main()
