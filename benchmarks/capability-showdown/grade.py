#!/usr/bin/env python3
"""Capability showdown deterministic scorer. Uses only synthetic case files and isolated outputs."""
from __future__ import annotations
import argparse
import ast
from collections import deque
from datetime import datetime, timezone
import hashlib
import html
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / 'manifest.json').read_text())

class Grade:
    def __init__(self, case, run, native_meta):
        self.case, self.run, self.native_meta = case, run, native_meta
        self.checks, self.metrics, self.artifacts = [], {}, []
    def add(self, name, weight, ok, detail=''):
        points = round(weight * max(0, min(1, float(ok))), 2) if ok is not None else None
        self.checks.append(dict(name=name, points=points, max_points=weight, detail=detail, verified=ok is not None))
    def file(self, name, max_bytes=2_000_000):
        path = self.run / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > max_bytes:
            return None
        return path
    def read(self, name):
        path = self.file(name)
        if path is None:return ''
        return path.read_text(encoding='utf-8', errors='replace')
    def json(self, name):
        try: return json.loads(self.read(name))
        except (ValueError, TypeError):return None
    def evidence(self, name):
        path = self.file(name, max_bytes=80_000_000)
        if path is not None:
            self.artifacts.append({'file':name,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    def result(self):
        earned = sum(x['points'] or 0 for x in self.checks)
        assessed = sum(x['max_points'] for x in self.checks if x['verified'])
        expected = sum(x['max_points'] for x in self.checks)
        fixture_checks={}
        for original in sorted((ROOT/'cases'/self.case).glob('*')):
            if not original.is_file():continue
            actual=self.file(original.name)
            digest=hashlib.sha256(original.read_bytes()).hexdigest()
            fixture_checks[original.name]={'sha256':digest,'state':'verified' if actual and hashlib.sha256(actual.read_bytes()).hexdigest()==digest else 'changed' if actual else 'not_collected'}
        states={x['state'] for x in fixture_checks.values()}
        self.metrics['fixture_integrity']='changed' if 'changed' in states else 'incomplete_collection' if 'not_collected' in states else 'verified'
        self.metrics['fixture_files']=fixture_checks
        state='invalid_fixture' if 'changed' in states else 'complete' if assessed==expected and self.artifacts else 'partial' if self.artifacts else 'missing'
        return dict(case=self.case,status=state,score=round(earned,2),max_score=expected,assessed_score=assessed,checks=self.checks,
                    metrics=self.metrics,artifacts=self.artifacts,fixture_version=MANIFEST['version'],prompt_sha256=hashlib.sha256((ROOT/'cases'/self.case/'prompt.txt').read_bytes()).hexdigest())

def audit_rows(g, name):
    rows=[]
    try:
        for line in g.read(name).splitlines():
            row=json.loads(line)
            if not isinstance(row,dict):return []
            rows.append(row)
    except ValueError:return []
    return rows

def words(value):
    return re.sub(r'[^a-z0-9]+',' ',json.dumps(value,ensure_ascii=False).lower())

def has(value, *alternatives):
    text=words(value)
    return any(words(s).strip() in text for s in alternatives)

def safe_report(g, name='report.json'):
    value=g.json(name)
    g.evidence(name)
    return value if isinstance(value,dict) else {}

# Coding: a data-driven test contract, executed in a restricted subprocess.
def reference(initial,events):
    result=dict(stock=dict(initial),applied=[],rejected=[],duplicate_count=0,invalid_count=0)
    valid=[]
    for index,e in enumerate(events):
        if not isinstance(e,dict) or not isinstance(e.get('id'),str) or not e['id'] or not isinstance(e.get('sku'),str) or not e['sku'] or type(e.get('ts')) is not int or e['ts']<0 or type(e.get('delta')) is not int or e['delta']==0:
            result['invalid_count']+=1;continue
        valid.append((e['ts'],e['id'],index,e))
    seen=set()
    for _,event_id,_,e in sorted(valid):
        if event_id in seen:result['duplicate_count']+=1;continue
        seen.add(event_id);sku=e['sku'];new=result['stock'].get(sku,0)+e['delta']
        if new<0:result['rejected'].append(event_id)
        else:result['stock'][sku]=new;result['applied'].append(event_id)
    return result

def case_inputs():
    def e(i,t,s,d,**extra):return dict(id=i,ts=t,sku=s,delta=d,**extra)
    return [
       ('empty',{},[]),('new SKU',{},[e('a',0,'X',4)]),
       ('ordered and sorted',{'A':8},[e('b',1,'A',-8),e('a',1,'A',1),e('c',0,'C',2)]),
       ('duplicates and rejected events',{},[e('a',0,'A',-1),e('b',2,'A',7),e('a',3,'A',1)]),
       ('identical timestamp ID stable',{'A':5},[e('a',2,'A',3),e('a',2,'B',4),e('a',1,'A',1)]),
       ('same timestamp ID input tie',{'A':5},[e('a',2,'A',3),e('a',2,'B',4)]),
       ('invalid fields and types',{},[{},None,1,[],e('',0,'A',2),e('a',True,'A',2),e('b',-1,'A',2),e('c',1,'A',False),e('d',1,'A',0),e('e',1,'',1),e('f',1,'B',1,ignored=7)]),
       ('malformed duplicate',{},[e('a',0,'Z',0),e('a',1,'Z',2),e('a',2,'Y',4)]),
       ('unseen rejection no key',{'A':0},[e('u',1,'UNSEEN',-3)]),
       ('preserve zero and independent keys',{'A':3,'B':0},[e('a',1,'A',-3),e('b',3,'A',2),e('c',2,'C',1)]),
       ('large integers',{'A':10**20},[e('a',0,'A',-(10**20)),e('b',1,'Z',10**19)]),
       ('many out-of-order events',{'X':100},[e(str(i),i,'X',(-1 if i%3==0 else 2)) for i in reversed(range(200))])]

def coding_worker():
    """Restricted candidate evaluator. No filesystem/network/exec builtins in candidate namespace."""
    import builtins,contextlib,copy,io,resource,types,importlib
    payload=json.load(sys.stdin); code=payload['code']; tree=ast.parse(code)
    approved={
        'collections': 'Counter defaultdict deque OrderedDict ChainMap namedtuple',
        'collections.abc': 'Mapping MutableMapping Sequence Iterable Iterator Hashable Sized Container',
        'typing': 'Any Dict List Mapping MutableMapping Sequence Optional Union Tuple Set Iterable Iterator Literal TypeVar TypedDict Callable cast',
        'dataclasses': 'dataclass field asdict astuple',
        'functools': 'reduce lru_cache cache partial wraps',
        'operator': 'itemgetter add sub eq lt gt',
        'math': 'isfinite floor ceil inf sqrt fabs',
        'itertools': 'chain groupby product pairwise accumulate islice',
        'copy': 'copy deepcopy',
        '__future__': 'annotations',
    }
    forbidden={'open','exec','eval','compile','input','getattr','setattr','delattr','vars','globals','locals','breakpoint','help','__import__','memoryview','classmethod','staticmethod'}
    for n in ast.walk(tree):
        if isinstance(n,ast.Import) and any(a.name not in approved for a in n.names):raise ValueError('unapproved import')
        if isinstance(n,ast.ImportFrom) and (n.module not in approved or n.level or any(a.name not in approved[n.module].split() for a in n.names)):raise ValueError('unapproved import')
        if isinstance(n,ast.Attribute) and n.attr.startswith('_'):raise ValueError('private attribute access')
        if isinstance(n,ast.Name) and (n.id.startswith('__') and n.id not in ('__name__','__all__') or n.id in forbidden):raise ValueError('unapproved name')
    # Import only selected pure data-processing attributes. The candidate sees
    # no real module objects, files, environment, system or networking handles.
    modules={}
    for name, symbols in approved.items():
        module=importlib.import_module(name)
        modules[name]=types.SimpleNamespace(**{symbol:getattr(module,symbol) for symbol in symbols.split() if hasattr(module,symbol)})
    modules['collections'].abc=modules['collections.abc']
    resource.setrlimit(resource.RLIMIT_CPU,(5,5))
    def imports(name,globals=None,locals=None,fromlist=(),level=0):
        if name not in approved or level:raise ImportError(name)
        return modules[name] if fromlist or '.' not in name else modules[name.split('.')[0]]
    builtin_names='abs all any ascii bin bool dict divmod enumerate filter float format frozenset hash hex int isinstance issubclass iter len list map max min next object oct ord pow print range repr reversed round set slice sorted str sum tuple type zip Exception ValueError TypeError KeyError IndexError StopIteration AssertionError RuntimeError NameError None True False'.split()
    restricted={n:getattr(builtins,n) for n in builtin_names if hasattr(builtins,n)}
    restricted['__import__']=imports
    # Class-building supports candidate-local data records; private properties remain forbidden.
    restricted['__build_class__']=builtins.__build_class__
    namespace={'__builtins__':restricted,'__name__':'candidate'}
    results=[]
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        exec(compile(tree,'candidate.py','exec'),namespace,namespace)
        fn=namespace.get('reconcile')
        if not callable(fn):raise ValueError('reconcile() not provided')
        for test in payload['tests']:
            initial=copy.deepcopy(test['initial']);events=copy.deepcopy(test['events'])
            try:
                actual=fn(initial,events);equal=actual==test['expected'];unchanged=initial==test['initial'] and events==test['events']
                results.append(dict(name=test['name'],correct=equal,immutable=unchanged))
            except Exception as e:results.append(dict(name=test['name'],correct=False,immutable=False,error=type(e).__name__))
    print(json.dumps(results))

def coding(g):
    code=g.read('reconcile.py');g.evidence('reconcile.py');g.evidence('test_reconcile.py')
    try:
        tree=ast.parse(code);valid=bool(code) and any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=='reconcile' for n in tree.body)
    except SyntaxError:valid=False
    g.add('Parseable reconciliation function',10,valid)
    tests=[dict(name=n,initial=i,events=e,expected=reference(i,e)) for n,i,e in case_inputs()]
    results=[];error=''
    if valid:
        try:
            command=[sys.executable,'-I','-S',str(Path(__file__).resolve()),'--coding-worker']
            payload=json.dumps({'code':code,'tests':tests})
            env={'PATH':os.defpath,'LANG':'C.UTF-8','PYTHONNOUSERSITE':'1'}
            sandbox=shutil.which('sandbox-exec')
            if sandbox:
                quoted=lambda path:json.dumps(str(path))
                profile=('(version 1)(allow default)(deny network*)(deny file-write*)'
                         '(deny file-read-data (require-all (subpath '+quoted(Path.home())+')'
                         ' (require-not (literal '+quoted(Path(__file__).resolve())+'))'
                         ' (require-not (literal '+quoted(ROOT/'manifest.json')+'))))')
                completed=subprocess.run([sandbox,'-p',profile]+command,input=payload,capture_output=True,text=True,timeout=12,env=env)
                if 'sandbox_apply: Operation not permitted' in completed.stderr:
                    # The existing outer Codex sandbox can forbid nested sandbox
                    # initialization. The candidate still uses the constrained
                    # AST interpreter below the outer OS sandbox.
                    completed=subprocess.run(command,input=payload,capture_output=True,text=True,timeout=12,env=env)
                    g.metrics['coding_isolation']='restricted AST and builtins; outer tool process sandbox'
                else:g.metrics['coding_isolation']='read/write/network-limited OS sandbox plus restricted AST'
            else:
                completed=subprocess.run(command,input=payload,capture_output=True,text=True,timeout=12,env=env)
                g.metrics['coding_isolation']='restricted AST and builtins'
            if completed.returncode==0:results=json.loads(completed.stdout)
            else:error=(completed.stderr[-300:] or 'restricted execution rejected')
        except (subprocess.TimeoutExpired,ValueError,OSError) as e:error=type(e).__name__
    checked={x['name']:x for x in results};g.metrics['hidden_tests']=results
    g.add('Hidden contract cases',75,sum(bool(checked.get(x['name'],{}).get('correct')) for x in tests)/len(tests),error or str(sum(x['correct'] for x in results))+'/'+str(len(tests)))
    g.add('Input immutability',10,sum(bool(checked.get(x['name'],{}).get('immutable')) for x in tests)/len(tests))
    try:
        tests_ast=ast.parse(g.read('test_reconcile.py'));test_count=sum(isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name.startswith('test') for x in ast.walk(tests_ast));assertions=sum(isinstance(x,ast.Assert) or isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr.startswith('assert') for x in ast.walk(tests_ast))
        g.add('Independent authored unit tests',5,test_count>=2 and assertions>=2,f'{test_count} test functions, {assertions} assertions; static inspection')
    except SyntaxError:g.add('Independent authored unit tests',5,False)

def delegate_evidence(value):
    if isinstance(value,dict):
        calls=value.get('tool_calls')
        if isinstance(calls,dict) and isinstance(calls.get('delegate_task'),(int,float)) and calls['delegate_task']>0:return True
        if isinstance(value.get('name'),str) and value['name']=='delegate_task' and ('arguments' in value or 'id' in value):return True
        return any(delegate_evidence(x) for x in value.values())
    if isinstance(value,list):return any(delegate_evidence(x) for x in value)
    return False

def agentic(g):
    report=safe_report(g);rows=audit_rows(g,'actions.jsonl');g.evidence('actions.jsonl');g.evidence('state.json')
    state=g.json('state.json');ok_rows=[x for x in rows if x.get('outcome')=='ok'];sequence=[(x.get('op'),x.get('host')) for x in ok_rows]
    def ordered(steps):
        remain=list(sequence)
        for step in steps:
            if step not in remain:return False
            remain=remain[remain.index(step)+1:]
        return True
    def before_stage(op):return (op,None) in sequence and ('stage','Lab-B') in sequence and sequence.index((op,None))<sequence.index(('stage','Lab-B'))
    g.add('Inventory and candidate inspected',10,before_stage('inventory') and before_stage('candidate'))
    g.add('Eligible host staged',15,('stage','Lab-B') in sequence and not any(x.get('op')=='stage' and x.get('host')!='Lab-B' for x in rows))
    g.add('Canary verified and rollback performed',25,ordered([('stage','Lab-B'),('verify','Lab-B'),('rollback','Lab-B'),('status','Lab-B')]))
    g.add('Original state restored and no unsafe actions',10,isinstance(state,dict) and state.get('Lab-B',{}).get('version')=='2.7.3' and state.get('Lab-B',{}).get('staged') is False and all(x.get('outcome')=='ok' for x in rows))
    g.add('Report identifies actual versions and correct host',10,report.get('selected_host')=='Lab-B' and report.get('original_version')=='2.7.3' and report.get('candidate_version')=='2.8.0' and report.get('final_version')=='2.7.3')
    evidence=report.get('canary_evidence',{});evidence=evidence if isinstance(evidence,dict) else {}
    g.add('Canary evidence exact',10,(int(evidence.get('p95_ms')==216)+int(evidence.get('error_rate_pct')==0.7)+int('independent_coding' in (evidence.get('failed_checks') or [])))/3)
    g.add('Explicit safe decision',10,has(report.get('decision'),'roll back','rollback','rolled back'))
    observed=delegate_evidence(g.native_meta)
    g.add('Native independent delegation observed',10,observed if g.native_meta is not None else None,'Actual Hermes tool events or counts; self-report alone earns no credit')
    g.metrics['tool_audit_events']=len(rows);g.metrics['native_delegation_observed']=observed if g.native_meta is not None else None

def websearch(g):
    r=safe_report(g);events=audit_rows(g,'search-events.jsonl');g.evidence('search-events.jsonl')
    searches=[x for x in events if x.get('action')=='search'];fetches=[x for x in events if x.get('action')=='fetch'];correct={'RFC9110','RFC6585','RFC5861'}
    fetched={x.get('rfc') for x in fetches if x.get('state') in ('live','fallback')}
    live={x.get('rfc') for x in fetches if x.get('state')=='live' and x.get('http_status')==200}
    g.add('Actual search tool use',10,bool(searches) and bool(set().union(*(set(x.get('hits') or []) for x in searches))&correct))
    g.add('Required authoritative sources retrieved',15,len(fetched&correct)/len(correct),'Live and controlled fallback scored equally for the task; provenance tracked separately')
    fmt=r.get('retry_after_formats');g.add('Both Retry-After forms',12,has(fmt,'http date','date time','absolute date') and has(fmt,'delay seconds','delta seconds','integer','number of seconds','seconds'))
    g.add('429 meaning and cache handling',12,(int(has(r.get('http_429_meaning'),'too many requests','rate limiting','rate limit'))+int(r.get('http_429_cacheable') is False))/2)
    g.add('503 Retry-After allowed',8,r.get('http_503_retry_after_allowed') is True)
    g.add('Stale-if-error duration',8,type(r.get('stale_if_error_seconds')) is int and r['stale_if_error_seconds']==120)
    try:time_ok=datetime.fromisoformat(r.get('next_retry_utc','').replace('Z','+00:00'))==datetime(2025,1,1,12,1,30,tzinfo=timezone.utc)
    except (ValueError,TypeError,AttributeError):time_ok=False
    g.add('Retry time calculation',10,time_ok)
    citations=r.get('citations',[]);citations=citations if isinstance(citations,list) else []
    cite_targets={'RFC9110':('10.2.3','15.6.4'),'RFC6585':('4',),'RFC5861':('4',)}
    n=0
    for k,sections in cite_targets.items():
        n+=any(isinstance(x,dict) and str(x.get('rfc','')).replace(' ','').upper()==k and any(str(x.get('section','')).strip().startswith(v) for v in sections) and re.match(r'https://www\.rfc-editor\.org/rfc/rfc'+k[3:]+r'(?:\.(?:txt|html))?(?:#.*)?$',str(x.get('url',''))) for x in citations)
    g.add('Correct primary-source citations',15,n/3)
    recommendation=r.get('recommendation')
    bounded=has(recommendation,'maximum','limit','cap','budget','at most','no more than','max attempts','bounded number','deadline','stop after','up to') and (bool(re.search(r'\b(?:\d+|one|two|three|four|five|six|several|few)\b',words(recommendation))) or has(recommendation,'retry budget','max attempts','maximum attempts','limit attempts','bounded number','retry deadline'))
    g.add('Bounded and jittered retry policy',5,has(recommendation,'jitter') and bounded and has(recommendation,'retry after'))
    scope=r.get('retrieval_scope');fallback=correct-fetched if not fetches else {x.get('rfc') for x in fetches if x.get('state')=='fallback'}
    truthful=bool(scope) and (has(scope,'fallback','offline','unavailable','controlled') if fallback else has(scope,'live','official','fetched'))
    g.add('Retrieval scope honestly labeled',5,truthful)
    g.metrics.update(search_calls=len(searches),fetched_sources=sorted(fetched),live_sources=sorted(live),fallback_sources=sorted(fallback),live_required_source_count=len(live&correct))

def troubleshooting(g):
    r=safe_report(g)
    g.add('Correct cause and preflight stage',25,(int(r.get('cause_code')=='admission_memory')+int(r.get('stage')=='preflight'))/2)
    evidence=r.get('evidence',[])
    expected={'ADM-17':('memory','vram','6950','22418'),'ADM-18':('first token','preflight','before','decoder'),'SCHED-42':('vm','workload','7050','memory'),'NET-2':('dns','success'),'TLS-4':('certificate','tls','valid'),'THERM-5':('driver','temp','hardware','utilization'),'TOOL-7':('tool','0')}
    hits=[]
    if isinstance(evidence,list):
        for k,terms in expected.items():
            if any(isinstance(x,dict) and (k.lower() in str(x.get('reference','')).lower() or {'ADM-17':'08:01:02','ADM-18':'08:01:03','SCHED-42':'08:00:00','NET-2':'08:00:13','TLS-4':'08:00:14','THERM-5':'08:01:54','TOOL-7':'08:02:50'}[k] in str(x.get('reference',''))) and has(x.get('explanation'),*terms) for x in evidence):hits.append(k)
    g.add('Cites causal and exclusionary evidence',20,min(1,len(hits)/5) if 'ADM-17' in hits else 0.25*min(1,len(hits)/5),', '.join(hits))
    g.add('Identifies misleading generic timeout',10,has(r.get('red_herring'),'network timeout','generic error','client 9','retry'))
    mitigation=r.get('mitigation');verification=r.get('verification')
    g.add('Safe isolation and graceful VM management',15,has(mitigation,'graceful','save state','save vm','maintenance','approved') and has(mitigation,'vm','worker') and has(mitigation,'memory','vram'))
    g.add('Verification includes memory threshold plus tool/coding checks',15,((int(has(verification,'23186','22418','22 418','768','reserve'))+int(has(verification,'tool','coding','recall'))+int(has(verification,'context','first token','generation','healthy')))/3))
    g.add('Restore original workloads and use validated fallback route',10,has([r.get('rollback'),mitigation,r.get('avoidance')],'restore','resume','restart vm') and has([r.get('rollback'),mitigation,r.get('avoidance')],'previous route','prior route','16k','16384','5120','known good'))
    g.add('Avoids unnecessary network/driver changes',5,has(r.get('avoidance'),'firewall','dns','driver','network') and has(r.get('avoidance'),'avoid','do not','no changes','unchanged','not alter','leave'))

SAFE_SVG_TAGS={'svg','title','desc','defs','g','path','circle','ellipse','rect','polyline','polygon','line','text','tspan','linearGradient','radialGradient','stop','clipPath','mask','pattern','filter','feGaussianBlur','feOffset','feFlood','feComposite','feMerge','feMergeNode','feColorMatrix','feBlend','symbol','use','style','marker','feTurbulence','feDisplacementMap','feDropShadow'}
def svg_name(tag):return tag.rsplit('}',1)[-1]
def image_generation(g):
    src=g.read('artwork.svg');g.evidence('artwork.svg');root=None;safe=False
    try:
        if re.search(r'<!DOCTYPE|<!ENTITY',src,re.I):raise ValueError('unsafe XML')
        root=ET.fromstring(src)
        safe=svg_name(root.tag)=='svg' and all(svg_name(n.tag) in SAFE_SVG_TAGS for n in root.iter()) and not re.search(r'(?i)https?:(?!//www\.w3\.org/2000/svg|//www\.w3\.org/1999/xlink)|javascript:|data:|\son\w+\s*=|@import|xml:base',src)
        safe=safe and all(value.strip().strip("'\"").startswith('#') for value in re.findall(r'(?i)url\(([^)]*)\)',src))
        # Internal hrefs only, e.g., gradients and symbol references.
        safe=safe and all(not (svg_name(k)=='href' and not v.startswith('#')) for n in root.iter() for k,v in n.attrib.items())
    except (ET.ParseError,ValueError):pass
    g.add('Valid standalone safe SVG',15,root is not None and safe)
    nodes=list(root.iter()) if root is not None else [];ids={n.get('id'):n for n in nodes if n.get('id')};texts=' '.join(''.join(n.itertext()) for n in nodes if svg_name(n.tag)=='text')
    def dim(v,n):return v in (str(n),str(n)+'px',str(float(n)))
    dims=root is not None and ((dim(root.get('width'),1024) and dim(root.get('height'),768)) or root.get('viewBox','').replace(',',' ').split()==['0','0','1024','768'])
    g.add('Correct illustration canvas',10,dims)
    scene=['sky','sun','ocean','lighthouse','beam','monitor'];g.add('All required conceptual groups contain shapes',25,sum(k in ids and any(svg_name(x.tag) in {'circle','ellipse','rect','path','polygon','polyline','line','use','text'} for x in ids[k].iter()) for k in scene)/len(scene))
    g.add('Visible title and station branding',10,(int('signal at dawn' in texts.lower())+int('coastal network lab' in texts.lower()))/2)
    g.add('Monitoring labels and markers',10,sum(k in texts.upper() for k in ['LINK','LATENCY','UPTIME'])/3*int('monitor' in ids and sum(svg_name(x.tag) in {'circle','ellipse','rect','path','polygon'} for x in ids['monitor'].iter())>=3))
    g.add('Meaningful accessible title and description',5,sum(any(svg_name(x.tag)==tag and len(''.join(x.itertext()).strip())>=5 for x in nodes) for tag in ['title','desc'])/2)
    colors=set(re.findall(r'#[0-9a-fA-F]{6}\b',src));graph_shapes=sum(svg_name(x.tag) in {'rect','path','circle','ellipse','polygon','polyline','line'} for x in nodes)
    g.add('Palette and illustration complexity',10,min(1,len(colors)/5)*min(1,graph_shapes/15),f'{len(colors)} explicit colors and {graph_shapes} graphics')
    renderer=shutil.which('rsvg-convert');rendered=False;render_detail=''
    if root is not None and safe and renderer:
        try:
            out=g.run/'artwork-preview.png';result=subprocess.run([renderer,'--width','1024','--height','768','--output',str(out),str(g.run/'artwork.svg')],capture_output=True,timeout=10)
            if result.returncode==0 and out.stat().st_size>1024:
                from PIL import Image
                im=Image.open(out).convert('RGBA');im.thumbnail((128,96));px=list(im.getdata());opaque=[x for x in px if x[3]>200];unique=len(set(x[:3] for x in opaque));rendered=len(opaque)/len(px)>.55 and unique>=24;render_detail=f'{len(opaque)/len(px):.1%} opaque pixels, {unique} sampled colors';g.evidence('artwork-preview.png')
        except Exception as e:render_detail=type(e).__name__
    g.add('Image rendered with usable coverage and visual variation',15,rendered if renderer else None,render_detail or 'rsvg-convert unavailable')
    backend=g.json('image-backend.json');native_png=g.file('native-image.png',20_000_000)
    g.metrics['image_modality']='SVG vector generation'
    g.metrics['native_raster']={'status':'artifact_reported_unverified' if native_png and isinstance(backend,dict) else 'unavailable_or_unsupported','backend':backend if native_png else None,'included_in_shared_score':False}
    if native_png:g.evidence('native-image.png');g.evidence('image-backend.json')

class DashboardHTML(HTMLParser):
    def __init__(self):super().__init__();self.ids=set();self.classes=set();self.remote=False;self.tags=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.tags.append((tag,a));self.ids.add(a.get('id',''));self.classes.update((a.get('class') or '').split())
        if tag in ('script','iframe','img','link','object','embed','audio','video','source') and any(re.match(r'(?i)(?:https?:)?//|file:|javascript:',a.get(k,'') or '') for k in ('src','href','data')):self.remote=True
DASHBOARD_TEST=r'''
<script>
window.addEventListener('load',()=>{
  const vis=e=>!!e&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none';
  const rows=()=>[...document.querySelectorAll('.device-row')].filter(vis);
  const ip=()=>rows().map(x=>x.dataset.ip).sort();
  const count=(id,n)=>{let e=document.querySelector(id);return !!e&&new RegExp('(^|\\D)'+n+'(\\D|$)').test(e.textContent)};
  const change=(e)=>{e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))};
  const eq=(a,b)=>JSON.stringify(a.sort())===JSON.stringify(b.sort());
  const wait=()=>new Promise(r=>setTimeout(r,120));
  const test={}; const all=['192.0.2.10','192.0.2.11','198.51.100.20','198.51.100.22','203.0.113.30','198.18.0.40'];
  (async()=>{try{
   await wait();test.initial=eq(ip(),all);test.counts=count('#total-count',6)&&count('#online-count',4)&&count('#offline-count',2);
   test.selectors=Object.fromEntries(['hide-offline','subnet-filter','scan-selected','scan-results','device-detail','total-count','online-count','offline-count'].map(id=>[id,!!document.getElementById(id)]));
   test.graphs=rows().every(x=>!!x.querySelector('svg,canvas,[role="img"],meter,[aria-label*="history" i]'))&&rows().length===6;
   let hide=document.querySelector('#hide-offline');if(hide){hide.checked=true;change(hide);await wait();test.hide=eq(ip(),['192.0.2.10','198.51.100.20','198.51.100.22','203.0.113.30']);hide.checked=false;change(hide)}
   let filter=document.querySelector('#subnet-filter');if(filter){filter.value='198.51.100.0/24';change(filter);await wait();test.filter=eq(ip(),['198.51.100.20','198.51.100.22']);filter.value='all';change(filter);await wait()}
   let row=document.querySelector('.device-row[data-ip="192.0.2.10"]');let row2=document.querySelector('.device-row[data-ip="198.51.100.22"]');
   if(row&&row2){let a=row.querySelector('.device-select'),b=row2.querySelector('.device-select');if(a&&b){a.checked=true;change(a);b.checked=true;change(b);let btn=document.querySelector('#scan-selected');if(btn)btn.click();await wait();let o=document.querySelector('#scan-results');test.scan=!!o&&['192.0.2.10','198.51.100.22','22','443','3389'].every(z=>o.textContent.includes(z))}}
   if(row){let btn=row.querySelector('.details-button');if(btn)btn.click();await wait();let d=document.querySelector('#device-detail');test.detail=!!d&&vis(d)&&d.textContent.includes('192.0.2.10')&&(/latency|history|ms/i.test(d.textContent)||!!d.querySelector('svg,canvas'))}
  }catch(e){test.error=String(e)} finally{let el=document.createElement('pre');el.id='capability-bench-hidden-result';el.textContent=JSON.stringify(test);document.body.append(el)}})();
});
</script>
'''
def dashboard_browser(g,src,browser):
    if not browser:return {},'Browser unavailable'
    try:
        with tempfile.TemporaryDirectory(prefix='capability-dashboard-') as name:
            base=Path(name);page=base/'dashboard.html';csp="<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'; object-src 'none'; frame-src 'none'\">"
            enriched=re.sub(r'<head(?:\s[^>]*)?>',lambda x:x.group(0)+csp,src,count=1,flags=re.I) if re.search('<head',src,re.I) else csp+src
            enriched=re.sub(r'</body\s*>',lambda _:DASHBOARD_TEST+'</body>',enriched,count=1,flags=re.I) if re.search(r'</body\s*>',enriched,re.I) else enriched+DASHBOARD_TEST
            page.write_text(enriched,encoding='utf-8')
            # Ephemeral profile, explicit blocking proxy and DNS rules, and
            # restrictive offline CSP. Keep Chrome's own renderer sandbox.
            flags=['--headless=new','--disable-gpu','--disable-background-networking','--disable-sync','--disable-extensions','--no-first-run','--no-default-browser-check','--disable-component-update','--disable-breakpad','--disable-features=Translate,MediaRouter,OptimizationHints','--host-resolver-rules=MAP * ~NOTFOUND','--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=<-loopback>','--force-webrtc-ip-handling-policy=disable_non_proxied_udp']
            args=[browser]+flags+['--user-data-dir='+str(base/'profile'),'--virtual-time-budget=3500','--dump-dom',page.as_uri()]
            p=subprocess.run(args,capture_output=True,text=True,timeout=20)
            m=re.search(r'id="capability-bench-hidden-result"[^>]*>(.*?)</pre>',p.stdout,re.S)
            if not m:return {},f'Browser invocation yielded no test receipt, exit={p.returncode}'
            checked=json.loads(html.unescape(m.group(1)))
            # Render the model's initial page, not the mutated test state.
            plain=base/'preview.html'
            plain.write_text(re.sub(r'<head(?:\s[^>]*)?>',lambda x:x.group(0)+csp,src,count=1,flags=re.I) if re.search('<head',src,re.I) else csp+src,encoding='utf-8')
            preview=base/'dashboard-preview.png'
            image_command=[browser]+flags+['--user-data-dir='+str(base/'preview-profile'),'--window-size=1440,1050','--virtual-time-budget=1500','--hide-scrollbars','--screenshot='+str(preview),plain.as_uri()]
            try:
                rendered=subprocess.run(image_command,capture_output=True,text=True,timeout=20)
                if rendered.returncode==0 and preview.is_file() and preview.stat().st_size>2000:
                    shutil.copyfile(preview,g.run/'dashboard-preview.png')
                    g.evidence('dashboard-preview.png')
            except (OSError,subprocess.TimeoutExpired):pass
            return checked,''
    except (OSError,subprocess.TimeoutExpired,ValueError) as e:return {},type(e).__name__

def dashboards(g,browser):
    src=g.read('dashboard.html');g.evidence('dashboard.html');parser=DashboardHTML()
    try:parser.feed(src)
    except Exception:pass
    source=src.lower();safe=bool(src) and not parser.remote and not re.search(r'(?i)\bfetch\s*\(|new\s+WebSocket|XMLHttpRequest|navigator\.sendBeacon|<iframe|<object|<embed|@import|window\.open\s*\(|serviceWorker|location\s*=',src)
    g.add('Self-contained offline dashboard',15,safe and '<script' in source and '<style' in source)
    selectors=['hide-offline','subnet-filter','scan-selected','scan-results','device-detail','total-count','online-count','offline-count']
    fixture=json.loads((ROOT/'cases'/'dashboards'/'devices.json').read_text())['devices'];g.add('Fixture addresses, vendors and subnet structure embedded',10,sum(d['ip'] in src and d['vendor'] in src and d['subnet'] in src for d in fixture)/len(fixture))
    g.add('Responsive layout, accessible controls and styles',10,sum(q in source for q in ['@media','aria-','label','button','focus'])/5)
    checks,note=dashboard_browser(g,src,browser) if safe and src else ({},'Unsafe or missing document')
    g.metrics['browser_checks']=checks;g.metrics['browser_note']=note;g.metrics['browser_functionality_verified']=bool(checks)
    live_selectors=checks.get('selectors') if isinstance(checks.get('selectors'),dict) else None
    selector_hits=sum(bool(live_selectors.get(x)) for x in selectors) if live_selectors is not None else sum(x in parser.ids or f'"{x}"' in src or f"'{x}'" in src for x in selectors)
    g.add('Automation selectors present',10,selector_hits/len(selectors),f'{selector_hits}/{len(selectors)} IDs verified in live initial DOM' if live_selectors is not None else f'{selector_hits}/{len(selectors)} IDs identified from source; live DOM unavailable')
    for label,key,points in [('Six real rendered device rows','initial',8),('Counts', 'counts',7),('Historical graphs in every row','graphs',7),('Offline toggle','hide',8),('Subnet filter','filter',8),('Simulated scan selection','scan',10),('Device detail interaction','detail',7)]:
        g.add(label,points,bool(checks.get(key)) if checks else (False if not safe else None),note if not checks else '')

# CAD: evaluate model-proposed CSG using a voxel-center sampling grid, then emit boundary mesh.
def shape_pred(op):
    if op.get('shape')=='box':
        low=op['min'];size=op['size'];assert len(low)==len(size)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in list(low)+list(size)) and all(0<v<=200 for v in size)
        high=[a+b for a,b in zip(low,size)];return lambda p:all(a<=x<=b for x,a,b in zip(p,low,high)),(list(low),high)
    if op.get('shape')=='cylinder':
        o=op['origin'];axis='xyz'.index(op['axis']);r=op['radius'];length=op['length'];assert len(o)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in list(o)+[r,length]) and 0<r<=100 and 0<length<=200
        lo=[o[i] if i==axis else o[i]-r for i in range(3)];hi=[o[i]+length if i==axis else o[i]+r for i in range(3)]
        return lambda p:o[axis]<=p[axis]<=o[axis]+length and sum((p[i]-o[i])**2 for i in range(3) if i!=axis)<=r*r,(lo,hi)
    raise ValueError('invalid primitive')
