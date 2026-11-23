"""Build the offline results catalogue from canonical records; never run inference."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from llm_experiments.run import summarize

EXCLUDED = {'retry_backup', 'retry_attempts', 'repair_revisions', 'technical_reviews', 'screening_source_snapshot'}
LABELS = {'qwen3.5:9b-q4_K_M':'Qwen3.5-9B', 'qwen3.5:122b':'Qwen3.5-122B-A10B', 'qwen3:8b':'Qwen3-8B', 'qwen3:32b':'Qwen3-32B', 'qwen3:235b':'Qwen3-235B',
          'qwen3.8:27b':'Qwen3.8-27B', 'gemma3:27b':'Gemma3-27B', 'gpt-oss:120b':'GPT-OSS-120B', 'deepseek-r1:70b':'DeepSeek-R1-70B'}


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def record_stats(records, expected):
    """Keep missing, scientific, format and truncation outcomes separate."""
    ids = [r['task_id'] for r in records]
    if len(ids) != len(set(ids)) or not set(ids) <= set(expected):
        raise ValueError('Duplicate or unexpected task IDs in an experiment.')
    statuses = Counter(r['status'] for r in records)
    correct = sum(r['answer_correct'] is True for r in records)
    return {'selected':len(expected), 'recorded':len(records), 'pending':len(expected)-len(records),
            'correct':correct, 'incorrect':sum(r['answer_correct'] is False for r in records),
            'truncated':statuses['output_truncated'],
            'format_errors':sum(v for k,v in statuses.items() if k.startswith('invalid_')),
            'failed_requests':statuses['request_failed'], 'status_counts':dict(sorted(statuses.items())),
            'success_rate':correct/len(expected) if expected else None,
            'mean_response_seconds':sum(r['response_seconds'] for r in records if r['request_completed'] and r['response_seconds'] is not None)/sum(r['request_completed'] and r['response_seconds'] is not None for r in records) if any(r['request_completed'] and r['response_seconds'] is not None for r in records) else None}


def campaign_cases(root):
    cases = {}
    for parent in (root/'results/provenance/campaigns', root/'results/provenance/history/mercury'):
        if not parent.exists():continue
        for file in sorted(parent.glob('*/plan.json')):
            plan=read(file);campaign=plan['campaign_id']
            for c in plan['cases']:
                n=c.get('expected_count',0);profile=c.get('profile');phase=c.get('phase')
                scope=('retry' if profile=='tokens' else 'full' if phase=='full' or n==140 else 'smoke' if phase=='smoke' or n==7 else 'other')
                if phase and c.get('condition'):key=f"{campaign}:{phase}:{c['condition']}"
                elif profile=='tokens':key=f"{campaign}:retry:{c['baseline_run']}"
                else:key=f"{campaign}:{c['run_id']}"
                expected=list(c.get('task_ids') or [])
                info={'id':key,'scope':scope,'campaign':campaign,'plan':str(file.relative_to(root)),'case':c,'expected':expected}
                if c['run_id'] in cases:raise ValueError('Ambiguous planned run ID: '+c['run_id'])
                cases[c['run_id']]=info
    return cases


def catalogue(root):
    root=Path(root);planned=campaign_cases(root);runs=[];grouped={}
    fabian_ids=set()
    for parent in (root/'results/runs',root/'results/archives/runs'):
        for validation in parent.glob('fabian/import_validation.json'):
            fabian_ids.update(Path(name).parts[1] for name in read(validation)['source_files_sha256'] if len(Path(name).parts)>2 and Path(name).parts[0]=='runs')
    discovered=[p for parent in (root/'results/runs',root/'results/archives/runs') if parent.exists() for p in parent.rglob('config.json')]
    for file in sorted(discovered):
        if EXCLUDED.intersection(file.relative_to(root).parts):continue
        directory=file.parent
        if not all((directory/n).exists() for n in ('summary.json','selected_tasks.json','responses.jsonl')):continue
        config=read(file);selected=read(directory/'selected_tasks.json')['tasks'];records=[json.loads(s) for s in (directory/'responses.jsonl').read_text().splitlines()]
        saved=read(directory/'summary.json')
        computed=summarize(selected,records,saved['execution_status'])['overall']
        original=saved['overall']
        missing=set(computed)-set(original)
        if any(computed.get(k)!=v for k,v in original.items()) or any(k!='truncated_generations' or computed[k]!=0 for k in missing):
            raise ValueError('Stored summary differs from original records: '+str(directory))
        rid=config['run_id'];info=planned.get(rid);params=config['parameters']
        if info and info['expected'] and set(info['expected'])!={r['id'] for r in selected}:raise ValueError('Task selection differs from the campaign plan: '+rid)
        scope=info['scope'] if info else 'full' if len(selected)==140 else 'smoke' if len(selected)==7 else 'other'
        if (directory/'repair_manifest.json').exists() or (directory/'active_revision.json').exists():scope='repaired'
        key=info['id'] if info else rid
        contributor='Fabian' if rid in fabian_ids or 'fabian' in directory.relative_to(root).parts else 'Lars' if params['backend']=='ollama' else 'Historical local experiment'
        run={'id':rid,'path':str(directory.relative_to(root)),'contributor':contributor,'scope':scope,'experiment':key,
             'parameters':params,'model_digest':config.get('model_metadata',{}).get('digest'),
             'summary':saved['overall'],'original_sha256':{n:sha(directory/n) for n in ('config.json','responses.jsonl','selected_tasks.json','summary.json','response_schemas.json')},
             'dataset_manifest_sha256':config['dataset']['manifest_sha256'],'execution_status':saved['execution_status']}
        runs.append(run)
        item=grouped.setdefault(key,{'id':key,'scope':scope,'campaign':info['campaign'] if info else None,
                                     'contributor':contributor,'parameters':params,'prompt_version':config['prompt']['version'],'model_digest':run['model_digest'],
                                     '_all_finished':True,'_signature':(config['prompt']['sha256'],config['dataset']['manifest_sha256'],config.get('model_metadata',{}).get('backend_version'),hashlib.sha256(json.dumps(config.get('source_sha256',{}),sort_keys=True).encode()).hexdigest()),'runs':[],'_records':[],'_expected':set(),'source_type':'original_records'})
        # Refuse to pool materially different conditions or different weights.
        fields=('backend','model','thinking','temperature','seed','context_size','max_tokens','structured_output')
        if any(item['parameters'].get(k,'off' if k=='structured_output' else None)!=params.get(k,'off' if k=='structured_output' else None) for k in fields) or item['model_digest']!=run['model_digest']:
            raise ValueError('Cannot combine different experimental conditions: '+key)
        if item['_signature']!=(config['prompt']['sha256'],config['dataset']['manifest_sha256'],config.get('model_metadata',{}).get('backend_version'),hashlib.sha256(json.dumps(config.get('source_sha256',{}),sort_keys=True).encode()).hexdigest()):raise ValueError('Cannot combine different prompts, datasets or runner versions: '+key)
        item['_all_finished'] &= saved['execution_status']=='finished'
        item['runs'].append(run['path']);item['_records']+=records;item['_expected'].update(r['id'] for r in selected)
        if info:
            for v in planned.values():
                if v['id']==key:item['_expected'].update(v['expected'])
    for item in grouped.values():
        item['stats']=record_stats(item.pop('_records'),item['_expected'])
        item['task_ids']=sorted(item.pop('_expected'))
        item['task_set_sha256']=hashlib.sha256(json.dumps(item['task_ids'],separators=(',',':')).encode()).hexdigest()
        finished=item.pop('_all_finished')
        item['complete']=item['stats']['pending']==0 and finished
        item.pop('_signature')
        item['anchor']=slug(item['id'])
    legacy=root/'results/provenance/legacy-summaries.json'
    if legacy.exists():
        for old in read(legacy):
            if any(r['id']==old['id'] for r in runs):continue
            o=old['overall'];stats={'selected':o['selected'],'recorded':o['recorded'],'pending':o['pending'],'correct':o['correct_final_answers'],'incorrect':o['evaluable_answers']-o['correct_final_answers'],'truncated':o['truncated_generations'],'format_errors':sum(v for k,v in o['status_counts'].items() if k.startswith('invalid_')),'failed_requests':o['failed_requests'],'status_counts':o['status_counts'],'success_rate':o['overall_final_answer_success_rate'],'mean_response_seconds':o['average_response_seconds']}
            grouped[old['id']]={'id':old['id'],'anchor':slug(old['id']),'scope':'smoke','campaign':'mercury-20261108','contributor':old['contributor'],'parameters':old['parameters'],'model_digest':old.get('model_digest'),'runs':[],'source_type':old['source_type'],'provenance':{k:v for k,v in old.items() if k.startswith('source_') or k=='report'},'stats':stats,'task_ids':old['task_ids'],'task_set_sha256':hashlib.sha256(json.dumps(sorted(old['task_ids']),separators=(',',':')).encode()).hexdigest(),'complete':True}
    return {'schema_version':1,'notes':['Generated offline from immutable original records; no model calls.','Full arrays are grouped only when planned task sets are disjoint and settings/weights match.','Legacy archive-summary entries are identified explicitly; LM Studio remains in the index but is excluded from Mercury overview tables.','Local imported results do not report live server status.'], 'run_count':len(runs),'original_response_count':sum(r['summary']['recorded'] for r in runs),'runs':runs,'experiments':sorted(grouped.values(),key=lambda x:x['id'])}


def render(index):
    mercury=[x for x in index['experiments'] if x['parameters']['backend']=='ollama' and x['complete']]
    lines=['# Results','', 'Mercury experiments, grouped by question count and requested Thinking control. Original answers are linked in the [run catalogue](runs.md); full machine-readable metadata is in [index.json](index.json). Regenerate both with `python3 scripts/build_results.py`. No inference is performed.','']
    def section(title,items,rate=False):
        lines.extend(['## '+title,''])
        if not items:lines.extend(['No complete local results.','']);return
        lines.append('| Model | Contributor / Thinking | Prompt | Output limit | JSON Schema | Correct |'+(' Overall success |' if rate else ''))
        lines.append('| --- | --- | --- | ---: | --- | ---: |'+(' ---: |' if rate else ''))
        for x in sorted(items,key=lambda x:(x['parameters']['model'],x['parameters']['max_tokens'],x['parameters'].get('structured_output','off'),x['id'])):
            p=x['parameters'];s=x['stats'];level={'true':'on','false':'off','auto':'auto'}.get(p['thinking'],p['thinking']);name=LABELS.get(p['model'],p['model'])
            lines.append(f"| [{name}](runs.md#{x['anchor']}) | {x['contributor']}; {level} | {x.get('prompt_version','1.0')} | {p['max_tokens']:,} | {'Yes' if p.get('structured_output')=='schema' else 'No'} | {s['correct']}/{s['selected']} |"+(f" {100*s['success_rate']:.1f}% |" if rate else ''))
        lines.append('')
    for scope,n in (('smoke','Seven questions'),('full','140 questions')):
        for mode,label in (('off','Thinking off'),('on','Thinking on'),('auto','Automatic Thinking')):
            items=[x for x in mercury if x['scope']==scope and ('off' if x['parameters']['thinking']=='false' else 'auto' if x['parameters']['thinking']=='auto' else 'on')==mode]
            if scope=='full' and mode=='auto' and not items:continue
            section(n+' — '+label,items,scope=='full')
    lines+=['## Reading the comparison','', '- Scores use every selected question as the denominator. Incorrect answers, format errors, transport failures and token-limit stops are separate outcomes in the catalogue.','- Lars and Fabian used partly different seven-question selections; different token budgets and JSON modes are separate conditions. These tables are not a controlled ranking across all rows.','- Named Thinking levels are model-specific. GPT-OSS `auto` is distinct from explicitly requested `medium`.','- Targeted retries are not full runs and are excluded from the tables above. [Retry and local-experiment details](runs.md) remain available.','- Historical November 8 smoke summaries are sourced from the separately checksummed reviewed archive; their provenance is explicit in the index.','- DeepSeek full results are included when imported; no local result is evidence of the current Slurm state.','', '## Detailed reports','', '- [23 November: prompt 1 versus prompt 2](reports/20261123-prompt-comparison.md)', '- [21 November: Qwen3.5 size and Thinking comparison](reports/20261121-qwen35-comparison.md)', '- [19 November: DeepSeek full dataset](reports/20261119-deepseek-full.md)','- [19 November: GPT-OSS, Qwen3.8 and DeepSeek smoke](reports/20261119-results.md)','- [17 November: JSON format and larger budgets](reports/20261117-results.md)','- [16 November: initial Mercury comparison](reports/20261116-results.md)','', '## Verify and refresh','', '```bash','python3 scripts/build_results.py --check','python3 scripts/verify_artifacts.py','```','', 'The original `responses.jsonl`, configurations, task selections and original summaries remain unchanged. Historical paths are documented in the [cleanup manifest](provenance/layout/repository-cleanup-manifest.json).','']
    detail=['# Run catalogue','', 'Generated from original response records. Follow the model links in [the results overview](README.md) to the relevant experiment. Local LM Studio history and targeted retries are retained here, separately from the Mercury comparison.','']
    for x in index['experiments']:
        p=x['parameters'];s=x['stats'];detail+=['## '+x['anchor'],'',f"**{LABELS.get(p['model'],p['model'])}** — {x['contributor']}; {x['scope']}; requested Thinking `{p['thinking']}`; output limit {p['max_tokens']:,}; context {p['context_size']:,}; structured output `{p.get('structured_output','off')}`.",'',f"Correct: **{s['correct']}/{s['selected']}**; incorrect: {s['incorrect']}; format errors: {s['format_errors']}; truncated: {s['truncated']}; request failures: {s['failed_requests']}; pending: {s['pending']}.",'']
        if x['scope']=='repaired':detail+=['This is a repaired canonical view with extra requests and differing retry budgets, not one uniform seven-request experiment. The original configuration alone does not describe every repair attempt. See the run repair manifests.','']
        if not x['runs']:
            detail += ['Source: reviewed archive summary. The archive is a local, ignored backup; its SHA-256 and summary-member SHA-256 are in `provenance/legacy-summaries.json`. No original generation was reconstructed.',''];continue
        detail+=['| Run | Answers and explanations | Configuration | Summary |','| --- | --- | --- | --- |']
        for path in x['runs']:
            folder=Path(path);link='../'+path
            detail.append(f"| [{folder.name}]({link}/) | [responses.jsonl]({link}/responses.jsonl) | [config.json]({link}/config.json) | [summary.json]({link}/summary.json) |")
        detail.append('')
    return '\n'.join(lines), '\n'.join(detail)


def outputs(root):
    index=catalogue(root);comparison,detail=render(index)
    from scripts.select_best_runs import winners
    selected=winners(index)
    selection_file=Path(root)/'results/provenance/selections/best-runs.json'
    if selection_file.exists():
        saved=read(selection_file)
        if {x['model_key']+'/'+x['scope']:x['experiment_id'] for x in saved['models']}!={k:x['id'] for k,x in selected.items()}:
            raise ValueError('Saved best-run selection is stale; review the physical run selection first.')
    index['selected_experiment_ids']=sorted(x['id'] for x in selected.values())
    overview=['# Results','', 'Best saved Mercury runs, shown separately for seven and 140 questions. For GPT-OSS-120B, Qwen3.5-122B-A10B, Qwen3.8-27B and Qwen3.5-9B, the 140-question table includes **both prompt 1.0 and prompt 2.0**, using the same Thinking setting and generation budgets. Other models show their best saved condition. Only complete original experiments qualify; targeted retries and repaired views are excluded. Ties prefer fewer non-evaluable answers, then a smaller output budget, then a stable experiment ID.','', 'All Thinking on/off conditions, Fabian’s runs and historical comparisons remain in [the complete comparison](comparisons.md). Original answers and exact settings are linked in [the catalogue](runs.md). The comparison uses different budgets and task selections and is not a controlled ranking.','']
    active=['# Selected best runs','', 'One best seven-question run and one best 140-question run per model, when available. Full experiments split across fourteen Slurm blocks are kept together under `full/blocks/`. Original scientific files retain their bytes and run IDs. Historical local models are retained here but excluded from the Mercury summary.','', '| Model | Seven questions | 140 questions |','| --- | --- | --- |']
    models=sorted({k.rsplit('/',1)[0] for k in selected})
    for model in models:
        cells=[]
        for scope in ('smoke','full'):
            x=selected.get(model+'/'+scope)
            cells.append(f"[{x['stats']['correct']}/{x['stats']['selected']}]({model}/{scope}/README.md)" if x else '—')
        active.append(f"| {model} | {' | '.join(cells)} |")
    active+=['', 'Other original runs, including unsuccessful attempts, remain in [the versioned archive](../archives/runs/). See [all comparisons](../comparisons.md), [exact records](../runs.md) and [selection metadata](../provenance/selections/best-runs.json). New raw runs are written to `results/archives/runs/` until reviewed for selection.','']
    # Show both prompt versions for the four paired-comparison models.
    display={x['id']:x for x in selected.values()}
    paired_models={'gpt-oss:120b','qwen3.5:122b','qwen3.8:27b','qwen3.5:9b-q4_K_M'}
    fields=('model','thinking','temperature','seed','context_size','max_tokens','structured_output')
    for baseline in selected.values():
        if baseline['scope']!='full' or baseline['parameters']['model'] not in paired_models:continue
        for version in ('1.0','2.0'):
            candidates=[x for x in index['experiments'] if x['scope']=='full' and x['complete'] and x['runs'] and x.get('prompt_version')==version and all(x['parameters'].get(k)==baseline['parameters'].get(k) for k in fields)]
            if candidates:
                best=max(candidates,key=lambda x:(x['stats']['success_rate'],-sum(x['stats'][k] for k in ('truncated','format_errors','failed_requests')),-x['parameters']['max_tokens'],x['id']))
                display[best['id']]=best
    for scope,label in (('smoke','7 questions'),('full','140 questions')):
        overview+=['## '+label,'', '| Model | Thinking | Prompt | Correct | Success | Output limit | JSON Schema |','| --- | --- | --- | ---: | ---: | ---: | --- |']
        for x in sorted(display.values(),key=lambda x:(-x['stats']['correct'],x['parameters']['model'],x.get('prompt_version','1.0'),x['id'])):
            if x['scope']!=scope or x['parameters']['backend']!='ollama':continue
            p=x['parameters'];t={'true':'Yes','false':'No','auto':'Automatic'}.get(p['thinking'],p['thinking']);st=x['stats']
            overview.append(f"| [{LABELS.get(p['model'],p['model'])}](runs.md#{x['anchor']}) | {t} | {x.get('prompt_version','1.0')} | {st['correct']}/{st['selected']} | {100*st['success_rate']:.1f}% | {p['max_tokens']:,} | {'Yes' if p.get('structured_output')=='schema' else 'No'} |")
        overview.append('')
    overview+=['## Files and verification','', '- [Prompt 1 versus prompt 2: four models](reports/20261123-prompt-comparison.md)','- [Qwen3.5: small/large, Thinking on/off](reports/20261121-qwen35-comparison.md)','- [Selected runs by model](runs/README.md)','- [All historical comparisons, including Thinking on/off](comparisons.md)','- [All original answers and settings](runs.md)','- [Detailed reports](reports/) and [provenance](provenance/README.md)','- [Archived original runs](archives/README.md); local TAR packages are ignored by Git.','', ('DeepSeek full results are now included; see [the detailed analysis](reports/20261119-deepseek-full.md).' if 'deepseek-r1-70b/full' in selected else 'DeepSeek has no imported complete 140-question result yet.')+' Local records do not report live server status. LM Studio experiments are excluded from this Mercury overview.','', '```bash','python3 scripts/build_results.py --check','python3 scripts/verify_artifacts.py','```','']
    comparison=comparison.replace('# Results\n','# All historical Mercury comparisons\n',1)
    return {'results/index.json':json.dumps(index,indent=2,ensure_ascii=False,allow_nan=False)+'\n','results/README.md':'\n'.join(overview),'results/comparisons.md':comparison,'results/runs.md':detail,'results/runs/README.md':'\n'.join(active)}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    stale=[]
    for name,text in outputs(ROOT).items():
        p=ROOT/name
        if args.check:
            if not p.exists() or p.read_text()!=text:stale.append(name)
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
    if stale:raise SystemExit('Stale generated files: '+', '.join(stale))
    print('Result catalogue verified.' if args.check else 'Generated results/index.json, results/README.md and results/runs.md.')

if __name__=='__main__':main()
