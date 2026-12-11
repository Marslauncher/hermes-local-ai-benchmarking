#!/usr/bin/env python3
"""Exercise the configured Hermes compressor on synthetic history and verify continuity."""

import argparse
import json
import os
from pathlib import Path
import socket
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener


EARLY = 'ORANGE-45317'
RECENT = 'COBALT-85692'


def history():
    messages = [{'role': 'system', 'content': 'You are the release engineer for an example project.'}]
    actions = ('audit', 'review', 'normalize', 'build', 'stage', 'validate', 'reproduce', 'approve')
    for turn in range(34):
        user = f'Work on synthetic milestone {turn:02d}. Record results in the release ledger.'
        if turn == 8:
            user += f' The hard release gate is {EARLY}. Retain this exact gate code in future handoffs.'
        if turn == 32:
            user += f' The latest rollback identifier is {RECENT}, which must be quoted exactly.'
        rows = [f'Record {turn:02d}-{i:03d}: {actions[(turn + i) % 8]} component {(turn * 73 + i * 31) % 7919:04d}; '
                f'fixture {(turn * 137 + i * 23) % 997:03d} complete, report staged for the next review.\n'
                for i in range(42)]
        messages.extend([{'role': 'user', 'content': user}, {'role': 'assistant', 'content': ''.join(rows)}])
    return messages


def run(config, scratch):
    os.environ['HERMES_HOME'] = str(scratch)
    os.environ['HERMES_DISABLE_LAZY_INSTALLS'] = '1'
    os.environ.pop('HERMES_PROFILE', None)
    import hermes_yaml
    from agent.context_compressor import ContextCompressor, estimate_messages_tokens_rough

    data = hermes_yaml.safe_load(config.read_text())
    model = data['model']
    settings = data['compression']
    auxiliary = data['auxiliary']['compression']
    model_url = model['base_url'].rstrip('/')
    parsed = urlsplit(model_url)
    if (parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.path != '/v1'
            or auxiliary['base_url'].rstrip('/') != model_url or auxiliary['model'] != model['default']
            or not settings['enabled']):
        raise RuntimeError('Expected an enabled compactor and a local shared model route.')
    (scratch / 'config.yaml').write_text(hermes_yaml.safe_dump({
        'model': model, 'compression': settings, 'auxiliary': {'compression': auxiliary},
        'fallback_providers': [],
    }))
    compressor = ContextCompressor(
        model=model['default'], base_url=model_url, api_key=model['api_key'],
        provider=model['provider'], api_mode=model['api_mode'], config_context_length=model['context_length'],
        threshold_percent=settings['threshold'], summary_target_ratio=settings.get('target_ratio', 0.20),
        threshold_tokens_cap=settings['threshold_tokens'], tail_mode=settings['tail_mode'],
        protect_first_n=settings.get('protect_first_n', 3), protect_last_n=settings.get('protect_last_n', 20),
        min_tail_user_messages=settings['min_tail_user_messages'], abort_on_summary_failure=True, quiet_mode=True,
    )
    threshold = compressor.threshold_tokens
    expected_threshold = min(settings['threshold_tokens'], int(settings['threshold'] * model['context_length']))
    if threshold != expected_threshold:
        raise RuntimeError(f'Effective threshold is {threshold:,}, expected {expected_threshold:,}.')
    threshold_check = [compressor.should_compress(threshold - 1), compressor.should_compress(threshold)]
    if threshold_check != [False, True]:
        raise RuntimeError(f'Unexpected automatic trigger at {threshold:,} tokens: {threshold_check}')

    messages = history()
    estimated_before = estimate_messages_tokens_rough(messages)
    started = time.monotonic()
    compacted = compressor.compress(messages, current_tokens=estimated_before,
                                   focus_topic='the exact release gate code and latest rollback identifier', force=True)
    elapsed = time.monotonic() - started
    estimated_after = estimate_messages_tokens_rough(compacted)
    condensed = ' '.join(item['content'] for item in compacted if isinstance(item.get('content'), str))
    if compressor.compression_count != 1 or estimated_after >= estimated_before:
        raise RuntimeError('Hermes did not reduce the synthetic history.')
    if EARLY not in condensed or RECENT not in condensed:
        raise RuntimeError('A required project identifier was lost by compaction.')

    chat = [{key: item[key] for key in ('role', 'content')}
            for item in compacted if item.get('role') in ('system', 'user', 'assistant')]
    chat.append({'role': 'user', 'content': 'Give the exact release gate and latest rollback identifier on one line.'})
    payload = {'model': model['default'], 'messages': chat, 'temperature': 0, 'reasoning_effort': 'off', 'max_tokens': 128}
    request = Request(model_url + '/chat/completions', json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with build_opener(ProxyHandler({})).open(request, timeout=180) as response:
        result = json.load(response)
    answer = result['choices'][0]['message']['content']
    if not all(marker in answer for marker in (EARLY, RECENT)):
        raise RuntimeError('The resumed model did not retrieve both exact identifiers.')
    return {'host': socket.gethostname(), 'context_length': compressor.context_length,
            'headroom_at_trigger_tokens': compressor.context_length - threshold, 'automatic_trigger_tokens': threshold,
            'trigger_below_and_at': threshold_check, 'tail_mode': compressor.tail_mode,
            'min_tail_user_messages': compressor.min_tail_user_messages, 'fixture_messages_before': len(messages),
            'fixture_messages_after': len(compacted), 'estimated_before_tokens': estimated_before,
            'estimated_after_tokens': estimated_after, 'compaction_seconds': round(elapsed, 2),
            'exact_identifiers_in_summary_and_tail': 2, 'exact_identifiers_after_resume': 2,
            'resumed_measured_input_tokens': result['usage']['prompt_tokens']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile_config', type=Path)
    parser.add_argument('result', type=Path)
    args = parser.parse_args()
    args.result.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='hermes-compaction-', dir=args.result.parent) as directory:
        evidence = run(args.profile_config, Path(directory))
    content = json.dumps(evidence, indent=2) + '\n'
    args.result.write_text(content)
    print(content, end='')