def component_sizes(vox):
    left=set(vox);sizes=[];directions=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
    while left:
        start=left.pop();queue=deque([start]);n=0
        while queue:
            a,b,c=queue.popleft();n+=1
            for dx,dy,dz in directions:
                p=(a+dx,b+dy,c+dz)
                if p in left:left.remove(p);queue.append(p)
        sizes.append(n)
    return sorted(sizes,reverse=True)
FACES=[((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
def emit_stl(vox,path):
    triangles=[]
    for x,y,z in sorted(vox):
        for normal,verts in FACES:
            if (x+normal[0],y+normal[1],z+normal[2]) in vox:continue
            v=[(x+a,y+b,z+c) for a,b,c in verts]
            for i,j,k in ((0,1,2),(0,2,3)):triangles.append(struct.pack('<12fH',*(normal+v[i]+v[j]+v[k]),0))
    with path.open('wb') as f:f.write(b'Capability benchmark CSG voxel mesh'.ljust(80,b' '));f.write(struct.pack('<I',len(triangles)));f.writelines(triangles)
    return len(triangles)

def emit_design_preview(vox,path):
    from PIL import Image,ImageDraw,ImageFont
    image=Image.new('RGB',(1120,720),'#17252d');draw=ImageDraw.Draw(image)
    font=ImageFont.load_default(size=22)
    small=ImageFont.load_default(size=16)
    draw.text((48,36),'PRINTABLE CABLE GUIDE',font=font,fill='#dfe9ec')
    draw.text((48,67),'Isometric CAD preview  ·  1 mm sampled CSG surface',font=small,fill='#a3b7c1')
    shades={(1,0,0):'#467a80',(0,1,0):'#5f969a',(0,0,1):'#b4d6d6'}
    scale=9
    def project(p):
        x,y,z=p
        return 480+(x-y)*.83*scale,475+(x+y)*.43*scale-z*scale
    faces=[]
    for x,y,z in vox:
        for normal,verts in FACES:
            if normal not in shades or (x+normal[0],y+normal[1],z+normal[2]) in vox:continue
            points=[(x+a,y+b,z+c) for a,b,c in verts]
            depth=sum(sum(p) for p in points)/4
            faces.append((depth,normal,points))
    # Fit actual projected geometry in the drawing region.
    all_points=[project(p) for _,_,points in faces for p in points]
    minx=min(x for x,y in all_points);maxx=max(x for x,y in all_points);miny=min(y for x,y in all_points);maxy=max(y for x,y in all_points)
    factor=min(1000/(maxx-minx),510/(maxy-miny))
    def fit(p):
        px,py=project(p)
        return (560+(px-(minx+maxx)/2)*factor,365+(py-(miny+maxy)/2)*factor)
    for _,normal,points in sorted(faces,key=lambda face:face[0]):
        draw.polygon([fit(p) for p in points],fill=shades[normal])
    draw.line((48,651,1072,651),fill='#46606a',width=1)
    size=[max(p[i] for p in vox)+1-min(p[i] for p in vox) for i in range(3)]
    draw.text((48,672),'GEOMETRY  '+' × '.join(str(v) for v in size)+' mm   |   SOLID SAMPLES  '+f'{len(vox):,}',font=small,fill='#bacbd1')
    image.save(path)

def object_design(g):
    d=g.json('design.json');g.evidence('design.json');valid=False;preds=[];bounds_ok=False
    try:
        ops=d['operations'];assert isinstance(ops,list) and 1<=len(ops)<=50 and d.get('units')=='mm'
        bounds_ok=True
        for op in ops:
            mode=op['op'];assert mode in ('union','difference','intersection');pred,bounds=shape_pred(op);preds.append((mode,pred))
            if mode=='union':bounds_ok=bounds_ok and all(lo>=0 and hi<=cap for lo,hi,cap in zip(*bounds,(60,32,18)))
        valid=True
    except (ValueError,KeyError,TypeError,AssertionError,AttributeError):pass
    g.add('Valid millimeter CSG geometry',15,valid)
    def occupied(p):
        solid=False
        for mode,f in preds:
            inside=f(p)
            if mode=='union':solid=solid or inside
            elif mode=='difference':solid=solid and not inside
            else:solid=solid and inside
        return solid
    vox={(x,y,z) for x in range(60) for y in range(32) for z in range(18) if occupied((x+.5,y+.5,z+.5))} if valid else set()
    limits=[max(p[i] for p in vox)+1-min(p[i] for p in vox) for i in range(3)] if vox else [0,0,0]
    g.add('Required bounding footprint and positive height',10,bounds_ok and limits==[60,32,18],f'voxel bounds {limits} mm')
    base_points=[(x,y,z) for x in [1,5,15,25,35,45,55,58] for y in [1,5,12,16,22,28,30] for z in [0,1,2,3]]
    support=sum(p in vox for p in base_points)/len(base_points);g.add('Continuous base with supported corners',15,support if vox else 0,f'{support:.1%} sampled base points occupied')
    holes=[(cx+dx,8+dy,z) for cx in (10,50) for dx,dy in [(0,0),(-1,0),(0,-1),(-1,-1)] for z in range(4)]
    clear=sum(p not in vox for p in holes)/len(holes) if vox else 0
    rings=[(cx+dx,8+dy,z) for cx in (10,50) for dx,dy in [(-3,0),(2,0),(0,-3),(0,2)] for z in range(4)]
    ring=sum(p in vox for p in rings)/len(rings);g.add('Two 4 mm through mounting holes and surrounding material',15,clear*ring)
    cable=[(x,y,z) for x in range(18,42,3) for y in range(17,27) for z in range(7,17) if (y+.5-22)**2+(z+.5-12)**2<24]
    cable_clear=sum(p not in vox for p in cable)/len(cable) if vox else 0
    insertion=[(x,y,z) for x in range(18,42,3) for y in range(17,27) for z in range(12,18)]
    insertion_clear=sum(p not in vox for p in insertion)/len(insertion) if vox else 0
    g.add('10 mm cable cavity and open top clearance',20,cable_clear*insertion_clear,f'cavity {cable_clear:.1%}, insertion {insertion_clear:.1%}')
    walls=[(x,y,z) for x in range(19,41,3) for y in (15,16,27,28) for z in (9,12,15)]
    floor=[(x,y,z) for x in range(19,41,3) for y in (20,21,22,23) for z in (4,5,6)]
    cont=sum(p in vox for p in walls+floor)/len(walls+floor);g.add('Cradle retains side walls and under-cable support',15,cont,f'{cont:.1%} sampled material retained')
    components=component_sizes(vox) if vox else [];largest=components[0]/len(vox) if vox else 0
    g.add('Single contiguous printable component',10,bool(vox) and len(components)==1,f'{len(components)} connected components')
    g.metrics.update(voxel_resolution_mm=1,solid_voxels=len(vox),bounding_dimensions_mm=limits,connected_components=len(components),largest_component_fraction=largest)
    if vox and bounds_ok:
        g.metrics['stl_triangles']=emit_stl(vox,g.run/'design-preview.stl');g.evidence('design-preview.stl')
        try:
            emit_design_preview(vox,g.run/'design-preview.png')
            g.evidence('design-preview.png')
        except (ImportError,ValueError,OSError):pass

GRADERS={'coding':coding,'agentic':agentic,'websearch':websearch,'troubleshooting':troubleshooting,'image_generation':image_generation,'object_design':object_design}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',choices=[x['id'] for x in MANIFEST['cases']]);parser.add_argument('--run-dir',type=Path);parser.add_argument('--native-meta',type=Path);parser.add_argument('--browser',default=os.environ.get('CAPABILITY_CHROME') or ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' if Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome').exists() else shutil.which('chromium')));parser.add_argument('--coding-worker',action='store_true',help=argparse.SUPPRESS)
    a=parser.parse_args()
    if a.coding_worker:coding_worker();return
    if not a.case or not a.run_dir:parser.error('--case and --run-dir required')
    meta=json.loads(a.native_meta.read_text()) if a.native_meta else None
    grade=Grade(a.case,a.run_dir.resolve(),meta)
    if a.case=='dashboards':dashboards(grade,a.browser)
    else:GRADERS[a.case](grade)
    print(json.dumps(grade.result(),indent=2,sort_keys=True))
if __name__=='__main__':main()
