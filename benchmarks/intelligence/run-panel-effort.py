#!/usr/bin/env python3
"""Run a fixed intelligence panel against a private OpenAI-compatible model endpoint."""
import argparse, json, math, re, statistics, time, hashlib
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError

HTTP=build_opener(ProxyHandler({}))
WIRE_OPTIONS=None

def stamp(): return datetime.now(timezone.utc).isoformat()

def save(path, report):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(report,indent=2)+'\n')
    # Windows readers can hold the destination briefly during collection.
    for attempt in range(25):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 24: raise
            time.sleep(0.2)

def chat(base, model, prompt, reasoning, max_tokens, timeout):
    payload={'model':model,'messages':[{'role':'user','content':prompt}], 'temperature':0, 'max_tokens':max_tokens,'stream':True,'stream_options':{'include_usage':True}}
    if WIRE_OPTIONS is not None: payload.update(WIRE_OPTIONS)
    elif reasoning!='default': payload['reasoning_effort']='none' if reasoning=='off' else reasoning
    request=Request(base+'/v1/chat/completions',json.dumps(payload).encode(),{'Content-Type':'application/json','Authorization':'Bearer benchmark-loopback'})
    start=time.monotonic(); first=None; visible=None; parts=[]; reasoning_parts=[]; usage={}; timings={}; finish=None
    with HTTP.open(request,timeout=timeout) as response:
        for raw in response:
            if time.monotonic()-start>timeout:raise TimeoutError('wall deadline exceeded')
            line=raw.decode('utf-8').strip()
            if not line.startswith('data:'):continue
            block=line[5:].strip()
            if block=='[DONE]':break
            data=json.loads(block)
            if data.get('error'):raise RuntimeError('provider_error')
            if isinstance(data.get('usage'),dict):usage=data['usage']
            if isinstance(data.get('timings'),dict):timings=data['timings']
            for choice in data.get('choices',[]):
                delta=choice.get('delta') or {}; txt=delta.get('content') or ''; thought=delta.get('reasoning_content') or delta.get('reasoning') or ''
                if (txt or thought) and first is None:first=time.monotonic()-start
                if txt and visible is None:visible=time.monotonic()-start
                if txt:parts.append(txt)
                if thought:reasoning_parts.append(thought)
                finish=choice.get('finish_reason') or finish
    elapsed=time.monotonic()-start; text=''.join(parts); thought=''.join(reasoning_parts)
    output=usage.get('completion_tokens'); reason=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
    decode=timings.get('predicted_per_second')
    if not isinstance(decode,(int,float)) or not math.isfinite(decode):decode=(output/(elapsed-first)) if isinstance(output,int) and first is not None and elapsed>first else None
    return {'answer':text,'reasoning_characters':len(thought),'reported_reasoning_tokens':reason,'input_tokens':usage.get('prompt_tokens'),'output_tokens':output,'first_token_s':first,'first_visible_s':visible,'wall_s':elapsed,'decode_tok_s':decode,'decode_source':'provider_timing' if 'predicted_per_second' in timings else 'generated_tokens_over_observed_decode','finish_reason':finish}

def strict_grade(case, answer):
    s=answer.strip(); g=case['grader']; expected=case['expected']
    if not s:return False
    if g=='python':return None
    if g in ('label','letter'):
        final=s.splitlines()[-1].strip(); final=re.sub(r'^(?:final\s+answer|answer)\s*[:=]\s*','',final,flags=re.I); final=final.strip('()[] .`*'); boxed=re.fullmatch(r'\\boxed\{([A-J0-9])\}',final,re.I)
        if boxed:final=boxed.group(1)
        return final.upper()==str(expected).upper()
    if g=='number':
        final=s.splitlines()[-1].strip(); final=re.sub(r'^(?:final\s+answer|answer|####)\s*[:=]?\s*','',final,flags=re.I); boxed=re.search(r'\\boxed\{([^{}]+)\}\s*\.?$',final)
        if boxed:final=boxed.group(1)
        final=final.strip('`*$ ').replace(',',''); final=re.sub(r'\.$','',final)
        try:return Fraction(final)==Fraction(str(expected))
        except (ValueError,ZeroDivisionError):return False
    if g=='punctuation:no_comma':return ',' not in s
    if g=='detectable_format:json_format':
        value=s.removeprefix('```json').removeprefix('```Json').removeprefix('```JSON').removeprefix('```').removesuffix('```').strip()
        try:json.loads(value);return True
        except ValueError:return False
    if g=='keywords:existence':return all(re.search(word,s,flags=re.I) for word in expected['keywords'])
    if g=='keywords:forbidden_words':return all(not re.search(r'\b'+word+r'\b',s,flags=re.I) for word in expected['forbidden_words'])
    raise ValueError('unknown grader')


