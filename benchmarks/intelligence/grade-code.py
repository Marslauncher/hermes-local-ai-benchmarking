#!/usr/bin/env python3
"""Grade collected HumanEval+ candidates in a restricted macOS subprocess."""
import argparse, ast, json, os, re, secrets, subprocess, sys, tempfile
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec

ALLOWED_IMPORTS={'math','collections','itertools','functools','heapq','bisect','typing','re','statistics','operator','string','decimal','fractions','random','numpy','copy','enum','dataclasses'}
FORBIDDEN_NAMES={'open','exec','eval','compile','__import__','getattr','setattr','delattr','globals','locals','vars','breakpoint','input','exit','quit','help','memoryview'}

def extract(text, name):
    blocks=re.findall(r'```(?:python|py)?\s*\n(.*?)```',text,flags=re.S|re.I)
    for candidate in [*blocks,text]:
        try: tree=ast.parse(candidate.strip())
        except SyntaxError:continue
        if any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name for n in tree.body):return candidate.strip()+'\n',tree
    raise ValueError('no parseable function with expected entry point')

def safe_ast(tree):
    for n in ast.walk(tree):
        if isinstance(n,ast.Import) and any(a.name.split('.')[0] not in ALLOWED_IMPORTS for a in n.names):return False
        if isinstance(n,ast.ImportFrom) and (n.level or (n.module or '').split('.')[0] not in ALLOWED_IMPORTS):return False
        if isinstance(n,ast.Attribute) and n.attr.startswith('_'):return False
        if isinstance(n,ast.Name) and (n.id in FORBIDDEN_NAMES or n.id.startswith('__')):return False
    return True

def evaluate(case, answer, python):
    try: source,tree=extract(answer,case['entry_point'])
    except ValueError:return False,'invalid_code_format'
    if not safe_ast(tree):return None,'unsupported_unsafe_code_for_local_sandbox'
    token=secrets.token_hex(16)
    with tempfile.TemporaryDirectory(prefix='hermes-intelligence-code-') as td:
        d=Path(td).resolve(); (d/'candidate.py').write_text(source); (d/'official_tests.py').write_text(case['test']);(d/'run.py').write_text(f'''import resource,runpy\nresource.setrlimit(resource.RLIMIT_CPU,(12,12))\nresource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576))\ncandidate=runpy.run_path('candidate.py')['{case['entry_point']}']\nrunpy.run_path('official_tests.py')['check'](candidate)\nprint('{token}')\n''')
        prefix=Path(python).resolve().parents[1]; venv=Path(python).absolute().parents[1]
        # Restrict file data to the Python distribution, standard system libraries and temporary grading files;
        # no network or production directories, no subprocess spawning.
        paths=[str(d),str(prefix),str(venv),'/System/Library','/usr/lib','/private/var/db/dyld','/opt/homebrew/Cellar/python@3.12','/opt/homebrew/opt','/opt/homebrew/Cellar/openblas']
        framework_exec=prefix/'Resources/Python.app/Contents/MacOS/Python'
        exec_allowed='(literal '+json.dumps(str(Path(python).resolve()))+') (literal '+json.dumps(str(framework_exec))+') (literal '+json.dumps(str(Path(python).absolute()))+')'
        allowed_temp='(subpath '+json.dumps(str(d))+') (subpath '+json.dumps(str(venv))+')'
        policy='(version 1)\n(allow default)\n(deny network*)\n(deny process-fork)\n(deny process-exec (require-not (require-any '+exec_allowed+')))\n(deny file-read-data (subpath "/Users") (subpath "/Volumes"))\n(deny file-read-data (require-all (require-any (subpath "/private/tmp") (subpath "/private/var/folders")) (require-not (require-any '+allowed_temp+'))))\n(deny file-write* (require-not (require-any (subpath '+json.dumps(str(d))+') (literal "/dev/null"))))\n'
        (d/'policy.sb').write_text(policy)
        try:
            p=subprocess.run(['/usr/bin/sandbox-exec','-f',str(d/'policy.sb'),str(python),'-I','-B',str(d/'run.py')],cwd=d,env={'PATH':'/usr/bin:/bin','HOME':str(d),'TMPDIR':str(d),'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,start_new_session=True)
        except subprocess.TimeoutExpired:return False,'independent_test_timeout'
        if p.returncode==0 and token.encode() in p.stdout.splitlines():return True,'passed'
        # Sandbox and dependency failures are not model quality scores.
        diagnostic=p.stderr.decode(errors='replace')
        if p.returncode < 0 or 'sandbox-exec:' in diagnostic or 'PermissionError:' in diagnostic or 'Operation not permitted' in diagnostic or 'ImportError: Unable to import required dependencies' in diagnostic:return None,'grader_infrastructure_blocked'
        return False,'independent_tests_failed'

def main():
    a=argparse.ArgumentParser();a.add_argument('--panel',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--python',type=Path,default=Path(sys.executable));a.add_argument('--output',type=Path,required=True);o=a.parse_args()
    s=spec_from_file_location('panel_runner',Path(__file__).with_name('run-panel.py'));runner=module_from_spec(s);s.loader.exec_module(runner)
    panel=json.loads(o.panel.read_text()); data=json.loads(o.receipt.read_text()); cases={(c['test_id'],c['case_id']):c for c in panel['cases']}; assert data['cohort']==panel['cohort']
    for r in data['cases']:
        if not isinstance(r.get('answer'),str):continue
        case=cases[r['test_id'],r['case_id']]
        if r.get('grader')!='python':
            r['strict_passed']=runner.strict_grade(case,r['answer']); r['passed']=runner.grade(case,r['answer']); continue
        if r.get('status')!='pending_code_grade':continue
        r['passed'],r['code_grade_reason']=evaluate(case,r['answer'],o.python);r['status']='measured' if r['passed'] is not None else 'blocked';print(r['case_id'],r['passed'],r['code_grade_reason'],flush=True)
    data['tests']=runner.aggregate(panel,data['cases'])
    for t in data['tests']:
        strict=[r['strict_passed'] for r in data['cases'] if r['test_id']==t['id'] and isinstance(r.get('strict_passed'),bool)]
        t['strict_passed']=sum(strict) if strict else None;t['strict_completed']=len(strict)
    data['grading']='explicit-answer-v2; strict format separately retained; HumanEval+ sandboxed official tests'
    runner.save(o.output,data)
if __name__=='__main__':main()
