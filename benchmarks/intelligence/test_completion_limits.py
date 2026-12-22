"""Run against simulated streaming responses without contacting any model."""
from contextlib import redirect_stdout, redirect_stderr
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
POLICY = json.loads((HERE / 'daily-runtime-policy.json').read_text())['qualification']


class CompletionLimits(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.panel = self.root / 'cases.json'
        self.panel.write_text(json.dumps({
            'cohort': 'sample',
            'tests': [{'id': 'sample', 'title': 'Letters', 'category': 'logical',
                       'dataset_revision': 'test', 'status': 'ready', 'case_ids': ['1', '2']}],
            'cases': [{'test_id': 'sample', 'case_id': key, 'grader': 'letter',
                       'expected': 'C', 'prompt': 'Respond C'} for key in ('1', '2')]
        }))
        self.requests = []

    def reply(self, request, timeout):
        body = json.loads(request.data)
        self.requests.append((body['max_tokens'], timeout))
        blank = len(self.requests) == 2
        chunks = [
            {'choices': [{'delta': {'reasoning_content': 'placeholder'}}]},
            {'choices': [{'delta': {'content': '' if blank else 'C'},
                          'finish_reason': 'length' if blank else 'stop'}],
             'usage': {'completion_tokens': body['max_tokens'] if blank else 2000, 'prompt_tokens': 5}}
        ]
        return BytesIO((''.join('data: '+json.dumps(c)+'\n\n' for c in chunks)+'data: [DONE]\n\n').encode())

    def invoke(self, name, *extra, context=64000):
        output = self.root / (name + '.json')
        argv = [name, '--endpoint', 'http://127.0.0.1:9999', '--panel', str(self.panel),
                '--output', str(output), '--context', str(context), '--model', 'demo', '--host', 'test',
                '--model-revision', 'abc', '--runtime', 'mock', '--runtime-revision', 'xyz', *extra]
        module = runpy.run_path(str(HERE / name))
        with patch.object(module['HTTP'], 'open', self.reply), patch.object(sys, 'argv', argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            module['main']()
        return json.loads(output.read_text())

    def test_progress_and_output_limits(self):
        for name in ('run-panel.py', 'run-panel-effort.py'):
            with self.subTest(name=name):
                self.requests.clear()
                first = self.invoke(name, '--max-new-cases', '1')
                self.assertEqual(self.requests, [(32768, 3600)])
                self.assertEqual(first['timeout_s'], POLICY['timeout_s'])
                self.assertEqual(first['output_limit'], POLICY['output_limit'])
                self.assertTrue(first['cases'][0]['passed'])
                for flag, value in [('--max-output', '1024'), ('--timeout', '120')]:
                    with self.assertRaises(SystemExit):
                        self.invoke(name, '--resume', flag, value)
                final = self.invoke(name, '--resume')
                self.assertEqual(len(self.requests), 2)
                self.assertEqual(final['cases'][0], first['cases'][0])
                blank = final['cases'][1]
                self.assertTrue(blank['hit_output_limit'])
                self.assertFalse(blank['visible_answer'])
                self.assertFalse(blank['passed'])
                self.assertEqual(final['tests'][0]['passed'], 1)

    def test_small_context_and_explicit_control(self):
        self.invoke('run-panel.py', '--max-new-cases', '1', context=16384)
        self.invoke('run-panel-effort.py', '--max-new-cases', '1', '--max-output', '1024', '--timeout', '120')
        self.assertEqual(self.requests, [(8192, 3600), (1024, 120)])

    def test_reject_short_qualification(self):
        module = runpy.run_path(str(HERE / 'select-runtime-candidates.py'))
        policy = json.loads((HERE / 'daily-runtime-policy.json').read_text())
        for arch in policy['architectures']:
            result = module['verify']({'settings': {'output_limit': 1024, 'temperature': 0}}, arch, policy)
            self.assertFalse(result['eligible'])
            self.assertIn('Different sampling/output budget', result['reasons'])


if __name__ == '__main__':
    unittest.main()
