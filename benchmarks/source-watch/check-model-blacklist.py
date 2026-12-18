#!/usr/bin/env python3
"""Check a candidate Hugging Face repository against the user-directed model exclusion registry."""
import argparse
import json
from pathlib import Path
from urllib.parse import unquote, urlparse


def canonical_id(value):
    value=value.strip()
    parsed=urlparse(value)
    if parsed.scheme in ('http','https'):
        if parsed.hostname not in ('huggingface.co','www.huggingface.co','hf.co','www.hf.co'):
            return None
        parts=unquote(parsed.path).strip('/').split('/')
    elif parsed.scheme=='hf':
        parts=(parsed.netloc+unquote(parsed.path)).strip('/').split('/')
        if parts and parts[0]=='models':parts=parts[1:]
    elif '://' in value:
        return None
    else:
        parts=value.strip('/').split('/')
    if len(parts)<2 or not parts[0] or not parts[1]:return None
    return '/'.join(parts[:2]).casefold()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',help='Hugging Face repository ID or model/file URL')
    parser.add_argument('--registry',type=Path,default=Path(__file__).with_name('model-blacklist.json'))
    args=parser.parse_args()
    key=canonical_id(args.candidate)
    if key is None:parser.error('Expected a Hugging Face repository ID or URL')
    registry=json.loads(args.registry.read_text())
    for entry in registry['entries']:
        ids=[entry['repository_id'],*entry.get('aliases',[])]
        if entry.get('excluded') and key in {canonical_id(value) for value in ids}:
            print(json.dumps({'status':'excluded','repository_id':entry['repository_id'],'source_url':entry['source_url'],'reason':entry['reason']}))
            return 2
    print(json.dumps({'status':'not_excluded','candidate':key}))
    return 0

if __name__=='__main__':raise SystemExit(main())
