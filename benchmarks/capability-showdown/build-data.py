#!/usr/bin/env python3
"""Assemble only sanitized, scored or explicitly blocked Hermes benchmark receipts for Pages."""
import argparse
import csv
from datetime import datetime, timezone
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METHODOLOGY = [
    "All seven cases use isolated native Hermes Agent sessions. The two frontier cloud models run first at requested Medium reasoning. Local RTX 3090 and standalone Apple Silicon candidates then run the exact same case prompts and grade checks. Requested and effective effort are recorded separately whenever the provider exposes the effective value. The subsequent Apple Silicon follow-up records each updated native Hermes build; identical tasks and budgets do not imply identical harness revisions.",
    "Each category has a fixed score out of 100 using independent acceptance checks and a disclosed scoring rubric. Scores measure the tested work product and tool behavior. The comparison table uses the matched first-pass budget. Extended-budget recovery and secondary observations are retained in the model card. Secondary observations include infrastructure attempts and separately configured benchmark follow-ups. They are excluded from both matched and best-including-recovery scores. Across matched first-pass repetitions the table uses the median of scored receipts. Overall capability gives equal weight to all seven categories, and is displayed after every category has a score.",
    "Provider decode measures generated tokens during generation when the runtime exposes it. Per-run notes identify provider log, provider response engine timing or audited client streaming active-generation estimators when recorded. Buffered client token-delivery bursts lacking genuine engine timing are excluded from comparable decode rates, with raw receipts retained. End-to-end generated rate divides reported output tokens by full task wall time, including tool execution and prefill. Partial timeout rates remain labeled; the model-level E2E median includes completed workflows only. Missing cloud engine telemetry stays blank. Tokenizers and reasoning accounting differ across providers. Wall time and accepted work product are the directly comparable user experience metrics. One sample is exploratory rather than a statistically established ranking. The linked uniform supplemental coding contract audit preserves the original matched primary grades.",
    "The image task evaluates generated visual output and distinguishes a generated vector artifact, direct raster generation, and separately invoked image-generation tools. A missing native image feature is recorded independently from vector design correctness. A separate qualitative design review uses fixed visual criteria and rendered previews, without changing objective acceptance scores. Dashboard and object outputs are generated from synthetic fixtures, with executable checks confined to the benchmark workspace.",
    "The original local cohort includes five previously measured RTX 3090 checkpoints plus Muse Glimmer 1.5. The subsequent Apple Silicon cohort includes five distinct previously tested Mac checkpoints and the user-requested Muse Glimmer 1.5 compatibility candidate. The platform and host are shown for every route, and the same model family can have separate Windows and macOS results. After the original MiniCPM MLX route exposed tool-loop difficulties, a native-smoke-qualified official MiniCPM GGUF/Metal route is evaluated as an additional runtime of the same model on the same Mac C. A second official Muse Glimmer Metal export/runtime was promoted to the seven-category suite after its matched coding case scored100 and finished 48.4% sooner. Alternate routes remain separate rows and scores. Prior evidence establishes candidate eligibility. New scores come from actual native Hermes runs of this suite."
]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipts', type=Path, default=ROOT/'receipts')
    p.add_argument('--output', type=Path, default=ROOT/'site'/'data.json')
    args = p.parse_args()
    models = json.loads((ROOT/'models.json').read_text())
    categories = json.loads((ROOT/'categories.json').read_text())
    model_ids = {m['id'] for m in models}; category_ids = {c['id'] for c in categories}
    records = []
    permitted = {'model_id','category','status','score','checks','host','wall_s','input_tokens','output_tokens','decode_tok_s','e2e_tok_s','reasoning_requested','reasoning_effective','notes','evidence','outputs','preview','run_id','started_utc','finished_utc','reported_model','hermes_revision','reasoning_tokens','provider_api_calls','provider_request_tok_s','first_visible_s','tool_calls','exact_route_verified','visual_review','phase','decode_measurement','provider_completed_requests','first_token_s','reasoning_effort_sent'}
    seen = set()
    for path in sorted(args.receipts.glob('*.json')):
        # Historic receipts are kept unchanged; display their evidence at the current repository URL.
        raw = json.loads(re.sub(
            r'(https://(?:github\.com/Marslauncher|marslauncher\.github\.io)/)mac-hermes-local-ai(?=[/#?"\']|$)',
            r'\1hermes-local-ai-benchmarking', path.read_text(), flags=re.IGNORECASE))
        if not isinstance(raw,dict) or raw.get('model_id') not in model_ids or raw.get('category') not in category_ids:
            raise ValueError(f'Unrecognized public receipt identity: {path.name}')
        receipt = {key:value for key,value in raw.items() if key in permitted}
        key = (receipt['model_id'],receipt['category'],receipt.get('run_id',path.stem))
        if key in seen: raise ValueError(f'Duplicate run {key}')
        seen.add(key)
        score = receipt.get('score')
        if score is not None and (type(score) not in (int,float) or not 0<=score<=100):
            raise ValueError(f'Invalid score in {path.name}')
        for field in ('wall_s','input_tokens','output_tokens','decode_tok_s','e2e_tok_s'):
            value=receipt.get(field)
            if value is not None and (type(value) not in (int,float) or value<0):raise ValueError(f'Invalid metric {field} from {path.name}')
        records.append(receipt)
    records.sort(key=lambda r:(r.get('started_utc',''),r.get('run_id',''),r['model_id'],r['category']))
    data = {'schema_version':1,'updated_utc':datetime.now(timezone.utc).isoformat(),'models':models,'categories':categories,'methodology':METHODOLOGY,'runs':records,'progress':json.loads((ROOT/'progress.json').read_text()) if (ROOT/'progress.json').exists() else {}}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.output.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n');tmp.replace(args.output)
    csv_path=args.output.with_name('results.csv')
    headers=['model','model_id','platform','category','phase','status','score','visual_score','decode_tok_s','e2e_tok_s','wall_s','input_tokens','output_tokens','reasoning_requested','reasoning_effective','reasoning_tokens','provider_api_calls','provider_request_tok_s','first_visible_s','host','hermes_revision','reported_model','exact_route_verified','decode_measurement','provider_completed_requests','first_token_s','reasoning_effort_sent','evidence']
    by_id={m['id']:m for m in models}
    with csv_path.open('w',newline='',encoding='utf-8') as handle:
        writer=csv.DictWriter(handle,fieldnames=headers);writer.writeheader()
        for record in records:
            row={k:record.get(k) for k in headers};row['model']=by_id[record['model_id']]['name'];row['platform']=by_id[record['model_id']].get('platform','Cloud' if by_id[record['model_id']]['kind']=='Cloud' else 'Windows RTX 3090');row['phase']=record.get('phase','first_pass');row['visual_score']=(record.get('visual_review') or {}).get('subjective_score');writer.writerow(row)
    report=ROOT/'public-results'/'README.md';report.parent.mkdir(exist_ok=True)
    def med(values):
        values=[v for v in values if isinstance(v,(int,float))]
        return statistics.median(values) if values else None
    def number(value,places=1):
        return f'{value:.{places}f}' if value is not None else '—'
    lines=['# Hermes seven-category capability scorecard','', '[Live comparison and model cards](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/)','', 'First-pass scores use the shared time and tool-turn budgets. Each category gives objective points out of 100. Extended recoveries remain separate. Best incl. recovery takes the highest artifact score per category across first-pass and explicit extended-recovery trials. Secondary observations, including differently configured follow-up trials, are excluded; the first-pass mean is the matched ranking. The status distinguishes completed workflows from artifacts recovered after an incomplete or timed-out workflow. Provider engine decode is shown only when measured. Cloud model tokenizer and reasoning usage accounting vary.','', '| Model | Platform | '+' | '.join(c['label']+' (/100)' for c in categories)+' | Mean (/100) | Best incl. recovery (/100) | Completed workflows | Median measured decode (tok/s) | Median completed E2E (tok/s) |','|---|---|'+'---:|'*(len(categories)+5)]
    for model in models:
        per_case=[]; all_primary=[]
        for category in categories:
            rr=[r for r in records if r['model_id']==model['id'] and r['category']==category['id'] and r.get('phase','first_pass')=='first_pass'];all_primary.extend(rr)
            score=med([r.get('score') for r in rr]);status=rr[-1].get('status') if rr else 'queued';per_case.append((score,status))
        scores=[v for v,_ in per_case if v is not None];average=statistics.mean(scores) if len(scores)==len(categories) else None
        row=[f"[{model['name']}](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#{model['id']})"]
        row.append(model.get('platform','Cloud' if model['kind']=='Cloud' else 'Windows RTX 3090'))
        row.extend(number(v,2)+(f' ({status})' if status!='complete' else '') for v,status in per_case)
        completed=sum(status=='complete' for _,status in per_case);best_scores=[max((r['score'] for r in records if r['model_id']==model['id'] and r['category']==c['id'] and r.get('score') is not None and r.get('phase','first_pass') in ('first_pass','extended')),default=None) for c in categories];best_mean=statistics.mean(best_scores) if all(v is not None for v in best_scores) else None;row.extend([number(average,2),number(best_mean,2),f'{completed}/{len(categories)}',number(med([r.get('decode_tok_s') for r in all_primary])),number(med([r.get('e2e_tok_s') for r in all_primary if r.get('status')=='complete']))]);lines.append('| '+' | '.join(row)+' |')
    lines.extend(['','## Extended and secondary results','', '| Model | Category | Run scope | Status | Score (/100) | Wall (s) | Evidence |','|---|---|---|---|---:|---:|---|'])
    for r in records:
        if r.get('phase','first_pass')=='first_pass':continue
        lines.append('| '+' | '.join([by_id[r['model_id']]['name'],r['category'],r['phase'],r['status'],number(r.get('score'),2),number(r.get('wall_s')),f"[Receipt]({r['evidence']})"])+' |')
    lines.extend(['','[Supplemental coding contract audit and reproducible guarded-CLI diagnostic](coding-diagnostic/README.md).', '\n[Standalone Apple Silicon runtime and matched wall-time comparisons](macos-route-comparison.md).', '', 'Objective rubric and prompts are in [the benchmark suite](../../benchmarks/capability-showdown/README.md). The model cards include full measured timing, native tool counts, artifact files, and separately scored rendered design reviews. All synthetic inputs are published.'])
    report.write_text('\n'.join(lines)+'\n')
    print(f'{len(records)} receipts; {sum(r.get("score") is not None for r in records)} scored; {len(models)} models × {len(categories)} categories')

if __name__ == '__main__': main()
