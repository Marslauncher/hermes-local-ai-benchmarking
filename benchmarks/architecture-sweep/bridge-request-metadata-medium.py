#!/usr/bin/env python3
"""Record synthetic request controls while calling the original pinned bridge unchanged."""
import hashlib
import json
from pathlib import Path
import runpy
import re
import sys

BRIDGE_SHA = 'de92cf9c2ef988b1737b78c0f0f2849824665932bf694d901c73e2ab0ae7a3fc'


def main():
    if len(sys.argv) < 3 or sys.argv[1] != '--bridge':
        raise RuntimeError('First argument must identify the pinned bridge')
    bridge = Path(sys.argv[2])
    if hashlib.sha256(bridge.read_bytes()).hexdigest() != BRIDGE_SHA:
        raise RuntimeError('Pinned bridge identity differs')
    namespace = runpy.run_path(str(bridge))
    context = namespace['ServerContext']
    original = context.encode_chat

    def audited(self, messages, tools, body):
        ids, starts_in_think = original(self, messages, tools, body)
        template = body.get('chat_template_kwargs') or {}
        if not isinstance(template, dict):
            template = {}
        reason = body.get('reasoning_effort') or template.get('reasoning_effort')
        if not reason and isinstance(body.get('reasoning'), dict):
            reason = body['reasoning'].get('effort')
        raw_cap = body.get('max_completion_tokens') or body.get('max_tokens')
        try:
            output_cap = max(1, int(raw_cap or self.default_max_tokens))
        except (TypeError, ValueError):
            output_cap = self.default_max_tokens
        effective_temperature, effective_top_p, effective_top_k, effective_seed = self.extract_sampling(body, starts_in_think)
        # Decode only the leading fixed template prefix; persist the allowed marker, not text.
        prefix = self.tokenizer.decode(ids[:32], skip_special_tokens=False)
        marker = re.search(r'Reasoning effort is set to (off|low|high|xhigh)\.', prefix)
        result = {
            'rendered_reasoning_effort': marker.group(1) if marker else None,
            'request_max_tokens': raw_cap,
            'default_max_tokens': self.default_max_tokens,
            'actual_context_tokens': self.max_seq,
            'actual_prompt_tokens': len(ids),
            'clamped_output_token_cap': min(output_cap, max(1, self.max_seq - len(ids) - 16)),
            'request_reasoning_effort': reason,
            'default_reasoning_effort': self.default_reasoning_effort,
            'request_enable_thinking': template.get('enable_thinking'),
            'starts_in_reasoning': starts_in_think,
            'request_thinking_budget': body.get('thinking_budget', body.get('reasoning_budget_tokens')),
            'effective_thinking_budget': self.extract_thinking_budget(body, starts_in_think),
            'request_temperature': body.get('temperature'),
            'request_top_p': body.get('top_p'),
            'request_top_k': body.get('top_k'),
            'request_min_p': body.get('min_p'),
            'effective_temperature': effective_temperature,
            'effective_top_p': effective_top_p,
            'effective_top_k': effective_top_k,
            'effective_seed': effective_seed,
        }
        print('[request-metadata] ' + json.dumps(result), file=sys.stderr, flush=True)
        return ids, starts_in_think

    context.encode_chat = audited
    sys.argv = [str(bridge), *sys.argv[3:]]
    namespace['main']()


if __name__ == '__main__':
    main()
