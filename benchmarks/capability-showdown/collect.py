#!/usr/bin/env python3
"""Stage only declared synthetic test outputs and audited receipts for the public comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parent
BASE_URL='https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/results/capability-showdown/'
FILES={
 'coding':('reconcile.py','test_reconcile.py'),
 'agentic':('report.json','state.json','actions.jsonl'),
 'websearch':('report.json','search-events.jsonl'),
 'troubleshooting':('report.json',),
 'image_generation':('artwork.svg','native-image.png','image-backend.json'),
 'dashboards':('dashboard.html',),
 'object_design':('design.json',),
}
METRICS=('model_id','model','provider','reported_model','hermes_revision','harness','category','host','status','started_utc','ended_utc','exit_code','wall_s','reasoning_requested','reasoning_effective','input_tokens','output_tokens','cache_read_tokens','cache_write_tokens','reasoning_tokens','decode_tok_s','e2e_tok_s','first_visible_s','tokens_source','tool_calls','tool_errors','prompt_sha256','final_answer_present','output','output_present','runtime','runtime_revision','model_revision','quant','context_tokens','placement','notes','budget_s','phase','blocker','infrastructure_note','shared_workflow_budget_s','outer_timeout_s','observed_partial_output_tokens','observed_partial_input_tokens','observed_partial_provider_calls','partial_provider_request_s','partial_provider_request_tok_s','reasoning_route_mapped','reasoning_scope','exact_route_verified','provider_api_calls','provider_request_tok_s','provider_request_scope','provider_requests','reasoning_tokens_scope','delegated_output_tokens','delegated_reasoning_tokens','transport_idle_watchdog_s','provider_routes','initial_attempt_status','initial_attempt_blocker','recovery_run_id','cumulative_wall_s','cumulative_output_tokens','continuation_wall_s','continuation_output_tokens','continuation_scope','run_scope','continuation_from','additional_budget_s','continuation_outer_timeout_s','frozen_policy_retained','additional_tool_calls','cumulative_api_call_count','cumulative_input_tokens','cumulative_e2e_tok_s','prior_session_usage','continuation_prompt_sha256','run_id','api_call_count','provider_decode_requests','run_budget_s','hermes_python','hermes_openai_sdk','hermes_overlay','runtime_exe_sha256','budget_closure_markers_case','budget_closure_observed_any_request','provider_observed_output_tokens','provider_completed_output_tokens','provider_metric_scope','provider_decode_metric','kv','server_still_ready','generated_artifacts','final_event_exit_code','cli_exit_code','decode_measurement','provider_completed_requests','first_token_s','reasoning_effort_sent','draft_revision','checkpoint','model_bytes','draft_bytes','served_context_tokens','visible_final_answer','hermes_aiohttp','original_context_tokens')
PRIVATE_PATTERNS=[re.compile(p,re.I) for p in [r'(?m)-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',r'(?<![a-z0-9])(?:sk-proj-|sk-ant-|ghp_|gho_|github_pat_)[a-z0-9_-]{20,}',r'(?i)["\']?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|authorization)["\']?\s*[:=]\s*["\']?[A-Za-z0-9_./+-]{25,}']]

def safe_text(source):
    value=source.read_bytes().decode('utf-8',errors='strict')
    if any(p.search(value) for p in PRIVATE_PATTERNS):raise ValueError(f'Secret-like text in {source.name}; review before publishing')
    value=re.sub(r'/Users/[^/\s"\']+/Documents/Codex/[^\s"\']+', '<benchmark-workspace>', value)
    value=re.sub(r'(?i)[A-Z]:\\Users\\[^\\\s"\']+\\[^\s"\']+', '<benchmark-workspace>',value)
    value=re.sub(r'/private/tmp/capability-showdown[^/\s"\']*/[^\s"\']+', '<benchmark-workspace>', value)
    return value

def write_json(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')

def stage_artifact(source,out_dir,public_rel):
    if not source.is_file() or source.is_symlink():return None
    if source.stat().st_size>5_000_000:raise ValueError(f'Artifact too large: {source.name}')
    name=source.name+('.txt' if source.suffix in ('.py','.html','.svg') else '')
    dest=out_dir/name
    if source.suffix=='.png':
        if source.read_bytes()[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Invalid PNG artifact')
        shutil.copyfile(source,dest)
    elif source.suffix=='.stl':shutil.copyfile(source,dest)
    else:dest.write_bytes(safe_text(source).encode('utf-8'))
    rel=f'{public_rel}/{name}'
    return {'name':source.name,'url':BASE_URL+rel,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',type=Path,default=ROOT/'runs');parser.add_argument('--model');parser.add_argument('--require-grade',action='store_true');parser.add_argument('--phase',choices=('first_pass','extended','secondary'),default='first_pass');parser.add_argument('--attempt');args=parser.parse_args()
    if args.attempt and not re.fullmatch(r'[A-Za-z0-9_-]+',args.attempt):raise ValueError('Invalid attempt label')
    suffix=args.phase if not args.attempt else f'{args.phase}-{args.attempt}'
    model_set={r['id'] for r in json.loads((ROOT/'models.json').read_text())}
    public=ROOT/'public-results';public.mkdir(exist_ok=True)
    recs=ROOT/'receipts';recs.mkdir(exist_ok=True)
    previews=ROOT/'site'/'previews';previews.mkdir(exist_ok=True)
    for source in sorted(args.runs.glob('*/*/receipt.json')):
        rec=json.loads(source.read_text()); mid=rec.get('model_id'); cid=rec.get('category')
        if mid not in model_set or cid not in FILES or (args.model and mid!=args.model):continue
        run=source.parent; grade=json.loads((run/'grade.json').read_text()) if (run/'grade.json').exists() else rec.get('grade')
        if args.require_grade and not grade:continue
        if grade is not None and not isinstance(grade,dict):raise ValueError('Grade must be a dict')
        public_rel=f'{mid}/{cid}' if args.phase=='first_pass' else f'{mid}/{cid}/{suffix}';out=public/public_rel;out.mkdir(parents=True,exist_ok=True)
        artifacts=[]
        for name in FILES[cid]:
            item=stage_artifact(run/'case'/name,out,public_rel)
            if item:artifacts.append(item)
        if (run/'receipt.blocked-original.json').is_file():
            item=stage_artifact(run/'receipt.blocked-original.json',out,public_rel)
            if item:artifacts.append(item)
        for telemetry in ('provider-boundary.json','engine-telemetry.json','progress-boundary.json','progress-live-snapshot.json','progress-final-partial.json'):
            if (run/telemetry).is_file():
                item=stage_artifact(run/telemetry,out,public_rel)
                if item:artifacts.append(item)
        if (run/'final-answer.txt').exists():
            item=stage_artifact(run/'final-answer.txt',out,public_rel)
            if item:artifacts.append(item)
        preview=None
        # Publish only independently rendered PNGs and derived STL. Raw generated executable files are plain text.
        for candidate in (run/'graded',run/'grading',run/'artifacts',run/'case'):
            if not candidate.is_dir():continue
            for name in ('preview.png','artwork.png','artwork-preview.png','dashboard.png','dashboard-preview.png','design.png','design-preview.png','design.stl','design-preview.stl','object.stl','model.stl'):
                a=candidate/name
                item=stage_artifact(a,out,public_rel)
                if item and item['url'] not in [x['url'] for x in artifacts]:artifacts.append(item)
                if item and a.suffix=='.png' and preview is None:
                    filename=f'{mid}-{cid}{"-"+suffix if args.phase!="first_pass" else ""}.png';shutil.copyfile(out/a.name,previews/filename);preview=f'previews/{filename}'
        sanitized={k:rec[k] for k in METRICS if k in rec}
        if rec.get('grade') is None and not grade and rec.get('status')=='complete':sanitized['status']='awaiting_grade'
        if grade:
            sanitized['grade']=grade
            sanitized['score']=grade.get('score') if grade.get('assessed_score',100)==100 else None
            if grade.get('assessed_score',100)<100:
                sanitized['notes']=f'Provisional grade {grade.get("score")}/{grade.get("assessed_score")} assessed points; full grade awaits checker recovery.'
                sanitized['status']='partial_grade'
        elif rec.get('score') is not None:sanitized['score']=rec['score']
        else:sanitized['score']=None
        decode_validation_path=run/'decode-validation.json'
        if decode_validation_path.is_file():
            validation=json.loads(decode_validation_path.read_text())
            if validation.get('raw_receipt_sha256')!=hashlib.sha256(source.read_bytes()).hexdigest():
                raise ValueError('Decode audit no longer matches the original native receipt')
            item=stage_artifact(decode_validation_path,out,public_rel)
            if item:artifacts.append(item)
            sanitized['decode_validation']=validation
            if validation.get('status') in ('invalid_buffered_client_window','provider_engine_timing_available'):
                original_metric={k:rec[k] for k in METRICS if k in rec}
                original_metric['original_native_receipt_sha256']=validation['raw_receipt_sha256']
                raw_metric_path=run/'receipt.raw-metric.json';write_json(raw_metric_path,original_metric)
                item=stage_artifact(raw_metric_path,out,public_rel)
                if item:artifacts.append(item)
                sanitized['raw_decode_tok_s']=rec.get('decode_tok_s')
                sanitized['decode_tok_s']=validation['comparable_decode_tok_s']
                sanitized['decode_measurement']=validation['comparable_measurement']
                sanitized['notes']=(str(sanitized.get('notes') or '')+' '+validation['note']+' Raw client estimate '+str(rec.get('decode_tok_s'))+' tok/s. Diagnostic unflagged client-window subset '+str(validation.get('diagnostic_unflagged_subset_tok_s'))+' tok/s across '+str(validation.get('diagnostic_unflagged_client_requests'))+'/'+str(validation.get('completed_provider_requests'))+' completed requests (excluded from ranking).').strip()
        review_path=run/'visual-review.json'
        if review_path.is_file():
            review=json.loads(review_path.read_text());sanitized['visual_review']=review
            item=stage_artifact(review_path,out,public_rel)
            if item:artifacts.append(item)
        diagnostic_path=run/'coding-diagnostic.json'
        if cid=='coding' and diagnostic_path.is_file():
            diagnostic=json.loads(diagnostic_path.read_text())
            sanitized['supplemental_diagnostic']=diagnostic
            item=stage_artifact(diagnostic_path,out,public_rel)
            if item:artifacts.append(item)
        if args.phase!='first_pass' and rec.get('api_call_count')==0 and rec.get('cli_exit_code')==3:
            sanitized['status']='blocked';sanitized['score']=None
            sanitized['notes']='Native continuation encountered a lost-turn admission fence before any provider request. Grade snapshot describes the original unchanged artifact; no new capability score.'
            sanitized['grade_scope']='prior artifact snapshot only'
        if rec.get('status')=='blocked' and mid.startswith('mac-') and rec.get('provider_requests') in (0,None) and not rec.get('generated_artifacts'):
            sanitized['score']=None
            sanitized['status']='blocked'
            sanitized['grade_scope']='provider admission blocked; no executed scored case'
        sanitized['phase']=args.phase
        sanitized['artifacts']=artifacts
        # Audit the receipt text before writing public files. Private absolute paths are replaced.
        raw=json.dumps(sanitized,indent=2,ensure_ascii=False)
        if any(p.search(raw) for p in PRIVATE_PATTERNS):raise ValueError(f'Secret-like text in {mid}/{cid} receipt')
        raw=re.sub(r'/Users/[^/\s"\']+/Documents/Codex/[^\s"\']+', '<benchmark-workspace>', raw)
        raw=re.sub(r'/private/tmp/capability-showdown[^/\s"\']*/[^\s"\']+', '<benchmark-workspace>',raw)
        receipt_path=out/'receipt.json';receipt_path.write_text(raw+'\n')
        cell=dict((k,v) for k,v in sanitized.items() if k!='grade' and k in ('model_id','category','status','score','host','wall_s','input_tokens','output_tokens','decode_tok_s','e2e_tok_s','reasoning_requested','reasoning_effective','notes','started_utc','reported_model','hermes_revision','reasoning_tokens','provider_api_calls','provider_request_tok_s','first_visible_s','tool_calls','exact_route_verified','decode_measurement','provider_completed_requests','first_token_s','reasoning_effort_sent'))
        cell['run_id']=f'{mid}-{cid}-{suffix}';cell['phase']=args.phase;cell['finished_utc']=rec.get('ended_utc');cell['evidence']=BASE_URL+public_rel+'/receipt.json';cell['outputs']=artifacts
        if preview:cell['preview']=preview
        if not cell.get('provider_api_calls') and sanitized.get('api_call_count') is not None:cell['provider_api_calls']=sanitized['api_call_count']
        if cell.get('provider_api_calls') is None and type(sanitized.get('provider_requests')) is int:cell['provider_api_calls']=sanitized['provider_requests']
        if sanitized.get('initial_attempt_blocker'):
            cell['notes']='Recovered previously unattempted case after infrastructure error: '+str(sanitized['initial_attempt_blocker'])
        if sanitized.get('run_scope') and args.phase!='first_pass' and sanitized.get('score') is not None:
            cell['notes']=str(sanitized.get('run_scope'))+f'; cumulative wall {sanitized.get("cumulative_wall_s","unreported")}s; cumulative generated {sanitized.get("cumulative_output_tokens","unreported")} tokens.'
        if sanitized.get('infrastructure_note') or sanitized.get('blocker'):
            cell['notes']=str(sanitized.get('infrastructure_note') or sanitized.get('blocker'))
        if sanitized.get('visual_review'):
            cell['visual_review']=sanitized['visual_review']
        if grade:
            summary={}
            for check in grade.get('checks',[]):
                label=check.get('name','check'); points=check.get('points'); maximum=check.get('max_points'); summary[label]=f'{points}/{maximum}' if maximum is not None else check.get('detail','Recorded')
            cell['checks']=summary
            cell['notes']=(cell.get('notes','')+' '+('Native raster output is reported separately. ' if cid=='image_generation' else '')).strip()
            if cid=='image_generation':
                native=run/'case'/'native-image.png';rendered=run/'case'/'artwork-preview.png'
                backend=grade.get('metrics',{}).get('native_raster',{}).get('backend') or {}
                if native.is_file() and rendered.is_file() and native.read_bytes()==rendered.read_bytes():
                    cell['notes'] += ' Additional PNG is byte-identical to the independently rendered SVG, not a separate native raster generation.'
                elif native.is_file() and backend.get('native_raster_generation_available') is False:
                    cell['notes'] += ' Raster-format output reported; the backend explicitly states native raster generation unavailable.'
                elif native.is_file():
                    cell['notes'] += ' Raster-format output present; native generation independently unverified.'
                else:
                    cell['notes'] += ' Native raster output not produced.'
            if cid=='websearch' and grade.get('metrics'):
                cell['notes']+=' Retrieval: '+str(grade['metrics'])[:450]
        if sanitized.get('supplemental_diagnostic'):
            diagnostic=sanitized['supplemental_diagnostic']
            cell['notes']=(cell.get('notes','')+' Supplemental pure-function diagnostic: '+str(diagnostic['hidden_tests_passed'])+'/'+str(diagnostic['total_tests'])+' hidden cases and '+str(diagnostic['immutability_tests_passed'])+'/'+str(diagnostic['total_tests'])+' immutability checks passed. Original full-file grade retained; diagnostic excluded from ranking.').strip()
        write_json(recs/f'{mid}-{cid}{"-"+suffix if args.phase!="first_pass" else ""}.json',cell)
        print(mid,cid,cell.get('status'),cell.get('score'))

if __name__=='__main__':main()