def grade(case, answer):
    """Deterministic extraction of an explicit final option/number, including common Markdown and TeX wrappers."""
    g=case['grader']; expected=case['expected']; s=answer.strip()
    if g not in ('label','letter','number'):return strict_grade(case,answer)
    if not s:return False
    if g in ('letter','label'):
        clean=s.replace('**','').replace('`','').strip()
        patterns=[r'(?im)\b(?:final\s+answer|answer|correct\s+(?:answer|option|choice))\s*(?:is|[:=])\s*\(?([A-J0-9])\)?(?=\s|[.!,:)]|$)',r'(?i)\b(?:corresponds\s+to|select)\s+(?:option|choice)\s+\(?([A-J0-9])\)?\b',r'\\boxed\{([A-J0-9])\}']
        explicit=[(m.start(),m.group(1)) for pattern in patterns for m in re.finditer(pattern,clean)]
        lines=[line.strip() for line in clean.splitlines() if line.strip()]
        for i,line in enumerate(lines):
            if i in (0,len(lines)-1):
                match=re.match(r'^\(?([A-J0-9])\)?(?:[.)]\s+.+|[.]?|$)$',line,re.I)
                if match:explicit.append((clean.find(line) if i==0 else clean.rfind(line),match.group(1)))
        if not explicit:return strict_grade(case,answer)
        return max(explicit,key=lambda item:item[0])[1].upper()==str(expected).upper()
    clean=s.replace('**','').replace('`','').strip(); boxed=list(re.finditer(r'\\boxed\{([^{}]+)\}',clean))
    if boxed and len(clean)-boxed[-1].end()<200:
        final=boxed[-1].group(1)
    else:
        lines=[line.strip() for line in clean.splitlines() if line.strip()];final=lines[-1].strip('$* ').removesuffix('.')
        marked=re.search(r'(?i)\b(?:final\s+answer|answer)\s*(?:is|[:=])\s*\$?(-?[\d,]+(?:\.\d+)?(?:/\d+)?)\$?[.]?\s*$',final)
        if marked:final=marked.group(1)
    final=final.strip('$* ').removesuffix('.').replace(',','')
    try:return Fraction(final)==Fraction(str(expected))
    except (ValueError,ZeroDivisionError):return strict_grade(case,answer)

def aggregate(panel,rows):
    results=[]
    for t in panel['tests']:
        selected=[r for r in rows if r['test_id']==t['id']]; completed=[r for r in selected if r.get('passed') is not None]; planned=len(t['case_ids']); rates=[r['decode_tok_s'] for r in selected if isinstance(r.get('decode_tok_s'),(int,float))]
        status='blocked' if t['status']=='blocked' else ('measured' if planned and len(completed)==planned else 'incomplete')
        result={k:t[k] for k in ('id','title','category','dataset_revision')}; result.update(sample_id=panel['cohort'],status=status,passed=sum(x['passed'] for x in completed),total=planned,completed=len(completed),wall_s=round(sum(r.get('wall_s',0) for r in selected),3),decode_tok_s=round(statistics.median(rates),3) if rates else None)
        if t.get('blocker'):result['blocker']=t['blocker']
        elif status!='measured':result['blocker']='Code awaiting independent sandboxed grading, unrun or provider error.'
        results.append(result)
    return results

