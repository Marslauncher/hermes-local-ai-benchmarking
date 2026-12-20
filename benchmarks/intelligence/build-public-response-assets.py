#!/usr/bin/env python3
"""Publish visible synthetic benchmark answers matched to public receipt digests.

Source prompts, answer keys, independent hidden code tests, and private reasoning
channels are intentionally kept out of these browser assets. The published
receipt remains the authority for every grade and measurement.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path



def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def discover_answers(paths):
    answers = {}
    for root in paths:
        if not root.exists():
            continue
        for path in root.rglob('*.private.json'):
            if path.stat().st_size > 5 * 1024 * 1024:
                continue
            if not any(word in path.name.lower() for word in ('panel', 'intelligence', 'aime', 'expanded', 'graded')):
                continue
            try:
                rows = load_json(path).get('cases', [])
            except (OSError, ValueError, AttributeError):
                continue
            for row in rows:
                answer = row.get('answer')
                if isinstance(answer, str):
                    answers[digest(answer)] = answer
    return answers


def redact_visible_answer(answer, prompt):
    """Only redact clearly private values or lengthy verbatim prompt excerpts."""
    reasons = []

    def mask(pattern, replacement, reason, value):
        value, count = re.subn(pattern, lambda _match: replacement, value, flags=re.I | re.S)
        if count and reason not in reasons:
            reasons.append(reason)
        return value

    answer = mask(r'<think>.*?</think>', '[Reasoning channel omitted.]', 'exposed reasoning channel', answer)
    answer = mask(r'<think>.*\Z', '[Reasoning channel omitted.]', 'exposed reasoning channel', answer)
    answer = mask(r'\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{25,}|AKIA[A-Z0-9]{16}|eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b',
                  '[Redacted credential-like value.]', 'credential-like value', answer)
    answer = mask(r'/Users/(?!Shared/)[^/\s]+', '/Users/[redacted]', 'local user path', answer)
    answer = mask(r'(?<![A-Za-z])(?:C:|D:)\\Users\\[^\\\s]+', 'C:\\Users\\[redacted]', 'local user path', answer)
    answer = mask(r'\bAuthorization\s*:\s*Bearer\s+[^\s]+', 'Authorization: Bearer [redacted]', 'credential-like value', answer)
    # Long exact phrases reproduced directly from a source question are not
    # required to inspect the response. Keep shorter answer excerpts, code
    # signatures and the model's own explanation.
    if prompt:
        question_words = re.findall(r'\S+', prompt)
        for i in range(len(question_words) - 25):
            phrase = ' '.join(question_words[i:i + 26])
            if phrase in answer:
                answer = answer.replace(phrase, '[Verbatim source question excerpt omitted.]')
                if 'verbatim source question excerpt' not in reasons:
                    reasons.append('verbatim source question excerpt')
    return answer, reasons


def criteria_for(row):
    grader = row.get('grader', '')
    names = {
        'letter': 'Explicit final option matches the official answer key after normalization',
        'label': 'Explicit final label matches the official answer key after normalization',
        'number': 'Explicit final numeric value equals the official answer after normalization',
        'punctuation:no_comma': 'The visible response contains no comma',
        'detectable_format:json_format': 'The response parses as JSON',
        'keywords:existence': 'Every required keyword occurs in the response',
        'keywords:forbidden_words': 'No forbidden word occurs in the response',
        'python': 'Independent HumanEval+ official hidden functional tests pass',
    }
    passed = row.get('passed')
    criteria = [{'name': names.get(grader, 'Pinned deterministic grading procedure'),
                 'points': int(passed) if isinstance(passed, bool) else None,
                 'max_points': 1, 'verified': isinstance(passed, bool)}]
    strict = row.get('strict_passed')
    if isinstance(strict, bool):
        criteria.append({'name': 'Separate strict-format control', 'points': int(strict),
                         'max_points': 1, 'verified': True})
    return criteria


def describe_grade(row, response):
    status = row.get('status')
    if status == 'blocked':
        return f"Grading blocked: {row.get('blocker') or 'infrastructure or unscored outcome'}."
    if not response and row.get('finish_reason') == 'length':
        return 'The generation budget was exhausted before a visible answer was produced.'
    if row.get('grader') == 'python':
        reason = row.get('code_grade_reason')
        if reason == 'passed':
            return 'The independently executed hidden functional tests all passed.'
        if reason == 'invalid_code_format':
            return 'The response contained no parseable function with the expected entry point.'
        if reason == 'independent_tests_failed':
            return 'At least one independent functional test failed.'
        if reason:
            return 'Independent grader outcome: ' + reason.replace('_', ' ') + '.'
    passed = row.get('passed')
    strict = row.get('strict_passed')
    if passed is True and strict is False:
        return 'The normalized explicit answer matched; the separately recorded strict response format failed.'
    if passed is True:
        return 'The visible answer satisfied the pinned grading criterion.'
    if passed is False:
        return 'The visible answer did not satisfy the pinned grading criterion.'
    return 'An independent scored outcome is unavailable.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--private-sweep', type=Path, required=True, help='Private benchmark workspace containing panel manifests and actual generated responses; never published.')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--extra-private', action='append', type=Path, default=[])
    options = parser.parse_args()
    sweep=options.private_sweep.resolve()
    answers = discover_answers([sweep, *options.extra_private])
    manifest = load_json(sweep / 'intelligence/panel-manifest.json')
    expanded = load_json(sweep / 'intelligence/expanded-panel-manifest.json')
    private_panel = load_json(sweep / 'intelligence/panel.private.json')
    private_expanded = load_json(sweep / 'intelligence/expanded-panel.private.json')
    source_by_test = {t['id']: t for t in manifest['tests'] + expanded['tests']}
    prompt_by_case = {(r['test_id'], r['case_id']): r.get('prompt', '')
                      for r in private_panel['cases'] + private_expanded['cases']}
    output = options.output / 'assets/responses'
    output.mkdir(parents=True, exist_ok=True)
    entries = {}
    audit = []
    for path in sorted((options.site / 'results/intelligence').glob('*.json')):
        report = load_json(path)
        rows = report.get('cases', [])
        if not rows or not any(row.get('answer_sha256') for row in rows):
            continue
        relative = path.relative_to(options.site).as_posix()
        score = report.get('score_summary', {})
        cases = []
        matched = missing = redacted = 0
        for row in rows:
            test = source_by_test.get(row['test_id'], {})
            source_hash = row.get('answer_sha256')
            raw = answers.get(source_hash) if source_hash else None
            if raw is not None:
                assert digest(raw) == source_hash
                response, reasons = redact_visible_answer(raw, prompt_by_case.get((row['test_id'], row['case_id']), ''))
                matched += 1
                redacted += bool(reasons)
            else:
                response, reasons = None, []
                missing += 1
            cases.append({'case_id': row['case_id'], 'test_id': row['test_id'],
                          'category': test.get('title', row['test_id']),
                          'prompt_source_url': test.get('source'),
                          'prompt_source_dataset': test.get('dataset'),
                          'response': response, 'response_available': raw is not None,
                          'response_sha256': source_hash, 'response_redactions': reasons,
                          'grade': {'status': row.get('status'),
                                    'normalized_passed': row.get('passed'), 'strict_passed': row.get('strict_passed'),
                                    'score': int(row['passed']) if isinstance(row.get('passed'), bool) else None,
                                    'max_score': 1, 'criteria': criteria_for(row),
                                    'code_grade_reason': row.get('code_grade_reason'),
                                    'explanation': describe_grade(row, raw)},
                          'measurements': {k: row[k] for k in ('decode_tok_s', 'first_token_s', 'first_visible_s', 'wall_s', 'input_tokens', 'output_tokens', 'finish_reason') if k in row}})
        asset = {'schema_version': 1, 'title': f"{report.get('model')} · {report.get('reasoning_requested', '')}",
                 'model': report.get('model'), 'host': report.get('host'), 'runtime': report.get('runtime'),
                 'reasoning': report.get('reasoning_effective') or report.get('reasoning_requested'), 'cohort': report.get('cohort'),
                 'score': score.get('passed'), 'score_detail': f"{score.get('passed')}/{score.get('graded')} graded; {score.get('selected')} selected",
                 'methodology_url': 'https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/docs/intelligence-benchmark-methodology.md',
                 'receipt_path': relative, 'cases': cases, 'references': [],
                 'response_scope': 'Visible generated model answers matched by SHA-256 to published receipts. Restricted source prompts, hidden test cases and internal reasoning omitted.'}
        target = output / (path.stem + '.json')
        target.write_text(json.dumps(asset, ensure_ascii=False, separators=(',', ':')) + '\n')
        entries[relative] = 'assets/responses/' + target.name
        audit.append({'receipt': relative, 'matched': matched, 'missing': missing, 'redacted': redacted})
    (output / 'academic-index.json').write_text(json.dumps({'schema_version': 1, 'entries': entries}, indent=2) + '\n')
    (options.output / 'academic-response-audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print(f'{len(entries)} receipts, {sum(r["matched"] for r in audit)} matched visible answers, '
          f'{sum(r["missing"] for r in audit)} unavailable, {sum(r["redacted"] for r in audit)} redacted')


if __name__ == '__main__':
    main()