def main():
    global WIRE_OPTIONS
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('endpoint','model','model-revision','host','runtime','runtime-revision'):a.add_argument('--'+k,required=True)
    a.add_argument('--panel',type=Path,required=True); a.add_argument('--output',type=Path,required=True); a.add_argument('--context',type=int,required=True);a.add_argument('--reasoning',choices=('default','off','low','medium','high','xhigh'),default='off');a.add_argument('--effective-reasoning');
    a.add_argument('--max-output', type=int, help='Generated tokens, including reasoning. Defaults to 32768 with prompt headroom.')
    a.add_argument('--timeout', type=int, default=3600, help='Seconds per case, including prefill and reasoning.')
    a.add_argument('--test',action='append');a.add_argument('--resume',action='store_true');a.add_argument('--retry-blocked',action='store_true');a.add_argument('--max-new-cases',type=int);a.add_argument('--wire-options');a.add_argument('--route-fingerprint');o=a.parse_args()
    if o.wire_options is not None:
        WIRE_OPTIONS=json.loads(o.wire_options)
        assert isinstance(WIRE_OPTIONS,dict) and set(WIRE_OPTIONS)<= {'reasoning_effort','chat_template_kwargs'}, 'Only reasoning wire options may differ.'
    if o.context < 2 or o.timeout <= 0:
        a.error('A positive timeout and room for both prompt and reply are required.')
    if o.max_output is None:
        o.max_output = min(32768, o.context // 2 if o.context < 40960 else o.context - 8192)
    if not 0 < o.max_output < o.context:
        a.error('The completion limit must leave room for the prompt.')
    if o.max_new_cases is not None and o.max_new_cases<=0:a.error('--max-new-cases must be positive')
    u=urlparse(o.endpoint); assert u.scheme=='http' and u.hostname in ('127.0.0.1','localhost','::1') and u.port and u.path in ('','/'), 'A private local HTTP endpoint is required.'
    panel=json.loads(o.panel.read_text()); digest=hashlib.sha256(o.panel.read_bytes()).hexdigest(); meta={'schema_version':1,'host':o.host,'model':o.model,'model_revision':o.model_revision,'runtime':o.runtime,'runtime_revision':o.runtime_revision,'reasoning_requested':o.reasoning,'reasoning_effective':o.effective_reasoning,'context_tokens':o.context,'mode':'direct API','cohort':panel['cohort'],'panel_sha256':digest,'output_limit':o.max_output,'temperature':0,'started_utc':stamp(),'cases':[],'tests':[],'reasoning_wire_options':WIRE_OPTIONS,'route_fingerprint':o.route_fingerprint}
    meta['timeout_s'] = o.timeout
    # The dataset ID stays fixed. Budget, model, sampler and rendering all
    # participate in the run identity, including when the case set is split.
    if o.output.exists():
        if not o.resume:
            a.error('Receipt exists. Use a new path or explicitly resume a matching run.')
        prev = json.loads(o.output.read_text())
        keys = set(meta) - {'cases', 'tests', 'started_utc', 'schema_version'}
        changed = sorted(k for k in keys if k not in prev or prev[k] != meta[k])
        if changed:
            a.error('Different or unrecorded settings: ' + ', '.join(changed) + '. Use a new receipt or the original pinned runner.')
        meta=prev
    if o.retry_blocked:meta['cases']=[r for r in meta['cases'] if r.get('status')!='blocked']
    done={(r['test_id'],r['case_id']) for r in meta['cases']};o.output.parent.mkdir(parents=True,exist_ok=True);new_count=0
    for case in panel['cases']:
        if o.max_new_cases is not None and new_count>=o.max_new_cases:break
        if o.test and case['test_id'] not in o.test:continue
        if (case['test_id'],case['case_id']) in done:continue
        row={k:case[k] for k in ('test_id','case_id','grader')}
        try:
            row.update(chat(o.endpoint.rstrip('/'),o.model,case['prompt'],o.reasoning,o.max_output,o.timeout))
            row['visible_answer'] = bool(row['answer'].strip())
            row['hit_output_limit'] = row['finish_reason'] == 'length' or row['output_tokens'] == o.max_output
            row['strict_passed']=strict_grade(case,row['answer']);row['passed']=grade(case,row['answer']);row['status']='pending_code_grade' if row['passed'] is None else 'measured'
        except (OSError,ValueError,TimeoutError,RuntimeError) as error:
            row.update(status='blocked',passed=None,blocker=type(error).__name__+(' HTTP '+str(error.code) if isinstance(error,HTTPError) else ''))
        meta.pop('completed_utc', None)
        meta['cases'].append(row);new_count+=1;meta['tests']=aggregate(panel,meta['cases']);save(o.output,meta);print(case['test_id'],case['case_id'],row['status'],row.get('passed'),round(row.get('wall_s',0),3),flush=True)
    meta['updated_utc']=stamp()
    if len(meta['cases'])==len(panel['cases']):meta['completed_utc']=stamp()
    else:meta.pop('completed_utc',None)
    save(o.output,meta)
if __name__=='__main__':main()
